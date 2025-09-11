import traceback
from flask import request
from flask_jwt_extended import jwt_required, get_jwt, current_user
from jsonschema import ValidationError, validate
from sqlalchemy import desc
from sqlalchemy.exc import SQLAlchemyError
from web.apis.models.file_uploads import FileUpload, ProductImage
from web.apis.models.orders import Order, OrderItem
from web.apis.utils.decorators import access_required
from web.apis.utils.serializers import PageSerializer, error_response, success_response
from web.apis.models.products import Product
from web.apis.models.reviews import Review
from web.apis.schemas.reviews import reviews_schema
from web.extensions import db, limiter
from web.apis import api_bp as reviews_bp

# List reviews for a specific product or all products
@reviews_bp.route('/reviews/products/<product_slug>', methods=['GET'])
@reviews_bp.route('/reviews/products', methods=['GET'])
@limiter.exempt
def list_reviews(product_slug=None):
    try:
        # If product_slug is provided, fetch its reviews
        page_size = request.args.get('page_size', 5, type=int)
        page = request.args.get('page', 1, type=int)
            
        if product_slug:
            product = Product.query.filter_by(slug=product_slug).first()
            if not product:
                return error_response("Product not found.", status_code=404)
            
            product_id = product.id

            reviews = Review.query.filter_by(product_id=product_id).order_by(
                desc(Review.created_at) ).paginate(page=page, per_page=page_size)

            data = PageSerializer(pagination_obj=reviews, resource_name="reviews", include_user=True).get_data()
            return success_response("Review. fetched successfully.", data=data)
        
        # fetch - return all reviews if slug is not provided
        reviews = Review.query.order_by(desc(Review.created_at) ).paginate(page=page, per_page=page_size)
        data = PageSerializer(pagination_obj=reviews, resource_name="reviews", include_user=True).get_data()
        return success_response("Review. fetched successfully.", data=data)
    
    except SQLAlchemyError as e:
        db.session.rollback()
        traceback.print_exc()
        return error_response(f"Database error: {str(e)}", status_code=500)
    except Exception as e:
        traceback.print_exc()
        return error_response(f"Unexpected error: {str(e)}", status_code=500)

# @reviews_bp.route('/reviews/users-0', methods=['GET'])
# @reviews_bp.route('/reviews/users-0/<int:user_id>', methods=['GET'])
# @jwt_required()
# @limiter.exempt
# def get_user_reviews_0(user_id=None):
    # try:
        
    #     if not user_id:
    #         user_id = current_user.id
    
    #     page_size = request.args.get('page_size', 5, type=int)
    #     page = request.args.get('page', 1, type=int)
        
    #     reviews = Review.query.filter_by(user_id=user_id).order_by(
    #         desc(Review.created_at)).paginate(page=page, per_page=page_size)
        
    #     data = PageSerializer(pagination_obj=reviews, resource_name="reviews").get_data()
    #     return success_response("User reviews fetched successfully.", data=data)
    
    # except SQLAlchemyError as e:
    #     db.session.rollback()
    #     return error_response(f"Database error: {str(e)}", status_code=500)
    # except Exception as e:
    #     return error_response(f"Unexpected error: {str(e)}", status_code=500)

# 
# @reviews_bp.route('/reviews/users', methods=['GET'])
# @reviews_bp.route('/reviews/users/<int:user_id>', methods=['GET'])
# @jwt_required()
# @limiter.exempt
# def get_user_reviews(user_id=None):
#     try:
#         if not user_id:
#             user_id = current_user.id
    
#         page_size = request.args.get('page_size', 5, type=int)
#         page = request.args.get('page', 1, type=int)
        
#         # Get products the user has purchased but hasn't reviewed
#         if request.args.get('filter') == 'products':
#             # This query would need to join with orders table
#             products = Product.query.join(OrderItem).join(Order).filter(
#                 Order.user_id == user_id,
#                 ~db.exists().where(Review.product_id == Product.id)
#             ).paginate(page=page, per_page=page_size)
            
