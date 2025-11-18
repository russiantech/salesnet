from datetime import datetime, timezone
from decimal import Decimal
import math
import os, re, traceback
from flask import request, current_app
from flask_jwt_extended import current_user, jwt_required
from jsonschema import ValidationError, validate
from pymysql import IntegrityError
from sqlalchemy import desc, func
from werkzeug.utils import secure_filename
from web.apis.models.addresses import ContactInfo, Location
from web.apis.models.favorites import Favorite
from web.apis.models.offers import Offer
from web.apis.models.orders import OrderItem
from web.apis.models.pages import Page
# from web.apis.utils.get_or_create import get_or_create
from web.apis.models.promotions import Promotion
from web.apis.models.reviews import Review
from web.apis.models.searches import Search
from web.apis.models.users import User
from web.apis.models.views import View
from web.apis.utils import get_or_create
from web.apis.utils.helpers import validate_file_upload
from web.apis.utils.middle_wares.track_views import track_view
from web.apis.utils.products.helpers import (
    get_associated_page, handle_media_delete, parse_datetime, 
    parse_nested_form_data, validate_product_data
)
from web.apis.utils.uploader import handle_product_media, uploader
from web.extensions import db, limiter, cache
from web.apis.models import Category, Tag, ProductImage, Product
from web.apis.schemas.product import product_schema
from web.apis.utils.serializers import PageSerializer, error_response, success_response

# 
from sqlalchemy import func, or_, desc
from web.apis.models.pages import products_pages
from web.apis.models.products import products_users
from web.apis.models.users import users_followers
from web.apis.models.pages import pages_followers
# 
from web.extensions import db
from web.apis.models.products import Product, ProductAttribute
from web.apis.models.categories import Category, products_categories
# 
from web.apis import api_bp as product_bp

# V4 - Refactored with Dedicated Processing Functions
# @product_bp.route('/products', methods=['POST'])
# @jwt_required()
# @limiter.limit("100/minute")
# def create_product():
#     """Create a new product with comprehensive relationships"""
#     try:
        
#         # Parse and validate request data
#         data = parse_nested_form_data(request)
#         current_app.logger.debug(f"Received product creation data: {data}")
#         current_app.logger.info(f"Creating product with sections: {list(data.keys())}")
#         current_app.logger.info(f"Form keys - values: {request.form.to_dict(flat=False)}")
        
#         # Validate required sections
#         required_sections = ['basic_info', 'location', 'contact_info']
#         if missing := [s for s in required_sections if s not in data]:
#             return error_response(f"Missing required sections: {', '.join(missing)}", 400)

#         try:
#             validated_data = validate_product_data(data)
#         # except ValidationError as e:
#         #     current_app.logger.error(f"Validation error: {e}")
#         #     return error_response(f"ValidationError: {e}", 400)
        
#         except ValidationError as e:
#             current_app.logger.error(f"Validation error: {e}")

#             # Build short descriptive message
#             field_path = ".".join(str(x) for x in e.path) if e.path else "unknown field"
#             short_message = f"Invalid values for '{field_path}': {e.message}"

#             return error_response(short_message, 400)

#         # Create new product instance
#         product = Product()
#         product.users.append(current_user)

#         # Process core sections
#         _process_basic_info(product, validated_data['basic_info'])
#         _process_location(product, validated_data['location'])
#         _process_contact_info(product, validated_data['contact_info'])
        
#         # Process optional sections
#         if 'delivery_options' in validated_data:
#             _process_delivery_options(product, validated_data['delivery_options'])
            
#         if 'promotions' in validated_data:
#             _process_promotions(product, validated_data['promotions'])
            
#         if 'media' in validated_data:
#             _process_media(product, validated_data['media'])
            
#         if 'attributes' in validated_data:
#             _process_attributes(product, validated_data['attributes'])
            
#         if 'tags' in validated_data:
#             _process_tags(product, validated_data['tags'])
            
#         if 'categories' in validated_data.get('basic_info', {}):
#             _process_categories(product, validated_data['basic_info']['categories'])

#         # Handle page association
#         if page := get_associated_page(data.get('page_id')):
#             product.pages.append(page)

#         # Persist to database
#         db.session.add(product)
#         db.session.commit()

#         current_app.logger.info(f"Created product {product.id}: {product.name}")
#         return success_response(
#             messages=f"{product.name} created successfully",
#             data=product.get_summary(),
#             status_code=201
#         )

#     except (IntegrityError, ValueError, Exception) as e:
#         db.session.rollback()
#         error_type = type(e).__name__
#         current_app.logger.error(f"{error_type} creating product: {str(e)}")
#         status_code = 409 if isinstance(e, IntegrityError) else 400
#         traceback.print_exc()
#         return error_response(f"{error_type}: {str(e)}", status_code)


# V5 - Fixed Session Management and Data Consistency

