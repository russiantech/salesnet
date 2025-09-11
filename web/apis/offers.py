from datetime import datetime, timedelta, timezone
import os
import traceback
import uuid
from sqlalchemy.exc import IntegrityError
from flask import request, current_app
from flask_jwt_extended import jwt_required
from jsonschema import validate
from web.apis.models.file_uploads import OfferImage
from web.apis.utils.products.helpers import parse_datetime
from web.apis.utils.uploader import uploader
from web.extensions import db, limiter
from web.apis.models import Offer, Product, Category
# 

from werkzeug.utils import secure_filename
from flask import current_app, request

from web.apis.utils.serializers import error_response
from web.extensions import db
# 
from web.apis.schemas.offer import (
  OFFER_UPDATE_SCHEMA,
  serialize_offer,
  validate_offer_create
)

from web.apis.utils.serializers import error_response, success_response, PageSerializer

# offer_bp = Blueprint('offers', __name__, url_prefix='/api/offers')
from web.apis import api_bp as offer_bp

@offer_bp.route('/offers/promotional-banners', methods=['GET'])
@limiter.exempt
def get_featured_offers():
    """
    Get featured/banner offers
    ---
    tags:
      - Offers
    parameters:
      - in: query
        name: limit
        schema:
          type: integer
          default: 5
        description: Maximum number of featured offers to return
      - in: query
        name: page
        schema:
          type: integer
          default: 1
        description: Page number for pagination
    responses:
      200:
        description: List of featured offers
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/OfferListResponse'
    """
    try:
        limit = request.args.get('limit', 5, type=int)
        page = request.args.get('page', 1, type=int)  # Added pagination support
        
        # Fetch featured offers with pagination
        paginated_offers = Offer.get_featured_offers(limit=limit, page=page)
        
        # Serialize results with PageSerializer
        data = PageSerializer(
            pagination_obj=paginated_offers,
            resource_name="banners",
            summary_func=lambda offer: offer.for_banner
        ).get_data()
        
        return success_response("Featured offers retrieved successfully", data=data)
      
    except Exception as e:
        traceback.print_exc()
        current_app.logger.error(f"Error fetching featured offers: {str(e)}")
        return error_response("Failed to retrieve featured offers", 500)

# @offer_bp.route('offers1', methods=['GET'])
# def list_offers1():
#     """
#     Get paginated list of offers with filtering.
#     ---
#     tags:
#       - Offers
#     parameters:
#       - in: query
#         name: page
#         schema:
#           type: integer
#           default: 1
#         description: Page number
#       - in: query
#         name: page_size
#         schema:
#           type: integer
#           default: 10
#         description: Items per page
#       - in: query
#         name: status
#         schema:
#           type: string
#           enum: [active, scheduled, expired]
#         description: Filter by offer status
#       - in: query
#         name: featured
#         schema:
#           type: boolean
#         description: Filter featured offers
#       - in: query
#         name: category_id
#         schema:
#           type: integer
#         description: Filter by category ID
#     responses:
#       200:
#         description: Paginated list of offers
#         content:
#           application/json:
#             schema:
#               $ref: '#/components/schemas/PaginatedOfferResponse'
#     """
#     try:
#         # Get query parameters
#         page = request.args.get('page', 1, type=int)
#         page_size = request.args.get('page_size', 10, type=int)
#         status = request.args.get('status')
#         featured = request.args.get('featured', type=lambda v: v.lower() == 'true')
#         category_id = request.args.get('category_id', type=int)

#         # Build base query
#         query = Offer.query

#         # Apply filters
#         now = datetime.now()
#         if status == 'active':
#             query = query.filter(
#                 Offer.is_active == True,
#                 Offer.start_date <= now,
#                 Offer.end_date >= now
#             )
#         elif status == 'scheduled':
#             query = query.filter(
#                 Offer.is_active == True,
#                 Offer.start_date > now
#             )
#         elif status == 'expired':
#             query = query.filter(
#                 Offer.end_date < now
#             )

#         if featured is not None:
#             query = query.filter(Offer.is_featured == featured)

#         if category_id:
#             query = query.join(Offer.categories).filter(Category.id == category_id)

#         # Order and paginate
#         query = query.order_by(Offer.is_featured.desc(), Offer.end_date.asc())
#         paginated = query.paginate(page=page, per_page=page_size, error_out=False)

#         # Prepare response
#         response = {
#             'items': [offer.get_summary(include_product=True) for offer in paginated.items],
#             'total': paginated.total,
#             'pages': paginated.pages,
#             'current_page': paginated.page
#         }

#         return success_response("Offers retrieved successfully", data=response)

