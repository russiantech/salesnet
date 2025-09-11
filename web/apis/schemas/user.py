import traceback
# from attr import validate
from jsonschema import ValidationError
from jsonschema import validate, ValidationError

# def friendly_error(e: ValidationError):
#     """
#     Turn raw jsonschema error messages into user-friendly messages.
#     """
#     field = ".".join(str(x) for x in e.path) if e.path else None

#     # Required field missing
#     if e.validator == "required":
#         missing = e.message.split("'")[1]
#         return f"'{missing}' field is required."

#     # Pattern mismatch
#     if e.validator == "pattern":
#         if field == "username":
#             return "Username must be 3–30 characters (letters, numbers, underscores)."
#         if field == "name":
#             return "Name must be 2–50 letters only."
#         if field == "phone":
#             return "Phone number must contain 7–15 digits."
#         return f"Invalid format for {field}."

#     # Min length
#     if e.validator == "minLength":
#         if field == "password":
#             return "Password must be at least 8 characters long."
#         return f"{field.capitalize()} must be at least {e.validator_value} characters."

#     # Max length
#     if e.validator == "maxLength":
#         return f"{field.capitalize()} must be at most {e.validator_value} characters."

#     # Enum mismatch
#     if e.validator == "enum":
#         allowed = ", ".join(map(str, e.validator_value))
#         return f"{field.capitalize()} must be one of: {allowed}."

#     # Format errors (email, ipv4, etc.)
#     if e.validator == "format":
#         if e.validator_value == "email":
#             return "Please provide a valid email address."
#         if e.validator_value == "ipv4":
#             return "Please provide a valid IPv4 address."
#         return f"{field.capitalize()} is not a valid {e.validator_value}."

#     # Fallback: raw message
#     return e.message


# Enhanced validation schemas with stricter patterns
import re
from flask import request

from web.apis.utils.serializers import error_response

def friendly_error(e: ValidationError):
    """Enhanced user-friendly error messages"""
    field = ".".join(str(x) for x in e.path) if e.path else None

    if e.validator == "required":
        missing = e.message.split("'")[1]
        return f"'{missing}' field is required."

    if e.validator == "pattern":
        if field == "username":
            return "Username must be 3-30 characters (letters, numbers, underscores only)."
        if field == "email":
            return "Please enter a valid email address."
        if field == "phone":
            return "Phone number must contain 10-15 digits only."
        if field == "name":
            return "Name must be 2-50 letters and spaces only."
        return f"Invalid format for {field}."

    if e.validator == "minLength":
        if field == "password":
            return "Password must be at least 3 characters long."
        if field == "username":
            return "Username must be at least 3 characters long."
        return f"{field.capitalize()} must be at least {e.validator_value} characters."

    if e.validator == "maxLength":
        return f"{field.capitalize()} must be at most {e.validator_value} characters."

    if e.validator == "format":
        if e.validator_value == "email":
            return "Please provide a valid email address."
        return f"Invalid {e.validator_value} format for {field}."

    return e.message

# Enhanced schemas with stricter validation
signin_schema = {
    "type": "object",
    "properties": {
        "username": {
            "type": "string",
            "minLength": 3,
            "maxLength": 50,
            # Allow username, email, or phone for signin flexibility
            "pattern": "^(?:[a-zA-Z0-9_]{3,30}|[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}|[0-9]{10,15})$"
        },
        "password": {
            "type": "string",
            "minLength": 3,
            "maxLength": 128
        }
    },
    "additionalProperties": False,
    "required": ["username", "password"]
}

