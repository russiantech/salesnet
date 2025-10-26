from flask import Blueprint, current_app as app, jsonify
from web.apis.utils.users.email import send_email

test_bp = Blueprint("test", __name__)

from flask import jsonify
@test_bp.route("/routes")
def site_map():
    links = []
    # for rule in app.url_map.iter_rules():
    for rule in app.url_map._rules:
        print(rule.rule)
        """ Filter out rules we can't navigate to in a browser, and rules that require parameters """
        links.append({'url': rule.rule, 'view': rule.endpoint})
    return jsonify(links), 200

@test_bp.route('/test-recovery-temp')
def test_recovery_email_temp():
    try:
        return render_template('email/recover_password.html')
    except Exception as e:
        return f"test-recovery-temp error: {str(e)}"
    
@test_bp.route('/test-email3')
def test_email3():
    try:
        msg = Message(
            'Test Email',
            sender=app.config['MAIL_USERNAME'],
            recipients=['jameschristo962@gmail.com']
        )
        msg.body = 'Test email body, suffering somebody since.'
        mail.send(msg)
        return "Email sent successfully!"
    except Exception as e:
        return f"Email failed: {str(e)}"

@test_bp.route("/test-email")
def test_email():
    try:
        send_email(
            sender=("Salenet Support", "hi@salenet.ng"),
            subject="Test Email from SalesNet",
            # recipients=["chrisjsmez@gmail.com", "jameschristo962@gmail.com"], 
            recipients=["chrisjsmez@gmail.com", "jameschristo962@gmail.com"], 
            text_body="Hello! This is a plain-text test email.",
            html_body="<p>Hello! This is a <b>test</b> email from <i>SalesNet</i> ON SUNDAY!!!.</p>"
        )
        return jsonify({"message": f"Test email sent successfully! Sender: {current_app.config.get('MAIL_DEFAULT_SENDER')}, Recipients: {['Techa <' + r + '>' for r in ['chrisjsmez@gmail.com', 'jameschristo962@gmail.com']]}" }), 200
    except Exception as e:
        
        return jsonify({"error": str(e)}), 500

# Updated email.py
from flask import current_app, render_template
from flask_mail import Message
from threading import Thread
import traceback
from web.extensions import mail

@test_bp.route("/debug-mail-config")
def debug_mail_config():
    config = {
        'MAIL_SERVER': current_app.config.get('MAIL_SERVER'),
        'MAIL_PORT': current_app.config.get('MAIL_PORT'),
        'MAIL_USE_SSL': current_app.config.get('MAIL_USE_SSL'),
        'MAIL_USE_TLS': current_app.config.get('MAIL_USE_TLS'),
        'MAIL_USERNAME': current_app.config.get('MAIL_USERNAME'),
        'MAIL_DEFAULT_SENDER': current_app.config.get('MAIL_DEFAULT_SENDER'),
        'MAIL_PASSWORD': ('***', current_app.config.get('MAIL_PASSWORD')) if current_app.config.get('MAIL_PASSWORD') else None
    }
    return jsonify(config)

def send_email_sync(subject, sender=None, recipients=None, text_body='', html_body=''):
    """
    Sends an email synchronously (blocking) and returns success/failure status.
    Use this for testing or when you need immediate feedback.
    """
    # Use default sender from app configuration if sender is not provided
    if sender is None:
        sender = current_app.config.get('MAIL_DEFAULT_SENDER')

    # Ensure the sender is in the format "Sender Name <email>"
    if isinstance(sender, str) and '@' in sender:
        sender = f"Techa <{sender}>"
        
    if not recipients:
        raise ValueError("Recipients list cannot be empty.")

    # Create the email message
    msg = Message(subject, sender=sender, recipients=recipients)
    msg.body = text_body
    msg.html = html_body

    try:
        # Send email synchronously
        mail.send(msg)
        print(f"Success: Email sent successfully!")
        return True, f"Email sent successfully! from {sender}, {recipients}"
    except Exception as e:
        error_msg = f"Failed to send email: {str(e)}"
        print(f"Error: {error_msg}")
        traceback.print_exc()
        return False, error_msg