#     except Exception as e:
#         traceback.print_exc()
#         current_app.logger.error(f"Error listing offers: {str(e)}")
#         return error_response("Failed to retrieve offers", 500)


@offer_bp.route('/offers', methods=['GET'])
@limiter.exempt
def list_offers():
    """
    Get paginated list of offers with filtering.
    ---
    tags:
      - Offers
    parameters:
      - in: query
        name: page
        schema:
          type: integer
          default: 1
        description: Page number
      - in: query
        name: page_size
        schema:
          type: integer
          default: 10
        description: Items per page
      - in: query
        name: status
        schema:
          type: string
          enum: [active, scheduled, expired]
        description: Filter by offer status
      - in: query
        name: featured
        schema:
          type: boolean
        description: Filter featured offers
      - in: query
        name: category_id
        schema:
          type: integer
        description: Filter by category ID
    responses:
      200:
        description: Paginated list of offers
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/PaginatedOfferResponse'
    """
    try:
        # Get query parameters
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 10, type=int)
        status = request.args.get('status')
        featured = request.args.get('featured', type=lambda v: v.lower() == 'true')
        category_id = request.args.get('category_id', type=int)

        # Build base query
        query = Offer.query

        # Apply filters
        now = datetime.now()
        if status == 'active':
            query = query.filter(
                Offer.is_active == True,
                Offer.start_date <= now,
                Offer.end_date >= now
            )
        elif status == 'scheduled':
            query = query.filter(
                Offer.is_active == True,
                Offer.start_date > now
            )
        elif status == 'expired':
            query = query.filter(
                Offer.end_date < now
            )

        if featured is not None:
            query = query.filter(Offer.is_featured == featured)

        if category_id:
            query = query.join(Offer.categories).filter(Category.id == category_id)

        # Order and paginate
        query = query.order_by(Offer.is_featured.desc(), Offer.end_date.desc())
        paginated_offers = query.paginate(page=page, per_page=page_size, error_out=False)

        # Serialize results with PageSerializer
        data = PageSerializer(
            pagination_obj=paginated_offers,
            resource_name="offers",
            summary_func=lambda offer: offer.get_summary(include_product=True)
            # summary_func=lambda offer: offer.for_products
        ).get_data()

        return success_response("Offers retrieved successfully", data=data)

    except Exception as e:
        traceback.print_exc()
        current_app.logger.error(f"Error listing offers: {str(e)}")
        return error_response("Failed to retrieve offers", 500)

@offer_bp.route('/offers/<string:slug>', methods=['GET'])
@limiter.exempt
def get_offer_by_slug(slug):
    """
    Get offer details by slug
    ---
    tags:
      - Offers
    parameters:
      - in: path
        name: slug
        required: true
        schema:
          type: string
    responses:
      200:
        description: Offer details
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/OfferResponse'
      404:
        description: Offer not found
    """
    try:
        offer = Offer.query.filter_by(slug=slug).first_or_404()
        return success_response("Offer retrieved successfully", data=offer.get_summary())
        # return success_response("Offer retrieved successfully", data=serialize_offer(offer))
    except Exception as e:
      traceback.print_exc()
      current_app.logger.error(f"Error fetching offer {slug}: {str(e)}")
      return error_response("Failed to retrieve offer", 500)

@offer_bp.route('/offers/<string:slug>/products', methods=['GET'])
@limiter.exempt
def get_offer_products(slug):
    """
    Get paginated products for a specific offer
    ---
    tags:
      - Offers
    parameters:
      - in: path
        name: slug
        required: true
        schema:
          type: string
      - in: query
        name: page
        schema:
          type: integer
          default: 1
      - in: query
        name: page_size
        schema:
          type: integer
          default: 20
    responses:
      200:
        description: Paginated list of products
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/PaginatedProductResponse'
    """
    try:
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 20, type=int)

        offer = Offer.query.filter_by(slug=slug).first_or_404()
        products_query = Product.query.join(Product.offers).filter(Offer.id == offer.id)
        
        paginated_products = products_query.paginate(page=page, per_page=page_size, error_out=False)

        data = PageSerializer(
            pagination_obj=paginated_products,
            resource_name="products",
            summary_func=lambda product: product.get_summary()
        ).get_data()

        return success_response("Products retrieved successfully", data=data)
    
    except Exception as e:
        current_app.logger.error(f"Error fetching products for offer {slug}: {str(e)}")
        return error_response("Failed to retrieve products", 500)
      
      