@product_bp.route('/products', methods=['POST'])
@jwt_required()
@limiter.limit("100/minute")
def create_product():
    """Create a new product with comprehensive relationships"""
    try:
        # Parse and validate request data
        data = parse_nested_form_data(request)
        current_app.logger.debug(f"Received product creation data: {data}")
        current_app.logger.info(f"Creating product with sections: {list(data.keys())}")
        
        # Validate required sections
        required_sections = ['basic_info', 'location', 'contact_info']
        if missing := [s for s in required_sections if s not in data]:
            return error_response(f"Missing required sections: {', '.join(missing)}", 400)

        try:
            validated_data = validate_product_data(data)
        except ValidationError as e:
            current_app.logger.error(f"Validation error: {e}")
            field_path = ".".join(str(x) for x in e.path) if e.path else "unknown field"
            short_message = f"Invalid values for '{field_path}': {e.message}"
            return error_response(short_message, 400)

        # ========== CREATE PRODUCT AND ADD TO SESSION FIRST ==========
        product = Product()
        
        # Process basic info BEFORE adding to session (non-relationship fields)
        basic_info = validated_data['basic_info']
        product.name = basic_info.get('name')
        product.description = basic_info.get('description')
        product.price = Decimal(str(basic_info.get('price', 0)))
        product.stock = int(basic_info.get('stock', 0))
        product.currency = basic_info.get('currency', "NGN")
        product.condition = basic_info.get('condition', 'new')
        product.listing_type = basic_info.get('listing_type', 'product')
        product.status = basic_info.get('status', 'draft')
        product.version = 0
        
        # Handle date fields
        for field in ['available_from', 'available_to']:
            if value := basic_info.get(field):
                setattr(product, field, parse_datetime(value))
        
        # Add product to session EARLY so relationships can work
        db.session.add(product)
        db.session.flush()  # Get product.id without committing
        
        # ========== NOW PROCESS RELATIONSHIPS ==========
        
        # Associate with current user
        product.users.append(current_user)
        
        # Process location
        _process_location(product, validated_data['location'])
        
        # Process contact info
        _process_contact_info(product, validated_data['contact_info'])
        
        # Process optional sections
        if 'delivery_options' in validated_data:
            _process_delivery_options(product, validated_data['delivery_options'])
            
        if 'promotions' in validated_data:
            _process_promotions(product, validated_data['promotions'])
            
        if 'media' in validated_data:
            _process_media(product, validated_data['media'])
            
        if 'attributes' in validated_data:
            _process_attributes(product, validated_data['attributes'])
            
        if 'tags' in validated_data:
            _process_tags(product, validated_data['tags'])
            
        # Process categories - fix JSON string parsing
        if 'categories' in basic_info:
            _process_categories(product, basic_info['categories'])

        # Handle page association
        if page := get_associated_page(data.get('page_id')):
            product.pages.append(page)

        # Final commit
        db.session.commit()

        current_app.logger.info(f"Created product {product.id}: {product.name}")
        return success_response(
            messages=f"{product.name} created successfully",
            data=product.get_summary(),
            status_code=201
        )

    except (IntegrityError, ValueError, Exception) as e:
        db.session.rollback()
        error_type = type(e).__name__
        current_app.logger.error(f"{error_type} creating product: {str(e)}")
        status_code = 409 if isinstance(e, IntegrityError) else 400
        traceback.print_exc()
        return error_response(f"{error_type}: {str(e)}", status_code)


# ========== UPDATED PROCESSING FUNCTIONS ==========

def _process_basic_info(product, basic_info):
    """Process core product information - ONLY non-relationship fields"""
    # This should only be called AFTER product is in session
    product.name = basic_info.get('name', product.name)
    product.description = basic_info.get('description', product.description)
    product.price = Decimal(str(basic_info.get('price', product.price)))
    product.stock = int(basic_info.get('stock', product.stock))
    product.currency = basic_info.get('currency', product.currency or "NGN")
    product.condition = basic_info.get('condition', product.condition or 'new')
    product.listing_type = basic_info.get('listing_type', product.listing_type or 'product')
    product.status = basic_info.get('status', product.status or 'published')
    
    # Handle date fields
    for field in ['available_from', 'available_to']:
        if value := basic_info.get(field):
            setattr(product, field, parse_datetime(value))


def _process_location(product, location_info):
    """Process location information - product MUST be in session"""
    def parse_coord(value):
        try:
            return float(value) if value not in [None, 'null', ''] else None
        except (TypeError, ValueError):
            return None

    # Create or update location
    if product.location:
        loc = product.location
    else:
        loc = Location(product_id=product.id)
        product.location = loc
    
    loc.address = location_info.get('address')
    loc.latitude = parse_coord(location_info.get('latitude'))
    loc.longitude = parse_coord(location_info.get('longitude'))
    
    # Validate at least one identifier exists
    if not any([loc.address, loc.latitude, loc.longitude]):
        current_app.logger.warning("Product location has no valid identifiers")


def _process_contact_info(product, contact_info):
    """Process contact information - product MUST be in session"""
    # Create or update contact
    if product.contact_info:
        contact = product.contact_info
    else:
        contact = ContactInfo(product_id=product.id)
        product.contact_info = contact
    
    # Use current user as fallback
    contact.email = contact_info.get('email') or current_user.email
    contact.phone = contact_info.get('phone') or current_user.phone
    
    # Handle name
    if 'first_name' in contact_info:
        contact.first_name = contact_info['first_name']
    elif 'name' in contact_info:
        contact.first_name = contact_info['name']
    elif not contact.first_name:
        contact.first_name = current_user.username


def _process_delivery_options(product, delivery_options):
    """Process delivery options"""
    if hasattr(product, 'delivery_type'):
        product.delivery_type = delivery_options.get('type')
    if hasattr(product, 'delivery_radius'):
        product.delivery_radius = delivery_options.get('radius')


def _process_attributes(product, attributes):
    """Process product attributes - product MUST be in session"""
    # Clear existing attributes - now safe because product is in session
    if product.id:
        ProductAttribute.query.filter_by(product_id=product.id).delete()
    
    if not attributes:
        return
    
    # Handle different input formats
    if all(isinstance(attr, dict) for attr in attributes):
        for attr in attributes:
            if attr.get('key') and attr.get('value'):
                db.session.add(ProductAttribute(
                    product_id=product.id,
                    key=attr['key'],
                    value=attr['value']
                ))
    
    elif all(isinstance(attr, str) for attr in attributes):
        for attr_str in attributes:
            if ':' in attr_str:
                key, value = attr_str.split(':', 1)
                if key.strip() and value.strip():
                    db.session.add(ProductAttribute(
                        product_id=product.id,
                        key=key.strip(),
                        value=value.strip()
                    ))
    
    elif isinstance(attributes, str) and ':' in attributes:
        key, value = attributes.split(':', 1)
        if key.strip() and value.strip():
            db.session.add(ProductAttribute(
                product_id=product.id,
                key=key.strip(),
                value=value.strip()
            ))
    else:
        current_app.logger.warning(f"Invalid attributes format: {attributes}")


def _process_categories(product, category_ids):
    """Process categories - handles JSON string and list formats"""
    import json
    
    try:
        # Handle JSON string format like '[44]'
        if isinstance(category_ids, str):
            category_ids = json.loads(category_ids)
        
        # Ensure it's a list
        if not isinstance(category_ids, list):
            category_ids = [category_ids]
        
        # Convert to integers and fetch categories
        ids = [int(cid) for cid in category_ids if cid]
        
        if ids:
            categories = Category.query.filter(Category.id.in_(ids)).all()
            product.categories = categories
            current_app.logger.info(f"Assigned {len(categories)} categories to product")
        else:
            current_app.logger.warning("No valid category IDs provided")
            
    except (ValueError, TypeError, json.JSONDecodeError) as e:
        current_app.logger.error(f"Invalid category IDs: {category_ids} - {str(e)}")
        raise ValueError(f"Invalid category IDs: {category_ids}")


