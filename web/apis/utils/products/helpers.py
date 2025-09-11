from decimal import Decimal
import os
import re
import traceback
import json
from flask import current_app
from flask_jwt_extended import current_user
from jsonschema import ValidationError, validate
from werkzeug.utils import secure_filename
# from web.apis.utils.get_or_create import get_or_create
from web.apis.models.pages import Page
from web.apis.utils.helpers import validate_file_upload
from web.apis.utils.uploader import uploader
from web.apis.models import ProductImage
from web.apis.schemas.product import product_schema
# from web.apis.utils.helpers import validate_file_upload
from web.apis.utils.serializers import error_response
from web.extensions import db

def parse_nested_form_data1(request):
    """Convert flat form data to nested structure"""
    data = {}
    for key in request.form:
        parts = key.split('[')
        current = data
        for part in parts[:-1]:
            part = part.rstrip(']')
            current = current.setdefault(part, {})
        last_part = parts[-1].rstrip(']')
        current[last_part] = request.form[key]
    
    # Handle arrays
    for key in request.form:
        if match := re.match(r'(\w+)\[\]', key):
            data.setdefault(match.group(1), []).append(request.form[key])
    
    # Handle files
    for key in request.files:
        if match := re.match(r'(\w+)\[\]', key):
            data.setdefault(match.group(1), []).extend(request.files.getlist(key))
    
    return data


def parse_nested_form_data2(request):
    data = {}
    pattern = re.compile(r'(\w+)(?:\[(\w+)\]|\[\])?')

    # raise ValueError(f"{request.form}")

    # Process form fields
    for key in request.form.keys():
        main_key, sub_key = pattern.match(key).groups()
        values = request.form.getlist(key)
        value = values[0] if len(values) == 1 else values
        
        # Handle list-type keys (e.g., categories[])
        if key.endswith('[]'):
            data.setdefault(main_key, []).extend(value)
        else:
            # Handle dictionary-type keys (e.g., basic_info[name])
            if sub_key:
                if main_key not in data or not isinstance(data[main_key], dict):
                    data[main_key] = {}
                data[main_key][sub_key] = value
            else:
                data.setdefault(main_key, []).append(value) if isinstance(data.get(main_key), list) \
                    else data.update({main_key: value})

    # Process file uploads
    for key in request.files:
        main_key, sub_key = pattern.match(key).groups()
        files = request.files.getlist(key)
        
        # List-type files (ending with [])
        if key.endswith('[]'):
            if main_key in data and not isinstance(data[main_key], list):
                raise ValueError(f"Type conflict: {main_key} is not a list, {files, data}")
            data.setdefault(main_key, []).extend(files)
        
        # Dict-type files (with subkeys)
        elif sub_key:
            if main_key in data and not isinstance(data[main_key], dict):
                raise ValueError(f"Type conflict: {main_key} is not a dict")
            data.setdefault(main_key, {})[sub_key] = files[0] if len(files) == 1 else files
        
        # Simple list files (no subkeys or [] suffix)
        else:
            if main_key in data and not isinstance(data[main_key], list):
                raise ValueError(f"Type conflict: {main_key} is not a list")
            data.setdefault(main_key, []).extend(files)

    return data


def parse_nested_form_data3(request):
    data = {}
    pattern = re.compile(r'(\w+)(?:\[(\w+)\]|\[\])?')

    # Process form fields
    for key in request.form:
        match = pattern.match(key)
        if not match:
            continue
            
        main_key, sub_key = match.groups()
        values = request.form.getlist(key)
        value = values[0] if len(values) == 1 else values

        # Handle array notation (e.g., categories[])
        if key.endswith('[]'):
            if main_key in data and not isinstance(data[main_key], list):
                raise ValueError(f"Type conflict: {main_key} should be list")
            data.setdefault(main_key, []).extend(value)
        # Handle nested objects (e.g., media[0][isCover])
        elif sub_key and sub_key.isdigit():  # Array of objects
            idx = int(sub_key)
            if main_key not in data or not isinstance(data[main_key], list):
                data[main_key] = []
            while len(data[main_key]) <= idx:
                data[main_key].append({})
            data[main_key][idx].update(value)
        elif sub_key:  # Regular nested object
            if main_key in data and not isinstance(data[main_key], dict):
                raise ValueError(f"Type conflict: {main_key} should be dict")
            data.setdefault(main_key, {})[sub_key] = value
        else:  # Simple key-value
            data[main_key] = value

    # Process file uploads
    for key in request.files:
        match = pattern.match(key)
        if not match:
            continue
            
        main_key, sub_key = match.groups()
        files = request.files.getlist(key)

        # Handle media structure (e.g., media[images][])
        if sub_key and sub_key.isalpha():
            if main_key not in data or not isinstance(data[main_key], dict):
                data[main_key] = {}
            data[main_key].setdefault(sub_key, []).extend(files)
        # Handle array files (e.g., images[])
        elif key.endswith('[]'):
            if main_key in data and not isinstance(data[main_key], list):
                raise ValueError(f"Type conflict: {main_key} should be list")
            data.setdefault(main_key, []).extend(files)
        else:
            data.setdefault(main_key, []).extend(files)

    return data