@offer_bp.route('/offers/<int:offer_id>', methods=['GET'])
@limiter.exempt
def get_offer(offer_id):
    """
    Get offer details
    ---
    tags:
      - Offers
    parameters:
      - in: path
        name: offer_id
        required: true
        schema:
          type: integer
    responses:
      200:
        description: Offer details
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/OfferResponse'
      404:
        description: Offer not found
    """
    try:
        offer = Offer.query.get_or_404(offer_id)
        return success_response("Offer retrieved successfully", data=serialize_offer(offer))
    except Exception as e:
        current_app.logger.error(f"Error fetching offer {offer_id}: {str(e)}")
        return error_response("Failed to retrieve offer", 500)

# @offer_bp.route('/offers', methods=['POST'])
# # @jwt_required()
# def create_offer():
#     """
#     Create a new offer
#     ---
#     tags:
#       - Offers
#     security:
#       - JWT: []
#     requestBody:
#       required: true
#       content:
#         application/json:
#           schema:
#             $ref: '#/components/schemas/OfferCreate'
#     responses:
#       201:
#         description: Offer created successfully
#         content:
#           application/json:
#             schema:
#               $ref: '#/components/schemas/OfferResponse'
#       400:
#         description: Validation error
#       401:
#         description: Unauthorized
#     """
#     try:
#         print(request.files)
        
#         # if request.is_json:
#         #   data = request.get_json()
#         # else:
#         #   data = request.form.to_dict()
#         # print('data->', data)
#         # # Validate with JSON Schema
#         # is_valid, error = validate_offer_create(data)
#         # if not is_valid:
#         #     return error_response(f"Validation error: {error}", 400)
        
#         # 
#         if request.is_json:
#             data = request.get_json()
#         else:
#             data = request.form.to_dict()
#             # Handle array fields from form data
#             for key in request.form:
#                 if key.endswith('[]'):
#                     array_key = key[:-2]
#                     data[array_key] = request.form.getlist(key)
        
#         # Convert string values to appropriate types
#         if 'product_ids' in data and isinstance(data['product_ids'], list):
#             data['product_ids'] = [int(id) for id in data['product_ids']]
            
#         if 'category_ids' in data and isinstance(data['category_ids'], list):
#             data['category_ids'] = [int(id) for id in data['category_ids']]
            
#         if 'discount_value' in data:
#             data['discount_value'] = float(data['discount_value'])
            
#         if 'is_featured' in data:
#             data['is_featured'] = data['is_featured'].lower() == 'true'

#         print('data->', data)
        
#         # Validate with JSON Schema
#         is_valid, error = validate_offer_create(data)
#         if not is_valid:
#             return error_response(f"Validation error: {error}", 400)
          
#         # Check product exists
#         product = Product.query.get(data['product_id'])
#         if not product:
#             return error_response("Product not found", 404)
            
#         # Create offer
#         offer = Offer(
#             name=data['name'],
#             discount_type=data['discount']['type'],
#             discount_value=data['discount']['value'],
#             # product_id=data['product_ids'],
#             is_active=data.get('is_active', True),
#             is_featured=data.get('is_featured', False),
#             promo_code=data.get('promo_code'),
#             description=data.get('description'),
#             start_date=parse_datetime(data.get('start_date')) or datetime.now(),
#             end_date=parse_datetime(data.get('end_date')) or datetime.now() + timedelta(days=7),
#             banner_image=data.get('banner_image'),
#             background_gradient=data.get('background_gradient'),
#             text_color=data.get('text_color', '#ffffff')
#         )
        
#         # Handle categories
#         if 'category_ids' in data:
#             categories = Category.query.filter(Category.id.in_(data['category_ids'])).all()
#             offer.categories = categories
            
#         if 'product_ids' in data:
#             products = Product.query.filter(Product.id.in_(data['product_ids'])).all()
#             offer.products = products
            
#         db.session.add(offer)
#         db.session.commit()
        
#         return success_response("Offer created successfully", data=serialize_offer(offer), status_code=201)
        
#     except Exception as e:
#         traceback.print_exc()
#         db.session.rollback()
#         current_app.logger.error(f"Error creating offer: {str(e)}")
#         return error_response("Failed to create offer", 500)