def _process_tags(product, tags_data):
    """Process tags with get-or-create pattern"""
    tags = []
    for tag_data in tags_data:
        tag, _ = get_or_create(
            db.session, Tag,
            defaults={'description': tag_data.get('description')},
            name=tag_data['name']
        )
        tags.append(tag)
    product.tags = tags


def _process_promotions(product, promotion_info):
    """Process promotions with validation"""
    promotion_ids = [
        int(pid) for pid in promotion_info.get('ids', []) 
        if pid and str(pid).isdigit()
    ]
    
    if promotion_ids:
        promotions = Promotion.query.filter(
            Promotion.id.in_(promotion_ids),
            Promotion.end_date > datetime.now(timezone=True)
        ).all()
        product.promotions = promotions


def _process_media(product, media_info):
    """Process media uploads - product MUST be in session"""
    # Handle media uploads
    if media_info:
        handle_product_media(product, media_info)
        
        # Process removals if present
        if isinstance(media_info, dict):
            removed_ids = media_info.get('removed_media_ids', [])
            
            if not isinstance(removed_ids, list):
                if removed_ids is not None and removed_ids != '':
                    removed_ids = [removed_ids]
                else:
                    removed_ids = []
            
            if removed_ids:
                valid_ids = [int(rid) for rid in removed_ids if str(rid).isdigit()]
                if valid_ids:
                    handle_media_delete(valid_ids)




# Enhance the update_product endpoint
@product_bp.route('/products/<product_id>', methods=['PUT'])
@jwt_required()
@limiter.exempt
def update_product(product_id):
    """Enhanced product update endpoint with partial updates and media handling"""
    try:
        # product = Product.query.get_or_404(product_id)
        product = Product.get_product(product_id)
        
        if not product:
            return error_response("Product not found", 404)
    
        if current_user not in product.users:
            return error_response("Unauthorized to modify this product", 401)

        data = parse_nested_form_data(request)
        current_app.logger.info(f"{data} Updating product {product_id} with data keys: {list(data.keys())}")
        
        # Validate version for optimistic locking
        if 'version' in data:
            client_version = int(data['version']) if data['version'] is not None else 0
            db_version = int(product.version) if product.version is not None else 0

            if client_version != db_version:
                return error_response(f"Version mismatch: client={client_version}, server={db_version}, refresh kindly..",
                    status_code=409
                )

        # Process each section only if provided in request
        updated_sections = []
        
        if 'basic_info' in data:
            _process_basic_info(product, data['basic_info'])
            updated_sections.append('basic_info')

        if 'location' in data:
            _process_location(product, data['location'])
            updated_sections.append('location')

        if 'contact_info' in data:
            _process_contact_info(product, data['contact_info'])
            updated_sections.append('contact_info')

        if 'delivery_options' in data:
            _process_delivery_options(product, data['delivery_options'])
            updated_sections.append('delivery_options')

        if 'media' in data:
            _process_media(product, data['media'])
            updated_sections.append('media')

        if 'attributes' in data:
            _process_attributes(product, data['attributes'])
            updated_sections.append('attributes')

        # Handle media files upload
        if 'media_files' in request.files:
            media_files = request.files.getlist('media_files')
            if media_files and any(f.filename for f in media_files):
                # saved_media = handle_product_media(product, media_files)
                handle_product_media(product, media_files)
                updated_sections.append('media_files')

        # Handle removed media - new consistent approach
        if 'media' in data and 'removed_media_ids' in data['media']:
            removed_ids = data['media']['removed_media_ids']
            
            # Normalize to list of integers
            valid_ids = []
            for id_str in removed_ids:
                try:
                    # Ensure ID is valid integer
                    if id_str and id_str.isdigit():
                        valid_ids.append(int(id_str))
                except (TypeError, ValueError):
                    continue
            
            if valid_ids:
                handle_media_delete(valid_ids)
                updated_sections.append('removed_media')

        # Update version and timestamp
        product.version += 1 if product.version is not None else 1
        product.updated_at = datetime.now(timezone.utc)

        db.session.commit()

        return success_response(
            messages=f"Updated sections: {', '.join(updated_sections)}",
            data=product.get_summary(),
            status_code=200
        )

    except Exception as e:
        db.session.rollback()
        traceback.print_exc()
        current_app.logger.error(f"Error updating product: {str(e)}")
        return error_response(f"Failed to update product: {str(e)}", 400)


# Dedicated Processing Functions ----------------------------------------------

# def _process_basic_info(product, basic_info):
#     """Process core product information with safe field access"""
#     product.name = basic_info.get('name', product.name)
#     product.description = basic_info.get('description', product.description)
#     product.price = Decimal(str((basic_info.get('price', product.price))))
#     product.stock = int(basic_info.get('stock', product.stock))
#     product.currency = basic_info.get('currency', product.currency or "NGN")
#     product.condition = basic_info.get('condition', product.condition or 'new')  # Add default
#     product.listing_type = basic_info.get('listing_type', product.listing_type or 'product')
#     product.status = basic_info.get('status', product.status or 'published')
#     product.version = basic_info.get('version', 0)

#     # Handle date fields
#     for field in ['available_from', 'available_to']:
#         if value := basic_info.get(field):
#             setattr(product, field, parse_datetime(value))

# def _process_location(product, location_info):
#     """Process location information with validation"""
#     # Parse coordinates
#     def parse_coord(value):
#         try:
#             return float(value) if value not in [None, 'null', ''] else None
#         except (TypeError, ValueError):
#             return None

#     # Create or update location
#     loc = product.location or Location()
#     loc.address = location_info.get('address')
#     loc.latitude = parse_coord(location_info.get('latitude'))
#     loc.longitude = parse_coord(location_info.get('longitude'))
    
#     # Validate at least one identifier exists
#     if not any([loc.address, loc.latitude, loc.longitude]):
#         current_app.logger.warning("Product location has no valid identifiers")
    
#     product.location = loc

# def _process_contact_info(product, contact_info):
#     """Process contact information with fallbacks"""
#     # Create or update contact
#     contact = product.contact_info or ContactInfo()
    
#     # Use current user as fallback
#     contact.email = contact_info.get('email') or current_user.email
#     contact.phone = contact_info.get('phone') or current_user.phone
    
#     # Special handling for name
#     if 'name' in contact_info:
#         contact.first_name = contact_info['name']
#     elif not contact.first_name:
#         contact.first_name = current_user.username
    
#     product.contact_info = contact