def parse_nested_form_data4(request):
    data = {}
    
    def set_nested(data_parts, value):
        current = data
        for i, part in enumerate(data_parts[:-1]):
            next_part = data_parts[i + 1]
            
            # Handle list indices
            if isinstance(current, list):
                if part.isdigit():
                    index = int(part)
                    if index >= len(current):
                        current.append({} if next_part.isdigit() else {})
                    current = current[index]
                else:
                    raise ValueError(f"Invalid list index: {part}")
            # Handle dictionary keys
            else:
                if part not in current:
                    # Create list if next part is numeric index
                    if next_part.isdigit():
                        current[part] = []
                    else:
                        current[part] = {}
                current = current[part]
                
                # Convert to list if numeric index follows
                if isinstance(current, dict) and next_part.isdigit():
                    current = current.setdefault(part, [])
        
        # Set final value
        last_part = data_parts[-1]
        if isinstance(current, list):
            if last_part.isdigit():
                index = int(last_part)
                while len(current) <= index:
                    current.append(None)
                current[index] = value
            else:
                current.append({last_part: value})
        else:
            current[last_part] = value

    # Process form data
    for key in request.form.keys():
        # Split key into components (e.g., 'media[0][isCover]' -> ['media', '0', 'isCover'])
        parts = re.findall(r'\w+', key)
        values = request.form.getlist(key)
        value = values[0] if len(values) == 1 else values
        
        if not parts:
            continue
            
        try:
            set_nested(parts, value)
        except (IndexError, ValueError) as e:
            raise ValueError(f"Invalid key structure: {key}") from e

    # Process file uploads
    for key in request.files:
        parts = re.findall(r'\w+', key)
        files = request.files.getlist(key)
        value = files[0] if len(files) == 1 else files
        
        if not parts:
            continue
            
        try:
            set_nested(parts, value)
        except (IndexError, ValueError) as e:
            raise ValueError(f"Invalid file key: {key}") from e

    return data

def parse_nested_form_data(request):
    data = {}
    
    def set_nested(data_parts, value):
        current = data
        for i, part in enumerate(data_parts[:-1]):
            next_part = data_parts[i + 1]
            
            # Handle list indices
            if isinstance(current, list):
                if part.isdigit():
                    index = int(part)
                    if index >= len(current):
                        current.append({} if next_part.isdigit() else {})
                    current = current[index]
                else:
                    raise ValueError(f"Invalid list index: {part}")
            # Handle dictionary keys
            else:
                if part not in current:
                    # Create list if next part is numeric index
                    if next_part.isdigit():
                        current[part] = []
                    else:
                        current[part] = {}
                current = current[part]
                
                # Convert to list if numeric index follows
                if isinstance(current, dict) and next_part.isdigit():
                    current = current.setdefault(part, [])
        
        # Set final value
        last_part = data_parts[-1]
        if isinstance(current, list):
            if last_part.isdigit():
                index = int(last_part)
                while len(current) <= index:
                    current.append(None)
                current[index] = value
            else:
                current.append({last_part: value})
        else:
            # Special handling for comma-separated values
            if last_part == 'removed_media_ids' and isinstance(value, str) and ',' in value:
                current[last_part] = [x.strip() for x in value.split(',')]
            else:
                current[last_part] = value

    # Process form data
    for key in request.form.keys():
        # Split key into components (e.g., 'media[0][isCover]' -> ['media', '0', 'isCover'])
        parts = re.findall(r'\w+', key)
        values = request.form.getlist(key)
        value = values[0] if len(values) == 1 else values
        
        if not parts:
            continue
            
        try:
            set_nested(parts, value)
        except (IndexError, ValueError) as e:
            raise ValueError(f"Invalid key structure: {key}") from e

    # Process file uploads
    for key in request.files:
        parts = re.findall(r'\w+', key)
        files = request.files.getlist(key)
        value = files[0] if len(files) == 1 else files
        
        if not parts:
            continue
            
        try:
            set_nested(parts, value)
        except (IndexError, ValueError) as e:
            raise ValueError(f"Invalid file key: {key}") from e

    return data


