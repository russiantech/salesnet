import re
import traceback
from functools import wraps
from flask import request
from jsonschema import validate, ValidationError

from web.apis.utils.serializers import error_response

def friendly_error(e: ValidationError):
    """Enhanced user-friendly error messages"""
    field = ".".join(str(x) for x in e.path) if e.path else None

    if e.validator == "required":
        missing = e.message.split("'")[1]
        return f"'{missing}' field is required."

    if e.validator == "pattern":
        if field == "username":
            return "Username must be 3–30 characters (letters, numbers, underscores only)."
        if field == "email":
            return "Please enter a valid email address."
        if field == "phone":
            return "Phone number must contain 10–15 digits only."
        if field == "name":
            return f"Name must be 2–50 letters and spaces only."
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


# -----------------------------
# Extra validation functions
# -----------------------------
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
    """Trim whitespace in all string values"""
    if isinstance(data, dict):
        return {key: value.strip() if isinstance(value, str) else value 
                for key, value in data.items()}
    return data


# -----------------------------
# Decorator
# -----------------------------
def enhanced_validation(schema):
    """Decorator for comprehensive input validation"""
    def decorator(func):
        @wraps(func)   #  preserves original function’s name & docstring
        def wrapper(*args, **kwargs):
            try:
                data = request.get_json()
                if not data:
                    return error_response("Invalid JSON data provided", status_code=400)

                # Sanitize input
                data = sanitize_input(data)
                # print(data)
                # Schema validation
                try:
                    validate(instance=data, schema=schema)
                except ValidationError as e:
                    return error_response(friendly_error(e), status_code=400)

                # Additional server-side validation
                if 'email' in data and not validate_email_format(data['email']):
                    return error_response("Invalid email format", status_code=400)
                if 'phone' in data and not validate_phone_format(data['phone']):
                    return error_response("Phone number must contain only digits (10-15 characters)", status_code=400)
                if 'username' in data and not validate_username_format(data['username']):
                    return error_response("Username must contain only letters, numbers, and underscores (3-30 characters)", status_code=400)

                # Attach sanitized/validated data
                request.validated_json = data
                
                # print("Validated Data:", data)

                return func(*args, **kwargs)

            except Exception as e:
                traceback.print_exc()
                return error_response(f"Validation error: {str(e)}", status_code=400)
        return wrapper
    return decorator


# -----------------------------
# Schemas
# -----------------------------
signin_schema = {
    "type": "object",
    "properties": {
        "username": {
            "type": "string",
            "pattern": "^[a-zA-Z0-9_]{3,30}$"
        },
        "password": {
            "type": "string",
            "minLength": 3
        },
        "rememberFor30Days": {
            "type": "boolean",
            "default": False,
            "description": "Optional flag to remember user preferences"
        },
    },
    "additionalProperties": False,
    "required": ["username", "password"]
}

signup_schema = {
    "type": "object",
    "properties": {
        "user_id": {"type": "number"},
        "name": {
            "type": "string",
            "pattern": "^[a-zA-Z\\s]{2,50}$"
        },
        "username": {
            "type": "string",
            "pattern": "^[a-zA-Z0-9_]{3,30}$"
        },
        "email": {"type": "string", "format": "email"},
        "phone": {
            "type": "string",
            "pattern": "^[0-9]{7,15}$"
        },
        "password": {"type": "string", "minLength": 3},
        "image": {"type": ["string", "null"]},
        "gender": {"type": "string", "enum": ["male", "female", "other"]},
        "about_me": {"type": "string", "maxLength": 500},
        "membership": {"type": "string", "enum": ["free", "premium", "vip"]},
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
        "name": {"type": "string"},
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
        "token": {"type": "string"},
        "password": {"type": "string"},
        "email": {"type": "string", "format": "email"}
    },
    "anyOf": [
        {"required": ["token"]},
        {"required": ["email"]}
    ]
}



# Token Processing Schema
process_token_schema = {
    "type": "object",
    "properties": {
        "token": {
            "type": "string",
            "minLength": 10,
            "description": "Password reset token"
        },
        "verification_code": {
            "type": "string",
            "pattern": r"^[A-Z0-9]{5}$",
            "description": "5-character verification code"
        },
        "new_password": {
            "type": "string",
            "minLength": 4,
            "maxLength": 128,
            "description": "New password (required for reset completion)"
        },
        "confirm_password": {
            "type": "string",
            "minLength": 4,
            "maxLength": 128,
            "description": "Password confirmation"
        }
    },
    "required": ["token"],
    "additionalProperties": False
}

# Password Reset Completion Schema
complete_password_reset_schema = {
    "type": "object",
    "properties": {
        "token": {
            "type": "string",
            "minLength": 10
        },
        "verification_code": {
            "type": "string",
            "pattern": r"^[A-Z0-9]{5}$"
        },
        "new_password": {
            "type": "string",
            "minLength": 4,
            "maxLength": 128
        },
        "confirm_password": {
            "type": "string",
            "minLength": 4,
            "maxLength": 128
        }
    },
    "required": ["token", "verification_code", "new_password", "confirm_password"],
    "additionalProperties": False
}

# Password Recovery Request Schema
# recover_password_schema = {
#     "type": "object",
#     "properties": {
#         "username": {
#             "type": "string",
#             "minLength": 1,
#             "maxLength": 255,
#             "pattern": r"^[^\s].*[^\s]$|^[^\s]$",  
#             "description": "Username, email, or phone number"
#         },
#         "rememberFor30Days": {
#             "type": "boolean",
#             "default": False,
#             "description": "Optional flag to remember user preferences"
#         }
#     },
#     "required": ["username"],
#     "additionalProperties": False
# }

recover_password_schema = {
    "type": "object",
    "properties": {
        "username": {
            "type": "string",
            "minLength": 1,
            "maxLength": 255,
            "pattern": r"^[^\s].*[^\s]$|^[^\s]$", # No leading/trailing whitespace
            "description": "Username, email, or phone number"
        },
        "rememberFor30Days": {
            "type": "boolean",
            "default": False,
            "description": "Optional flag to remember user preferences"
        },
        "callback_url": {
            "type": "string",
            "format": "uri",
            "description": "Client callback URL for password recovery completion",
            "default": None
        }
    },
    "required": ["username"],
    "additionalProperties": False
}


change_password_schema = {
    "type": "object",
    "properties": {
        "confirm_password": {"type": "string", "minLength": 4},
        "new_password": {"type": "string", "minLength": 4},
        "current_password": {"type": "string", "minLength": 4},
    },
    "required": ["confirm_password", "new_password", "current_password"]
}