signup_schema = {
    "type": "object",
    "properties": {
        "name": {
            "type": "string",
            "minLength": 2,
            "maxLength": 100,
            "pattern": "^[a-zA-Z\\s'-]{2,100}$"  # Letters, spaces, hyphens, apostrophes
        },
        "username": {
            "type": "string",
            "minLength": 3,
            "maxLength": 30,
            "pattern": "^[a-zA-Z0-9_]{3,30}$"  # Only letters, numbers, underscores
        },
        "email": {
            "type": "string",
            "format": "email",
            "minLength": 5,
            "maxLength": 254,
            # More comprehensive email regex
            "pattern": "^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$"
        },
        "phone": {
            "type": "string",
            "minLength": 10,
            "maxLength": 15,
            "pattern": "^[0-9]{10,15}$"  # Only digits, 10-15 length
        },
        "password": {
            "type": "string",
            "minLength": 3,
            "maxLength": 128,
            # At least one letter and one number
            "pattern": "^(?=.*[A-Za-z])(?=.*\\d)[A-Za-z\\d@$!%*#?&]{3,}$" # Minimum 3 characters, at least one letter and one number
        },
        "about_me": {
            "type": "string",
            "maxLength": 1000
        },
        "gender": {
            "type": "string",
            "enum": ["male", "female", "other", "prefer_not_to_say"]
        }
    },
    "additionalProperties": False,
    "required": ["username", "email", "phone", "password"]
}

# Additional validation functions for server-side checks
def validate_email_format(email):
    """Strict email validation"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def validate_phone_format(phone):
    """Strict phone validation - only digits, proper length"""
    pattern = r'^[0-9]{10,15}$'
    return re.match(pattern, phone) is not None

def validate_username_format(username):
    """Strict username validation"""
    pattern = r'^[a-zA-Z0-9_]{3,30}$'
    return re.match(pattern, username) is not None

def sanitize_input(data):
    """Sanitize input data by trimming whitespace"""
    if isinstance(data, dict):
        return {key: value.strip() if isinstance(value, str) else value 
                for key, value in data.items()}
    return data


from functools import wraps

def enhanced_validation(schema):
    """Decorator for comprehensive input validation"""
    def decorator(func):
        @wraps(func)   # ✅ this preserves the original function’s name & docstring
        def wrapper(*args, **kwargs):
            try:
                # Get and sanitize JSON data
                data = request.get_json()
                if not data:
                    return error_response("Invalid JSON data provided", status_code=400)
                
                # Sanitize input
                data = sanitize_input(data)
                
                # Schema validation first
                try:
                    validate(instance=data, schema=schema)
                except ValidationError as e:
                    return error_response(friendly_error(e), status_code=400)
                
                # Additional server-side validation for critical fields
                if 'email' in data and not validate_email_format(data['email']):
                    return error_response("Invalid email format", status_code=400)
                
                if 'phone' in data and not validate_phone_format(data['phone']):
                    return error_response("Phone number must contain only digits (10-15 characters)", status_code=400)
                
                if 'username' in data and not validate_username_format(data['username']):
                    return error_response("Username must contain only letters, numbers, and underscores (3-30 characters)", status_code=400)
                
                # Store sanitized data in request for the route function
                request.validated_json = data
                
                return func(*args, **kwargs)
                
            except Exception as e:
                traceback.print_exc()
                return error_response(f"Validation error: {str(e)}", status_code=400)
        
        return wrapper
    return decorator


# Enhanced validation decorator
""" This one causes view function name to be lost"""
def enhanced_validation_0(schema):
    """Decorator for comprehensive input validation"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            try:
                # Get and sanitize JSON data
                data = request.get_json()
                if not data:
                    return error_response("Invalid JSON data provided", status_code=400)
                
                # Sanitize input
                data = sanitize_input(data)
                
                # Schema validation first
                try:
                    validate(instance=data, schema=schema)
                except ValidationError as e:
                    return error_response(friendly_error(e), status_code=400)
                
                # Additional server-side validation for critical fields
                if 'email' in data and not validate_email_format(data['email']):
                    return error_response("Invalid email format", status_code=400)
                
                if 'phone' in data and not validate_phone_format(data['phone']):
                    return error_response("Phone number must contain only digits (10-15 characters)", status_code=400)
                
                if 'username' in data and not validate_username_format(data['username']):
                    return error_response("Username must contain only letters, numbers, and underscores (3-30 characters)", status_code=400)
                
                # Store sanitized data in request for the route function
                request.validated_json = data
                
                return func(*args, **kwargs)
                
            except Exception as e:
                return error_response(f"Validation error: {str(e)}", status_code=400)
        
        return wrapper
    return decorator


