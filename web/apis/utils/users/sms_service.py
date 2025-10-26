# # v2

# """
# SMS utility functions for Salesnet
# Handles asynchronous SMS sending via Brevo API
# """

# from flask import current_app, Flask
# from threading import Thread
# import traceback
# import requests
# from web.extensions import logger

# # ============================================
# # SMS FUNCTIONS (Brevo Integration)
# # ============================================

# def send_async_sms(app: Flask, phone_number: str, message: str, sender: str):
#     """Send SMS in background thread"""
#     try:
#         with app.app_context():
#             api_key = current_app.config.get('BREVO_API_KEY')
#             api_url = current_app.config.get('BREVO_SMS_API_URL', 'https://api.brevo.com/v3/transactionalSMS/sms')
            
#             headers = {
#                 'api-key': api_key,
#                 'Content-Type': 'application/json',
#             }
            
#             data = {
#                 "sender": sender,
#                 "recipient": phone_number,
#                 "content": message,
#                 "type": "transactional"
#             }
            
#             response = requests.post(api_url, headers=headers, json=data, timeout=30)
            
#             if response.status_code in [200, 201]:
#                 logger.info(f"SMS sent successfully to {phone_number}")
#                 return True
#             else:
#                 logger.error(f"SMS sending failed: {response.status_code} - {response.text}")
#                 return False
                
#     except requests.Timeout:
#         logger.error(f"SMS request timed out for {phone_number}")
#         return False
#     except Exception as e:
#         logger.error(f"SMS sending error: {e}")
#         traceback.print_exc()
#         return False


# def send_sms(phone_number: str, message: str, sender: str = None, sync: bool = False) -> bool:
#     """
#     Send SMS via Brevo API
    
#     Args:
#         phone_number (str): Recipient phone number (E.164 format recommended)
#         message (str): SMS message content
#         sender (str, optional): Sender name/number. Defaults to config value
#         sync (bool): If True, send synchronously; if False, send in background
    
#     Returns:
#         bool: True if SMS queued/sent successfully, False otherwise
#     """
#     try:
#         # Validate Brevo API key is configured
#         api_key = current_app.config.get('BREVO_API_KEY')
#         if not api_key:
#             logger.error("BREVO_API_KEY not configured")
#             return False
        
#         # Use default sender if not provided
#         if sender is None:
#             sender = current_app.config.get('BREVO_SMS_SENDER', 'Salesnet')
        
#         # Validate phone number format (basic check)
#         if not phone_number or not phone_number.strip():
#             raise ValueError("Phone number cannot be empty")
        
#         # Clean phone number (remove spaces, dashes)
#         phone_number = phone_number.strip().replace(' ', '').replace('-', '')
        
#         # Validate message
#         if not message or len(message) > 160:
#             raise ValueError("Message must be between 1-160 characters")
        
#         if sync:
#             # Send synchronously
#             return send_async_sms(current_app._get_current_object(), phone_number, message, sender)
#         else:
#             # Send in background thread
#             Thread(
#                 target=send_async_sms,
#                 args=(current_app._get_current_object(), phone_number, message, sender)
#             ).start()
#             return True
        
#     except Exception as e:
#         logger.error(f"Failed to queue SMS: {e}")
#         traceback.print_exc()
#         return False


# # ============================================
# # SMS TEMPLATES
# # ============================================

# def send_verification_sms(phone_number: str, verification_code: str) -> bool:
#     """
#     Send SMS verification code
    
#     Args:
#         phone_number (str): Recipient phone number
#         verification_code (str): Verification code to send
    
#     Returns:
#         bool: True if SMS sent successfully, False otherwise
#     """
#     try:
#         company_name = current_app.config.get('COMPANY_NAME', 'Salesnet')
#         message = f"Your {company_name} verification code is: {verification_code}. Valid for 10 minutes."
        
#         return send_sms(phone_number, message)
        
#     except Exception as e:
#         logger.error(f"Failed to send verification SMS: {e}")
#         traceback.print_exc()
#         return False


