# # web/apis/utils/users/email.py
# from datetime import datetime, timezone
# from flask import current_app as app, render_template
# from flask_mail import Message
# from threading import Thread
# import traceback
# from datetime import datetime
# from flask import current_app, render_template
# from web.extensions import logger
# from web.apis.utils.serializers import error_response, success_response
# from web.extensions import mail, logger, db


# # ============================================
# # EMAIL FUNCTIONS
# # ============================================

# def send_email(subject, sender=None, recipients=None, text_body='', html_body=''):
#     """
#     Sends an email asynchronously using Flask-Mail.
    
#     Args:
#         subject (str): The subject of the email.
#         sender (str, optional): The email sender. Defaults to `MAIL_DEFAULT_SENDER` if not provided.
#         recipients (list, optional): List of recipient email addresses.
#         text_body (str, optional): The plain-text content of the email.
#         html_body (str, optional): The HTML content of the email.

#     """
#     def send_async_email(app, msg):
#         try:
#             with app.app_context():
#                 mail.send(msg)
#                 print(f"Success: Email sent successfully. printing from `send_async_email!")
#         except Exception:
#             traceback.print_exc()

#     # Use default sender from app configuration if sender is not provided
#     if sender is None:
#         sender = app.config.get('MAIL_DEFAULT_SENDER', 'Salesnet Support <hi@salesnet.ng>')

#     # Only wrap in "Name <email>" format if it's just a plain email
#     if isinstance(sender, str) and '@' in sender and '<' not in sender:
#         # sender = f"Salenet <{sender}>"
#         sender=("Salenet Support", f"{sender}")

#     # Flask-Mail works best with (name, email) tuples
#     # if isinstance(sender, str) and "<" in sender:
#     #     # Bad format — strip to just the email
#     #     import re
#     #     match = re.search(r'<([^>]+)>', sender)
#     #     sender = match.group(1) if match else sender

#     if not recipients:
#         raise ValueError("Recipients list cannot be empty.")

#     # Create the email message
#     msg = Message(subject, sender=sender, recipients=recipients)
#     msg.body = text_body
#     msg.html = html_body

#     # Use Flask's application context in a separate thread
#     try:
#         # Thread(target=send_async_email, args=(app, msg)).start()
#         Thread(target=send_async_email, args=(app._get_current_object(), msg)).start()
#         return True
#     except Exception as e:
#         app.logger.error(f"Thread start failed: {e}")
#         return False

# def welcome_email(user):
#     send_email(
#         '[Salesnet] . Welcome to Internet of sales!',
#         # sender="no-reply@techa.tech",
#         recipients=[user.email],
#         text_body=render_template('email/welcome.txt', user=user),
#         html_body=render_template('email/welcome.html', user=user)
#     )
    

# def recover_password_email(user):
#     """Send password recovery email with proper template variables"""
#     try:
#         # Prepare all template variables
#         template_vars = {
#             'user': user,
#             'verification_code': user.verification_code,
#             'recovery_link': user.recovery_link,
#             'token': user.recovery_token,
#             'current_time': datetime.now(timezone.utc),
#             'current_year': datetime.now().year,
#             'client_ip': getattr(user, 'client_ip', 'Unknown'),
#             'user_agent': getattr(user, 'user_agent', 'Unknown'),
#             'expires_in': '1 hour',
#             'company_name': 'Salesnet',
#             'support_email': app.config.get('SUPPORT_EMAIL', 'support@techa.tech')
#         }
        
#         subject = f"[{template_vars['company_name']}] Password Recovery Code: {user.verification_code}"
        
#         # Send email with proper template rendering
#         return send_email(
#             subject=subject,
#             recipients=[user.email],
#             html_body=render_template('email/recover_password.html', **template_vars),
#             text_body=render_template('email/recover_password.txt', **template_vars)
#         )
        
#     except Exception as e:
#         logger.error(f"Failed to send recovery email: {str(e)}")
#         traceback.print_exc()
#         return False

    
# def reset_email(user):
#     token = user.make_token(token_type="reset_password")
#     send_email(
#         '[Techa] . Reset Your Password',
#         # sender="no-reply@techa.tech",
#         recipients=[user.email],
#         text_body=render_template('email/forgot.txt', user=user, token=token),
#         html_body=render_template('email/forgot.html', user=user, token=token)
#     )

# def verify_email(user):
#     token = user.make_token(token_type="verify_email")
#     print("verification-token-emails ->", token)
#     send_email(
#         '[Techa] . Verify Your Email Address.',
#         # sender="no-reply@techa.tech",
#         recipients=[user.email],
#         text_body=render_template('email/verify.txt', user=user, token=token),
#         html_body=render_template('email/verify.html', user=user, token=token)
#     )

# def confirm_email(user):
#     token = user.make_token(token_type="confirm_email")
#     send_email(
#         '[Techa] . Confirmations',
#         sender="no-reply@techa.tech",
#         recipients=[user.email],
#         text_body=render_template('email/verify.txt', user=user, token=token),
#         html_body=render_template('email/verify.html', user=user, token=token)
#     )