def handle_media_uploads(product, files, existing_files=None):
    """Process and validate media uploads with proper error handling"""
    dir_path = os.path.join(current_app.config['IMAGES_LOCATION'], 'products')
    os.makedirs(dir_path, exist_ok=True)

    # Process new files
    for idx, file in enumerate(files.getlist('media[]')):
        try:
            if not validate_file_upload(file.filename):
                raise ValueError(f"Invalid file type: {file.filename}")

            filename = secure_filename(file.filename)
            file_path = uploader(file, upload_dir=dir_path)
            
            product_image = ProductImage(
                file_path=file_path,
                file_name=filename,
                original_name=file.filename,
                file_size=file.content_length,
                is_cover=(idx == 0)  # Default cover logic
            )
            product.images.append(product_image)
        except Exception as e:
            traceback.print_exc()
            current_app.logger.error(f"Failed to process file {file.filename}: {str(e)}")
            raise
            # return error_response(f"Failed to process file {file.filename}: {str(e)}", 400)

def handle_media_delete(media_ids):
    """Safe media deletion with filesystem cleanup"""
    try:
        images_to_delete = ProductImage.query.filter(
            ProductImage.id.in_(media_ids)
        ).all()

        for image in images_to_delete:
            if os.path.exists(image.file_path):
                os.remove(image.file_path)
            db.session.delete(image)

        db.session.commit()
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Media deletion failed: {str(e)}")
        raise error_response("Could not delete media items")

# def handle_media_delete(self, media_ids):
#     """Safe media deletion with filesystem cleanup"""
#     try:
#         images_to_delete = ProductImage.query.filter(
#             ProductImage.id.in_(media_ids),
#             ProductImage.product == self.product
#         ).all()

#         for image in images_to_delete:
#             if os.path.exists(image.file_path):
#                 os.remove(image.file_path)
#             db.session.delete(image)

#         db.session.commit()
#     except Exception as e:
#         db.session.rollback()
#         current_app.logger.error(f"Media deletion failed: {str(e)}")
#         raise error_response("Could not delete media items")


# def validate_product_data(data):
#     """Centralized data validation with proper error messages"""
#     try:
#         # Convert numeric fields
#         data['basic_info']['price'] = float(data['basic_info']['price'])
#         data['basic_info']['stock'] = int(data['basic_info']['stock']) or 1
#         data['basic_info']['categories'] = json.loads(data['basic_info'].get('categories', []))
        
#         # Validate against JSON Schema
#         data = validate(instance=data, schema=product_schema)
        
#         return data
    
#     except ValidationError as e:
#         return error_response(f"Validation error: {e.message}", 400)
#     except (ValueError, TypeError) as e:
#         traceback.print_exc()
#         return error_response(f"Invalid data format 0: {str(e)}", 400)
    
#     return None

# def validate_product_data(data):
#     """Centralized data validation with proper error handling"""
#     try:
#         # Convert and validate basic info
#         basic_info = data.get('basic_info', {})
        
#         # Required fields
#         if 'price' not in basic_info:
#             raise ValidationError("Missing required field: price")
#         if 'name' not in basic_info:
#             raise ValidationError("Missing required field: name")
        
#         # Type conversions
#         try:
#             basic_info['price'] = float(basic_info['price'])
#             basic_info['stock'] = int(basic_info.get('stock', 1))
#             if 'categories' in basic_info:
#                 if isinstance(basic_info['categories'], str):
#                     basic_info['categories'] = json.loads(basic_info['categories'])
                    
#         except (ValueError, TypeError, json.JSONDecodeError) as e:
#             traceback.print_exc()
#             raise ValidationError(f"Invalid data format: {str(e)}")

#         # Validate against JSON Schema
#         validate(instance=data, schema=product_schema)
        
#         return data  # Return validated data

#     except ValidationError as e:
#         raise  # Re-raise for proper handling in the endpoint
#     except Exception as e:
#         raise ValidationError(f"Validation failed: {str(e)}") from e

def validate_product_data(data, partial_update=False):
    """Centralized data validation with proper error handling"""
    try:
        basic_info = data.get('basic_info', {})

        # Only enforce required fields on full update
        if not partial_update:
            if 'price' not in basic_info:
                raise ValidationError("Missing required field: price")
            if 'name' not in basic_info:
                raise ValidationError("Missing required field: name")

        # Type conversions
        try:
            if 'price' in basic_info:
                basic_info['price'] = Decimal(str(basic_info['price']))
            if 'stock' in basic_info:
                basic_info['stock'] = int(basic_info.get('stock', 1))
            if 'categories' in basic_info:
                if isinstance(basic_info['categories'], str):
                    basic_info['categories'] = json.loads(basic_info['categories'])
        except (ValueError, TypeError, json.JSONDecodeError) as e:
            traceback.print_exc()
            raise ValidationError(f"Invalid data format: {str(e)}")

        # Validate against JSON Schema only if full update
        if not partial_update:
            validate(instance=data, schema=product_schema)

        return data

    except ValidationError:
        raise
    except Exception as e:
        raise ValidationError(f"Validation failed: {str(e)}") from e