# def send_password_reset_sms(phone_number, reset_code):
#     """
#     Send SMS password reset code
    
#     Args:
#         phone_number (str): Recipient phone number
#         reset_code (str): Password reset code
    
#     Returns:
#         bool: True if SMS sent successfully, False otherwise
#     """
#     try:
#         company_name = current_app.config.get('COMPANY_NAME', 'Salesnet')
#         message = f"Your {company_name} password reset code is: {reset_code}. Do not share this code."
        
#         return send_sms(phone_number, message)
        
#     except Exception as e:
#         logger.error(f"Failed to send password reset SMS: {e}")
#         traceback.print_exc()
#         return False


# def send_welcome_sms(phone_number: str, user_name: str = None):
#     """
#     Send welcome SMS to new user
    
#     Args:
#         phone_number (str): Recipient phone number
#         user_name (str, optional): User's name for personalization
    
#     Returns:
#         bool: True if SMS sent successfully, False otherwise
#     """
#     try:
#         company_name = current_app.config.get('COMPANY_NAME', 'Salesnet')
        
#         if user_name:
#             message = f"Welcome to {company_name}, {user_name}! Thanks for joining us."
#         else:
#             message = f"Welcome to {company_name}! Thanks for joining us."
        
#         return send_sms(phone_number, message)
        
#     except Exception as e:
#         logger.error(f"Failed to send welcome SMS: {e}")
#         traceback.print_exc()
#         return False


# def send_verification_sms_twilio(phone: str, code: str) -> bool:
#     """
#     Send SMS verification code
#     Implement with your SMS provider (Twilio, etc.)
#     """
#     try:
#         # Example with Twilio (you'll need to implement this)
#         # from twilio.rest import Client
#         # client = Client(account_sid, auth_token)
#         # message = client.messages.create(
#         #     body=f"Your Salesnet verification code is: {code}",
#         #     from_='+1234567890',
#         #     to=phone
#         # )
#         # return message.sid is not None
        
#         # For now, log it (REMOVE IN PRODUCTION)
#         logger.info(f"SMS Code for {phone}: {code}")
#         return True
        
#     except Exception as e:
#         logger.error(f"SMS sending failed: {str(e)}")
#         return False


# def send_otp_sms(phone_number, otp_code, purpose="login"):
#     """
#     Send OTP SMS for various purposes
    
#     Args:
#         phone_number (str): Recipient phone number
#         otp_code (str): OTP code
#         purpose (str): Purpose of OTP (login, transaction, etc.)
    
#     Returns:
#         bool: True if SMS sent successfully, False otherwise
#     """
#     try:
#         company_name = current_app.config.get('COMPANY_NAME', 'Salesnet')
#         message = f"Your {company_name} {purpose} OTP is: {otp_code}. Valid for 5 minutes. Do not share."
        
#         return send_sms(phone_number, message)
        
#     except Exception as e:
#         logger.error(f"Failed to send OTP SMS: {e}")
#         traceback.print_exc()
#         return False


# # ============================================
# # DUAL CHANNEL FUNCTIONS (Email + SMS)
# # ============================================

# def send_dual_verification(user, verification_code):
#     """
#     Send verification code via both email and SMS
    
#     Args:
#         user: User object with email and phone attributes
#         verification_code: Verification code to send
    
#     Returns:
#         dict: Status of email and SMS sending
#     """
#     results = {
#         'email': False,
#         'sms': False
#     }
    
#     try:
#         # Send email
#         if user.email:
#             results['email'] = recover_password_email(user)
        
#         # Send SMS if phone number available
#         if hasattr(user, 'phone') and user.phone:
#             results['sms'] = send_verification_sms(user.phone, verification_code)
        
#         return results
        
#     except Exception as e:
#         logger.error(f"Failed to send dual verification: {e}")
#         traceback.print_exc()
#         return results


# # ============================================
# # EXPORT ALL FUNCTIONS
# # ============================================

