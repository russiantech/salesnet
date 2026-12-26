"""
Termii SMS API Integration
Following: https://developer.termii.com/messaging-api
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


def format_phone_number(phone_number, user_country=None):
    """
    Format phone number to E.164 international format for Termii
    
    Args:
        phone_number (str): Phone number in any format
        user_country (str): User's country code or name (optional)
    
    Returns:
        str: Formatted phone number without + sign (e.g., '2348012345678')
    
    Examples:
        format_phone_number('08012345678')  # Nigeria -> '2348012345678'
        format_phone_number('07026561327')  # Nigeria -> '2347026561327'
        format_phone_number('5551234567', 'US')  # -> '15551234567'
        format_phone_number('+2348012345678')  # Already formatted -> '2348012345678'
    """
    if not phone_number:
        return None
    
    # Clean phone number - remove spaces, dashes, parentheses
    cleaned = re.sub(r'[\s\-\(\)]', '', phone_number.strip())
    
    # Remove leading + if present
    if cleaned.startswith('+'):
        cleaned = cleaned[1:]
    
    # Try to parse with phonenumbers library first
    try:
        # Try parsing as-is first (might already have country code)
        parsed = phonenumbers.parse(f'+{cleaned}', None)
        if phonenumbers.is_valid_number(parsed):
            # Return E.164 without the + sign
            return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)[1:]
    except NumberParseException:
        pass
    
    # Detect appropriate country code
    country_code = detect_country_code(phone_number, user_country)
    country_digits = country_code.lstrip('+')  # e.g., '234' for Nigeria
    
    # Remove ALL leading zeros
    cleaned = cleaned.lstrip('0')
    
    # Check if number already starts with country code
    if cleaned.startswith(country_digits):
        # Already has country code, use as-is
        formatted = cleaned
    else:
        # Add country code
        formatted = f'{country_digits}{cleaned}'
    
    # Validate the formatted number
    try:
        parsed = phonenumbers.parse(f'+{formatted}', None)
        if phonenumbers.is_valid_number(parsed):
            # Return E.164 without + sign
            return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)[1:]
        else:
            logger.error(f"Phone number validation failed: +{formatted}")
            return None
    except NumberParseException as e:
        logger.error(f"Failed to parse formatted number +{formatted}: {e}")
        return None


def validate_phone_number(phone_number):
    """
    Validate phone number using phonenumbers library
    
    Args:
        phone_number (str): Phone number to validate (with or without +)
    
    Returns:
        bool: True if valid, False otherwise
    """
    if not phone_number:
        return False
    
    try:
        # Add + if not present for validation
        test_number = f'+{phone_number}' if not phone_number.startswith('+') else phone_number
        parsed = phonenumbers.parse(test_number, None)
        return phonenumbers.is_valid_number(parsed)
    except Exception:
        # Fallback to pattern validation
        pattern = r'^[1-9]\d{9,14}$'  # Without + sign
        return bool(re.match(pattern, phone_number))


def send_async_sms(app, phone_number, message, sender_id, channel, user_country=None):
    """
    Send SMS in background thread via Termii API
    
    Args:
        app: Flask app instance
        phone_number: Recipient phone number
        message: SMS message text
        sender_id: Sender ID registered with Termii
        channel: Termii channel (dnd, WhatsApp, generic)
        user_country: User's country code for formatting
    """
    try:
        with app.app_context():
            api_key = current_app.config.get('TERMII_API_KEY')
            api_url = current_app.config.get('TERMII_API_URL', 'https://api.ng.termii.com/api/sms/send')
            
            if not api_key:
                logger.error("TERMII_API_KEY not configured")
                return False
            
            # Format phone number with intelligent country detection
            formatted_phone = format_phone_number(phone_number, user_country)
            
            if not formatted_phone:
                logger.error(f"Invalid phone number format: {phone_number}")
                return False
            
            if not validate_phone_number(formatted_phone):
                logger.error(f"Phone number validation failed: {formatted_phone}")
                return False
            
            # Termii API request payload
            payload = {
                "to": formatted_phone,
                "from": sender_id,
                "sms": message,
                "type": "plain",
                "channel": channel or 'generic',
                "api_key": api_key,
                
            }
            
            # Termii expects form-encoded data (application/x-www-form-urlencoded)
            # Add Authorization header and also send api_key as query param for compatibility
            # headers = {
            #     'Content-Type': 'application/x-www-form-urlencoded',
            #     'Authorization': f'Bearer {api_key}'
            # }
            
            # params = {
            #     'api_key': api_key
            # }

            # print(params, payload)

            # logger.info(f"Sending SMS to {formatted_phone} via Termii")

            # # Send as form data (data=) and include api_key in query params to avoid 401
            # # response = requests.post(api_url, data=payload, params=params, headers=headers, timeout=30)
            # response = requests.post(api_url, data=payload, params=params, headers=headers, timeout=30)
            
            # print(api_url, payload)
            
            headers = {
                'Content-Type': 'application/json',
                }
            
            response = requests.request("POST", api_url, headers=headers, json=payload)
            
            # print(response.text)

            if response.status_code == 200:
                result = response.json()
                message_id = result.get('message_id', 'N/A')
                balance = result.get('balance', 'N/A')
                logger.info(f"SMS sent successfully to {formatted_phone}. Message ID: {message_id}, Balance: {balance}")
                return True
            else:
                logger.error(f"Termii SMS failed: {response.status_code} - {response.text}")
                return False
                
    except requests.Timeout:
        logger.error(f"Termii SMS request timed out for {phone_number}")
        return False
    except Exception as e:
        logger.error(f"Termii SMS sending error: {e}")
        traceback.print_exc()
        return False


def send_sms(phone_number, message, sender_id=None, channel=None, sync=False, user_country=None):
    """
    Send SMS via Termii API with automatic country detection
    
    Args:
        phone_number (str): Recipient phone number (any format)
        message (str): SMS message content
        sender_id (str, optional): Sender ID. Defaults to config value
        channel (str, optional): Termii channel. Defaults to 'generic'
        sync (bool): Send synchronously if True
        user_country (str, optional): User's country code for better formatting
    
    Returns:
        bool: True if SMS queued/sent successfully
    
    Examples:
        # User from Nigeria (detected from IP)
        send_sms('08012345678', 'Your code is 123456')
        
        # User from USA (detected from IP)
        send_sms('5551234567', 'Your code is 123456')
        
        # Explicit country
        send_sms('08012345678', 'Your code is 123456', user_country='NG')
    """
    try:
        api_key = current_app.config.get('TERMII_API_KEY')
        if not api_key:
            logger.error("TERMII_API_KEY not configured")
            return False
        
        # Use default sender ID if not provided
        if sender_id is None:
            sender_id = current_app.config.get('TERMII_SENDER_ID', 'Salesnet')
        
        # Use default channel if not provided
        if channel is None:
            channel = current_app.config.get('TERMII_CHANNEL', 'generic')
        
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
            return send_async_sms(
                current_app._get_current_object(), 
                formatted_phone, 
                message, 
                sender_id, 
                channel,
                user_country
            )
        else:
            Thread(
                target=send_async_sms,
                args=(
                    current_app._get_current_object(), 
                    formatted_phone, 
                    message, 
                    sender_id, 
                    channel,
                    user_country
                )
            ).start()
            return True
        
    except Exception as e:
        logger.error(f"Failed to queue SMS: {e}")
        traceback.print_exc()
        return False


def send_verification_sms(phone_number, verification_code, user_country=None, sender_id=None):
    """
    Send SMS verification code via Termii
    
    Args:
        phone_number (str): Recipient phone number
        verification_code (str): Verification code
        user_country (str, optional): User's country code
    
    Returns:
        bool: True if SMS sent successfully
    """
    try:
        company_name = current_app.config.get('COMPANY_NAME', 'Salesnet')
        message = f"Your {company_name} verification code is: {verification_code}. Valid for 10 minutes."
        
        logger.info(f"Attempting to send verification SMS to {phone_number}")
        if sender_id is None:
            sender_id = current_app.config.get('TERMII_SENDER_ID', 'smsalesnet')
        result = send_sms(phone_number, message, user_country=user_country, sender_id=sender_id)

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
    """Send password reset SMS via Termii"""
    try:
        company_name = current_app.config.get('COMPANY_NAME', 'Salesnet')
        message = f"Your {company_name} password reset code is: {reset_code}. Do not share this code."
        
        return send_sms(phone_number, message, user_country=user_country)
        
    except Exception as e:
        logger.error(f"Failed to send password reset SMS: {e}")
        traceback.print_exc()
        return False


def send_welcome_sms(phone_number, user_name=None, user_country=None):
    """Send welcome SMS via Termii"""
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
    """Send OTP SMS via Termii"""
    try:
        company_name = current_app.config.get('COMPANY_NAME', 'Salesnet')
        message = f"Your {company_name} {purpose} OTP is: {otp_code}. Valid for 5 minutes. Do not share."
        
        return send_sms(phone_number, message, user_country=user_country)
        
    except Exception as e:
        logger.error(f"Failed to send OTP SMS: {e}")
        traceback.print_exc()
        return False


def check_termii_balance():
    """
    Check Termii account balance
    
    Returns:
        dict: Balance information or None if failed
    """
    try:
        api_key = current_app.config.get('TERMII_API_KEY')
        if not api_key:
            logger.error("TERMII_API_KEY not configured")
            return None
        
        balance_url = 'https://api.ng.termii.com/api/get-balance'
        
        params = {'api_key': api_key}
        
        response = requests.get(balance_url, params=params, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            balance = data.get('balance', 'N/A')
            currency = data.get('currency', 'NGN')
            logger.info(f"Termii balance: {balance} {currency}")
            return {
                'balance': balance,
                'currency': currency,
                'status': 'success'
            }
        else:
            logger.error(f"Failed to check balance: {response.status_code} - {response.text}")
            return None
            
    except Exception as e:
        logger.error(f"Balance check error: {e}")
        traceback.print_exc()
        return None


# Export all functions
__all__ = [
    'format_phone_number',
    'validate_phone_number',
    'detect_country_code',
    'get_country_from_ip',
    'send_sms',
    'send_verification_sms',
    'send_password_reset_sms',
    'send_welcome_sms',
    'send_otp_sms',
    'check_termii_balance',
]