# NEW
def get_associated_page(page_id=None):
    if page_id:
        page = Page.query.get(page_id)
        if page and current_user in page.users:
            return page
    return current_user.pages.first()

from datetime import datetime
from dateutil.parser import parse as dateutil_parse  # Requires python-dateutil

def parse_datetime(value):
    """
    Safely parse datetime from various string formats
    Returns:
        datetime object or None
    Raises:
        ValueError for unparseable formats
    """
    if not value:
        return None

    try:
        # Try ISO format first
        return datetime.fromisoformat(value)
    except ValueError:
        try:
            # Fallback to dateutil's flexible parser
            return dateutil_parse(value)
        except Exception as e:
            raise ValueError(
                f"Invalid datetime format: {value}. "
                f"Valid formats: ISO 8601 (e.g., 2024-03-15T12:30:00) "
                f"or common date/time formats."
            ) from e

# Usage in your endpoint
# try:
#     product.available_from = parse_datetime(basic_info.get('available_from'))
#     product.available_to = parse_datetime(basic_info.get('available_to'))
# except ValueError as e:
#     db.session.rollback()
#     return error_response(str(e), 400)


# # 
# class ProductMediaHandler:
#     def __init__(self, product):
#         self.product = product
#         self.upload_dir = os.path.join(
#             os.getenv('IMAGES_LOCATION', 'uploads'),
#             'products',
#             str(product.id) if product.id else 'temp'
#         )

#     def process_uploads(self, files):
#         """Process uploaded media files with validation and storage"""
#         os.makedirs(self.upload_dir, exist_ok=True)
        
#         for file in files:
#             if not file or file.filename == '':
#                 continue
                
#             if not self._allowed_file(file.filename):
#                 raise MediaProcessingError(f"Invalid file type: {file.filename}")
                
#             try:
#                 image = self._create_image_from_file(file)
#                 self.product.images.append(image)
#             except Exception as e:
#                 current_app.logger.error(f"Failed to process file {file.filename}: {str(e)}")
#                 raise MediaProcessingError(f"Could not process {file.filename}")

#     def _create_image_from_file(self, file):
#         """Safe file upload handling with sanitation"""
#         original_name = secure_filename(file.filename)
#         file_ext = os.path.splitext(original_name)[1].lower()
#         unique_name = f"{uuid.uuid4().hex}{file_ext}"
#         file_path = os.path.join(self.upload_dir, unique_name)

#         # Save file
#         file.save(file_path)
        
#         # Verify file contents
#         if not self._is_valid_image(file_path):
#             os.remove(file_path)
#             raise MediaProcessingError(f"Invalid image file: {original_name}")

#         return ProductImage(
#             file_path=file_path,
#             file_name=unique_name,
#             original_name=original_name,
#             file_size=os.path.getsize(file_path),
#             mime_type=file.mimetype
#         )

#     def set_cover_images(self, cover_ids):
#         """Update cover images with transaction safety"""
#         try:
#             with db.session.begin_nested():
#                 for image in self.product.images:
#                     image.is_cover = image.id in cover_ids
#                 db.session.add_all(self.product.images)
#         except SQLAlchemyError as e:
#             current_app.logger.error(f"Cover image update failed: {str(e)}")
#             raise MediaProcessingError("Could not update cover images")

#     def delete_media(self, media_ids):
#         """Safe media deletion with filesystem cleanup"""
#         try:
#             images_to_delete = ProductImage.query.filter(
#                 ProductImage.id.in_(media_ids),
#                 ProductImage.product == self.product
#             ).all()

#             for image in images_to_delete:
#                 if os.path.exists(image.file_path):
#                     os.remove(image.file_path)
#                 db.session.delete(image)

#             db.session.commit()
#         except Exception as e:
#             db.session.rollback()
#             current_app.logger.error(f"Media deletion failed: {str(e)}")
#             raise MediaProcessingError("Could not delete media items")

#     @staticmethod
#     def _allowed_file(filename):
#         return '.' in filename and \
#             filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']

#     @staticmethod
#     def _is_valid_image(file_path):
#         try:
#             with Image.open(file_path) as img:
#                 img.verify()
#             return True
#         except Exception:
#             return False