# __all__ = [
#     # Email functions
#     'send_email',
#     'welcome_email',
#     'recover_password_email',
#     'reset_password_email',
#     'verify_email',
#     'confirm_email',
    
#     # SMS functions
#     'send_sms',
#     'send_verification_sms',
#     'send_password_reset_sms',
#     'send_welcome_sms',
#     'send_otp_sms',
    
#     # Dual channel
#     'send_dual_verification'
# ]

# v3
# This version tries to determine the country code as brevo requires phone numbers in this format:
"""
Smart SMS utility functions with automatic country detection
"""

from flask import current_app, request
from threading import Thread
import traceback
import requests
import re
from web.extensions import logger
import phonenumbers
from phonenumbers import geocoder, carrier, NumberParseException


# Country code mapping from common formats
COUNTRY_CODE_MAP = {
    # Africa
    'NG': '+234', 'nigeria': '+234',
    'GH': '+233', 'ghana': '+233',
    'ZA': '+27', 'south africa': '+27',
    'KE': '+254', 'kenya': '+254',
    'EG': '+20', 'egypt': '+20',
    'TZ': '+255', 'tanzania': '+255',
    
    # North America
    'US': '+1', 'usa': '+1', 'united states': '+1',
    'CA': '+1', 'canada': '+1',
    
    # Europe
    'GB': '+44', 'uk': '+44', 'united kingdom': '+44',
    'FR': '+33', 'france': '+33',
    'DE': '+49', 'germany': '+49',
    'IT': '+39', 'italy': '+39',
    'ES': '+34', 'spain': '+34',
    
    # Asia
    'IN': '+91', 'india': '+91',
    'CN': '+86', 'china': '+86',
    'JP': '+81', 'japan': '+81',
    'PK': '+92', 'pakistan': '+92',
    'BD': '+880', 'bangladesh': '+880',
    'ID': '+62', 'indonesia': '+62',
    'PH': '+63', 'philippines': '+63',
    
    # Middle East
    'SA': '+966', 'saudi arabia': '+966',
    'AE': '+971', 'uae': '+971', 'dubai': '+971',
    'TR': '+90', 'turkey': '+90',
    
    # Oceania
    'AU': '+61', 'australia': '+61',
    'NZ': '+64', 'new zealand': '+64',
}


def get_country_from_ip():
    """
    Detect country from user's IP address using request headers
    
    Returns:
        str: Country code (e.g., 'NG', 'US') or None
    """
    try:
        # Try to get country from Cloudflare header (if using Cloudflare)
        country = request.headers.get('CF-IPCountry')
        if country and country != 'XX':
            return country.upper()
        
        # Try to get IP address
        ip = request.headers.get('X-Forwarded-For', request.remote_addr)
        if ip:
            # Split if multiple IPs
            ip = ip.split(',')[0].strip()
            
            # Use ip-api.com for geolocation (free, no API key needed)
            try:
                response = requests.get(
                    f'http://ip-api.com/json/{ip}',
                    timeout=2
                )
                if response.status_code == 200:
                    data = response.json()
                    if data.get('status') == 'success':
                        return data.get('countryCode')
            except Exception as e:
                logger.debug(f"IP geolocation failed: {e}")
        
        return None
        
    except Exception as e:
        logger.debug(f"Country detection from IP failed: {e}")
        return None


def get_country_code_for_region(country_code_or_name):
    """
    Get phone country code from country code or name
    
    Args:
        country_code_or_name (str): Country code ('NG', 'US') or name ('Nigeria')
    
    Returns:
        str: Phone country code (e.g., '+234') or None
    """
    if not country_code_or_name:
        return None
    
    lookup = country_code_or_name.lower().strip()
    return COUNTRY_CODE_MAP.get(lookup) or COUNTRY_CODE_MAP.get(lookup.upper())