#             data = PageSerializer(pagination_obj=products, resource_name="products").get_data()
#             return success_response("Products awaiting review fetched successfully.", data=data)
        
#         # Get user's existing reviews
#         reviews = Review.query.filter_by(user_id=user_id).order_by(
#             desc(Review.created_at)).paginate(page=page, per_page=page_size)
        
#         # Include product information in the response
#         serialized_reviews = []
#         for review in reviews.items:
#             print(review.products.images)
#             review_data = review.get_summary(include_user=True)
#             if review.products:
#                 # review_data['products'] = review.products.get_summary()
#                 review_data['products'] = {
#                     'id': review.products.id,
#                     'name': review.products.name,
#                     'slug': review.products.slug,
#                     'price': str(review.products.price),
#                     # 'image_urls': review.products.images.image_urls or [],
#                     'image_urls': [ image.file_path.replace('\\', '/') for image in review.products.images ] if review.products.images else None,
#                 }
#             serialized_reviews.append(review_data)
        
#         data = {
#             'reviews': serialized_reviews,
#             'pagination': {
#                 'current_page': reviews.page,
#                 'total_pages': reviews.pages,
#                 'per_page': reviews.per_page,
#                 'total_items': reviews.total,
#                 'has_next': reviews.has_next,
#                 'has_prev': reviews.has_prev
#             }
#         }
        
#         return success_response("User reviews fetched successfully.", data=data)
#     except SQLAlchemyError as e:
#         db.session.rollback()
#         traceback.print_exception(e)
#         return error_response(f"Database error: {str(e)}", status_code=500)
#     except Exception as e:
#         traceback.print_exception(e)
#         return error_response(f"Unexpected error: {str(e)}", status_code=500)

# v3
from sqlalchemy.orm import joinedload
from sqlalchemy import exists, desc
from sqlalchemy.exc import SQLAlchemyError

# @reviews_bp.route('/reviews/users', methods=['GET'])
# @reviews_bp.route('/reviews/users/<int:user_id>', methods=['GET'])
# @jwt_required()
# @limiter.exempt
# def get_user_reviews(user_id=None):
#     try:
#         if not user_id:
#             user_id = current_user.id
    
#         page_size = request.args.get('page_size', 5, type=int)
#         page = request.args.get('page', 1, type=int)
#         filter_type = request.args.get('filter', 'reviews')
        
#         # Get products the user has purchased but hasn't reviewed
#         if filter_type == 'products':
#             products = Product.query.join(OrderItem).join(Order).filter(
#                 Order.user_id == user_id,
#                 ~exists().where(Review.product_id == Product.id)
#             ).paginate(page=page, per_page=page_size)
            
#             # Minimal product data
#             serialized_products = []
#             for product in products.items:
#                 serialized_products.append({
#                     'id': product.id,
#                     'name': product.name,
#                     'slug': product.slug,
#                     'price': str(product.price),
#                     'image_url': product.images[0].file_path.replace('\\', '/') if product.images else None
#                 })
            
#             return success_response("Products awaiting review", data={
#                 'products': serialized_products,
#                 'pagination': {
#                     'current_page': products.page,
#                     'total_pages': products.pages,
#                     'per_page': products.per_page,
#                     'total_items': products.total,
#                     'has_next': products.has_next,
#                     'has_prev': products.has_prev
#                 }
#             })
        
#         # Get user's existing reviews with minimal data
#         # reviews = Review.query.options(
#         #     joinedload(Review.products).joinedload(Product.images)
#         #     .filter_by(user_id=user_id)
#         #     .order_by(desc(Review.created_at))
#         #     .paginate(page=page, per_page=page_size)
        
#         reviews = Review.query.options(
#             joinedload(Review.products).joinedload(Product.images)
#         ).filter_by(user_id=user_id).order_by(desc(Review.created_at)).paginate(page=page, per_page=page_size)

#         serialized_reviews = []
#         for review in reviews.items:
#             review_data = {
#                 'id': review.id,
#                 'comment': review.comment,
#                 'rating': review.rating,
#                 'recommend': review.recommend,
#                 'created_at': review.created_at.isoformat(),
#                 'user': {
#                     'id': review.user_id,
#                     'name': review.users.name,
#                     'avatar': review.users.avatar
#                 }
#             }
            
