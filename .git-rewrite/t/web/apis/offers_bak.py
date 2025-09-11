# web/apis/routes/offers.py
from datetime import datetime, timedelta
from flask import Blueprint, request, current_app
from flask_jwt_extended import jwt_required, current_user
from web.extensions import db
from web.apis.models import Offer, Product, Category
from web.apis.schemas.offer import offer_schema, offer_list_schema, serialize_offer, validate_offer_create
from web.apis.utils.serializers import error_response, success_response, PageSerializer
from web.apis.utils.helpers import parse_datetime

offer_bp = Blueprint('offers', __name__, url_prefix='/api/offers')

@offer_bp.route('', methods=['GET'])
def get_offers():
    """
    Get active offers with filtering and pagination
    ---
    tags:
      - Offers
    parameters:
      - in: query
        name: status
        schema:
          type: string
          enum: [active, scheduled, expired, draft]
        description: Filter by offer status
      - in: query
        name: featured
        schema:
          type: boolean
        description: Filter featured offers
      - in: query
        name: category
        schema:
          type: integer
        description: Filter by category ID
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
    responses:
      200:
        description: List of offers
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/OfferListResponse'
    """
    try:
        # Pagination parameters
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 10, type=int)
        
        # Filter parameters
        status = request.args.get('status')
        featured = request.args.get('featured', type=lambda v: v.lower() == 'true')
        category_id = request.args.get('category', type=int)
        
        # Base query
        query = Offer.query
        
        # Apply filters
        if status:
            query = query.filter(Offer.status == status)
        if featured is not None:
            query = query.filter(Offer.is_featured == featured)
        if category_id:
            query = query.join(Offer.categories).filter(Category.id == category_id)
            
        # Only show active offers to non-authenticated users
        if not current_user:
            query = query.filter(Offer.is_active == True, Offer.status == 'active')
        
        # Order by featured and end date
        query = query.order_by(Offer.is_featured.desc(), Offer.end_date.asc())
        
        # Paginate results
        paginated_offers = query.paginate(page=page, per_page=page_size, error_out=False)
        
        # Serialize results
        data = PageSerializer(
            pagination_obj=paginated_offers,
            resource_name="offers",
            schema=offer_list_schema
        ).get_data()
        
        return success_response("Offers retrieved successfully", data=data)
    
    except Exception as e:
        current_app.logger.error(f"Error fetching offers: {str(e)}")
        return error_response("Failed to retrieve offers", 500)

@offer_bp.route('/featured', methods=['GET'])
def get_featured_offers():
    """
    Get featured offers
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
        offers = Offer.get_featured_offers(limit=limit)
        return success_response(
            "Featured offers retrieved successfully",
            data=offer_list_schema.dump(offers)
        )
    except Exception as e:
        current_app.logger.error(f"Error fetching featured offers: {str(e)}")
        return error_response("Failed to retrieve featured offers", 500)

@offer_bp.route('/<int:offer_id>', methods=['GET'])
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
        
        # Hide inactive offers from non-authenticated users
        if not current_user and (not offer.is_active or offer.status != 'active'):
            return error_response("Offer not found", 404)
            
        return success_response(
            "Offer retrieved successfully",
            data=offer_schema.dump(offer)
        )
    except Exception as e:
        current_app.logger.error(f"Error fetching offer {offer_id}: {str(e)}")
        return error_response("Failed to retrieve offer", 500)

@offer_bp.route('', methods=['POST'])
@jwt_required()
def create_offer():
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
        application/json:
          schema:
            $ref: '#/components/schemas/OfferCreate'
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
    """
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['title', 'discount_type', 'discount_value', 'product_id']
        missing_fields = [field for field in required_fields if field not in data]
        if missing_fields:
            return error_response(f"Missing required fields: {', '.join(missing_fields)}", 400)
        
        # Check product exists
        product = Product.query.get(data['product_id'])
        if not product:
            return error_response("Product not found", 404)
            
        # Create offer
        offer = Offer(
            title=data['title'],
            discount_type=data['discount_type'],
            discount_value=data['discount_value'],
            product_id=data['product_id'],
            is_active=data.get('is_active', True),
            is_featured=data.get('is_featured', False),
            promo_code=data.get('promo_code'),
            description=data.get('description'),
            start_date=parse_datetime(data.get('start_date')) or datetime.now(),
            end_date=parse_datetime(data.get('end_date')) or datetime.now() + timedelta(days=7),
            banner_image=data.get('banner_image'),
            background_gradient=data.get('background_gradient'),
            text_color=data.get('text_color', '#ffffff')
        )
        
        # Handle categories
        if 'category_ids' in data:
            categories = Category.query.filter(Category.id.in_(data['category_ids'])).all()
            offer.categories = categories
            
        db.session.add(offer)
        db.session.commit()
        
        return success_response(
            "Offer created successfully",
            data=offer_schema.dump(offer),
            status_code=201
        )
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error creating offer: {str(e)}")
        return error_response("Failed to create offer", 500)