def detect_country_code(phone_number=None, user_country=None):
    """
    Intelligently detect the appropriate country code
    
    Priority:
    1. If phone already has country code, use it
    2. Use user's provided country
    3. Detect from IP address
    4. Fall back to default from config
    
    Args:
        phone_number (str): Phone number (may already have country code)
        user_country (str): User's country code or name (optional)
    
    Returns:
        str: Country code (e.g., '+234')
    """
    # 1. Check if phone already has country code
    if phone_number:
        cleaned = re.sub(r'[\s\-\(\)]', '', phone_number.strip())
        if cleaned.startswith('+'):
            # Extract country code (first 1-4 digits after +)
            match = re.match(r'\+(\d{1,4})', cleaned)
            if match:
                return f'+{match.group(1)}'
        
        # Check if starts with known country code (without +)
        for country_code in ['+234', '+1', '+44', '+91', '+86', '+233']:
            if cleaned.startswith(country_code.lstrip('+')):
                return country_code
    
    # 2. Use user's provided country
    if user_country:
        country_code = get_country_code_for_region(user_country)
        if country_code:
            logger.info(f"Using country code {country_code} from user country: {user_country}")
            return country_code
    
    # 3. Try to detect from IP
    try:
        detected_country = get_country_from_ip()
        if detected_country:
            country_code = get_country_code_for_region(detected_country)
            if country_code:
                logger.info(f"Detected country code {country_code} from IP: {detected_country}")
                return country_code
    except Exception as e:
        logger.debug(f"IP-based country detection failed: {e}")
    
    # 4. Fall back to config default
    default = current_app.config.get('DEFAULT_COUNTRY_CODE', '+234')
    logger.info(f"Using default country code: {default}")
    return default


def parse_phone_number(phone_number, country_hint=None):
    """
    Parse phone number using phonenumbers library (Google's libphonenumber)
    
    Args:
        phone_number (str): Phone number to parse
        country_hint (str): Country code hint (e.g., 'NG', 'US')
    
    Returns:
        phonenumbers.PhoneNumber or None
    """
    try:
        # If no country hint, try to detect
        if not country_hint:
            detected_code = detect_country_code(phone_number)
            # Convert +234 to 'NG'
            country_hint = None
            for code, phone_code in COUNTRY_CODE_MAP.items():
                if phone_code == detected_code and len(code) == 2:
                    country_hint = code
                    break
        
        # Try to parse
        parsed = phonenumbers.parse(phone_number, country_hint)
        
        # Validate
        if phonenumbers.is_valid_number(parsed):
            return parsed
        
        return None
        
    except NumberParseException as e:
        logger.debug(f"Failed to parse phone number {phone_number}: {e}")
        return None


def format_phone_number(phone_number, user_country=None):
    """
    Intelligently format phone number to E.164 international format
    
    Args:
        phone_number (str): Phone number in any format
        user_country (str): User's country code or name (optional)
    
    Returns:
        str: Formatted phone number in E.164 format or None
    
    Examples:
        format_phone_number('08012345678')  # Nigeria (from IP) -> '+2348012345678'
        format_phone_number('5551234567', 'US')  # -> '+15551234567'
        format_phone_number('+2348012345678')  # Already formatted -> '+2348012345678'
    """
    if not phone_number:
        return None
    
    # Clean phone number
    cleaned = re.sub(r'[\s\-\(\)]', '', phone_number.strip())
    
    # If already in E.164 format and valid, return it
    if cleaned.startswith('+'):
        try:
            parsed = parse_phone_number(cleaned)
            if parsed:
                return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
        except Exception:
            pass
    
    # Detect appropriate country code
    country_code = detect_country_code(cleaned, user_country)
    
    # Remove leading zeros
    cleaned = cleaned.lstrip('0')
    
    # If it already starts with country code (without +)
    country_digits = country_code.lstrip('+')
    if cleaned.startswith(country_digits):
        formatted = f'+{cleaned}'
    else:
        # Add country code
        formatted = f'{country_code}{cleaned}'
    
    # Validate using phonenumbers library
    try:
        parsed = parse_phone_number(formatted)
        if parsed and phonenumbers.is_valid_number(parsed):
            return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
    except Exception:
        pass
    
    # Fallback: return formatted if it looks valid
    if len(formatted) >= 10 and formatted.startswith('+'):
        return formatted
    
    return None