# 
@offer_bp.route('/offers0', methods=['POST'])
@jwt_required()
def create_offer0():
    """
    Create a new offer
    ---
    tags:
      - Offers
    security:
      - JWT: []
    requestBody:
      required: true
      content:
        multipart/form-data:
          schema:
            type: object
            properties:
              name:
                type: string
              description:
                type: string
              discount_type:
                type: string
                enum: [percentage, fixed_amount, buy_x_get_y]
              discount_value:
                type: number
              product_ids[]:
                type: array
                items:
                  type: integer
              category_ids[]:
                type: array
                items:
                  type: integer
              is_featured:
                type: boolean
              promo_code:
                type: string
              start_date:
                type: string
                format: date-time
              end_date:
                type: string
                format: date-time
              banner_image:
                type: string
              background_gradient:
                type: string
              text_color:
                type: string
    responses:
      201:
        description: Offer created successfully
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/OfferResponse'
      400:
        description: Validation error
      401:
        description: Unauthorized
      500:
        description: Internal server error
    """
    try:
        # Handle both JSON and form-data
        print(request.form)
        if request.is_json:
            data = request.get_json()
        else:
            data = request.form.to_dict()
            # Process array fields from form-data
            for key in request.form:
                if key.endswith('[]'):
                    array_key = key[:-2]
                    data[array_key] = request.form.getlist(key)
        print('offer-data->', data)
        # Type conversion and validation
        try:
            if 'product_ids' in data:
                data['product_ids'] = [int(id) for id in data['product_ids']] if isinstance(data['product_ids'], list) else [int(data['product_ids'])]
            
            if 'category_ids' in data:
                data['category_ids'] = [int(id) for id in data['category_ids']] if isinstance(data['category_ids'], list) else [int(data['category_ids'])]
            
            data['discount_value'] = float(data['discount_value'])
            data['is_featured'] = str(data.get('is_featured', 'false')).lower() == 'true'
            
            # Parse dates with timezone awareness
            tz = timezone.utc
            data['start_date'] = parse_datetime(data.get('start_date')) or datetime.now(tz)
            data['end_date'] = parse_datetime(data.get('end_date')) or (datetime.now(tz) + timedelta(days=7))
            
            # 
            # Convert dates to strings if they're datetime objects
            if 'start_date' in data and isinstance(data['start_date'], datetime):
                data['start_date'] = data['start_date'].isoformat()
            if 'end_date' in data and isinstance(data['end_date'], datetime):
                data['end_date'] = data['end_date'].isoformat()
            
        except (ValueError, TypeError) as e:
            return error_response(f"Invalid data format: {str(e)}", 400)

        # Schema validation
        is_valid, error = validate_offer_create(data)
        if not is_valid:
            return error_response(f"Validation error: {error}", 400)
        
        # Verify referenced products and categories exist
        missing_products = []
        if 'product_ids' in data:
            existing_products = Product.query.filter(Product.id.in_(data['product_ids'])).all()
            missing_products = set(data['product_ids']) - {p.id for p in existing_products}
            if missing_products:
                return error_response(f"Products not found: {missing_products}", 404)
        
        missing_categories = []
        if 'category_ids' in data:
            existing_categories = Category.query.filter(Category.id.in_(data['category_ids'])).all()
            missing_categories = set(data['category_ids']) - {c.id for c in existing_categories}
            if missing_categories:
                return error_response(f"Categories not found: {missing_categories}", 404)

        print('offer-data->', data)
        
        # Before creating the offer, add this check:
        promo_code = data.get('promo_code', '').strip()
        if promo_code:
            # Check if promo code already exists
            existing = Offer.query.filter_by(promo_code=promo_code).first()
            if existing:
                return error_response('Promo code already exists', 400)
        elif promo_code == '':
            # Set to None if empty string
            promo_code = None

        # Create offer
        offer = Offer(
            name=data['name'],
            description=data.get('description', ''),
            discount_type=data['discount_type'],
            discount_value=data['discount_value'],
            is_featured=data['is_featured'],
            promo_code=data.get('promo_code'),
            start_date=data['start_date'],
            end_date=data['end_date'],
            banner_image=data.get('banner_image'),
            background_gradient=data.get('background_gradient'),
            text_color=data.get('text_color', '#ffffff')
        )

        # Set relationships
        if 'product_ids' in data:
            offer.products = existing_products
        if 'category_ids' in data:
            offer.categories = existing_categories

        db.session.add(offer)
        db.session.commit()

        data = offer.get_summary()
        
        # return success_response(
        #     "Offer created successfully",
        #     data=serialize_offer(offer),
        #     status_code=201
        # )
        # 
        # Serialize results with PageSerializer
        # data = PageSerializer(
        #     pagination_obj=paginated_offers,
        #     resource_name="offers",
        #     summary_func=lambda offer: offer.get_summary(include_product=True)
        #     # summary_func=lambda offer: offer.for_products
        # ).get_data()

        return success_response("Offers retrieved successfully", data=data)
      
    except IntegrityError as e:
        db.session.rollback()  # Rollback the session
        return error_response('Duplicate promo code. Please use a unique promo code.', 400)
              
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error creating offer: {str(e)}\n{traceback.format_exc()}")
        return error_response("Internal server error", 500)
      
