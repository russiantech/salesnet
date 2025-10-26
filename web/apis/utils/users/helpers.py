# Helper function to handle email verification
import secrets
import string
import traceback
from flask import current_app, request
from jsonschema import ValidationError, validate
from web.apis.utils.serializers import success_response, error_response
from web.extensions import db
from web.apis.schemas.user import validTokenSchema

# Helper function to handle password reset
# from flask_expects_json import expects_json
# @expects_json(reset_password_schema)
def handle_reset_password(user, data):
    try:
       
        try:
            validate(instance=data, schema=validTokenSchema)
        except ValidationError as e:
            return error_response(f"Validation error: {e.message}")
        
        new_password = data["password"]
        
        if not new_password:
            return error_response(f"Missing password in the reset password request")
        
        user.set_password(new_password)
        db.session.commit()
        
        return success_response(f'Your password has been updated for {user.username}. successfully.')
    
    except ValueError as e:
        traceback.print_exc()
        return error_response(f"{str(e)}")
    except Exception as e:
        traceback.print_exc()
        return error_response(f"{str(e)}")


def generate_secure_code(length: int = 5) -> str:
    """Generate cryptographically secure verification code"""
    alphabet = string.ascii_uppercase + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))


def _construct_default_callback_url():
    """Construct default callback URL from request origin"""
    origin = request.headers.get('Origin') or request.headers.get('Referer', '')
    if origin:
        from urllib.parse import urlparse
        parsed = urlparse(origin)
        base_url = f"{parsed.scheme}://{parsed.netloc}"
        return f"{base_url}/auth/verify-recovery"
    return None

def _is_valid_callback_url(url):
    """Validate callback URL against whitelist"""
    from urllib.parse import urlparse
    
    ALLOWED_CALLBACK_DOMAINS = current_app.config.get('ALLOWED_CALLBACK_DOMAINS', [
        'localhost',
        '127.0.0.1',
        'salesnet.ng',
        'api.salesnet.ng'
    ])
    
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        
        # Remove port if present
        if ':' in domain:
            domain = domain.split(':')[0]
            
        return any(
            domain == allowed or domain.endswith(f'.{allowed}')
            for allowed in ALLOWED_CALLBACK_DOMAINS
        )
    except Exception:
        return False