# def _process_delivery_options(product, delivery_options):
#     """Process delivery options"""
#     product.delivery_type = delivery_options.get('type')
#     product.delivery_radius = delivery_options.get('radius')

# def _process_promotions(product, promotion_info):
#     """Process promotions with validation"""
#     # Extract and validate promotion IDs
#     promotion_ids = [
#         int(pid) for pid in promotion_info.get('ids', []) 
#         if pid and str(pid).isdigit()
#     ]
    
#     # Fetch active promotions
#     promotions = Promotion.query.filter(
#         Promotion.id.in_(promotion_ids),
#         Promotion.end_date > datetime.utcnow()
#     ).all()
    
#     product.promotions = promotions

# def _process_media(product, media_info):
#     """Process media uploads and associations"""
#     # Handle media uploads
#     handle_product_media(product, media_info)
    
#     # # Process removals
#     if media_info and isinstance(media_info, dict):
#         removed_ids = media_info.get('removed_media_ids', [])
        
#         # Normalize to list format for consistent processing
#         if not isinstance(removed_ids, list):
#             # Convert non-list to list only if it's non-empty/non-blank
#             if removed_ids is not None and removed_ids != '':
#                 removed_ids = [removed_ids]
#             else:
#                 removed_ids = []  # Set to empty list if invalid
        
#         print(f"removed_ids - {removed_ids}")
#         if isinstance(removed_ids, list) and len(removed_ids) > 0:
#             handle_media_delete(removed_ids)


# def _process_attributes(product, attributes):
#     """Process product attributes with flexible input handling"""
#     # Clear existing attributes
#     ProductAttribute.query.filter_by(product_id=product.id).delete()
    
#     # Handle different input formats
#     if not attributes:
#         return
        
#     # Case 1: Array of objects
#     if all(isinstance(attr, dict) for attr in attributes):
#         for attr in attributes:
#             if attr.get('key') and attr.get('value'):
#                 product.attributes.append(ProductAttribute(
#                     key=attr['key'],
#                     value=attr['value']
#                 ))
    
#     # Case 2: Array of strings (key:value format)
#     elif all(isinstance(attr, str) for attr in attributes):
#         for attr_str in attributes:
#             if ':' in attr_str:
#                 key, value = attr_str.split(':', 1)
#                 if key.strip() and value.strip():
#                     product.attributes.append(ProductAttribute(
#                         key=key.strip(),
#                         value=value.strip()
#                     ))
    
#     # Case 3: Single string (key:value format)
#     elif isinstance(attributes, str) and ':' in attributes:
#         key, value = attributes.split(':', 1)
#         if key.strip() and value.strip():
#             product.attributes.append(ProductAttribute(
#                 key=key.strip(),
#                 value=value.strip()
#             ))
    
#     # Log invalid format
#     else:
#         current_app.logger.warning(f"Invalid attributes format: {attributes}")


# def _process_tags(product, tags_data):
#     """Process tags with get-or-create pattern"""
#     tags = []
#     for tag_data in tags_data:
#         tag, _ = get_or_create(
#             db.session, Tag,
#             defaults={'description': tag_data.get('description')},
#             name=tag_data['name']
#         )
#         tags.append(tag)
#     product.tags = tags

# def _process_categories(product, category_ids):
#     """Process categories with validation"""
#     try:
#         ids = [int(cid) for cid in category_ids]
#         product.categories = Category.query.filter(Category.id.in_(ids)).all()
#     except (ValueError, TypeError) as e:
#         raise ValueError(f"Invalid category IDs: {category_ids} - {str(e)}")


@product_bp.route('/products', methods=['GET'])
@jwt_required(optional=True)
@limiter.exempt
def products():
    """
    Retrieve a paginated list of products.

    Returns a list of products, paginated by the specified page and page size.
    If no products are found, an empty list is returned.

    :return: JSON response with paginated product data.
    """
    try:
        # Pagination parameters: Default page = 1, page_size = 5
        page = request.args.get('page', 1, type=int)  # Ensure 'page' is an integer
        page_size = request.args.get('page_size', 5, type=int)  # Ensure 'page_size' is an integer

        # Fetch products with pagination
        products = Product.query.order_by(desc(Product.created_at)).paginate(page=page, per_page=page_size)

        # Serialize the paginated result using PageSerializer
        data = PageSerializer(pagination_obj=products, resource_name="products").get_data()
        
        return success_response("Products fetched successfully.", data=data)

    except Exception as e:
        traceback.print_exc()
        # Handle any unexpected errors
        return error_response(f"An error occurred: {str(e)}", status_code=500)

@product_bp.route('/business/<string:username>/stats', methods=['GET'])
@jwt_required(optional=True)
@limiter.exempt
def get_business_stats(username):
    if not username:
        return error_response("Missing 'username' parameter", 400)

    user = User.query.filter_by(username=username).first()
    page = Page.query.filter_by(username=username).first()

    if not user and not page:
        return error_response("No user or page found with that username", 404)

    user_id = user.id if user else None
    page_id = page.id if page else None

    # --- Product Count ---
    product_query = Product.query
    if user_id:
        product_query = product_query.join(products_users).filter(products_users.c.user_id == user_id)
    if page_id:
        product_query = product_query.union_all(
            Product.query.join(products_pages).filter(products_pages.c.page_id == page_id)
        )
    product_count = product_query.distinct().count()

    # --- Follower Count ---
    follower_count = 0
    if user_id:
        follower_count += db.session.query(func.count()).select_from(users_followers)\
            .filter(users_followers.c.followed_id == user_id).scalar()
    if page_id:
        follower_count += db.session.query(func.count()).select_from(pages_followers)\
            .filter(pages_followers.c.page_id == page_id).scalar()

    # --- Average Rating ---
    rating_query = db.session.query(func.coalesce(func.avg(Review.rating), 0.0))
    rating_query = rating_query.filter(
        or_(
            Review.user_id == user_id if user_id else False,
            Review.page_id == page_id if page_id else False
        )
    )
    avg_rating = rating_query.scalar()

    return success_response("Business stats", data={
        "products_count": product_count,
        "followers_count": follower_count,
        "rating": float(avg_rating)
    })