@offer_bp.route('', methods=['POST'])
@jwt_required()
def create_offer():
    try:
        data = request.get_json()
        
        # Validate with JSON Schema
        is_valid, error = validate_offer_create(data)
        if not is_valid:
            return error_response(f"Validation error: {error}", 400)
        
        # Check product exists
        product = Product.query.get(data['product_id'])
        if not product:
            return error_response("Product not found", 404)
            
        # Create offer
        offer = Offer(
            title=data['title'],
            discount_type=data['discount_type'],
            discount_value=data['discount_value'],
            product_id=data['product_id'],
            is_active=data.get('is_active', True),
            is_featured=data.get('is_featured', False),
            promo_code=data.get('promo_code'),
            description=data.get('description'),
            start_date=parse_datetime(data.get('start_date')) or datetime.now(),
            end_date=parse_datetime(data.get('end_date')) or datetime.now() + timedelta(days=7),
            banner_image=data.get('banner_image'),
            background_gradient=data.get('background_gradient'),
            text_color=data.get('text_color', '#ffffff')
        )
        
        # Handle categories
        if 'category_ids' in data:
            categories = Category.query.filter(Category.id.in_(data['category_ids'])).all()
            offer.categories = categories
            
        db.session.add(offer)
        db.session.commit()
        
        return success_response(
            "Offer created successfully",
            data=serialize_offer(offer),
            status_code=201
        )
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error creating offer: {str(e)}")
        return error_response("Failed to create offer", 500)
    