@offer_bp.route('/offers1', methods=['POST'])
@jwt_required()
@limiter.exempt
def create_offer1():
    """
    Create a new offer with media uploads
    ---
    tags:
      - Offers
    security:
      - JWT: []
    consumes:
      - multipart/form-data
    parameters:
      - in: formData
        name: media_files[]
        type: array
        items:
          type: file
        description: Multiple media files for the offer
      - in: formData
        name: banner_image
        type: file
        description: The offer banner image
      - in: formData
        name: name
        type: string
        required: true
      - in: formData
        name: description
        type: string
      - in: formData
        name: discount_type
        type: string
        enum: [percentage, fixed_amount, buy_x_get_y]
        required: true
      - in: formData
        name: discount_value
        type: number
        required: true
      - in: formData
        name: product_ids[]
        type: array
        items:
          type: integer
      - in: formData
        name: category_ids[]
        type: array
        items:
          type: integer
      - in: formData
        name: is_featured
        type: boolean
      - in: formData
        name: promo_code
        type: string
      - in: formData
        name: start_date
        type: string
        format: date-time
      - in: formData
        name: end_date
        type: string
        format: date-time
      - in: formData
        name: background_gradient
        type: string
      - in: formData
        name: text_color
        type: string
    responses:
      201:
        description: Offer created successfully
      400:
        description: Validation error
      401:
        description: Unauthorized
      500:
        description: Internal server error
    """
    try:
        # Initialize data dictionary from form data
        data = request.form.to_dict()
        
        # Process array fields from form data
        for key in request.form:
            if key.endswith('[]'):
                array_key = key[:-2]
                data[array_key] = request.form.getlist(key)
        
        # Handle file uploads
        media_files = request.files.getlist('media_files[]')
        banner_image = request.files.get('banner_image')
        
        # Configure upload settings
        upload_folder = os.path.join(current_app.root_path, current_app.config['UPLOAD_FOLDER'])
        os.makedirs(upload_folder, exist_ok=True)
        
        # Process banner image if provided
        if banner_image and banner_image.filename:
            if not allowed_file(banner_image.filename):
                return error_response("Invalid banner image file type", 400)
            
            banner_filename = secure_filename(f"banner_{uuid.uuid4().hex}_{banner_image.filename}")
            banner_path = os.path.join(upload_folder, banner_filename)
            banner_image.save(banner_path)
            data['banner_image'] = os.path.join('uploads', banner_filename)
        
        # Process media files
        uploaded_media = []
        for media_file in media_files:
            if media_file and media_file.filename:
                if not allowed_file(media_file.filename):
                    continue  # Skip invalid files or return error
                
                media_filename = secure_filename(f"media_{uuid.uuid4().hex}_{media_file.filename}")
                media_path = os.path.join(upload_folder, media_filename)
                media_file.save(media_path)
                uploaded_media.append({
                    'file_path': os.path.join('uploads', media_filename),
                    'file_name': media_filename,
                    'original_name': media_file.filename,
                    'file_size': os.path.getsize(media_path)
                })
        
        # Type conversion and validation
        try:
            if 'product_ids' in data:
                data['product_ids'] = [int(id) for id in data['product_ids']] if isinstance(data['product_ids'], list) else [int(data['product_ids'])]
            
            if 'category_ids' in data:
                data['category_ids'] = [int(id) for id in data['category_ids']] if isinstance(data['category_ids'], list) else [int(data['category_ids'])]
            
            data['discount_value'] = float(data['discount_value'])
            data['is_featured'] = data.get('is_featured', 'false').lower() == 'true'
            
            # Parse dates
            tz = timezone.utc
            data['start_date'] = parse_datetime(data.get('start_date')) or datetime.now(tz)
            data['end_date'] = parse_datetime(data.get('end_date')) or (datetime.now(tz) + timedelta(days=7))
            
            # Convert dates to strings if they're datetime objects
            if isinstance(data['start_date'], datetime):
                data['start_date'] = data['start_date'].isoformat()
            if isinstance(data['end_date'], datetime):
                data['end_date'] = data['end_date'].isoformat()
            
        except (ValueError, TypeError) as e:
            return error_response(f"Invalid data format: {str(e)}", 400)

        # Schema validation
        is_valid, error = validate_offer_create(data)
        if not is_valid:
            return error_response(f"Validation error: {error}", 400)
        
        # Verify referenced products and categories exist
        missing_products = []
        if 'product_ids' in data:
            existing_products = Product.query.filter(Product.id.in_(data['product_ids'])).all()
            missing_products = set(data['product_ids']) - {p.id for p in existing_products}
            if missing_products:
                return error_response(f"Products not found: {missing_products}", 404)
        
        missing_categories = []
        if 'category_ids' in data:
            existing_categories = Category.query.filter(Category.id.in_(data['category_ids'])).all()
            missing_categories = set(data['category_ids']) - {c.id for c in existing_categories}
            if missing_categories:
                return error_response(f"Categories not found: {missing_categories}", 404)

        # Check for duplicate promo code
        promo_code = data.get('promo_code', '').strip()
        if promo_code:
            existing = Offer.query.filter_by(promo_code=promo_code).first()
            if existing:
                return error_response('Promo code already exists', 400)
        elif promo_code == '':
            promo_code = None

        # Create offer
        offer = Offer(
            name=data['name'],
            description=data.get('description', ''),
            discount_type=data['discount_type'],
            discount_value=data['discount_value'],
            is_featured=data['is_featured'],
            promo_code=promo_code,
            start_date=data['start_date'],
            end_date=data['end_date'],
            banner_image=data.get('banner_image'),
            background_gradient=data.get('background_gradient'),
            text_color=data.get('text_color', '#ffffff')
        )

        # Set relationships
        if 'product_ids' in data:
            offer.products = existing_products
        if 'category_ids' in data:
            offer.categories = existing_categories

        db.session.add(offer)
        
        # Save media files after offer is created
        for idx, media in enumerate(uploaded_media):
            media_item = OfferImage(
                file_path=media['file_path'],
                file_name=media['file_name'],
                original_name=media['original_name'],
                file_size=media['file_size'],
                is_cover=(idx == 0),  # First image as cover
                offer_id=offer.id
            )
            db.session.add(media_item)
        
        db.session.commit()

        return success_response(
            "Offer created successfully with media",
            data=offer.get_summary(include_media=True),
            status_code=201
        )
      
    except IntegrityError as e:
        db.session.rollback()
        return error_response('Database error: ' + str(e), 400)
              
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error creating offer: {str(e)}\n{traceback.format_exc()}")
        return error_response("Internal server error", 500)
         
 
