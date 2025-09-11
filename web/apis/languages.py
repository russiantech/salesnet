

import traceback
# from sqlalchemy.exc import IntegrityError, SQLAlchemyError
# from flask_jwt_extended import jwt_optional, get_jwt_claims // deprecated
from flask_jwt_extended import jwt_required, current_user  # Instead of get_jwt_claims
from jsonschema import validate, ValidationError
from flask import (
    request
)

from web.apis.models.languages import Language
from web.extensions import db, limiter
from web.apis.utils.serializers import (
    PageSerializer, error_response, success_response
)


from web.apis import api_bp as language_bp
# 
# Language schema for validation (if needed for POST/PUT operations)
language_schema = {
    "type": "object",
    "properties": {
        "name": {"type": "string", "minLength": 1, "maxLength": 100},
        "code": {"type": "string", "minLength": 2, "maxLength": 10},
        "is_active": {"type": "boolean"},
        "is_default": {"type": "boolean"}
    },
    "required": ["name", "code"],
    "additionalProperties": False
}

@language_bp.route('/languages', methods=['GET'])
@limiter.exempt
def get_languages():
    """Get all languages with pagination support."""
    try:
        # Pagination parameters: Default page = 1, page_size = 20
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 20, type=int)
        search = request.args.get('search', '').strip()
        sort = request.args.get('sort', 'name')  # name, code, id
        order = request.args.get('order', 'asc')  # asc, desc
        active_only = request.args.get('active_only', 'true').lower() == 'true'
        
        # Validate page_size limits
        if page_size > 100:
            page_size = 100
        if page_size < 1:
            page_size = 20
            
        # Build query
        query = Language.query
        
        # Filter by active status
        if active_only:
            query = query.filter(Language.is_active == True)
            
        # Apply search filter
        if search:
            query = query.filter(
                db.or_(
                    Language.name.ilike(f'%{search}%'),
                    Language.code.ilike(f'%{search}%')
                )
            )
        
        # Apply sorting - put default language (English) first
        if sort == 'name':
            query = query.order_by(
                db.desc(Language.is_default),  # Default language first
                db.asc(Language.name) if order == 'asc' else db.desc(Language.name)
            )
        elif sort == 'code':
            query = query.order_by(
                db.desc(Language.is_default),  # Default language first
                db.asc(Language.code) if order == 'asc' else db.desc(Language.code)
            )
        else:  # default to created_at
            query = query.order_by(
                db.desc(Language.is_default),  # Default language first
                db.desc(Language.created_at)
            )
        
        # Fetch languages with pagination
        languages = query.paginate(page=page, per_page=page_size)
        
        # Serialize the paginated result using PageSerializer
        data = PageSerializer(pagination_obj=languages, resource_name="languages").get_data()
        
        return success_response("Languages retrieved successfully", data=data)
        
    except Exception as e:
        traceback.print_exc()
        return error_response(f"An error occurred: {str(e)}", status_code=500)


@language_bp.route('/languages/<int:language_id>', methods=['GET'])
@limiter.exempt
def get_language(language_id):
    """Get a specific language by ID."""
    try:
        language = Language.query.get(language_id)
        if not language:
            return error_response("Language not found", status_code=404)
            
        return success_response("Language retrieved successfully", data=language.get_summary())
        
    except Exception as e:
        traceback.print_exc()
        return error_response(f"An error occurred: {str(e)}", status_code=500)