# New Arrivals Endpoint
@product_bp.route('/products/new-arrivals', methods=['GET'])
@jwt_required(optional=True)
@limiter.exempt
def get_new_arrivals():
    """
    Retrieve new arrival products with pagination.
    
    Returns a paginated list of products ordered by creation date.
    Also includes a banner product if available (featured offer with banner image).
    
    Query parameters:
        - page: Page number (default: 1)
        - page_size: Items per page (default: 5)
    
    Returns:
        JSON response with paginated product data and banner product.
    """
    try:
        # Get pagination parameters
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 5, type=int)
        
        # First, get the banner product (join with offers table)
        banner_product = Product.query.join(Product.offers).filter(
            Offer.is_featured == True,
            Offer.banner_image.isnot(None)
        ).order_by(
            Product.created_at.desc()
        ).first()
        
        # Then get paginated new arrival products
        paginated_products = Product.query.filter(
            Product.is_active == True
        ).order_by(
            Product.created_at.desc()
        ).paginate(
            page=page,
            per_page=page_size,
            error_out=False
        )
        
        # Serialize the paginated result
        product_data = PageSerializer(
            pagination_obj=paginated_products,
            resource_name="products"
        ).get_data()
        
        # Add banner product to the response if available
        if banner_product:
            product_data["banner_product"] = banner_product.get_summary()
        else:
            product_data["banner_product"] = None
        
        return success_response(
            "New arrival products fetched successfully.",
            data=product_data
        )
    
    except Exception as e:
        current_app.logger.error(f"Error retrieving new arrivals: {str(e)}\n{traceback.format_exc()}")
        return error_response(
            "Error retrieving new arrival products",
            status_code=500
        )

 
@product_bp.route('/products/new-arrivals1', methods=['GET'])
@jwt_required(optional=True)
@limiter.exempt
def get_new_arrivals1():
    """
    Retrieve new arrival products with pagination.
    
    Returns a paginated list of featured products ordered by creation date.
    Also includes a banner product if available.
    
    Query parameters:
        - page: Page number (default: 1)
        - page_size: Items per page (default: 5)
    
    Returns:
        JSON response with paginated product data and banner product.
    """
    try:
        # Get pagination parameters
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 5, type=int)
        
        # First, get the banner product separately (not included in pagination)
        # banner_product = Product.query.filter_by(is_featured=True, is_banner=True).first()
        # First, get the banner product separately (not included in pagination)
        
        banner_product = Product.query.filter_by(Product.offers.is_featured==True, Product.offers.is_banner==True).first()
        
        # Then get paginated regular featured products
        # paginated_products = Product.query.filter_by(
        #     Product.offers==True, 
        #     # Product.offers.is_featured==True, 
        #     # Product.offers.is_banner==False
        # ).order_by(
        #     Product.created_at.desc()
        # ).paginate(
        #     page=page, 
        #     per_page=page_size,
        #     error_out=False
        # )
        
        # paginated_products = Product.query.filter(
        #     Product.is_active == True
        # ).order_by(
        #     Product.created_at.desc()
        # ).paginate(
        #     page=page,
        #     per_page=page_size,
        #     error_out=False
        # )
        
        paginated_products = Product.query.filter(
            # Product.is_active == True,
            # Product.offers.any()  # Only products with offers
        ).order_by(
            Product.created_at.desc()
        ).paginate(
            page=page,
            per_page=page_size,
            error_out=False
        )
        
        # Serialize the paginated result
        product_data = PageSerializer(pagination_obj=paginated_products, resource_name="products").get_data()
        
        # Add banner product to the response if available
        if banner_product:
            product_data["banner_product"] = banner_product.get_summary()
        else:
            product_data["banner_product"] = None
        
        return success_response("New arrival products fetched successfully.", data=product_data)
    
    except Exception as e:
        traceback.print_exc()
        return error_response(f"Error retrieving new arrival products: {str(e)}", status_code=500)

# 
@product_bp.route('/products/trending')
@limiter.exempt
# @cache.memoize(timeout=3600)  # Cache for 1 hour
def get_trending_prooducts():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 8, type=int)

        # Main query with counts // navigating relationships
        query = (
            db.session.query(
                Product,
                func.count(Product.order_items).label('order_count'),
                func.count(Product.views).label('view_count'),
                func.count(Product.favorites).label('favorite_count')
            )
            .select_from(Product)
            .join(Product.order_items)
            .outerjoin(Product.views)
            .outerjoin(Product.favorites)
            .group_by(Product.id)
            .order_by(
                db.func.count(Product.order_items).desc(),
                db.func.count(Product.views).desc(),
                db.func.count(Product.favorites).desc(),
                Product.created_at.desc()
            )
        )
        
        # expliciti joins - recommended and faster.
        query1 = (
            db.session.query(
                Product,
                func.count(OrderItem.id).label('order_count'),
                func.count(View.id).label('view_count'),
                func.count(Favorite.id).label('favorite_count')
            )
            .select_from(Product)
            .join(OrderItem, Product.id == OrderItem.product_id)
            .outerjoin(View, Product.id == View.product_id)
            .outerjoin(Favorite, Product.id == Favorite.product_id)
            .group_by(Product.id)
            .order_by(
                func.count(OrderItem.id).desc(),
                func.count(View.id).desc(),
                func.count(Favorite.id).desc(),
                Product.created_at.desc()
            )
        )

        paginated = query.paginate(page=page, per_page=per_page)

        # Create summary function that preserves your existing structure
        def trending_summary(item):
            product, order_count, view_count, favorite_count = item
            summary = product.get_summary()
            summary.update({
                'metrics': {
                    'orders': order_count,
                    'views': view_count,
                    'favorites': favorite_count
                },
                'trend_score': round((order_count * 0.5 + view_count * 0.3 + favorite_count * 0.2), 2)
            })
            return summary

        data = PageSerializer(
            pagination_obj=paginated,
            resource_name='products',
            summary_func=trending_summary
        ).get_data()

        return success_response('Trending products fetched successfully', data=data)

    except Exception as e:
        current_app.logger.error(f"Trending products error: {str(e)}")
        return error_response("Failed to fetch trending products")


@product_bp.route('/products/<product_id>/by_id', methods=['GET'])
# @jwt_required()
@limiter.exempt
@track_view(entity_type='product')
def by_id(product_id):
    """
    Retrieve a product by its ID.

    :param product_id: The ID of the product to retrieve.
    :return: JSON response with product data or error message.
    """
    try:
        product = Product.query.get_or_404(product_id)
        return success_response("Product fetched successfully", data=product.get_summary())
    except Exception as e:
        return error_response(f"An error occurred: {str(e)}", status_code=500)