from flask import request, current_app
from flask_jwt_extended import jwt_required
from web.apis.utils.serializers import error_response, success_response
from web.extensions import db
from web.apis import api_bp as offer_bp
from web.apis.models.offers import Offer
from web.apis.models.products import Product
from web.apis.models.categories import Category
from sqlalchemy.exc import IntegrityError
from pathlib import Path
from werkzeug.utils import secure_filename
import traceback
import uuid
import os
import hashlib
import cv2
import numpy as np
from datetime import datetime, timezone, timedelta

# def parse_datetime(date_str):
#     """Parse datetime string in ISO format"""
#     if not date_str:
#         return None
#     try:
#         return datetime.fromisoformat(date_str.replace('Z', '+00:00'))
#     except (ValueError, TypeError):
#         return None

# def allowed_file(filename):
#     """Check if file extension is allowed"""
#     ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp', 'mp4', 'mov', 'avi', 'webm'}
#     return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# def uploader(file, upload_subdir=None):
#     """
#     Secure file upload handler with proper URL generation
#     Returns: (url, error) tuple
#     """
#     try:
#         # Validate input
#         if not file or not file.filename:
#             return None, "No file selected"

#         # Get configuration
#         media_root = Path(current_app.root_path) / current_app.config['MEDIA_LOCATION'].strip('/')
#         host_url = request.host_url.rstrip('/')
        
#         # Create upload directory structure
#         upload_rel_path = Path('products') if not upload_subdir else Path(upload_subdir)
#         upload_full_path = media_root / upload_rel_path
#         upload_full_path.mkdir(parents=True, exist_ok=True)

#         # Generate secure filename
#         orig_filename = secure_filename(file.filename)
#         name, ext = os.path.splitext(orig_filename)
#         file_hash = hashlib.md5(file.read()).hexdigest()
#         file.seek(0)  # Reset file pointer

#         # Create unique filename
#         unique_name = f"{name[:50]}_{file_hash[:8]}{ext.lower()}"
#         save_path = upload_full_path / unique_name

#         # Check for existing file
#         if save_path.exists():
#             return f"{host_url}/{current_app.config['MEDIA_LOCATION']}/{upload_rel_path}/{unique_name}", None

#         # Process and save file
#         if ext.lower() in ['.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp']:
#             img = cv2.imdecode(np.frombuffer(file.read(), np.uint8), -1)
#             if img is None:
#                 raise ValueError("Invalid image file")
#             cv2.imwrite(str(save_path), cv2.resize(img, (200, 300)))
#         else:  # Handle videos and other files
#             file.save(str(save_path))