@language_bp.route('/languages', methods=['POST'])
@jwt_required()
@limiter.limit("10 per minute")
def create_language():
    """Create a new language (admin only)."""
    try:
        # Check if user has admin privileges (adjust based on your user model)
        if not hasattr(current_user, 'is_admin') or not current_user.is_admin:
            return error_response("Insufficient permissions", status_code=403)
            
        data = request.json
        if not data:
            return error_response("Request body is required", status_code=400)
            
        # Validate input data
        validate(instance=data, schema=language_schema)
        
        # Check if language code already exists
        existing_language = Language.query.filter_by(code=data['code']).first()
        if existing_language:
            return error_response("Language code already exists", status_code=409)
        
        # Ensure only one default language exists
        is_default = data.get('is_default', False)
        if is_default:
            # Remove default status from other languages
            Language.query.filter_by(is_default=True).update({'is_default': False})
        
        # Create new language
        language = Language(
            name=data['name'],
            code=data['code'],
            is_active=data.get('is_active', True),
            is_default=is_default
        )
        
        db.session.add(language)
        db.session.commit()
        
        return success_response("Language created successfully", data=language.get_summary(), status_code=201)
        
    except ValidationError as e:
        db.session.rollback()
        return error_response(f"Validation error: {e.message}", status_code=400)
    except Exception as e:
        db.session.rollback()
        traceback.print_exc()
        return error_response(f"An error occurred: {str(e)}", status_code=500)


@language_bp.route('/languages/<int:language_id>', methods=['PUT'])
@jwt_required()
@limiter.limit("20 per minute")
def update_language(language_id):
    """Update an existing language (admin only)."""
    try:
        # Check if user has admin privileges
        if not hasattr(current_user, 'is_admin') or not current_user.is_admin:
            return error_response("Insufficient permissions", status_code=403)
            
        language = Language.query.get(language_id)
        if not language:
            return error_response("Language not found", status_code=404)
            
        data = request.json
        if not data:
            return error_response("Request body is required", status_code=400)
            
        # Validate input data
        validate(instance=data, schema=language_schema)
        
        # Check if new code conflicts with existing language (if code is being changed)
        if 'code' in data and data['code'] != language.code:
            existing_language = Language.query.filter_by(code=data['code']).first()
            if existing_language:
                return error_response("Language code already exists", status_code=409)
        
        # Handle default language update
        if 'is_default' in data and data['is_default'] and not language.is_default:
            # Remove default status from other languages
            Language.query.filter_by(is_default=True).update({'is_default': False})
        
        # Update fields
        language.name = data.get('name', language.name)
        language.code = data.get('code', language.code)
        language.is_active = data.get('is_active', language.is_active)
        language.is_default = data.get('is_default', language.is_default)
        
        db.session.commit()
        
        return success_response("Language updated successfully", data=language.get_summary())
        
    except ValidationError as e:
        db.session.rollback()
        return error_response(f"Validation error: {e.message}", status_code=400)
    except Exception as e:
        db.session.rollback()
        traceback.print_exc()
        return error_response(f"An error occurred: {str(e)}", status_code=500)


@language_bp.route('/languages/<int:language_id>', methods=['DELETE'])
@jwt_required()
@limiter.limit("10 per minute")
def delete_language(language_id):
    """Delete a language (admin only)."""
    try:
        # Check if user has admin privileges
        if not hasattr(current_user, 'is_admin') or not current_user.is_admin:
            return error_response("Insufficient permissions", status_code=403)
            
        language = Language.query.get(language_id)
        if not language:
            return error_response("Language not found", status_code=404)
        
        # Prevent deletion of default language
        if language.is_default:
            return error_response("Cannot delete the default language", status_code=409)
        
        # Check if language is being used by any users
        users_count = language.users.count() if hasattr(language, 'users') else 0
        if users_count > 0:
            return error_response(f"Cannot delete language. {users_count} users have selected this language", status_code=409)
        
        db.session.delete(language)
        db.session.commit()
        
        return success_response("Language deleted successfully")
        
    except Exception as e:
        db.session.rollback()
        traceback.print_exc()
        return error_response(f"An error occurred: {str(e)}", status_code=500)

# Create default language
@language_bp.route('/languages/create-default', methods=['GET'])
def create_default_language():
    """Create default English language if it doesn't exist"""
    english = Language.query.filter_by(code='en').first()
    if not english:
        english = Language(
            name='English',
            code='en',
            is_active=True,
            is_default=True
        )
        db.session.add(english)
        db.session.commit()
        print("Default English language created.")
        return success_response("Default English language created.")
    else:
        print("Default English language already exists.")
    return success_response("Default English language already exists.")