# @product_bp.route('/products/<product_slug>', methods=['GET', 'OPTIONS'])
@product_bp.route('/products/<product_slug>', methods=['GET'])
@product_bp.route('/products/<product_slug>/slug', methods=['GET', 'OPTIONS'])
@jwt_required(optional=True)
@limiter.exempt
@track_view(entity_type='product')
def by_slug(product_slug):
    """
    Retrieve a product by its slug.

    :param product_slug: The slug of the product to retrieve.
    :return: JSON response with product data or error message.
    """
    try:
        # product = Product.query.filter_by(slug=product_slug).first()
        product = Product.get_product(product_slug)
        if not product:
            return error_response(f"Product <{product_slug}> not found.", status_code=404)
        return success_response(
            "Product fetched successfully.", 
            data=product.get_summary(
            description=True, 
            include_user=True, 
            include_page=True,
            include_reviews=True,
            ))

    except Exception as e:
        traceback.print_exc()
        return error_response(f"An error occurred: {str(e)}", status_code=500)

@product_bp.route('/products/<int:user_id>/user', methods=['GET'])
@jwt_required()
@limiter.exempt
def by_user(user_id):
    """
    Fetch products associated with a specific user.

    :param user_id: The ID of the user to filter products.
    :return: JSON response with paginated product data for the user.
    """
    try:
        user = current_user
        
        if not user:
            return error_response("User not found.", status_code=404)

        # Pagination parameters: Default page = 1, page_size = 5
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 5, type=int)

        # Fetch products associated with the user
        products = Product.query.filter(Product.users.any(id=user_id)).order_by(desc(Product.created_at)).paginate(page=page, per_page=page_size)

        # Serialize the paginated result using PageSerializer
        data = PageSerializer(pagination_obj=products, resource_name="products", context_id=user_id, include_user=True).get_data()

        return success_response("Products fetched successfully.", data=data)

    except Exception as e:
        traceback.print_exc()
        return error_response(f"An error occurred: {str(e)}", status_code=500)
    
@product_bp.route('/products/<page_id>/page', methods=['GET'])
@jwt_required()
@limiter.exempt
def by_page(page_id):
    """
    Fetch products associated with a specific page.

    :param page_id: The ID of the page to filter products.
    :return: JSON response with paginated product data for the page.
    """
    try:
        # Pagination parameters: Default page = 1, page_size = 5
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 5, type=int)

        # Fetch products associated with the page
        products = Product.query.filter(Product.pages.any(id=page_id)).order_by(desc(Product.created_at)).paginate(page=page, per_page=page_size)

        # Serialize the paginated result using PageSerializer
        data = PageSerializer(pagination_obj=products, resource_name="products", context_id=page_id, include_user=True, include_page=True).get_data()

        return success_response("Products fetched successfully.", data=data)

    except Exception as e:
        traceback.print_exc()
        return error_response(f"An error occurred: {str(e)}", status_code=500)


# get products under a given category by category_id
@product_bp.route('/products/<int:category_id>/category', methods=['GET'])
# @jwt_required()
@limiter.exempt
def by_category_id(category_id):
    """
    Fetch products associated with a specific category.
    """
    try:
        category = Category.query.get(category_id)
        if not category:
            return error_response("Category not found.", status_code=404)

        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 5, type=int)

        products = Product.query.join(products_categories).filter(
            products_categories.c.category_id == category.id
        ).order_by(desc(Product.created_at)).paginate(page=page, per_page=page_size)

        # data = PageSerializer(
        #     pagination_obj=products,
        #     resource_name="products",
        #     context_id=category_id  # ✅ correct key for url_for()
        # ).get_data()
        data = PageSerializer(
            pagination_obj=products,
            resource_name="products",
            context_key="category_id",     # Required by your route definition
            context_id=category_id
        ).get_data()


        return success_response("Products fetched successfully.", data=data)

    except Exception as e:
        traceback.print_exc()
        return error_response(f"An error occurred: {str(e)}", status_code=500)

# 
@product_bp.route('/products/<string:slug>/category', methods=['GET'])
@limiter.exempt
def by_category_slug(slug):
    """
    Fetch products associated with a specific category using its slug.
    """
    try:
        category = Category.query.filter_by(slug=slug).first()
        if not category:
            return error_response("Category not found.", status_code=404)

        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 5, type=int)

        products = Product.query.join(products_categories).filter(
            products_categories.c.category_id == category.id
        ).order_by(desc(Product.created_at)).paginate(page=page, per_page=page_size)

        data = PageSerializer(
            pagination_obj=products,
            resource_name="products",
            context_key="slug",     # ✅ matches Flask route parameter
            context_id=slug         # ✅ pass the actual slug value
        ).get_data()

        return success_response("Products fetched successfully.", data=data)

    except Exception as e:
        traceback.print_exc()
        return error_response(f"An error occurred: {str(e)}", status_code=500)


@product_bp.route('/products/<identifier>', methods=['DELETE'])
@jwt_required()
def destroy(identifier):
    """
    Delete a product by its slug or ID.

    :param identifier: The product slug or ID.
    :return: JSON response indicating success or failure.
    """
    try:
        # Attempt to find the product by ID first
        product = Product.query.get(identifier)
        
        # If no product is found by ID, try to find it by slug
        if product is None:
            product = Product.query.filter_by(slug=identifier).first()
        
        # If product is still None, return a 404 error
        if product is None:
            return error_response(f'Product not found <{identifier}>', status_code=404)

        # Delete the product and commit the transaction
        db.session.delete(product)
        db.session.commit()
        return success_response('Product deleted successfully')
    
    except Exception as e:
        traceback.print_exc()
        return error_response(f'Error deleting product: {e}', status_code=400)