#         # Generate clean URL
#         url_path = f"/{current_app.config['MEDIA_LOCATION']}/{upload_rel_path}/{unique_name}".replace('//', '/')
#         return f"{host_url}{url_path}", None

#     except Exception as e:
#         current_app.logger.error(f"Upload error: {str(e)}")
#         return None, f"File upload failed: {str(e)}"

def validate_offer_create(data):
    """Validate offer data"""
    # Basic validation logic, can be expanded
    if not data.get('name'):
        return False, "Offer name is required"
    if not data.get('discount_type') or data['discount_type'] not in ['percentage', 'fixed_amount', 'buy_x_get_y']:
        return False, "Valid discount type is required"
    if not data.get('discount_value'):
        return False, "Discount value is required"
    
    return True, None

@offer_bp.route('/offers', methods=['POST'])
@jwt_required()
@limiter.exempt
def create_offer():
    """
    Create a new offer with media uploads
    """
    try:
        # Initialize data dictionary from form data
        data = request.form.to_dict()
        print(data)
        # Process array fields from form data
        for key in request.form:
            if key.endswith('[]'):
                array_key = key[:-2]
                data[array_key] = request.form.getlist(key)
        
        # Handle file uploads
        media_files = request.files.getlist('media_files[]')
        banner_image = request.files.get('banner_image')
        print(media_files, banner_image)
        
        # Process banner image if provided
        # banner_url = None
        # if banner_image and banner_image.filename:
        #     # Use the uploader function for banner image
        #     banner_url, error = uploader(banner_image, upload_subdir='offers/banners')
        #     # banner_url, error = uploader(banner_image, upload_subdir='offers/banners', dimensions=(840, 504))
        #     if error:
        #         return error_response(f"Banner image upload failed: {error}", 400)
        #     data['banner_image'] = banner_url
        
        # Process banner image if provided
        banner_url = None
        if banner_image and banner_image.filename:
            # Use the uploader function for banner image with specific dimensions
            banner_url, error = uploader(banner_image, upload_subdir='offers/banners', dimensions=(840, 504))
            if error:
                return error_response(f"Banner image upload failed: {error}", 400)
            data['banner_image'] = banner_url
    
        # Type conversion and validation
        try:
            if 'product_ids' in data:
                data['product_ids'] = [int(id) for id in data['product_ids']] if isinstance(data['product_ids'], list) else [int(data['product_ids'])]
            
            if 'category_ids' in data:
                data['category_ids'] = [int(id) for id in data['category_ids']] if isinstance(data['category_ids'], list) else [int(data['category_ids'])]
            
            data['discount_value'] = float(data['discount_value'])
            data['is_featured'] = data.get('is_featured', 'false').lower() == 'true'
            
            # Parse dates
            tz = timezone.utc
            data['start_date'] = parse_datetime(data.get('start_date')) or datetime.now(tz)
            data['end_date'] = parse_datetime(data.get('end_date')) or (datetime.now(tz) + timedelta(days=7))
            
        except (ValueError, TypeError) as e:
            return error_response(f"Invalid data format: {str(e)}", 400)

        # Schema validation
        is_valid, error = validate_offer_create(data)
        if not is_valid:
            return error_response(f"Validation error: {error}", 400)
        
        # Verify referenced products and categories exist
        missing_products = []
        if 'product_ids' in data:
            existing_products = Product.query.filter(Product.id.in_(data['product_ids'])).all()
            missing_products = set(data['product_ids']) - {p.id for p in existing_products}
            if missing_products:
                return error_response(f"Products not found: {missing_products}", 404)
        
        missing_categories = []
        if 'category_ids' in data:
            existing_categories = Category.query.filter(Category.id.in_(data['category_ids'])).all()
            missing_categories = set(data['category_ids']) - {c.id for c in existing_categories}
            if missing_categories:
                return error_response(f"Categories not found: {missing_categories}", 404)

        # Check for duplicate promo code
        promo_code = data.get('promo_code', '').strip()
        if promo_code:
            existing = Offer.query.filter_by(promo_code=promo_code).first()
            if existing:
                return error_response('Promo code already exists', 400)
        elif promo_code == '':
            promo_code = None

        # Create offer
        offer = Offer(
            name=data['name'],
            description=data.get('description', ''),
            discount_type=data['discount_type'],
            discount_value=data['discount_value'],
            is_featured=data['is_featured'],
            promo_code=promo_code,
            start_date=data['start_date'],
            end_date=data['end_date'],
            banner_image=data.get('banner_image'),
            background_gradient=data.get('background_gradient'),
            text_color=data.get('text_color', '#ffffff')
        )

        # Generate slug
        offer.generate_slug()

        # Set relationships
        if 'product_ids' in data:
            offer.products = existing_products
        if 'category_ids' in data:
            offer.categories = existing_categories

        db.session.add(offer)
        db.session.flush()  # Get the offer ID without committing
        
        # Process media files using the uploader function
        for idx, media_file in enumerate(media_files):
            if media_file and media_file.filename:
                # Use the uploader function for each media file
                file_url, error = uploader(media_file, upload_subdir='offers/banners', dimensions=(840, 504))  #// NOT RESIZED
                # file_url, error = uploader(banner_image, upload_subdir='offers/banners'.replace('\\', '/'), dimensions=(840, 504)) # RESIZED
                if error:
                    current_app.logger.warning(f"Media file upload failed: {error}")
                    continue
                
                # Get file size from the saved file
                file_path = Path(current_app.root_path) / file_url.replace(request.host_url.rstrip('/'), '').lstrip('/')
                file_size = os.path.getsize(file_path) if file_path.exists() else 0
                
                # Create OfferImage record
                media_item = OfferImage(
                    file_path=file_url,
                    file_name=os.path.basename(file_url),
                    original_name=media_file.filename,
                    file_size=file_size,
                    # is_cover=(idx == 0),  # First image as cover
                    offer_id=offer.id
                )
                db.session.add(media_item)
        
        db.session.commit()

        return success_response(
            "Offer created successfully with media",
            data=offer.get_summary(include_product=True),
            status_code=201
        )
      
    except IntegrityError as e:
        db.session.rollback()
        return error_response('Database error: ' + str(e), 400)
              
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error creating offer: {str(e)}\n{traceback.format_exc()}")
        return error_response("Internal server error", 500)
      
           
