from collections import defaultdict
import os
import traceback
from flask_jwt_extended import jwt_required
from flask import current_app, jsonify, request
from jsonschema import ValidationError, validate
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from werkzeug.utils import secure_filename
from web.apis.models.products import Product
from web.apis.utils.decorators import access_required
from web.apis.utils.serializers import PageSerializer, error_response, success_response
from web.extensions import db, limiter, cache
from web.apis.models.categories import Category
from web.apis.models.file_uploads import CategoryImage
from web.apis.utils.helpers import validate_file_upload
from web.apis import api_bp as categories_bp
from web.apis.utils.uploader import uploader
from web.apis.schemas.categories import category_schema

@categories_bp.route('/categories', methods=['POST'])
@jwt_required()
@access_required('admin', 'dev')
@limiter.exempt
def create_category():
    try:
        if request.content_type == 'application/json':
            data = request.get_json()
        elif 'multipart/form-data' in request.content_type:
            data = request.form.to_dict()
        else:
            return error_response("Content-Type must be application/json or multipart/form-data")

        try:
            validate(instance=data, schema=category_schema)
        except ValidationError as e:
            return error_response(f"Validation error: {e.message}")

        # Create the category
        category = Category(
            name=data.get('name'),
            description=data.get('description', ''),
            parent_id=data.get('parent_id')  # Set parent_id for nested categories
        )

        # Handle images
        if 'images[]' in request.files:
            dir_path = os.getenv('IMAGES_LOCATION')
            dir_path = os.path.join(dir_path, 'categories')

            for image in request.files.getlist('images[]'):
                if image and validate_file_upload(image.filename):
                    file_name = secure_filename(image.filename)
                    file_path = uploader(image, upload_dir=dir_path)
                    file_size = image.content_length or os.stat(file_path).st_size

                    ci = CategoryImage(
                        file_path=file_path,
                        file_name=file_name,
                        original_name=image.filename,
                        file_size=file_size
                    )
                    category.images.append(ci)

        db.session.add(category)
        db.session.commit()
        return success_response("Category created successfully.", data=category.get_summary())

    except IntegrityError:
        db.session.rollback()
        return error_response(f"Integrity error. <{data.get('name')}> already exists.")

    except SQLAlchemyError as e:
        db.session.rollback()
        return error_response(f"Database error: {str(e)}")

    except Exception as e:
        return error_response(f"Unexpected error: {str(e)}")