def validate_phone_number(phone_number):
    """
    Validate phone number using phonenumbers library
    
    Args:
        phone_number (str): Phone number to validate
    
    Returns:
        bool: True if valid, False otherwise
    """
    if not phone_number:
        return False
    
    try:
        parsed = parse_phone_number(phone_number)
        return parsed is not None and phonenumbers.is_valid_number(parsed)
    except Exception:
        # Fallback to regex validation
        pattern = r'^\+[1-9]\d{1,14}$'
        return bool(re.match(pattern, phone_number))


def get_phone_info(phone_number):
    """
    Get information about a phone number
    
    Args:
        phone_number (str): Phone number
    
    Returns:
        dict: Phone number information
    """
    try:
        parsed = parse_phone_number(phone_number)
        if not parsed:
            return None
        
        return {
            'formatted': phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164),
            'international': phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.INTERNATIONAL),
            'national': phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.NATIONAL),
            'country_code': f'+{parsed.country_code}',
            'country': geocoder.description_for_number(parsed, 'en'),
            'carrier': carrier.name_for_number(parsed, 'en'),
            'is_valid': phonenumbers.is_valid_number(parsed),
            'number_type': phonenumbers.number_type(parsed)
        }
    except Exception as e:
        logger.error(f"Failed to get phone info: {e}")
        return None


def send_async_sms(app, phone_number, message, sender, user_country=None):
    """Send SMS in background thread with automatic country detection"""
    try:
        with app.app_context():
            api_key = current_app.config.get('BREVO_API_KEY')
            api_url = current_app.config.get('BREVO_SMS_API_URL', 'https://api.brevo.com/v3/transactionalSMS/sms')
            
            if not api_key:
                logger.error("BREVO_API_KEY not configured")
                return False
            
            headers = {
                'api-key': api_key,
                'Content-Type': 'application/json',
            }
            
            # Format phone number with intelligent country detection
            formatted_phone = format_phone_number(phone_number, user_country)
            
            if not formatted_phone:
                logger.error(f"Invalid phone number format: {phone_number}")
                return False
            
            if not validate_phone_number(formatted_phone):
                logger.error(f"Phone number validation failed: {formatted_phone}")
                return False
            
            data = {
                "sender": sender,
                "recipient": formatted_phone,
                "content": message,
                "type": "transactional"
            }
            
            logger.info(f"Sending SMS to {formatted_phone} via Brevo")
            
            response = requests.post(api_url, headers=headers, json=data, timeout=30)
            
            if response.status_code in [200, 201]:
                logger.info(f"SMS sent successfully to {formatted_phone}")
                return True
            else:
                logger.error(f"SMS sending failed: {response.status_code} - {response.text}")
                return False
                
    except requests.Timeout:
        logger.error(f"SMS request timed out for {phone_number}")
        return False
    except Exception as e:
        logger.error(f"SMS sending error: {e}")
        traceback.print_exc()
        return False