#             if review.products:
#                 review_data['product'] = {
#                     'id': review.products.id,
#                     'name': review.products.name,
#                     'slug': review.products.slug,
#                     'price': str(review.products.price),
#                     'image_url': review.products.images[0].file_path.replace('\\', '/') if review.products.images else None
#                 }
            
#             serialized_reviews.append(review_data)
        
#         return success_response("User reviews fetched", data={
#             'reviews': serialized_reviews,
#             'pagination': {
#                 'current_page': reviews.page,
#                 'total_pages': reviews.pages,
#                 'per_page': reviews.per_page,
#                 'total_items': reviews.total,
#                 'has_next': reviews.has_next,
#                 'has_prev': reviews.has_prev
#             }
#         })
        
#     except SQLAlchemyError as e:
#         db.session.rollback()
#         return error_response(f"Database error: {str(e)}", status_code=500)
#     except Exception as e:
#         return error_response(f"Unexpected error: {str(e)}", status_code=500)

# v2
# @reviews_bp.route('/reviews/users', methods=['GET'])
# @reviews_bp.route('/reviews/users/<int:user_id>', methods=['GET'])
# @jwt_required()
# @limiter.exempt
# def get_user_reviews(user_id=None):
#     try:
#         if not user_id:
#             user_id = current_user.id
    
#         page_size = request.args.get('page_size', 5, type=int)
#         page = request.args.get('page', 1, type=int)
#         filter_type = request.args.get('filter', 'reviews')
        
#         # Get products the user has purchased but hasn't reviewed
#         if filter_type == 'products':
#             products = Product.query.join(OrderItem).join(Order).filter(
#                 Order.user_id == user_id,
#                 ~exists().where(Review.product_id == Product.id)
#             ).options(
#                 joinedload(Product.images)
#             ).paginate(page=page, per_page=page_size)
            
#             # Minimal product data
#             serialized_products = []
#             for product in products.items:
#                 serialized_products.append({
#                     'id': product.id,
#                     'name': product.name,
#                     'slug': product.slug,
#                     'price': str(product.price),
#                     'image_url': product.images[0].file_path.replace('\\', '/') if product.images else None
#                 })
            
#             return success_response("Products awaiting review", data={
#                 'products': serialized_products,
#                 'pagination': {
#                     'current_page': products.page,
#                     'total_pages': products.pages,
#                     'per_page': products.per_page,
#                     'total_items': products.total,
#                     'has_next': products.has_next,
#                     'has_prev': products.has_prev
#                 }
#             })
        
#         # # Get user's existing reviews with minimal data
#         # reviews = Review.query.options(
#         #     joinedload(Review.products).joinedload(Product.images)
#         # ).filter_by(user_id=user_id).order_by(desc(Review.created_at)).paginate(page=page, per_page=page_size)
        
#         reviews = Review.query.options(
#                 joinedload(Review.products)  # Only load valid relationship
#             ).filter_by(user_id=user_id).order_by(desc(Review.created_at)).paginate(page=page, per_page=page_size)

#         serialized_reviews = []
#         for review in reviews.items:
#             review_data = {
#                 'id': review.id,
#                 'comment': review.comment,
#                 'rating': review.rating,
#                 'recommend': review.recommend,
#                 'created_at': review.created_at.isoformat(),
#                 'user': {
#                     'id': review.user_id,
#                     'name': review.users.name,
#                     'avatar': review.users.avatar
#                 }
#             }
            
#             if review.products:
#                 review_data['product'] = {
#                     'id': review.products.id,
#                     'name': review.products.name,
#                     'slug': review.products.slug,
#                     'price': str(review.products.price),
#                     'image_url': review.products.images[0].file_path.replace('\\', '/') if review.products.images else None
#                 }
            
#             serialized_reviews.append(review_data)
        