@categories_bp.route('/categories-former', methods=['GET'])
@categories_bp.route('/categories-former/<int:category_id>', methods=['GET'])
@limiter.exempt
def get_categories_former(category_id=None):
    try:
        if category_id:
            category = Category.query.get(category_id)
            if not category:
                return error_response("Category not found.")
            return success_response("Category fetched successfully.", data=category.get_summary(include_products=True))

        # Pagination
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('page_size', 10, type=int)

        categories = Category.query.order_by(Category.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        # Modify your query to use joinedload for relationships
        # from sqlalchemy.orm import joinedload

        # categories = Category.query.options(
        #     # joinedload(Category.children),
        #     joinedload(Category.parent),
        #     joinedload(Category.products)
        # ).order_by(Category.created_at.desc()).paginate(
        #     page=page, per_page=per_page, error_out=False
        # )
        
        #
        # page = request.args.get('page', 1, type=int)  # Ensure 'page' is an integer
        # page_size = request.args.get('page_size', 5, type=int)  # Ensure 'page_size' is an integer

        # # Fetch products with pagination
        # products = Product.query.order_by(desc(Product.created_at)).paginate(page=page, per_page=page_size)

        # # Serialize the paginated result using PageSerializer
        # data = PageSerializer(pagination_obj=products, resource_name="products").get_data()
        
        # return success_response("Products fetched successfully.", data=data) 
        # 
        
        data = PageSerializer(pagination_obj=categories, resource_name='categories').get_data()
        return success_response("Categories fetched successfully.", data=data)

    except Exception as e:
        return error_response(f"Error fetching categories: {str(e)}")

# 
# from sqlalchemy.orm import joinedload
# from sqlalchemy.orm import joinedload, selectinload

# @categories_bp.route('/categories', methods=['GET'])
# @categories_bp.route('/categories/<int:category_id>', methods=['GET'])
# @limiter.exempt
# def get_categories(category_id=None):
#     try:
#         if category_id:
#             # For single category, use selectinload for children and parent
#             category = Category.query.options(
#                 selectinload(Category.images),
#                 selectinload(Category.products),  # Only if needed
#                 selectinload(Category.parent)
#             ).get(category_id)
             
#             if not category:
#                 return error_response("Category not found.")
            
#             return success_response(
#                 "Category fetched successfully.",
#                 data=category.get_summary(include_products=True)
#             )

#         # For paginated list, keep it simple with just joinedload for images
#         page = request.args.get('page', 1, type=int)
#         per_page = request.args.get('page_size', 100, type=int)

#         categories = Category.query.options(
#             joinedload(Category.images)
#             # Don't load relationships we won't use in the list view
#         ).order_by(Category.created_at.desc()).paginate(
#             page=page, per_page=per_page, error_out=False
#         )
        
#         # Use your existing PageSerializer
#         data = PageSerializer(
#             pagination_obj=categories,
#             resource_name='categories'
#         ).get_data()
        
#         return success_response("Categories fetched successfully.", data=data)

#     except Exception as e:
#         return error_response(f"Error fetching categories: {str(e)}")


# from sqlalchemy.orm import joinedload

# @categories_bp.route('/categories', methods=['GET'])
# @limiter.exempt
# def get_categories():
#     try:
#         # Pagination parameters
#         page = request.args.get('page', 1, type=int)
#         per_page = request.args.get('page_size', 10, type=int)

#         # Fetch categories with images, ordered by created_at
#         categories = Category.query.options(
#             joinedload(Category.images)
#         ).order_by(Category.created_at.desc()).paginate(
#             page=page, per_page=per_page, error_out=False
#         )
        
#         # Build a unique category tree from the paginated categories
#         category_tree = build_category_tree(categories.items)

#         # Prepare the response data
#         data = {
#             'page_meta': {
#                 'current_page_number': categories.page,
#                 'has_next_page': categories.has_next,
#                 'has_prev_page': categories.has_prev,
#                 'next_page_url': categories.next_num,
#                 'prev_page_url': categories.prev_num,
#                 'requested_page_size': per_page,
#                 'total_items_count': categories.total,
#                 'total_pages_count': categories.pages
#             },
#             'categories': category_tree  # Only include the tree here
#         }

#         return success_response("Categories fetched successfully.", data=data)

#     except Exception as e:
#         return error_response(f"Error fetching categories: {str(e)}")

# def build_category_tree(categories, parent_id=None):
#     """ This will format a multi-level query object into a list of nested dict """
#     nested_list = []
#     for cat in categories:
#         if cat.parent_id == parent_id:
#             nested_dict = {
#                 'id': cat.id,
#                 'name': cat.name,
#                 'slug': cat.slug,
#                 'children': build_category_tree(categories, cat.id)
#             }
#             nested_list.append(nested_dict)
#     return nested_list

# 
# from sqlalchemy.orm import joinedload
# @categories_bp.route('/categories', methods=['GET'])
# @limiter.exempt
# def get_categories():
#     try:
#         # Pagination parameters
#         page = request.args.get('page', 1, type=int)
#         per_page = request.args.get('page_size', 10, type=int)

#         # Fetch categories with images, ordered by created_at
#         categories_query = Category.query.options(
#             joinedload(Category.images)
#         ).order_by(Category.created_at.desc())

#         # Get the total count of categories for pagination
#         total_count = categories_query.count()

#         # Paginate the query
#         # categories = categories_query.offset((page - 1) * per_page).limit(per_page).all()
#         categories = categories_query.offset((page) * per_page).limit(per_page).all()
        
#         # Build a unique category tree from the paginated categories
#         category_tree = build_category_tree(categories)
#         print(categories)
#         # Prepare the response data
#         data = {
#             'categories': category_tree,
#             'page_meta': {
#                 'current_page_number': page,
#                 'has_next_page': (page * per_page < total_count),
#                 'has_prev_page': (page > 1),
#                 'next_page_url': f"/categories?page={page + 1}&page_size={per_page}" if (page * per_page < total_count) else None,
#                 'prev_page_url': f"/categories?page={page - 1}&page_size={per_page}" if (page > 1) else None,
#                 'requested_page_size': per_page,
#                 'total_items_count': total_count,
#                 'total_pages_count': (total_count // per_page) + (1 if total_count % per_page > 0 else 0)
#             },
#         }

#         return success_response("Categories fetched successfully.", data=data)

#     except Exception as e:
#         return error_response(f"Error fetching categories: {str(e)}")

# def build_category_tree(categories, parent_id=None):
#     """ This will format a multi-level query object into a list of nested dict """
#     nested_list = []
#     for category in categories:
#         if category.parent_id == parent_id:
#             nested_dict = {
#                 'id': category.id,
#                 'name': category.name,
#                 'slug': category.slug,
#                 'children': build_category_tree(categories, category.id)
#             }
#             nested_list.append(nested_dict)
#     return nested_list

# 

def build_category_tree(categories, parent_id=None):
    """ This will format a multi-level query object into a list of nested dict """
    nested_list = []
    for category in categories:
        if category.parent_id == parent_id:
            nested_dict = {
                'id': category.id,
                'name': category.name,
                'slug': category.slug,
                'children': build_category_tree(categories, category.id)
            }
            nested_list.append(nested_dict)
    return nested_list

# @categories_bp.route('/categories', methods=['GET'])
# @limiter.exempt
# def get_categories():
#     page = request.args.get('page', 1, type=int)  # Get page number from query params
#     per_page = request.args.get('page_size', 10, type=int)  # Get items per page

#     try:
#         # Fetch paginated categories
#         paginated_categories = Category.query.paginate(page=page, per_page=per_page, error_out=False)
#         category_tree = build_category_tree(paginated_categories.items)
#         total_count = paginated_categories.count()
#         # # Prepare response
#         # response = {
#         #     'categories': category_tree,
#         #     'pagination': {
#         #         'total': paginated_categories.total,
#         #         'page': paginated_categories.page,
#         #         'per_page': paginated_categories.per_page,
#         #         'pages': paginated_categories.pages,
#         #     }
#         # }

#         # return success_response(response), 200
#         data = {
#             'page_meta': {
#                 'current_page_number': page,
#                 'has_next_page': (page * per_page < total_count),
#                 'has_prev_page': (page > 1),
#                 'next_page_url': f"/categories?page={page + 1}&page_size={per_page}" if (page * per_page < total_count) else None,
#                 'prev_page_url': f"/categories?page={page - 1}&page_size={per_page}" if (page > 1) else None,
#                 'requested_page_size': per_page,
#                 'total_items_count': total_count,
#                 'total_pages_count': (total_count // per_page) + (1 if total_count % per_page > 0 else 0)
#             },
#             'categories':  category_tree
#         }

#         return success_response("Categories fetched successfully.", data=data)

#     except Exception as e:
#         return jsonify({"error": f"Error fetching categories: {str(e)}"}), 500

# 
@categories_bp.route('/categories', methods=['GET'])
@limiter.exempt
@cache.cached(timeout=300)  # Cache for 5 minutes
def get_categories():
    page = request.args.get('page', 1, type=int)  # Get page number from query params
    per_page = request.args.get('page_size', 100, type=int)  # Get items per page

    try:
        # Fetch paginated categories
        paginated_categories = Category.query.paginate(page=page, per_page=per_page, error_out=False)
        category_tree = build_category_tree(paginated_categories.items)
        total_count = paginated_categories.total  # Total number of categories

        # Prepare response data
        data = {
            'page_meta': {
                'current_page_number': page,
                'has_next_page': paginated_categories.has_next,
                'has_prev_page': paginated_categories.has_prev,
                'next_page_url': f"/categories?page={page + 1}&page_size={per_page}" if paginated_categories.has_next else None,
                'prev_page_url': f"/categories?page={page - 1}&page_size={per_page}" if paginated_categories.has_prev else None,
                 # Calculate offset
                'offset': (page - 1) * per_page,
                'requested_page_size': per_page,
                'total_items_count': total_count,
                'total_pages_count': paginated_categories.pages
            },
            'categories': category_tree
        }

        return success_response("Categories fetched successfully.", data=data)

    except Exception as e:
        return jsonify({"error": f"Error fetching categories: {str(e)}"}), 500


@categories_bp.route('/categories/<int:category_id>', methods=['PUT'])

@jwt_required()
@access_required('admin', 'dev')
@limiter.exempt
def update_category(category_id):
    try:
        category = Category.query.get(category_id)
        if not category:
            return error_response("Category not found.")

        data = request.json
        category.name = data.get('name', category.name)
        category.description = data.get('description', category.description)

        db.session.commit()
        return success_response("Category updated successfully.")

    except SQLAlchemyError as e:
        db.session.rollback()
        return error_response(f"Database error: {str(e)}")

    except Exception as e:
        return error_response(f"Unexpected error: {str(e)}")

@categories_bp.route('/categories/<int:category_id>', methods=['DELETE'])
@jwt_required()
@access_required('admin', 'dev')
def delete_category(category_id):
    try:
        category = Category.query.get(category_id)
        if not category:
            return error_response("Category not found.")

        db.session.delete(category)
        db.session.commit()
        return success_response("Category deleted successfully.")

    except SQLAlchemyError as e:
        db.session.rollback()
        return error_response(f"Database error: {str(e)}")

    except Exception as e:
        return error_response(f"Unexpected error: {str(e)}")