# Validation shemas
# signin_schema = {
#     "type": "object",
#     "properties": {
#         "username": {"type": "string"},
#         "password": {"type": "string"},
#         "remember": {"type": "boolean"}
#     },
#     "required": ["username", "password"]
# }

signin_schema = {
    "type": "object",
    "properties": {

        "username": {
            "type": "string",
            "pattern": "^[a-zA-Z0-9_]{3,30}$"  # letters, numbers, underscores
        },
        
        "password": {
            "type": "string",
            "minLength": 3
        },
    },
    "additionalProperties": False,
    "required": ["username", "password"]
}


# signup_schema = {
#     "type": "object",
#     "properties": {
#         "user_id": {"type": "number"},
#         "name": {"type": "string"},
#         "username": {"type": "string"},
#         "email": {"type": "string", "format": "email"},
#         "phone": {"type": "string"},
#         "password": {"type": "string"},
#         "image": {"type": ["string", "null"]},
#         "gender": {"type": "string"},
#         "about_me": {"type": "string"},
#         "membership": {"type": "string"},
#         "balance": {"type": "number"},
#         "withdrawal_password": {"type": "string"},
#         "valid_email": {"type": "boolean"},
#         "ip": {"type": "string"},
#     },
#     "required": ["username", "phone", "email", "password"]
# }

signup_schema = {
    "type": "object",
    "properties": {
        "user_id": {"type": "number"},
        "name": {
            "type": "string",
            "pattern": "^[a-zA-Z\\s]{2,50}$"  # only letters + spaces
        },
        "username": {
            "type": "string",
            "pattern": "^[a-zA-Z0-9_]{3,30}$"  # letters, numbers, underscores
        },
        "email": {"type": "string", "format": "email"}, # standard email format
        "phone": {  
            "type": "string",
            "pattern": "^[0-9]{7,15}$"  # only digits, 7–15 long
        },
        "password": {
            "type": "string",
            "minLength": 3
        },
        "image": {"type": ["string", "null"]},
        "gender": {
            "type": "string",
            "enum": ["male", "female", "other"]  # restrict options
        },
        "about_me": {
            "type": "string",
            "maxLength": 500
        },
        "membership": {
            "type": "string",
            "enum": ["free", "premium", "vip"]  # only expected values
        },
        "balance": {"type": "number"},
        "withdrawal_password": {"type": "string"},
        "valid_email": {"type": "boolean"},
        "ip": {"type": "string", "format": "ipv4"},
    },
    "additionalProperties": False,
    "required": ["username", "phone", "email", "password"]
}


request_schema = {
    "type": "object",
    "properties": {
        "name": {"type": "string", "format": "string"},
        "email": {"type": "string", "format": "email"},
        "phone": {"type": "string"},
        "budget": {"type": "number"},
        "details": {"type": "string"},
        "concern": {"type": "string"}
    },
    "required": ["email", "details"]
}

validTokenSchema = {
    "type": "object",
    "properties": {
        "token": { "type": "string" },
        "password": { "type": "string" },
        "email": { "type": "string", "format": "email" }
    },
    "anyOf": [
        { "required": ["token"] },
        { "required": ["email"] }
    ]
}


# JSON schema for request validation
reset_password_email_schema = {
    "type": "object",
    "properties": {
        "email": {
            "type": "string",
            "format": "email",
        },
    },
    "required": ["email"],
    "additionalProperties": False,
}

# JSON Schema for password change validation
change_password_schema = {
    "type": "object",
    "properties": {
        "confirm_password": {"type": "string", "minLength": 4},
        "new_password": {"type": "string", "minLength": 4},
        "current_password": {"type": "string", "minLength": 4},
    },
    
    "required": ["confirm_password", "new_password", "current_password"]
}