@product_bp.route('/by-categories', methods=['GET'])
@limiter.exempt
def get_products_by_categories():
    """
    Fetch products organized by categories and subcategories.
    Uses PageSerializer for pagination and response handlers for consistent responses.
    """
    try:
        # Pagination parameters
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 2, type=int)

        def build_category_tree(category):
            # Fetch products for the current category
            products = Product.query.join(products_categories).filter(
                products_categories.c.category_id == category.id
            ).order_by(Product.created_at.desc()).limit(8).all()
            # ).order_by(func.random()).limit(4).all()
            
            # Fetch subcategories
            subcategories = Category.query.filter_by(parent_id=category.id).paginate(page=page, per_page=per_page, error_out=False)
            
            # Recursively build the tree for subcategories
            subcategory_tree = [build_category_tree(subcategory) for subcategory in subcategories.items]
            
            return {
                'id': category.id,
                'name': category.name,
                'slug': category.slug,
                'products': [product.get_summary() for product in products],
                'subcategories': subcategory_tree
            }
        
        # Fetch top-level categories with at least 1 product
        top_level_categories = (
            Category.query
            .filter_by(parent_id=None)  # Ensure it's a top-level category
            .join(products_categories)  # Join with products_categories
            .group_by(Category.id)  # Group by category
            .having(func.count(products_categories.c.product_id) >= 1)  # Ensure at least 1 product
            .paginate(page=page, per_page=per_page, error_out=False)
        )

        # Build the full category tree
        category_tree = [build_category_tree(category) for category in top_level_categories.items]
        
        # Serialize pagination metadata for top-level categories
        page_meta = {
            'current_page_number': top_level_categories.page,
            'has_next_page': top_level_categories.has_next,
            'has_prev_page': top_level_categories.has_prev,
            'next_page_url': f"/api/products?page={top_level_categories.next_num}&page_size={per_page}" if top_level_categories.has_next else None,
            'offset': (top_level_categories.page - 1) * per_page,
            'prev_page_url': f"/api/products?page={top_level_categories.prev_num}&page_size={per_page}" if top_level_categories.has_prev else None,
            'requested_page_size': per_page,
            'total_items_count': top_level_categories.total,
            'total_pages_count': top_level_categories.pages
        }
        
        # Wrap the response data
        response_data = {
            'categories': category_tree,
            'page_meta': page_meta
        }   
        
        return success_response("Products by categories fetched successfully.", data=response_data)

    except Exception as e:
        return error_response(f"Error fetching products by categories: {str(e)}")

# 
@product_bp.route('/by-categories-all', methods=['GET'])
@limiter.exempt
def get_products_all_by_categroeis():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_size', 12, type=int)
        
        # Fix: Properly clamp products_per between 1 and 16
        products_per = request.args.get('products_per', 8, type=int)
        products_per_category = max(1, min(products_per, 16))  # Ensures value between 1-16

        # Get all categories with at least 1 product (flat list)
        categories_query = (
            Category.query
            .join(products_categories)
            .group_by(Category.id)
            .having(func.count(products_categories.c.product_id) >= 1)
            .order_by(Category.name)
        )

        # Paginate categories
        paginated_categories = categories_query.paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )

        # Get products for each category (with deduplication)
        categories_with_products = []
        seen_product_ids = set()
        
        for category in paginated_categories.items:
            products = (
                Product.query
                .join(products_categories)
                .filter(
                    products_categories.c.category_id == category.id,
                    ~Product.id.in_(seen_product_ids) if seen_product_ids else True
                )
                .order_by(Product.created_at.desc())
                .limit(products_per_category)
                .all()
            )
            
            if products:
                new_product_ids = {p.id for p in products}
                seen_product_ids.update(new_product_ids)
                
                categories_with_products.append({
                    'id': category.id,
                    'name': category.name,
                    'slug': category.slug,
                    'products': [p.get_summary() for p in products],
                    'products_count': len(products)
                })

        # Calculate accurate pagination metadata
        total_categories = categories_query.count()
        total_pages = math.ceil(total_categories / per_page) if per_page > 0 else 1
        
        page_meta = {
            'current_page_number': page,
            'has_next_page': page < total_pages,
            'has_prev_page': page > 1,
            'total_items_count': total_categories,
            'total_pages_count': total_pages,
            'products_per_category': products_per_category
        }
        
        return success_response(
            "Products by categories fetched successfully.",
            data={
                'categories': categories_with_products,
                'page_meta': page_meta
            }
        )
        
    except Exception as e:
        return error_response(f"Error fetching products by categories: {str(e)}")



# ANALYTICS SECTION
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import func, or_, and_, case

@product_bp.route('/products/<string:username>/users', methods=['GET'])
@jwt_required(optional=True)
@limiter.exempt
def products_4_users(username):
    """
    Get products for a specific user or page with comprehensive metrics tracking
    """
    try:
        # Extract query parameters
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 10, type=int)
        status = request.args.get("status", type=str)
        search = request.args.get("search", type=str)
        sort_by = request.args.get("sort_by", "created_at")
        sort_order = request.args.get("sort_order", "desc")

        # Validate username
        if not username:
            return error_response("Missing 'username' parameter", 400)

        # Find user or page
        user = User.query.filter_by(username=username).first()
        page_owner = Page.query.filter_by(username=username).first()

        if not user and not page_owner:
            return error_response("No user or page found with that username", 404)

        user_id = user.id if user else None
        page_id = page_owner.id if page_owner else None

        # Build base query with proper joins for metrics
        query = (
            Product.query
            .join(products_users)
            .outerjoin(products_pages)
            .filter(
                or_(
                    products_users.c.user_id == user_id if user_id else False,
                    products_pages.c.page_id == page_id if page_id else False
                )
            )
            .group_by(Product.id)
        )

        # Apply status filter
        if status:
            query = query.filter(Product.status == status)

        # Apply search filter
        if search:
            query = query.filter(
                or_(
                    Product.name.ilike(f"%{search}%"),
                    Product.slug.ilike(f"%{search}%"),
                    Product.description.ilike(f"%{search}%")
                )
            )

        # Define allowed sort columns with proper SQL expressions
        allowed_sort_columns = {
            "name": Product.name,
            "created_at": Product.created_at,
            "updated_at": Product.updated_at,
            "price": Product.price,
            "stock": Product.stock,
            "average_rating": Product.average_rating,
            # Using hybrid properties - these will work in queries
            "sales_count": Product.sales_count,
            "earnings": Product.earnings,
            "views_count": Product.views_count,
            "favorites_count": Product.favorites_count,
            "reviews_count": Product.reviews_count,
        }

        # Apply sorting
        if sort_by in allowed_sort_columns:
            sort_column = allowed_sort_columns[sort_by]
            if sort_order == "asc":
                query = query.order_by(sort_column.asc())
            else:
                query = query.order_by(sort_column.desc())
        else:
            # Default sorting
            query = query.order_by(Product.created_at.desc())

        # Execute pagination
        paginated = query.paginate(
            page=page, 
            per_page=page_size,
            error_out=False
        )

        # Track this view for analytics (optional)
        try:
            current_user_id = user.id
            View.track_view(
                entity_type='user' if user else 'page',
                entity_id=user_id if user_id else page_id,
                user_id=current_user_id,
                session_id=request.headers.get('X-Session-ID'),
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent'),
                referrer=request.headers.get('Referer'),
                meta_data={
                    'action': 'products_listing',
                    'filters': {
                        'status': status,
                        'search': search,
                        'sort_by': sort_by,
                        'sort_order': sort_order
                    }
                }
            )
        except Exception as e:
            print(f"Warning: Could not track view: {e}")

        # Serialize data
        data = PageSerializer(
            pagination_obj=paginated,
            resource_name="products",
            context_key='username',
            context_id=username,
        ).get_data()

        return success_response("Products fetched successfully.", data=data)

    except Exception as e:
        traceback.print_exc()
        return error_response(f"An error occurred while fetching products: {str(e)}", 500)