def send_sms(phone_number, message, sender=None, sync=False, user_country=None):
    """
    Send SMS with automatic country detection from IP
    
    Args:
        phone_number (str): Recipient phone number (any format)
        message (str): SMS message content
        sender (str, optional): Sender name. Defaults to config value
        sync (bool): Send synchronously if True
        user_country (str, optional): User's country code or name for better formatting
    
    Returns:
        bool: True if SMS queued/sent successfully
    
    Examples:
        # User from Nigeria (detected from IP)
        send_sms('08012345678', 'Code: 123456')  # -> +2348012345678
        
        # User from USA (detected from IP)
        send_sms('5551234567', 'Code: 123456')  # -> +15551234567
        
        # Explicit country
        send_sms('5551234567', 'Code: 123456', user_country='US')
    """
    try:
        api_key = current_app.config.get('BREVO_API_KEY')
        if not api_key:
            logger.error("BREVO_API_KEY not configured")
            return False
        
        if sender is None:
            sender = current_app.config.get('BREVO_SMS_SENDER', 'Salesnet')
        
        if not phone_number or not phone_number.strip():
            raise ValueError("Phone number cannot be empty")
        
        # Format with intelligent country detection
        formatted_phone = format_phone_number(phone_number, user_country)
        
        if not formatted_phone:
            logger.error(f"Failed to format phone number: {phone_number}")
            return False
        
        if not validate_phone_number(formatted_phone):
            logger.error(f"Invalid phone number after formatting: {formatted_phone}")
            return False
        
        if not message or len(message) > 160:
            raise ValueError("Message must be between 1-160 characters")
        
        if sync:
            return send_async_sms(current_app._get_current_object(), formatted_phone, message, sender, user_country)
        else:
            Thread(
                target=send_async_sms,
                args=(current_app._get_current_object(), formatted_phone, message, sender, user_country)
            ).start()
            return True
        
    except Exception as e:
        logger.error(f"Failed to queue SMS: {e}")
        traceback.print_exc()
        return False


def send_verification_sms(phone_number, verification_code, user_country=None):
    """Send SMS verification code with automatic country detection"""
    try:
        company_name = current_app.config.get('COMPANY_NAME', 'Salesnet')
        message = f"Your {company_name} verification code is: {verification_code}. Valid for 10 minutes."
        
        logger.info(f"Attempting to send verification SMS to {phone_number}")
        result = send_sms(phone_number, message, user_country=user_country)
        
        if result:
            formatted = format_phone_number(phone_number, user_country)
            logger.info(f"Verification SMS queued for {formatted}")
        else:
            logger.error(f"Failed to queue verification SMS for {phone_number}")
        
        return result
        
    except Exception as e:
        logger.error(f"Failed to send verification SMS: {e}")
        traceback.print_exc()
        return False


def send_password_reset_sms(phone_number, reset_code, user_country=None):
    """Send password reset SMS"""
    try:
        company_name = current_app.config.get('COMPANY_NAME', 'Salesnet')
        message = f"Your {company_name} password reset code is: {reset_code}. Do not share this code."
        
        return send_sms(phone_number, message, user_country=user_country)
        
    except Exception as e:
        logger.error(f"Failed to send password reset SMS: {e}")
        traceback.print_exc()
        return False


def send_welcome_sms(phone_number, user_name=None, user_country=None):
    """Send welcome SMS"""
    try:
        company_name = current_app.config.get('COMPANY_NAME', 'Salesnet')
        
        if user_name:
            message = f"Welcome to {company_name}, {user_name}! Thanks for joining us."
        else:
            message = f"Welcome to {company_name}! Thanks for joining us."
        
        return send_sms(phone_number, message, user_country=user_country)
        
    except Exception as e:
        logger.error(f"Failed to send welcome SMS: {e}")
        traceback.print_exc()
        return False


def send_otp_sms(phone_number, otp_code, purpose="login", user_country=None):
    """Send OTP SMS"""
    try:
        company_name = current_app.config.get('COMPANY_NAME', 'Salesnet')
        message = f"Your {company_name} {purpose} OTP is: {otp_code}. Valid for 5 minutes. Do not share."
        
        return send_sms(phone_number, message, user_country=user_country)
        
    except Exception as e:
        logger.error(f"Failed to send OTP SMS: {e}")
        traceback.print_exc()
        return False


# Export all functions
__all__ = [
    'format_phone_number',
    'validate_phone_number',
    'detect_country_code',
    'get_phone_info',
    'get_country_from_ip',
    'send_sms',
    'send_verification_sms',
    'send_password_reset_sms',
    'send_welcome_sms',
    'send_otp_sms',
]