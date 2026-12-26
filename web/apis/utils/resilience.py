"""Outbound email/SMS that cannot block or crash requests, plus a global error handler."""
import logging
import smtplib
import time
from concurrent.futures import ThreadPoolExecutor
from email.utils import parseaddr
from threading import BoundedSemaphore

import requests
from flask import current_app, jsonify
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from werkzeug.exceptions import HTTPException

log = logging.getLogger(__name__)

_pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix='outbound')
_slots = BoundedSemaphore(200)  # caps the backlog during a long outage


def _submit(task, *args):
    if not _slots.acquire(blocking=False):
        log.error('Outbound queue full; dropped %s', task.__name__)
        return False

    def run():
        try:
            task(*args)
        except Exception:
            log.exception('%s failed', task.__name__)
        finally:
            _slots.release()

    try:
        _pool.submit(run)
    except RuntimeError:  # process is shutting down
        _slots.release()
        log.error('Could not queue %s', task.__name__)
        return False
    return True


def _connect(cfg):
    cls = smtplib.SMTP_SSL if cfg['MAIL_USE_SSL'] else smtplib.SMTP
    smtp = cls(cfg['MAIL_SERVER'], cfg['MAIL_PORT'], timeout=cfg['MAIL_TIMEOUT'])
    try:
        if cfg['MAIL_USE_TLS'] and not cfg['MAIL_USE_SSL']:
            smtp.starttls()
        if cfg['MAIL_USERNAME']:
            smtp.login(cfg['MAIL_USERNAME'], cfg['MAIL_PASSWORD'])
    except Exception:
        smtp.close()
        raise
    return smtp


def _deliver_email(cfg, sender, recipients, body, attempts=3):
    for attempt in range(1, attempts + 1):
        try:
            smtp = _connect(cfg)
            break
        except OSError as exc:  # covers DNS, timeout and SMTP errors
            log.warning('SMTP connect to %s failed (%s/%s): %s', cfg['MAIL_SERVER'], attempt, attempts, exc)
            if attempt == attempts:
                raise
            time.sleep(2 ** attempt)
    with smtp:
        refused = smtp.sendmail(sender, recipients, body)  # sent once, so no duplicates
    # warning level so it shows even when logging is not configured
    log.warning('Email accepted by %s: from=%r to=%r refused=%r',
                cfg['MAIL_SERVER'], sender, recipients, refused or None)


def send_email(msg):
    """Queue a flask_mail.Message. Call inside a request or app context. Never raises."""
    try:
        cfg = dict(current_app.config)
        if cfg.get('MAIL_SUPPRESS_SEND', cfg.get('TESTING')):
            return True
        return _submit(_deliver_email, cfg, parseaddr(msg.sender)[1],
                       list(msg.send_to), msg.as_bytes())
    except Exception:
        log.exception('Could not prepare email')
        return False


def send_email_now(msg):
    """Send immediately, for OTP, password reset and verification mail.

    Returns True once the mail server accepts it, False if it fails. Never raises.
    """
    try:
        cfg = current_app.config
        if cfg.get('MAIL_SUPPRESS_SEND', cfg.get('TESTING')):
            return True
        # two attempts only, because a user is waiting
        _deliver_email(cfg, parseaddr(msg.sender)[1], list(msg.send_to), msg.as_bytes(), attempts=2)
        return True
    except Exception:
        log.exception('Email not sent')
        return False


def _deliver_sms(url, payload):
    # Retry only failures to connect; a request that may have arrived is not resent.
    retry = Retry(total=3, connect=3, read=0, status=0, other=0,
                  backoff_factor=1, allowed_methods=None)
    with requests.Session() as session:
        session.mount('https://', HTTPAdapter(max_retries=retry))
        response = session.post(url, json=payload, timeout=(5, 15))
        response.raise_for_status()


def send_sms(to, text):
    """Queue a Termii SMS. Returns True if queued, not if delivered. Never raises."""
    try:
        cfg = current_app.config
        if not cfg.get('TERMII_API_KEY'):
            log.error('TERMII_API_KEY is not set; SMS not sent')
            return False
        payload = {
            'api_key': cfg['TERMII_API_KEY'], 'to': to, 'sms': text,
            'from': cfg['TERMII_SENDER_ID'], 'channel': cfg['TERMII_CHANNEL'],
            'type': 'plain',
        }
        return _submit(_deliver_sms, cfg['TERMII_API_URL'], payload)
    except Exception:
        log.exception('Could not prepare SMS')
        return False


def init_resilience(app, db):
    @app.errorhandler(Exception)
    def handle_unexpected(exc):
        if isinstance(exc, HTTPException):
            return exc
        log.exception('Unhandled error')
        try:
            db.session.rollback()
        except Exception:
            log.exception('Rollback failed')
        return jsonify(error='Something went wrong. Please try again.'), 500