#         return success_response("User reviews fetched", data={
#             'reviews': serialized_reviews,
#             'pagination': {
#                 'current_page': reviews.page,
#                 'total_pages': reviews.pages,
#                 'per_page': reviews.per_page,
#                 'total_items': reviews.total,
#                 'has_next': reviews.has_next,
#                 'has_prev': reviews.has_prev
#             }
#         })
        
#     except SQLAlchemyError as e:
#         db.session.rollback()
#         traceback.print_exc()
#         return error_response(f"Database error: {str(e)}", status_code=500)
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f"Unexpected error: {str(e)}", status_code=500)
        

# # v3
# @reviews_bp.route('/reviews/users', methods=['GET'])
# @reviews_bp.route('/reviews/users/<int:user_id>', methods=['GET'])
# @jwt_required()
# @limiter.exempt
# def get_user_reviews(user_id=None):
#     try:
#         if not user_id:
#             user_id = current_user.id
    
#         page_size = request.args.get('page_size', 5, type=int)
#         page = request.args.get('page', 1, type=int)
#         filter_type = request.args.get('filter', 'reviews')
        
#         # Get products the user has purchased but hasn't reviewed
#         if filter_type == 'products':
#             products = Product.query.join(OrderItem).join(Order).filter(
#                 Order.user_id == user_id,
#                 ~exists().where(Review.product_id == Product.id)
#             ).paginate(page=page, per_page=page_size)
            
#             # Minimal product data
#             serialized_products = []
#             for product in products.items:
#                 # Get first image if exists
#                 # image = FileUpload.query.filter_by(
#                 #     product_id=product.id,
#                 #     type='product'
#                 # ).order_by(FileUpload.created_at).first()
#                 # Get image URL following seed_orders pattern
#                 summary = product.get_summary()
#                 image_url = summary['image_urls'][0] if summary.get('image_urls') else None
                
#                 # serialized_products.append(summary)
                
#                 serialized_products.append({
#                     'id': product.id,
#                     'name': product.name,
#                     'slug': product.slug,
#                     'price': str(product.price),
#                     # 'image_url': image.file_path.replace('\\', '/') if image else None,
#                     # 'image_url': review.products.images[0].file_path.replace('\\', '/') if review.products.images else None
#                     # 'image_url': product.images[0].file_path.replace('\\', '/') if product.images else None,
#                     'image_url': image_url,
#                     # 'image_url': review.products.images[0].file_path.replace('\\', '/') if review.products.images else None
#                     #  'image_urls': [ image.file_path.replace('\\', '/') for image in product.images ] if product.images else None,
#                 })
            
#             return success_response("Products awaiting review", data={
#                 'products': serialized_products,
#                 'pagination': {
#                     'current_page': products.page,
#                     'total_pages': products.pages,
#                     'per_page': products.per_page,
#                     'total_items': products.total,
#                     'has_next': products.has_next,
#                     'has_prev': products.has_prev
#                 }
#             })
        
#         # Get user's existing reviews
#         reviews = Review.query.filter_by(user_id=user_id)\
#             .order_by(desc(Review.created_at))\
#             .paginate(page=page, per_page=page_size)

#         serialized_reviews = []
#         for review in reviews.items:
#             review_data = {
#                 'id': review.id,
#                 'comment': review.comment,
#                 'rating': review.rating,
#                 'recommend': review.recommend,
#                 'created_at': review.created_at.isoformat(),
#                 'user': {
#                     'id': review.user_id,
#                     'name': review.users.name,
#                     'avatar': review.users.avatar
#                 }
#             }
            
#             if review.products:

#                 review_data['product'] = {
#                     'id': review.products.id,
#                     'name': review.products.name,
#                     'slug': review.products.slug,
#                     'price': str(review.products.price),
#                     'image_url': review.products.images[0].file_path.replace('\\', '/') if review.products.images else None
#                 }

#             serialized_reviews.append(review_data)

#         return success_response("User reviews fetched", data={
#             'reviews': serialized_reviews,
#             'pagination': {
#                 'current_page': reviews.page,
#                 'total_pages': reviews.pages,
#                 'per_page': reviews.per_page,
#                 'total_items': reviews.total,
#                 'has_next': reviews.has_next,
#                 'has_prev': reviews.has_prev
#             }
#         })
        