# def handle_verify_email(user):
#     try:
#         if user.valid_email:
#             return success_response(f'Your email address, {user.username}, is already verified.')
#         user.valid_email = True
#         db.session.commit()
#         return success_response(f'Email address verified for {user.username}.')
#     except Exception as e:
        
#         return error_response(f"{e}")


# def send_verification_code_email(user):
#     """
#     Send email verification code during signup
    
#     Args:
#         user: User object or temporary user object with:
#             - email
#             - name (or username)
#             - email_verification_code
    
#     Returns:
#         bool: True if email sent successfully, False otherwise
#     """
#     try:
#         subject = "Verify Your Email - Salesnet"
        
#         context = {
#             'name': getattr(user, 'name', None) or getattr(user, 'username', 'User'),
#             'email': user.email,
#             'email_verification_code': user.email_verification_code,
#             'year': datetime.now().year
#         }
        
#         text_body = f"""
#         Hello {context['name']},
        
#         Thank you for signing up with Salesnet!
        
#         Your email verification code is: {user.email_verification_code}
        
#         This code expires in 10 minutes.
        
#         If you didn't request this, please ignore this email.
        
#         Best regards,
#         The Salesnet Team
#         """
        
#         html_body = render_template('email/verification_code.html', **context)
        
#         result = send_email(
#             subject=subject,
#             recipients=[user.email],
#             text_body=text_body,
#             html_body=html_body
#         )
        
#         if result:
#             logger.info(f"Verification code email sent to {user.email}")
#         else:
#             logger.error(f"Failed to send verification code email to {user.email}")
            
#         return result
        
#     except Exception as e:
#         logger.error(f"Error sending verification code email: {str(e)}")
#         return False


# def send_phone_verification_code_email(user):
#     """
#     Send phone verification code as backup (optional)
#     Can be used if SMS fails
#     """
#     try:
#         subject = "Your Phone Verification Code - Salesnet"
        
#         context = {
#             'name': getattr(user, 'name', None) or getattr(user, 'username', 'User'),
#             'email': user.email,
#             'phone': user.phone,
#             'phone_verification_code': user.phone_verification_code,
#             'year': datetime.now().year
#         }
        
#         text_body = f"""
#         Hello {context['name']},
        
#         Your phone verification code is: {user.phone_verification_code}
        
#         This code should have been sent to your phone {user.phone} via SMS.
#         If you didn't receive it, you can use this code instead.
        
#         This code expires in 10 minutes.
        
#         Best regards,
#         The Salesnet Team
#         """
        
#         html_body = render_template('email/phone_verification_code.html', **context)
        
#         result = send_email(
#             subject=subject,
#             recipients=[user.email],
#             text_body=text_body,
#             html_body=html_body
#         )
        
#         return result
        
#     except Exception as e:
#         logger.error(f"Error sending phone verification code email: {str(e)}")
#         return False


# def resend_verification_code(user, code_type='email'):
#     """
#     Resend verification code
    
#     Args:
#         user: User object with verification code
#         code_type: 'email' or 'phone'
    
#     Returns:
#         bool: Success status
#     """
#     try:
#         if code_type == 'email':
#             return send_verification_code_email(user)
#         elif code_type == 'phone':
#             # Send via SMS primarily, email as backup
#             from web.apis.utils.sms_service import send_verification_sms
            
#             sms_sent = send_verification_sms(user.phone, user.phone_verification_code)
            
#             if not sms_sent:
#                 # Fallback to email
#                 return send_phone_verification_code_email(user)
                
#             return sms_sent
#         else:
#             return False
            
#     except Exception as e:
#         logger.error(f"Error resending verification code: {str(e)}")
#         return False


# v2
# web/apis/utils/users/email.py
import traceback
from datetime import datetime, timezone

from flask import current_app as app, render_template
from flask_mail import Message

from web.apis.utils.resilience import send_email as queue_email, send_email_now
from web.apis.utils.serializers import error_response, success_response
from web.extensions import logger, db


# ============================================
# EMAIL FUNCTIONS
# ============================================

def send_email(subject, sender=None, recipients=None, text_body='', html_body='', urgent=False):
    """
    Build and send an email.

    urgent=True sends now and returns True only if the mail server accepts it.
    Otherwise the email is queued and True means it was queued.
    """
    if sender is None:
        sender = app.config.get('MAIL_DEFAULT_SENDER') or 'Salesnet Support <hi@salesnet.ng>'

    # Only wrap in "Name <email>" format if it's just a plain email
    if isinstance(sender, str) and '@' in sender and '<' not in sender:
        sender = ("Salesnet Support", sender)

    if not recipients:
        raise ValueError("Recipients list cannot be empty.")

    msg = Message(subject, sender=sender, recipients=recipients)
    msg.body = text_body
    msg.html = html_body

    return send_email_now(msg) if urgent else queue_email(msg)


def welcome_email(user):
    return send_email(
        '[Salesnet] . Welcome to Internet of sales!',
        recipients=[user.email],
        text_body=render_template('email/welcome.txt', user=user),
        html_body=render_template('email/welcome.html', user=user)
    )