@offer_bp.route('/offers/<int:offer_id>', methods=['PUT'])
@jwt_required()
def update_offer(offer_id):
    """
    Update an existing offer
    ---
    tags:
      - Offers
    security:
      - JWT: []
    parameters:
      - in: path
        name: offer_id
        required: true
        schema:
          type: integer
    requestBody:
      required: true
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/OfferUpdate'
    responses:
      200:
        description: Offer updated successfully
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/OfferDetail'
      400:
        description: Validation error
      401:
        description: Unauthorized
      404:
        description: Offer not found
    """
    try:
        offer = Offer.query.get_or_404(offer_id)
        data = request.get_json()

        # Validate request data
        errors = validate(data, OFFER_UPDATE_SCHEMA)
        if errors:
            return error_response("Validation errors", 400, errors=errors)

        # Update fields
        if 'title' in data:
            offer.name = data['title']
        if 'discount_type' in data:
            offer.discount_type = data['discount_type']
        if 'discount_value' in data:
            offer.discount_value = data['discount_value']
        if 'product_id' in data:
            offer.product_id = data['product_id']
        if 'promo_code' in data:
            offer.promo_code = data['promo_code']
        if 'start_date' in data:
            offer.start_date = parse_datetime(data['start_date'])
        if 'end_date' in data:
            offer.end_date = parse_datetime(data['end_date'])
        if 'banner_image' in data:
            offer.banner_image = data['banner_image']
        if 'background_gradient' in data:
            offer.background_gradient = data['background_gradient']
        if 'text_color' in data:
            offer.text_color = data['text_color']
        if 'is_featured' in data:
            offer.is_featured = data['is_featured']

        # Update categories if specified
        if 'category_ids' in data:
            categories = Category.query.filter(Category.id.in_(data['category_ids'])).all()
            offer.categories = categories

        db.session.commit()

        return success_response(
            "Offer updated successfully",
            data=offer.get_summary(include_product=True)
        )

    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error updating offer {offer_id}: {str(e)}")
        return error_response("Failed to update offer", 500)

@offer_bp.route('/offers/<int:offer_id>', methods=['DELETE'])
@jwt_required()
def delete_offer(offer_id):
    """
    Delete an offer
    ---
    tags:
      - Offers
    security:
      - JWT: []
    parameters:
      - in: path
        name: offer_id
        required: true
        schema:
          type: integer
    responses:
      204:
        description: Offer deleted successfully
      401:
        description: Unauthorized
      404:
        description: Offer not found
    """
    try:
        offer = Offer.query.get_or_404(offer_id)
        db.session.delete(offer)
        db.session.commit()
        return success_response("Offer deleted successfully", status_code=204)
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error deleting offer {offer_id}: {str(e)}")
        return error_response("Failed to delete offer", 500)