#     except SQLAlchemyError as e:
#         db.session.rollback()
#         traceback.print_exc()
#         return error_response(f"Database error: {str(e)}", status_code=500)
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f"Unexpected error: {str(e)}", status_code=500)


# v4
# Fixed Backend Code
@reviews_bp.route('/reviews/users', methods=['GET'])
@reviews_bp.route('/reviews/users/<int:user_id>', methods=['GET'])
@jwt_required()
@limiter.exempt
def get_user_reviews(user_id=None):
    try:
        if not user_id:
            user_id = current_user.id
    
        page_size = request.args.get('page_size', 5, type=int)
        page = request.args.get('page', 1, type=int)
        filter_type = request.args.get('filter', 'reviews')
        
        # Get products the user has purchased but hasn't reviewed
        if filter_type == 'products':
            products = Product.query.join(OrderItem).join(Order).filter(
                Order.user_id == user_id,
                ~exists().where(Review.product_id == Product.id)
            ).paginate(page=page, per_page=page_size, error_out=False)
            
            # Minimal product data
            serialized_products = []
            for product in products.items:
                summary = product.get_summary()
                image_url = summary['image_urls'][0] if summary.get('image_urls') else None
                
                serialized_products.append({
                    'id': product.id,
                    'name': product.name,
                    'slug': product.slug,
                    'price': str(product.price),
                    'image_url': image_url,
                })
            
            return success_response("Products awaiting review", data={
                'products': serialized_products,
                'pagination': {
                    'current_page': products.page,
                    'total_pages': products.pages,
                    'per_page': products.per_page,
                    'total_items': products.total,
                    'has_next': products.has_next,
                    'has_prev': products.has_prev
                }
            })
        
        # Get user's existing reviews
        reviews = Review.query.filter_by(user_id=user_id)\
            .order_by(desc(Review.created_at))\
            .paginate(page=page, per_page=page_size, error_out=False)

        serialized_reviews = []
        for review in reviews.items:
            review_data = {
                'id': review.id,
                'comment': review.comment,
                'rating': review.rating,
                'recommend': review.recommend,
                'created_at': review.created_at.isoformat(),
                'user': {
                    'id': review.user_id,
                    'name': review.users.name,
                    'avatar': review.users.avatar
                }
            }
            
            if review.products:
                
                summary = review.products.get_summary()
                image_url = summary['image_urls'][0] if summary.get('image_urls') else None
                
                review_data['product'] = {
                    'id': review.products.id,
                    'name': review.products.name,
                    'slug': review.products.slug,
                    'price': str(review.products.price),
                    # 'image_url': review.products.images[0].file_path.replace('\\', '/') if review.products.images else None,
                    'image_url': image_url
                }

            serialized_reviews.append(review_data)

        return success_response("User reviews fetched", data={
            'reviews': serialized_reviews,
            'pagination': {
                'current_page': reviews.page,
                'total_pages': reviews.pages,
                'per_page': reviews.per_page,
                'total_items': reviews.total,
                'has_next': reviews.has_next,
                'has_prev': reviews.has_prev
            }
        })
        
    except SQLAlchemyError as e:
        db.session.rollback()
        traceback.print_exc()
        return error_response(f"Database error: {str(e)}", status_code=500)
    except Exception as e:
        traceback.print_exc()
        return error_response(f"Unexpected error: {str(e)}", status_code=500)



        
# Get details of a specific review by id
@reviews_bp.route('/reviews/<int:review_id>', methods=['GET'])
def show_review(review_id):
    try:
        review = Review.query.get_or_404(review_id)
        # data = PageSerializer(items=[review], resource_name="review").get_data()
        data = review.get_summary(include_user=True)
        return success_response("Review fetched successfully.", data=data)
    except Exception as e:
        return error_response(f"Unexpected error: {str(e)}", status_code=500)