@product_bp.route('/products/<int:product_id>/analytics', methods=['GET'])
@jwt_required(optional=True)
@limiter.exempt
def get_product_analytics(product_id):
    """
    Get comprehensive analytics for a specific product
    """
    try:
        # Get the product
        product = Product.query.get_or_404(product_id)
        
        # Check permissions (you might want to restrict this to product owners)
        current_user_id = get_jwt_identity()
        if current_user_id:
            # Check if current user owns this product
            is_owner = product.users.filter_by(id=current_user_id).first() is not None
            if not is_owner:
                # You might want to restrict analytics to owners only
                pass
        
        # Get query parameters
        period_days = request.args.get('period_days', 30, type=int)
        
        # Get comprehensive metrics
        metrics = product.get_metrics_summary(period_days=period_days)
        
        # Get view analytics
        view_analytics = View.get_analytics(
            entity_type='product',
            entity_id=product_id,
            period_days=period_days
        )
        
        # Combine all analytics
        analytics_data = {
            'product_id': product_id,
            'product_name': product.name,
            'product_slug': product.slug,
            'period_days': period_days,
            'metrics': metrics,
            'view_analytics': view_analytics,
            'generated_at': datetime.now(timezone.utc).isoformat()
        }
        
        return success_response("Product analytics retrieved successfully.", data=analytics_data)
        
    except Exception as e:
        traceback.print_exc()
        return error_response(f"An error occurred while fetching analytics: {str(e)}", 500)


@product_bp.route('/products/<int:product_id>/view', methods=['POST'])
@jwt_required(optional=True)
@limiter.exempt
def track_product_view(product_id):
    """
    Track a view for a specific product with detailed metrics
    """
    try:
        # Get the product
        product = Product.query.get_or_404(product_id)
        
        # Get current user if authenticated
        current_user_id = get_jwt_identity()
        
        # Get additional data from request
        request_data = request.get_json() or {}
        
        # Track the view
        view = View.track_view(
            entity_type='product',
            entity_id=product_id,
            user_id=current_user_id,
            session_id=request.headers.get('X-Session-ID') or request_data.get('session_id'),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent'),
            referrer=request.headers.get('Referer') or request_data.get('referrer'),
            metadata={
                'view_source': request_data.get('source', 'direct'),
                'page_url': request_data.get('page_url'),
                'timestamp': datetime.now(timezone.utc).isoformat()
            }
        )
        
        if view:
            return success_response("Product view tracked successfully.", data={
                'view_id': view.id,
                'product_id': product_id,
                'tracked_at': view.viewed_at.isoformat()
            })
        else:
            return error_response("Failed to track product view", 500)
            
    except Exception as e:
        traceback.print_exc()
        return error_response(f"An error occurred while tracking view: {str(e)}", 500)


@product_bp.route('/products/<int:product_id>/interaction', methods=['PUT'])
@jwt_required(optional=True)
@limiter.exempt
def update_product_interaction(product_id):
    """
    Update interaction metrics for a product view
    """
    try:
        request_data = request.get_json() or {}
        
        # Get the most recent view for this user/session
        current_user_id = get_jwt_identity()
        session_id = request.headers.get('X-Session-ID') or request_data.get('session_id')
        
        # Find the view to update
        view_query = View.query.filter(
            View.entity_type == 'product',
            View.entity_id == product_id
        )
        
        if current_user_id:
            view_query = view_query.filter(View.user_id == current_user_id)
        elif session_id:
            view_query = view_query.filter(View.session_id == session_id)
        else:
            view_query = view_query.filter(View.ip_address == request.remote_addr)
        
        # Get the most recent view
        view = view_query.order_by(View.viewed_at.desc()).first()
        
        if not view:
            return error_response("No recent view found to update", 404)
        
        # Update interaction metrics
        duration_seconds = request_data.get('duration_seconds')
        scroll_percentage = request_data.get('scroll_percentage')
        interactions_count = request_data.get('interactions_count')
        
        success = view.update_interaction_metrics(
            duration_seconds=duration_seconds,
            scroll_percentage=scroll_percentage,
            interactions_count=interactions_count
        )
        
        if success:
            return success_response("Interaction metrics updated successfully.", data={
                'view_id': view.id,
                'updated_metrics': {
                    'duration_seconds': view.duration_seconds,
                    'scroll_percentage': view.scroll_percentage,
                    'interactions_count': view.interactions_count
                }
            })
        else:
            return error_response("Failed to update interaction metrics", 500)
            
    except Exception as e:
        traceback.print_exc()
        return error_response(f"An error occurred while updating interaction: {str(e)}", 500)


@product_bp.route('/analytics/popular-products', methods=['GET'])
@jwt_required(optional=True)
@limiter.exempt
def get_popular_products():
    """
    Get popular products based on view analytics
    """
    try:
        # Get query parameters
        limit = request.args.get('limit', 10, type=int)
        period_days = request.args.get('period_days', 7, type=int)
        
        # Get popular products
        popular_products = View.get_popular_content(
            entity_type='product',
            limit=limit,
            period_days=period_days
        )
        
        # Enrich with product details
        enriched_products = []
        for item in popular_products:
            product = Product.query.get(item['entity_id'])
            if product:
                product_data = product.get_summary()
                product_data.update({
                    'analytics': {
                        'view_count': item['view_count'],
                        'unique_viewers': item['unique_viewers'],
                        'unique_ips': item['unique_ips'],
                        'period_days': period_days
                    }
                })
                enriched_products.append(product_data)
        
        return success_response("Popular products retrieved successfully.", data={
            'products': enriched_products,
            'period_days': period_days,
            'limit': limit
        })
        
    except Exception as e:
        traceback.print_exc()
        return error_response(f"An error occurred while fetching popular products: {str(e)}", 500)