@offer_bp.route('/<int:offer_id>', methods=['PUT'])
@jwt_required()
def update_offer(offer_id):
    """
    Update an offer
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
              $ref: '#/components/schemas/OfferResponse'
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
        
        # Update fields
        if 'title' in data:
            offer.title = data['title']
        if 'description' in data:
            offer.description = data['description']
        if 'discount_type' in data:
            offer.discount_type = data['discount_type']
        if 'discount_value' in data:
            offer.discount_value = data['discount_value']
        if 'is_active' in data:
            offer.is_active = data['is_active']
        if 'is_featured' in data:
            offer.is_featured = data['is_featured']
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
            
        # Update categories if provided
        if 'category_ids' in data:
            categories = Category.query.filter(Category.id.in_(data['category_ids'])).all()
            offer.categories = categories
            
        db.session.commit()
        
        return success_response(
            "Offer updated successfully",
            data=offer_schema.dump(offer)
            
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error updating offer {offer_id}: {str(e)}")
        return error_response("Failed to update offer", 500)

@offer_bp.route('/<int:offer_id>', methods=['DELETE'])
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

@offer_bp.route('/<int:offer_id>/activate', methods=['POST'])
@jwt_required()
def activate_offer(offer_id):
    """
    Activate an offer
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
      200:
        description: Offer activated successfully
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/OfferResponse'
      401:
        description: Unauthorized
      404:
        description: Offer not found
    """
    try:
        offer = Offer.query.get_or_404(offer_id)
        offer.is_active = True
        offer.status = 'active' if offer.start_date <= datetime.now() else 'scheduled'
        db.session.commit()
        return success_response(
            "Offer activated successfully",
            data=offer_schema.dump(offer))
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error activating offer {offer_id}: {str(e)}")
        return error_response("Failed to activate offer", 500)

@offer_bp.route('/<int:offer_id>/deactivate', methods=['POST'])
@jwt_required()
def deactivate_offer(offer_id):
    """
    Deactivate an offer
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
      200:
        description: Offer deactivated successfully
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/OfferResponse'
      401:
        description: Unauthorized
      404:
        description: Offer not found
    """
    try:
        offer = Offer.query.get_or_404(offer_id)
        offer.is_active = False
        offer.status = 'draft'
        db.session.commit()
        return success_response(
            "Offer deactivated successfully",
            data=offer_schema.dump(offer))
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error deactivating offer {offer_id}: {str(e)}")
        return error_response("Failed to deactivate offer", 500)

@offer_bp.route('/<int:offer_id>/feature', methods=['POST'])
@jwt_required()
def feature_offer(offer_id):
    """
    Feature an offer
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
      200:
        description: Offer featured successfully
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/OfferResponse'
      401:
        description: Unauthorized
      404:
        description: Offer not found
    """
    try:
        offer = Offer.query.get_or_404(offer_id)
        offer.is_featured = True
        db.session.commit()
        return success_response(
            "Offer featured successfully",
            data=offer_schema.dump(offer))
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error featuring offer {offer_id}: {str(e)}")
        return error_response("Failed to feature offer", 500)

@offer_bp.route('/<int:offer_id>/unfeature', methods=['POST'])
@jwt_required()
def unfeature_offer(offer_id):
    """
    Unfeature an offer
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
      200:
        description: Offer unfeatured successfully
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/OfferResponse'
      401:
        description: Unauthorized
      404:
        description: Offer not found
    """
    try:
        offer = Offer.query.get_or_404(offer_id)
        offer.is_featured = False
        db.session.commit()
        return success_response(
            "Offer unfeatured successfully",
            data=offer_schema.dump(offer))
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error unfeaturing offer {offer_id}: {str(e)}")
        return error_response("Failed to unfeature offer", 500)

@offer_bp.route('/<int:offer_id>/banner', methods=['POST'])
@jwt_required()
def upload_banner(offer_id):
    """
    Upload offer banner image
    ---
    tags:
      - Offers
    security:
      - JWT: []
    consumes:
      - multipart/form-data
    parameters:
      - in: path
        name: offer_id
        required: true
        schema:
          type: integer
      - in: formData
        name: banner
        required: true
        type: file
        description: The banner image to upload
    responses:
      200:
        description: Banner uploaded successfully
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/OfferResponse'
      400:
        description: Invalid file
      401:
        description: Unauthorized
      404:
        description: Offer not found
    """
    try:
        offer = Offer.query.get_or_404(offer_id)
        
        if 'banner' not in request.files:
            return error_response("No file uploaded", 400)
            
        file = request.files['banner']
        if not file or file.filename == '':
            return error_response("No selected file", 400)
            
        if not validate_file_upload(file.filename):
            return error_response("Invalid file type", 400)
            
        # Create upload directory if not exists
        upload_dir = os.path.join(current_app.config['MEDIA_LOCATION'], 'offers')
        os.makedirs(upload_dir, exist_ok=True)
        
        # Save file
        filename = secure_filename(file.filename)
        file_path = os.path.join(upload_dir, filename)
        file.save(file_path)
        
        # Update offer with relative path
        offer.banner_image = os.path.join('offers', filename)
        db.session.commit()
        
        return success_response(
            "Banner uploaded successfully",
            data=offer_schema.dump(offer))
            
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error uploading banner for offer {offer_id}: {str(e)}")
        return error_response("Failed to upload banner", 500)