# 
# Add error handling for recommendation field
@reviews_bp.route('/reviews/<product_slug>/products', methods=['POST'])
@jwt_required()
@limiter.exempt
def create_review(product_slug):
    try:
        data = request.json
        
        # print(data)
        data['recommend'] = data.get('recommend', None)  # Handle optional field
        
        # Validate incoming data
        try:
            validate(instance=data, schema=reviews_schema)
        except ValidationError as e:
            return error_response(f"Validation error: {e.message}", status_code=400)

        product = Product.query.filter_by(slug=product_slug).first()
        if not product:
            return error_response("Product not found.", status_code=404)

        review = Review(
            comment=data['comment'],
            user_id=current_user.id,
            rating=data['rating'],
            recommend=data.get('recommend'),
            product_id=product.id
        )

        db.session.add(review)
        db.session.commit()

        # Update product rating
        product.update_average_rating()
        
        return success_response("Review submitted successfully!", data=review.get_summary())

    except SQLAlchemyError as e:
        db.session.rollback()
        return error_response(f"Database error: {str(e)}", status_code=500)
    except Exception as e:
        traceback.print_exc()
        return error_response(f"Unexpected error: {str(e)}", status_code=500)
    
# Update an existing review
@reviews_bp.route('/reviews/<int:review_id>', methods=['PUT'])
@jwt_required()
@limiter.exempt
def update_review(review_id):
    try:
        
        review = Review.query.get_or_404(review_id)

        # Check permissions - only the review owner or an admin can update
        if not current_user.is_admin() and review.user_id != current_user.id:
            return error_response("Permission denied.", status_code=403)

        # Validate incoming data
        data = request.json
        
        try:
            validate(instance=data, schema=reviews_schema)
        except ValidationError as e:
            return error_response(f"Validation error: {e.message}", status_code=400)

        comment = data.get('comment')
        rating = data.get('rating')
        recommend = data.get('recommend', None)  # Handle optional field

        # Update the review comment or rating if provided
        if comment:
            review.comment = comment
        if rating is not None:  # Ensure rating is updated even if it's 0
            review.rating = rating
            
        if recommend is not None:  # Handle optional field
            review.recommend = recommend

        db.session.commit()
        # data = PageSerializer(items=[review], resource_name="review").get_data()
        data = review.get_summary()
        return success_response("Review updated successfully.", data=data)

    except SQLAlchemyError as e:
        db.session.rollback()
        return error_response(f"Database error: {str(e)}", status_code=500)
    except Exception as e:
        return error_response(f"Unexpected error: {str(e)}", status_code=500)


# Delete an existing review
# from werkzeug.exceptions import HTTPException
# @reviews_bp.route('/reviews/<int:review_id>', methods=['DELETE'])
# @jwt_required()
# @access_required('admin')
# @limiter.exempt
# def destroy_review(review_id):
#     try:
#         review = Review.query.get_or_404(review_id)

#         # if not review:
#         #     return error_response("Review.not found.", status_code=404)
        
#         # Check permissions
#         if not current_user.is_admin() and review.user_id != current_user.id:
#             return error_response("Permission denied.", status_code=403)

#         db.session.delete(review)
#         db.session.commit()
#         return success_response("Review deleted successfully.")

#     except SQLAlchemyError as e:
#         db.session.rollback()
#         return error_response(f"Database error: {str(e)}", status_code=500)
    
#     except HTTPException as http_err:
#         # Let Flask's error handler catch this by re-raising it
#         raise http_err
    
#     except Exception as e:
#         print(traceback.format_exc())
#         return error_response(f"Unexpected error: {str(e)}", status_code=500)

# 
@reviews_bp.route('/reviews/<int:review_id>', methods=['DELETE'])
@jwt_required()
@access_required('admin')
@limiter.exempt
def destroy_review(review_id):
    review = Review.query.get_or_404(review_id)  # This will raise 404 and be handled globally

    if not current_user.is_admin() and review.user_id != current_user.id:
        return error_response("Permission denied.", status_code=403)

    try:
        db.session.delete(review)
        db.session.commit()
        return success_response("Review deleted successfully.")
    except SQLAlchemyError as e:
        db.session.rollback()
        return error_response(f"Database error: {str(e)}", status_code=500)