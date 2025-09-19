from datetime import datetime, timezone
from flask import current_app as app, render_template
from flask_mail import Message
from threading import Thread
import traceback
# from web.apis.utils.helpers import error_response, success_response
from web.extensions import mail, logger

def send_email(subject, sender=None, recipients=None, text_body='', html_body=''):
    """
    Sends an email asynchronously using Flask-Mail.
    
    Args:
        subject (str): The subject of the email.
        sender (str, optional): The email sender. Defaults to `MAIL_DEFAULT_SENDER` if not provided.
        recipients (list, optional): List of recipient email addresses.
        text_body (str, optional): The plain-text content of the email.
        html_body (str, optional): The HTML content of the email.

    """
    def send_async_email(app, msg):
        try:
            with app.app_context():
                mail.send(msg)
                print(f"Success: Email sent successfully. printing from `send_async_email!")
        except Exception:
            traceback.print_exc()

    # Use default sender from app configuration if sender is not provided
    if sender is None:
        sender = app.config.get('MAIL_DEFAULT_SENDER')

    # Only wrap in "Name <email>" format if it's just a plain email
    if isinstance(sender, str) and '@' in sender and '<' not in sender:
        # sender = f"Salenet <{sender}>"
        sender=("Salenet Support", f"{sender}")

    # Flask-Mail works best with (name, email) tuples
    # if isinstance(sender, str) and "<" in sender:
    #     # Bad format — strip to just the email
    #     import re
    #     match = re.search(r'<([^>]+)>', sender)
    #     sender = match.group(1) if match else sender

    if not recipients:
        raise ValueError("Recipients list cannot be empty.")

    # Create the email message
    msg = Message(subject, sender=sender, recipients=recipients)
    msg.body = text_body
    msg.html = html_body

    # Use Flask's application context in a separate thread
    try:
        # Thread(target=send_async_email, args=(app, msg)).start()
        Thread(target=send_async_email, args=(app._get_current_object(), msg)).start()
        return True
    except Exception as e:
        app.logger.error(f"Thread start failed: {e}")
        return False


# 

# from web import mail, app


# def send_async_email(app, msg):
#     """Send email in a separate thread."""
#     with app.app_context():
#         try:
#             mail.send(msg)
#             app.logger.info(f"Email sent successfully to {msg.recipients}")
#         except Exception as e:
#             app.logger.error(f"Email sending failed: {e}")


# def send_email(subject, sender, recipients, text_body, html_body=None):
#     """
#     Build and send an email. Returns True if queued for sending.
#     """
#     msg = Message(subject, sender=sender, recipients=recipients)
#     msg.body = text_body
#     if html_body:
#         msg.html = html_body

#     try:
#         Thread(target=send_async_email, args=(app, msg)).start()
#         return True
#     except Exception as e:
#         app.logger.error(f"Thread start failed: {e}")
#         return False

# #
def welcome_email(user):
    send_email(
        '[Salesnet] . Welcome to Internet of sales!',
        # sender="no-reply@techa.tech",
        recipients=[user.email],
        text_body=render_template('email/welcome.txt', user=user),
        html_body=render_template('email/welcome.html', user=user)
    )
    
# def recover_password_email(user):
#     token = user.make_token(token_type="recover_password")
#     send_email(
#         '[Techa] . Recover Your Password',
#         # sender="no-reply@techa.tech",
#         recipients=[user.email],
#         html_body=render_template('email/recover_password.html', user=user, token=token),
#         html_body=render_template('email/recover_password.text', user=user, token=token)
#     )

def recover_password_email(user):
    """Send password recovery email with proper template variables"""
    try:
        # Prepare all template variables
        template_vars = {
            'user': user,
            'verification_code': user.verification_code,
            'recovery_link': user.recovery_link,
            'token': user.recovery_token,
            'current_time': datetime.now(timezone.utc),
            'current_year': datetime.now().year,
            'client_ip': getattr(user, 'client_ip', 'Unknown'),
            'user_agent': getattr(user, 'user_agent', 'Unknown'),
            'expires_in': '1 hour',
            'company_name': 'Salesnet',
            'support_email': app.config.get('SUPPORT_EMAIL', 'support@techa.tech')
        }
        
        subject = f"[{template_vars['company_name']}] Password Recovery Code: {user.verification_code}"
        
        # Send email with proper template rendering
        return send_email(
            subject=subject,
            recipients=[user.email],
            html_body=render_template('email/recover_password.html', **template_vars),
            text_body=render_template('email/recover_password.txt', **template_vars)
        )
        
    except Exception as e:
        logger.error(f"Failed to send recovery email: {str(e)}")
        traceback.print_exc()
        return False

    
def reset_email(user):
    token = user.make_token(token_type="reset_password")
    send_email(
        '[Techa] . Reset Your Password',
        # sender="no-reply@techa.tech",
        recipients=[user.email],
        text_body=render_template('email/forgot.txt', user=user, token=token),
        html_body=render_template('email/forgot.html', user=user, token=token)
    )

def verify_email(user):
    token = user.make_token(token_type="verify_email")
    print("verification-token-emails ->", token)
    send_email(
        '[Techa] . Verify Your Email Address.',
        # sender="no-reply@techa.tech",
        recipients=[user.email],
        text_body=render_template('email/verify.txt', user=user, token=token),
        html_body=render_template('email/verify.html', user=user, token=token)
    )

def confirm_email(user):
    token = user.make_token(token_type="confirm_email")
    send_email(
        '[Techa] . Confirmations',
        sender="no-reply@techa.tech",
        recipients=[user.email],
        text_body=render_template('email/verify.txt', user=user, token=token),
        html_body=render_template('email/verify.html', user=user, token=token)
    )