def send_email_async(subject, sender=None, recipients=None, text_body='', html_body='', callback=None):
    """
    Sends an email asynchronously using Flask-Mail.
    
    Args:
        subject (str): The subject of the email.
        sender (str, optional): The email sender. Defaults to `MAIL_DEFAULT_SENDER` if not provided.
        recipients (list, optional): List of recipient email addresses.
        text_body (str, optional): The plain-text content of the email.
        html_body (str, optional): The HTML content of the email.
        callback (function, optional): Function to call with success/failure result.
    """
    def send_async_email(app, msg, callback=None):
        try:
            with app.app_context():
                mail.send(msg)
                print("Success: Email sent successfully!")
                if callback:
                    callback(True, "Email sent successfully!")
        except Exception as e:
            error_msg = f"Failed to send email: {str(e)}"
            print(f"Error: {error_msg}")
            traceback.print_exc()
            if callback:
                callback(False, error_msg)

    # Use default sender from app configuration if sender is not provided
    if sender is None:
        sender = current_app.config.get('MAIL_DEFAULT_SENDER')

    # Ensure the sender is in the format "Sender Name <email>"
    if isinstance(sender, str) and '@' in sender:
        sender = f"Techa <{sender}>"
        
    if not recipients:
        raise ValueError("Recipients list cannot be empty.")

    # Create the email message
    msg = Message(subject, sender=sender, recipients=recipients)
    msg.body = text_body
    msg.html = html_body

    # Use Flask's application context in a separate thread
    Thread(target=send_async_email, args=(current_app._get_current_object(), msg, callback)).start()

# Keep the original function for backward compatibility but rename it
def send_email(subject, sender=None, recipients=None, text_body='', html_body=''):
    """
    Original async function - kept for backward compatibility.
    Consider using send_email_sync for testing or send_email_async with callback for production.
    """
    send_email_async(subject, sender, recipients, text_body, html_body)


# Updated route implementations
@test_bp.route("/test-email1")
def test_email2():
    try:
        
        # Use synchronous version for testing to get immediate feedback
        success, message = send_email_sync(
            subject="Test Email from SalesNet",
            recipients=["chrisjsmez@gmail.com", "jameschristo962@gmail.com"], 
            text_body="Hello! This is a plain-text test email.",
            html_body="<p>Hello! This is a <b>test</b> email from <i>SalesNet</i>.locals</p>"
        )
        
        if success:
            return jsonify({"message": message}), 200
        else:
            return jsonify({"error": message}), 500
            
    except Exception as e:
        return jsonify({"error": f"Unexpected error: {str(e)}"}), 500

@test_bp.route("/test-email-async")
def test_email_async():
    """
    Alternative async test with callback logging (for demonstration)
    """
    def email_callback(success, message):
        if success:
            print(f"✅ Async email sent: {message}")
        else:
            print(f"❌ Async email failed: {message}")
    
    try:
        send_email_async(
            subject="Async Test Email from SalesNet",
            recipients=["chrisjsmez@gmail.com", "jameschristo962@gmail.com"], 
            text_body="Hello! This is an async test email.",
            html_body="<p>Hello! This is an <b>async test</b> email from <i>SalesNet</i>.</p>",
            callback=email_callback
        )
        return jsonify({"message": "Async email queued successfully! Check console for actual result."}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# Updated utility functions for production use
def reset_email(user):
    """Use async version for production since password reset isn't time-critical"""
    token = user.make_token(token_type="reset_password")
    
    def callback(success, message):
        if success:
            print(f"✅ Password reset email sent to {user.email}")
        else:
            print(f"❌ Failed to send password reset email to {user.email}: {message}")
    
    send_email_async(
        '[Techa] . Reset Your Password',
        recipients=[user.email],
        text_body=render_template('email/forgot.txt', user=user, token=token),
        html_body=render_template('email/forgot.html', user=user, token=token),
        callback=callback
    )

def verify_email(user):
    """Use async version for production"""
    token = user.make_token(token_type="verify_email")
    print("verification-token-emails ->", token)
    
    def callback(success, message):
        if success:
            print(f"✅ Verification email sent to {user.email}")
        else:
            print(f"❌ Failed to send verification email to {user.email}: {message}")
    
    send_email_async(
        '[Techa] . Verify Your Email Address.',
        recipients=[user.email],
        text_body=render_template('email/verify.txt', user=user, token=token),
        html_body=render_template('email/verify.html', user=user, token=token),
        callback=callback
    )

def confirm_email(user):
    """Use async version for production"""
    token = user.make_token(token_type="confirm_email")
    
    def callback(success, message):
        if success:
            print(f"✅ Confirmation email sent to {user.email}")
        else:
            print(f"❌ Failed to send confirmation email to {user.email}: {message}")
    
    send_email_async(
        '[Techa] . Confirmations',
        sender="no-reply@techa.tech",
        recipients=[user.email],
        text_body=render_template('email/verify.txt', user=user, token=token),
        html_body=render_template('email/verify.html', user=user, token=token),
        callback=callback
    )