def recover_password_email(user):
    """Send password recovery email with proper template variables"""
    try:
        template_vars = {
            'user': user,
            'verification_code': user.verification_code,
            'recovery_link': user.recovery_link,
            'token': user.recovery_token,
            'current_time': datetime.now(timezone.utc),
            'current_year': datetime.now().year,
            'client_ip': getattr(user, 'client_ip', 'Unknown'),
            'user_agent': getattr(user, 'user_agent', 'Unknown'),
            'expires_in': '10 minutes',
            'company_name': 'Salesnet',
            'support_email': app.config.get('SUPPORT_EMAIL', 'support@techa.tech')
        }

        return send_email(
            subject=f"[Salesnet] Password Recovery Code: {user.verification_code}",
            recipients=[user.email],
            html_body=render_template('email/recover_password.html', **template_vars),
            text_body=render_template('email/recover_password.txt', **template_vars),
            urgent=True
        )

    except Exception as e:
        logger.error(f"Failed to send recovery email: {str(e)}")
        traceback.print_exc()
        return False


def reset_email(user):
    token = user.make_token(token_type="reset_password")
    return send_email(
        '[Techa] . Reset Your Password',
        recipients=[user.email],
        text_body=render_template('email/forgot.txt', user=user, token=token),
        html_body=render_template('email/forgot.html', user=user, token=token),
        urgent=True
    )


def verify_email(user):
    token = user.make_token(token_type="verify_email")
    return send_email(
        '[Techa] . Verify Your Email Address.',
        recipients=[user.email],
        text_body=render_template('email/verify.txt', user=user, token=token),
        html_body=render_template('email/verify.html', user=user, token=token),
        urgent=True
    )


def confirm_email(user):
    token = user.make_token(token_type="confirm_email")
    return send_email(
        '[Techa] . Confirmations',
        sender="no-reply@techa.tech",
        recipients=[user.email],
        text_body=render_template('email/verify.txt', user=user, token=token),
        html_body=render_template('email/verify.html', user=user, token=token),
        urgent=True
    )


def handle_verify_email(user):
    try:
        if user.valid_email:
            return success_response(f'Your email address, {user.username}, is already verified.')
        user.valid_email = True
        db.session.commit()
        return success_response(f'Email address verified for {user.username}.')
    except Exception as e:
        return error_response(f"{e}")


def send_verification_code_email(user):
    """
    Send email verification code during signup

    Args:
        user: User object or temporary user object with email,
              name (or username) and email_verification_code

    Returns:
        bool: True if the mail server accepted it, False otherwise
    """
    try:
        context = {
            'name': getattr(user, 'name', None) or getattr(user, 'username', 'User'),
            'email': user.email,
            'email_verification_code': user.email_verification_code,
            'year': datetime.now().year
        }

        text_body = f"""
        Hello {context['name']},

        Thank you for signing up with Salesnet!

        Your email verification code is: {user.email_verification_code}

        This code expires in 10 minutes.

        If you didn't request this, please ignore this email.

        Best regards,
        The Salesnet Team
        """

        result = send_email(
            subject="Verify Your Email - Salesnet",
            recipients=[user.email],
            text_body=text_body,
            html_body=render_template('email/verification_code.html', **context),
            urgent=True
        )

        if result:
            logger.info(f"Verification code email sent to {user.email}")
        else:
            logger.error(f"Failed to send verification code email to {user.email}")

        return result

    except Exception as e:
        logger.error(f"Error sending verification code email: {str(e)}")
        return False


def send_phone_verification_code_email(user):
    """
    Send phone verification code as backup (optional)
    Can be used if SMS fails
    """
    try:
        context = {
            'name': getattr(user, 'name', None) or getattr(user, 'username', 'User'),
            'email': user.email,
            'phone': user.phone,
            'phone_verification_code': user.phone_verification_code,
            'year': datetime.now().year
        }

        text_body = f"""
        Hello {context['name']},

        Your phone verification code is: {user.phone_verification_code}

        This code should have been sent to your phone {user.phone} via SMS.
        If you didn't receive it, you can use this code instead.

        This code expires in 10 minutes.

        Best regards,
        The Salesnet Team
        """

        return send_email(
            subject="Your Phone Verification Code - Salesnet",
            recipients=[user.email],
            text_body=text_body,
            html_body=render_template('email/phone_verification_code.html', **context),
            urgent=True
        )

    except Exception as e:
        logger.error(f"Error sending phone verification code email: {str(e)}")
        return False


def resend_verification_code(user, code_type='email'):
    """
    Resend verification code

    Args:
        user: User object with verification code
        code_type: 'email' or 'phone'

    Returns:
        bool: Success status
    """
    try:
        if code_type == 'email':
            return send_verification_code_email(user)
        elif code_type == 'phone':
            # Send via SMS primarily, email as backup
            from web.apis.utils.users.termii_msg_service import send_verification_sms

            sms_sent = send_verification_sms(user.phone, user.phone_verification_code)

            if not sms_sent:
                return send_phone_verification_code_email(user)

            return sms_sent
        else:
            return False

    except Exception as e:
        logger.error(f"Error resending verification code: {str(e)}")
        return False

