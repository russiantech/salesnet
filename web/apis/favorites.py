# from flask import request
# from flask_jwt_extended import current_user, jwt_required
# from sqlalchemy import desc, asc, or_
# from web.apis.models.favorites import Favorite, FavoriteList
# from web.apis.models.products import  Product
# from web.apis.utils.serializers import (
#     PageSerializer,
#     error_response,
#     success_response,
#     FavoriteSerializer,
#     FavoriteListSerializer
# )
# from web.extensions import db, limiter
# from web.apis import api_bp as favorites_bp
# from datetime import datetime

# @favorites_bp.route('/favorites/lists', methods=['GET'])
# @jwt_required()
# @limiter.exempt
# def get_favorite_lists():
#     """Get all favorite lists for the current user."""
#     try:
#         page = request.args.get('page', 1, type=int)
#         page_size = request.args.get('page_size', 10, type=int)
#         sort_by = request.args.get('sort_by', 'updated')

#         query = FavoriteList.query.filter_by(user_id=current_user.id)

#         # Apply sorting
#         if sort_by == 'name':
#             query = query.order_by(asc(FavoriteList.name))
#         elif sort_by == 'date':
#             query = query.order_by(desc(FavoriteList.created_at))
#         else:  # Default sort by updated
#             query = query.order_by(desc(FavoriteList.updated_at))

#         lists = query.paginate(page=page, per_page=page_size, error_out=False)
        
#         serializer = PageSerializer(
#             pagination_obj=lists,
#             resource_name='favorite_lists',
#             # serializer=FavoriteListSerializer
#         )
#         return success_response(
#             "Favorite lists retrieved successfully.",
#             data=serializer.get_data()
#         )
#     except Exception as e:
#         return error_response(f"Error retrieving favorite lists: {str(e)}", status_code=500)

# @favorites_bp.route('/favorites/lists/default', methods=['GET'])
# @jwt_required()
# @limiter.exempt
# def get_default_favorite_list():
#     """Get or create the default favorite list for the user."""
#     try:
#         default_list = FavoriteList.ensure_default_list_exists(current_user.id)
#         return success_response(
#             "Default favorite list retrieved.",
#             data={'favorite_list': FavoriteListSerializer.serialize(default_list)}
#         )
#     except Exception as e:
#         return error_response(f"Error retrieving default list: {str(e)}", status_code=500)

# @favorites_bp.route('/favorites/lists', methods=['POST'])
# @jwt_required()
# @limiter.exempt
# def create_favorite_list():
#     """Create a new favorite list."""
#     try:
#         data = request.get_json()
#         name = data.get('name')
#         description = data.get('description', '')
#         privacy = data.get('privacy', 'private')

#         if not name:
#             return error_response("List name is required.", status_code=400)

#         # Check for existing list with same name
#         existing = FavoriteList.query.filter_by(
#             user_id=current_user.id,
#             name=name
#         ).first()
#         if existing:
#             return error_response("You already have a list with this name.", status_code=400)

#         new_list = FavoriteList(
#             user_id=current_user.id,
#             name=name,
#             description=description,
#             privacy=privacy
#         )
#         db.session.add(new_list)
#         db.session.commit()

#         return success_response(
#             "Favorite list created successfully.",
#             data={'favorite_list': FavoriteListSerializer.serialize(new_list)},
#             status_code=201
#         )
#     except Exception as e:
#         db.session.rollback()
#         return error_response(f"Error creating favorite list: {str(e)}", status_code=500)

# @favorites_bp.route('/favorites/lists/<string:list_id>', methods=['PATCH'])
# @jwt_required()
# @limiter.exempt
# def update_favorite_list(list_id):
#     """Update a favorite list."""
#     try:
#         data = request.get_json()
#         favorite_list = FavoriteList.query.filter_by(
#             id=list_id,
#             user_id=current_user.id
#         ).first()

#         if not favorite_list:
#             return error_response("Favorite list not found.", status_code=404)

#         if 'name' in data:
#             # Check for name conflict
#             existing = FavoriteList.query.filter(
#                 FavoriteList.user_id == current_user.id,
#                 FavoriteList.name == data['name'],
#                 FavoriteList.id != list_id
#             ).first()
#             if existing:
#                 return error_response("You already have a list with this name.", status_code=400)
#             favorite_list.name = data['name']

#         if 'description' in data:
#             favorite_list.description = data['description']

#         if 'privacy' in data and data['privacy'] in ['private', 'public', 'shared']:
#             favorite_list.privacy = data['privacy']

#         db.session.commit()

#         return success_response(
#             "Favorite list updated successfully.",
#             data={'favorite_list': FavoriteListSerializer.serialize(favorite_list)}
#         )
#     except Exception as e:
#         db.session.rollback()
#         return error_response(f"Error updating favorite list: {str(e)}", status_code=500)

# @favorites_bp.route('/favorites/lists/<string:list_id>', methods=['DELETE'])
# @jwt_required()
# @limiter.exempt
# def delete_favorite_list(list_id):
#     """Delete a favorite list."""
#     try:
#         favorite_list = FavoriteList.query.filter_by(
#             id=list_id,
#             user_id=current_user.id
#         ).first()

#         if not favorite_list:
#             return error_response("Favorite list not found.", status_code=404)

#         if favorite_list.is_default:
#             return error_response("Cannot delete the default favorite list.", status_code=400)

#         db.session.delete(favorite_list)
#         db.session.commit()

#         return success_response("Favorite list deleted successfully.")
#     except Exception as e:
#         db.session.rollback()
#         return error_response(f"Error deleting favorite list: {str(e)}", status_code=500)

# @favorites_bp.route('/favorites', methods=['GET'])
# @jwt_required()
# @limiter.exempt
# def get_favorites():
#     """Get favorite items for the current user."""
#     try:
#         list_id = request.args.get('list_id')
#         page = request.args.get('page', 1, type=int)
#         page_size = request.args.get('page_size', 12, type=int)
#         sort_by = request.args.get('sort_by', 'date')

#         query = Favorite.query.filter_by(
#             user_id=current_user.id,
#             is_deleted=False
#         )

#         if list_id:
#             query = query.filter_by(list_id=list_id)

#         # Apply sorting
#         if sort_by == 'price_asc':
#             query = query.join(Product).order_by(asc(Product.price))
#         elif sort_by == 'price_desc':
#             query = query.join(Product).order_by(desc(Product.price))
#         elif sort_by == 'rating':
#             query = query.join(Product).order_by(desc(Product.rating))
#         else:  # Default sort by date
#             query = query.order_by(desc(Favorite.created_at))

#         favorites = query.paginate(page=page, per_page=page_size, error_out=False)
        
#         serializer = PageSerializer(
#             pagination_obj=favorites,
#             resource_name='favorites',
#             # serializer=FavoriteSerializer
#         )
#         return success_response(
#             "Favorites retrieved successfully.",
#             data=serializer.get_data()
#         )
#     except Exception as e:
#         return error_response(f"Error retrieving favorites: {str(e)}", status_code=500)



# @favorites_bp.route('/favorites', methods=['POST'])
# @jwt_required()
# @limiter.exempt
# def add_favorite():
#     """Add a product to favorites."""
#     try:
#         data = request.get_json()
#         product_id = data.get('product_id')
#         list_id = data.get('list_id')

#         if not product_id:
#             return error_response("Product ID is required.", status_code=400)

#         # Get or create default list if none specified
#         if not list_id:
#             default_list = FavoriteList.ensure_default_list_exists(current_user.id)
#             list_id = default_list.id

#         # Check if product exists
#         product = Product.query.get(product_id)
#         if not product:
#             return error_response("Product not found.", status_code=404)

#         # Check if already favorited
#         existing = Favorite.query.filter_by(
#             user_id=current_user.id,
#             product_id=product_id,
#             list_id=list_id,
#             is_deleted=False
#         ).first()

#         if existing:
#             return success_response("Product already in favorites.", status_code=200)

#         new_favorite = Favorite(
#             user_id=current_user.id,
#             product_id=product_id,
#             list_id=list_id
#         )
#         db.session.add(new_favorite)
#         db.session.commit()

#         return success_response(
#             "Product added to favorites successfully.",
#             data={'favorite': FavoriteSerializer.serialize(new_favorite)},
#             status_code=201
#         )
#     except Exception as e:
#         db.session.rollback()
#         return error_response(f"Error adding to favorites: {str(e)}", status_code=500)

# @favorites_bp.route('/favorites/bulk', methods=['POST'])
# @jwt_required()
# @limiter.exempt
# def bulk_add_favorites():
#     """Add multiple products to favorites at once."""
#     try:
#         data = request.get_json()
#         product_ids = data.get('product_ids', [])
#         list_id = data.get('list_id')

#         if not isinstance(product_ids, list) or len(product_ids) == 0:
#             return error_response("Product IDs array is required.", status_code=400)

#         # Get or create default list if none specified
#         if not list_id:
#             default_list = FavoriteList.ensure_default_list_exists(current_user.id)
#             list_id = default_list.id

#         # Get existing favorites to avoid duplicates
#         existing = {
#             f.product_id for f in Favorite.query.filter(
#                 Favorite.user_id == current_user.id,
#                 Favorite.product_id.in_(product_ids),
#                 Favorite.list_id == list_id,
#                 Favorite.is_deleted == False
#             ).all()
#         }

#         added_count = 0
#         for product_id in product_ids:
#             if product_id not in existing:
#                 product = Product.query.get(product_id)
#                 if product:
#                     new_favorite = Favorite(
#                         user_id=current_user.id,
#                         product_id=product_id,
#                         list_id=list_id
#                     )
#                     db.session.add(new_favorite)
#                     added_count += 1

#         db.session.commit()

#         return success_response(
#             f"Added {added_count} products to favorites.",
#             data={'added_count': added_count}
#         )
#     except Exception as e:
#         db.session.rollback()
#         return error_response(f"Error adding products to favorites: {str(e)}", status_code=500)

# @favorites_bp.route('/favorites/<int:favorite_id>', methods=['DELETE'])
# @jwt_required()
# @limiter.exempt
# def remove_favorite(favorite_id):
#     """Remove a product from favorites."""
#     try:
#         favorite = Favorite.query.filter_by(
#             id=favorite_id,
#             user_id=current_user.id,
#             is_deleted=False
#         ).first()

#         if not favorite:
#             return error_response("Favorite item not found.", status_code=404)

#         favorite.is_deleted = True
#         db.session.commit()

#         return success_response("Product removed from favorites successfully.")
#     except Exception as e:
#         db.session.rollback()
#         return error_response(f"Error removing from favorites: {str(e)}", status_code=500)

# @favorites_bp.route('/favorites/move', methods=['POST'])
# @jwt_required()
# @limiter.exempt
# def move_favorites():
#     """Move favorites between lists."""
#     try:
#         data = request.get_json()
#         favorite_ids = data.get('favorite_ids', [])
#         target_list_id = data.get('target_list_id')

#         if not isinstance(favorite_ids, list) or len(favorite_ids) == 0:
#             return error_response("Favorite IDs array is required.", status_code=400)
#         if not target_list_id:
#             return error_response("Target list ID is required.", status_code=400)

#         # Verify target list exists and belongs to user
#         target_list = FavoriteList.query.filter_by(
#             id=target_list_id,
#             user_id=current_user.id
#         ).first()
#         if not target_list:
#             return error_response("Target list not found.", status_code=404)

#         # Get favorites to move
#         favorites = Favorite.query.filter(
#             Favorite.id.in_(favorite_ids),
#             Favorite.user_id == current_user.id,
#             Favorite.is_deleted == False
#         ).all()

#         if not favorites:
#             return error_response("No valid favorites found to move.", status_code=404)

#         moved_count = 0
#         for favorite in favorites:
#             if favorite.list_id != target_list_id:
#                 # Check if already exists in target list
#                 exists = Favorite.query.filter_by(
#                     user_id=current_user.id,
#                     product_id=favorite.product_id,
#                     list_id=target_list_id,
#                     is_deleted=False
#                 ).first()
#                 if not exists:
#                     favorite.list_id = target_list_id
#                     moved_count += 1

#         db.session.commit()

#         return success_response(
#             f"Moved {moved_count} favorites to new list.",
#             data={'moved_count': moved_count}
#         )
#     except Exception as e:
#         db.session.rollback()
#         return error_response(f"Error moving favorites: {str(e)}", status_code=500)

# VERSION 02

# from flask import request, session
# from flask_jwt_extended import current_user, jwt_required
# from web.apis.models.products import Product
# from web.apis.models.users import User
# from web.apis.models.favorites import FavoriteList, Favorite
# from web.apis.utils.serializers import (
#     PageSerializer,
#     error_response,
#     success_response,
#     FavoriteSerializer,
#     FavoriteListSerializer,
#     # FavoriteListItemSerializer
# )
# from web.extensions import db, limiter
# from web.apis import api_bp as favorites_bp
# from datetime import datetime
# from sqlalchemy import desc, asc

import traceback
from flask import request
from flask_jwt_extended import current_user, jwt_required
from sqlalchemy import desc, asc, func, or_
from web.apis.models.favorites import Favorite, FavoriteList
from web.apis.models.products import  Product
from web.apis.models.users import User
from web.apis.utils.serializers import (
    PageSerializer,
    error_response,
    success_response,
    FavoriteSerializer,
    FavoriteListSerializer
)
from web.extensions import db, limiter
from web.apis import api_bp as favorites_bp
from datetime import datetime

# 
@favorites_bp.route('/favorites', methods=['POST'])
@jwt_required()
@limiter.exempt
def add_favorite():
    """Add a product to favorites."""
    try:
        data = request.get_json()
        product_id = data.get('product_id')
        list_id = data.get('list_id')

        if not product_id:
            return error_response("Product ID is required.", status_code=400)

        # Get or create default list if none specified
        if not list_id:
            default_list = FavoriteList.ensure_default_list_exists(current_user.id)
            list_id = default_list.id

        # Check if product exists
        product = Product.query.get(product_id)
        if not product:
            return error_response("Product not found.", status_code=404)

        # Check if already favorited
        existing = Favorite.query.filter_by(
            user_id=current_user.id,
            product_id=product_id,
            list_id=list_id,
            is_deleted=False
        ).first()

        if existing:
            return success_response("Product already in favorites.", status_code=200)

        new_favorite = Favorite(
            user_id=current_user.id,
            product_id=product_id,
            list_id=list_id
        )
        db.session.add(new_favorite)
        db.session.commit()

        return success_response(
            "Product added to favorites successfully.",
            data={'favorite': FavoriteSerializer.serialize(new_favorite)},
            status_code=201
        )
    except Exception as e:
        db.session.rollback()
        return error_response(f"Error adding to favorites: {str(e)}", status_code=500)

@favorites_bp.route('/favorites/lists', methods=['GET'])
@jwt_required(optional=True)
@limiter.exempt
def get_favorite_lists():
    """Retrieve all favorite lists for a user."""
    user_id = request.args.get('user_id') or (current_user.id if current_user else None)
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 10, type=int)
    sort_by = request.args.get('sort_by', 'updated', type=str)

    try:
        if user_id:
            # Authenticated user
            user = User.get_user(user_id)
            if not user:
                return error_response("User not found.", status_code=404)

            query = FavoriteList.query.filter_by(user_id=user_id)

            # Apply sorting
            if sort_by == 'name':
                query = query.order_by(asc(FavoriteList.name))
            elif sort_by == 'date':
                query = query.order_by(desc(FavoriteList.created_at))
            else:  # Default sort by updated
                query = query.order_by(desc(FavoriteList.updated_at))

            lists = query.paginate(page=page, per_page=page_size, error_out=False)
            serializer = PageSerializer(
                pagination_obj=lists, 
                resource_name='favorite_lists',
                # serializer_class=FavoriteListSerializer
            )
            return success_response(
                "Favorite lists retrieved successfully.",
                data=serializer.get_data()
            )
        else:
            # Guest user - return empty response
            return success_response(
                "No favorite lists for guest user.",
                data={'favorite_lists': []}
            )
    except Exception as e:
        return error_response(f"Error retrieving favorite lists: {str(e)}", status_code=500)


@favorites_bp.route('/favorites/lists/default', methods=['GET'])
@jwt_required(optional=True)
@limiter.exempt
def get_default_favorite_list():
    """Get the user's default favorite list (first created list)."""
    user_id = request.args.get('user_id') or (current_user.id if current_user else None)

    try:
        if user_id:
            user = User.get_user(user_id)
            if not user:
                return error_response("User not found.", status_code=404)

            default_list = FavoriteList.query.filter_by(
                user_id=user_id
            ).order_by(
                FavoriteList.created_at
            ).first()

            if default_list:
                serializer = FavoriteListSerializer.serialize(default_list)
                # data={'favorite_list': FavoriteListSerializer.serialize(favorite_list)}
                return success_response(
                    "Default favorite list retrieved.",
                    data={'favorite_list': serializer}
                )
            return success_response(
                "No favorite lists found.",
                data={'favorite_list': None}
            )
        else:
            return success_response(
                "Guest users don't have favorite lists.",
                data={'favorite_list': None}
            )
    except Exception as e:
        return error_response(f"Error retrieving default list: {str(e)}", status_code=500)


# @favorites_bp.route('/favorites/lists/<string:list_id>/items', methods=['GET'])
# @jwt_required(optional=True)
# @limiter.exempt
# def get_favorite_list_items(list_id):
#     """Get items in a specific favorite list."""
#     user_id = request.args.get('user_id') or (current_user.id if current_user else None)
#     page = request.args.get('page', 1, type=int)
#     page_size = request.args.get('page_size', 12, type=int)
#     sort_by = request.args.get('sort_by', 'date', type=str)

#     try:
#         if user_id:
#             # Verify list belongs to user
#             favorite_list = FavoriteList.query.filter_by(
#                 id=list_id,
#                 user_id=user_id
#             ).first()

#             if not favorite_list:
#                 return error_response("Favorite list not found.", status_code=404)

#             # Get items with sorting
#             query = Favorite.query.filter_by(list_id=list_id)

#             if sort_by == 'price_asc':
#                 query = query.join(Product).order_by(asc(Product.price))
#             elif sort_by == 'price_desc':
#                 query = query.join(Product).order_by(desc(Product.price))
#             elif sort_by == 'rating':
#                 # query = query.join(Product).order_by(desc(Product.ratings))
#                 # query = query.join(Product).order_by(desc(Product.reviews.count() if hasattr(Product, 'reviews') else 0))
#                 query = query.join(Product).order_by(desc(len(Product.reviews)))
#             else:  # Default sort by date added
#                 query = query.order_by(desc(Favorite.created_at))

#             items = query.paginate(page=page, per_page=page_size, error_out=False)
            
#             serializer = PageSerializer(
#                 pagination_obj=items,
#                 resource_name='favorite_items',
#                 # serializer_class=FavoriteListItemSerializer
#             )
#             return success_response(
#                 "Favorite items retrieved successfully.",
#                 data=serializer.get_data()
#             )
#         else:
#             return error_response("Guest users don't have favorite lists.", status_code=400)
#     except Exception as e:
#         return error_response(f"Error retrieving favorite items: {str(e)}", status_code=500)

@favorites_bp.route('/favorites/lists/<string:list_id>/items', methods=['GET'])
@jwt_required(optional=True)
@limiter.exempt
def get_favorite_list_items(list_id):
    """Get items in a specific favorite list."""
    user_id = request.args.get('user_id') or (current_user.id if current_user else None)
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 12, type=int)
    sort_by = request.args.get('sort_by', 'date', type=str)

    try:
        if user_id:
            # Verify list belongs to user
            favorite_list = FavoriteList.query.filter_by(
                id=list_id,
                user_id=user_id
            ).first()

            if not favorite_list:
                return error_response("Favorite list not found.", status_code=404)

            # Get items with sorting
            query = Favorite.query.filter_by(list_id=list_id)

            if sort_by == 'price_asc':
                query = query.join(Product).order_by(asc(Product.price))
            elif sort_by == 'price_desc':
                query = query.join(Product).order_by(desc(Product.price))
            elif sort_by == 'rating':
                # Fix: Use average_rating instead of ratings
                query = query.join(Product).order_by(desc(Product.average_rating))
            else:  # Default sort by date added
                query = query.order_by(desc(Favorite.created_at))

            items = query.paginate(page=page, per_page=page_size, error_out=False)
            
            serializer = PageSerializer(
                pagination_obj=items,
                resource_name='favorite_items',
                # serializer_class=FavoriteListItemSerializer
            )
            return success_response(
                "Favorite items retrieved successfully.",
                data=serializer.get_data()
            )
        else:
            return error_response("Guest users don't have favorite lists.", status_code=400)
    except Exception as e:
        return error_response(f"Error retrieving favorite items: {str(e)}", status_code=500)
    
@favorites_bp.route('/favorites/lists', methods=['POST'])
@jwt_required(optional=True)
@limiter.exempt
def create_favorite_list():
    """Create a new favorite list."""
    user_id = request.json.get('user_id') or (current_user.id if current_user else None)
    name = request.json.get('name')
    description = request.json.get('description', '')
    privacy = request.json.get('privacy', 'private')

    if not user_id:
        return error_response("User ID is required.", status_code=400)
    if not name:
        return error_response("List name is required.", status_code=400)
    if privacy not in ['private', 'public', 'shared']:
        return error_response("Invalid privacy setting.", status_code=400)

    try:
        user = User.get_user(user_id)
        if not user:
            return error_response("User not found.", status_code=404)

        # Check if list with same name exists
        existing_list = FavoriteList.query.filter_by(
            user_id=user_id,
            name=name
        ).first()

        if existing_list:
            return error_response("You already have a list with this name.", status_code=400)

        new_list = FavoriteList(
            user_id=user_id,
            name=name,
            description=description,
            privacy=privacy
        )
        db.session.add(new_list)
        db.session.commit()

        # serializer = FavoriteListSerializer(new_list)
        return success_response(
            "Favorite list created successfully.",
            data={'favorite_list': new_list.get_summary()},
            status_code=201
        )
    except Exception as e:
        db.session.rollback()
        return error_response(f"Error creating favorite list: {str(e)}", status_code=500)


@favorites_bp.route('/favorites/lists/<string:list_id>', methods=['PATCH'])
@jwt_required()
@limiter.exempt
def update_favorite_list(list_id):
    """Update a favorite list."""
    name = request.json.get('name')
    description = request.json.get('description')
    privacy = request.json.get('privacy')

    try:
        favorite_list = FavoriteList.query.filter_by(
            id=list_id,
            user_id=current_user.id
        ).first()

        if not favorite_list:
            return error_response("Favorite list not found.", status_code=404)

        if name:
            # Check if another list with this name exists
            existing = FavoriteList.query.filter(
                FavoriteList.user_id == current_user.id,
                FavoriteList.name == name,
                FavoriteList.id != list_id
            ).first()
            if existing:
                return error_response("You already have a list with this name.", status_code=400)
            favorite_list.name = name

        if description is not None:
            favorite_list.description = description

        if privacy in ['private', 'public', 'shared']:
            favorite_list.privacy = privacy

        favorite_list.updated_at = datetime.utcnow()
        db.session.commit()

        serializer = FavoriteListSerializer(favorite_list)
        return success_response(
            "Favorite list updated successfully.",
            data={'favorite_list': serializer.get_data()}
        )
    except Exception as e:
        db.session.rollback()
        return error_response(f"Error updating favorite list: {str(e)}", status_code=500)


@favorites_bp.route('/favorites/lists/<string:list_id>', methods=['DELETE'])
@jwt_required()
@limiter.exempt
def delete_favorite_list(list_id):
    """Delete a favorite list and all its items."""
    try:
        favorite_list = FavoriteList.query.filter_by(
            id=list_id,
            user_id=current_user.id
        ).first()

        if not favorite_list:
            return error_response("Favorite list not found.", status_code=404)

        # Delete all items first
        Favorite.query.filter_by(list_id=list_id).delete()
        db.session.delete(favorite_list)
        db.session.commit()

        return success_response("Favorite list deleted successfully.")
    except Exception as e:
        db.session.rollback()
        return error_response(f"Error deleting favorite list: {str(e)}", status_code=500)


@favorites_bp.route('/favorites/lists/<string:list_id>/items', methods=['POST'])
@jwt_required(optional=True)
@limiter.exempt
def add_favorite_item(list_id):
    """Add an item to a favorite list."""
    user_id = request.json.get('user_id') or (current_user.id if current_user else None)
    product_id = request.json.get('product_id')

    if not user_id:
        return error_response("User ID is required.", status_code=400)
    if not product_id:
        return error_response("Product ID is required.", status_code=400)

    try:
        # Verify list belongs to user
        favorite_list = FavoriteList.query.filter_by(
            id=list_id,
            user_id=user_id
        ).first()

        if not favorite_list:
            return error_response("Favorite list not found.", status_code=404)

        # Verify product exists
        product = Product.get_product(product_id)
        if not product:
            return error_response("Product not found.", status_code=404)

        # Check if item already exists in list
        existing_item = Favorite.query.filter_by(
            list_id=list_id,
            product_id=product_id
        ).first()

        if existing_item:
            return success_response("Product already in favorites.", status_code=200)

        new_item = Favorite(
            list_id=list_id,
            product_id=product_id
        )
        db.session.add(new_item)
        favorite_list.updated_at = datetime.utcnow()
        db.session.commit()

        serializer = FavoriteListSerializer(new_item)
        return success_response(
            "Product added to favorites successfully.",
            data={'favorite_item': serializer.get_data()},
            status_code=201
        )
    except Exception as e:
        db.session.rollback()
        return error_response(f"Error adding product to favorites: {str(e)}", status_code=500)


@favorites_bp.route('/favorites/lists/<string:list_id>/items/bulk', methods=['POST'])
@jwt_required()
@limiter.exempt
def bulk_add_favorite_items(list_id):
    """Add multiple items to a favorite list at once."""
    product_ids = request.json.get('product_ids', [])
    
    if not isinstance(product_ids, list) or len(product_ids) == 0:
        return error_response("Product IDs array is required.", status_code=400)

    try:
        # Verify list belongs to user
        favorite_list = FavoriteList.query.filter_by(
            id=list_id,
            user_id=current_user.id
        ).first()

        if not favorite_list:
            return error_response("Favorite list not found.", status_code=404)

        # Get existing items to avoid duplicates
        existing_items = {
            item.product_id 
            for item in Favorite.query.filter_by(list_id=list_id)
            .filter(Favorite.product_id.in_(product_ids))
            .all()
        }

        added_count = 0
        for product_id in product_ids:
            if product_id not in existing_items:
                # Verify product exists
                product = Product.get_product(product_id)
                if product:
                    new_item = Favorite(
                        list_id=list_id,
                        product_id=product_id
                    )
                    db.session.add(new_item)
                    added_count += 1

        if added_count > 0:
            favorite_list.updated_at = func.now()
            db.session.commit()

        return success_response(
            f"Added {added_count} products to favorites.",
            data={'added_count': added_count}
        )
    except Exception as e:
        db.session.rollback()
        return error_response(f"Error adding products to favorites: {str(e)}", status_code=500)


# @favorites_bp.route('/favorites/lists/<string:list_id>/items/<string:product_id>', methods=['DELETE'])
# @jwt_required(optional=True)
# @limiter.exempt
# def remove_favorite_item(list_id, product_id):
    
#     print(list_id, product_id)
    
#     """Remove an item from a favorite list."""
#     user_id = request.args.get('user_id') or (current_user.id if current_user else None)

#     try:
#         if user_id:
#             # Verify list belongs to user
#             favorite_list = FavoriteList.query.filter_by(
#                 id=list_id,
#                 user_id=user_id
#             ).first()

#             if not favorite_list:
#                 return error_response("Favorite list not found.", status_code=404)

#             # Find and remove the item
#             item = Favorite.query.filter_by(
#                 list_id=list_id,
#                 product_id=product_id
#             ).first()

#             print(item)
#             if item:
#                 db.session.delete(item)
#                 favorite_list.updated_at = func.now()
#                 db.session.commit()
#                 return success_response("Product removed from favorites successfully.")
#             return error_response("Product not found in favorites.", status_code=404)
#         else:
#             return error_response("Guest users can't manage favorite lists.", status_code=400)
#     except Exception as e:
#         db.session.rollback()
#         return error_response(f"Error removing product from favorites: {str(e)}", status_code=500)

# 

# // ------------------------------------------------------------
# // Proposed backend implementation (Python Flask)
# // ------------------------------------------------------------

@favorites_bp.route('/favorites/lists/<string:list_id>/items/batch-remove', methods=['POST'])
@jwt_required(optional=True)
@limiter.exempt
def remove_batch_favorite_items(list_id):
    """Remove multiple items from a favorite list."""
    user_id = request.args.get('user_id') or (current_user.id if current_user else None)
    
    try:
        # Parse request data
        data = request.get_json()
        if not data or 'product_ids' not in data or not isinstance(data['product_ids'], list):
            return error_response("Invalid request. Expected array of product_ids.", status_code=400)
        
        product_ids = data['product_ids']
        
        if not user_id:
            return error_response("Guest users can't manage favorite lists.", status_code=400)
            
        # Verify list belongs to user
        favorite_list = FavoriteList.query.filter_by(
            id=list_id,
            user_id=user_id
        ).first()
        
        if not favorite_list:
            return error_response("Favorite list not found.", status_code=404)
        
        # Find and remove the items
        items_removed = 0
        for product_id in product_ids:
            item = Favorite.query.filter_by(
                list_id=list_id,
                product_id=product_id
            ).first()
            
            if item:
                db.session.delete(item)
                items_removed += 1
        
        if items_removed > 0:
            favorite_list.updated_at = func.now()
            db.session.commit()
            return success_response(f"{items_removed} products removed from favorites successfully.")
        else:
            return error_response("No matching products found in favorites.", status_code=404)
            
    except Exception as e:
        db.session.rollback()
        return error_response(f"Error removing products from favorites: {str(e)}", status_code=500)

# Fix for the existing single item removal endpoint
@favorites_bp.route('/favorites/lists/<string:list_id>/items/<string:product_id>', methods=['DELETE'])
@jwt_required(optional=True)
@limiter.exempt
def remove_favorite_item(list_id, product_id):
    """Remove an item from a favorite list."""
    user_id = request.args.get('user_id') or (current_user.id if current_user else None)
    
    try:
        if not user_id:
            return error_response("Guest users can't manage favorite lists.", status_code=400)
            
        # Verify list belongs to user
        favorite_list = FavoriteList.query.filter_by(
            id=list_id,
            user_id=user_id
        ).first()
        
        if not favorite_list:
            return error_response("Favorite list not found.", status_code=404)
        
        # Find and remove the item - query by list_id and product_id
        item = Favorite.query.filter_by(
            list_id=list_id,
            product_id=product_id
        ).first()
        
        if item:
            db.session.delete(item)
            favorite_list.updated_at = func.now()
            db.session.commit()
            return success_response("Product removed from favorites successfully.")
        
        return error_response("Product not found in favorites.", status_code=404)
        
    except Exception as e:
        db.session.rollback()
        return error_response(f"Error removing product from favorites: {str(e)}", status_code=500)
    
# 

# @favorites_bp.route('/favorites/items/move', methods=['POST'])
# @jwt_required()
# @limiter.exempt
# def move_favorite_items():
#     """Move items between favorite lists."""
#     source_list_id = request.json.get('source_list_id')
#     target_list_id = request.json.get('target_list_id')
#     product_ids = request.json.get('product_ids') or request.json.get('favorite_ids', [])

#     print(f"moving data: {source_list_id, target_list_id, product_ids}")
    
#     if not source_list_id or not target_list_id:
#         return error_response("Source and target list IDs are required.", status_code=400)
#     if not isinstance(product_ids, list) or len(product_ids) == 0:
#         return error_response("Product IDs array is required.", status_code=400)

#     try:
#         # Verify both lists belong to user
#         source_list = FavoriteList.query.filter_by(
#             id=source_list_id,
#             user_id=current_user.id
#         ).first()
#         target_list = FavoriteList.query.filter_by(
#             id=target_list_id,
#             user_id=current_user.id
#         ).first()

#         if not source_list or not target_list:
#             return error_response("Favorite list not found.", status_code=404)

#         # Get items to move
#         items_to_move = Favorite.query.filter(
#             Favorite.list_id == source_list_id,
#             Favorite.product_id.in_(product_ids)
#         ).all()

#         if not items_to_move:
#             return error_response("No matching items found in source list.", status_code=404)

#         # Get existing items in target list to avoid duplicates
#         existing_items = {
#             item.product_id 
#             for item in Favorite.query.filter_by(list_id=target_list_id)
#             .filter(Favorite.product_id.in_(product_ids))
#             .all()
#         }

#         moved_count = 0
#         for item in items_to_move:
#             if item.product_id not in existing_items:
#                 # Create new item in target list
#                 new_item = Favorite(
#                     list_id=target_list_id,
#                     product_id=item.product_id
#                 )
#                 db.session.add(new_item)
#                 # Remove from source list
#                 db.session.delete(item)
#                 moved_count += 1

#         if moved_count > 0:
#             source_list.updated_at = datetime.utcnow()
#             target_list.updated_at = datetime.utcnow()
#             db.session.commit()

#         return success_response(
#             f"Moved {moved_count} products to new list.",
#             data={'moved_count': moved_count}
#         )
#     except Exception as e:
#         traceback.print_exc()
#         db.session.rollback()
#         return error_response(f"Error moving products: {str(e)}", status_code=500)
    
    
@favorites_bp.route('/favorites/items/move', methods=['POST'])
@jwt_required()
@limiter.exempt
def move_favorite_items():
    """Move items between favorite lists."""
    source_list_id = request.json.get('source_list_id')
    target_list_id = request.json.get('target_list_id')
    product_ids = request.json.get('favorite_ids', [])

    print(f"moving data: {source_list_id, target_list_id, product_ids}")
    
    if not source_list_id or not target_list_id:
        return error_response("Source and target list IDs are required.", status_code=400)
    if not isinstance(product_ids, list) or len(product_ids) == 0:
        return error_response("Product IDs array is required.", status_code=400)

    try:
        # Verify both lists belong to user
        source_list = FavoriteList.query.filter_by(
            id=source_list_id,
            user_id=current_user.id
        ).first()
        target_list = FavoriteList.query.filter_by(
            id=target_list_id,
            user_id=current_user.id
        ).first()

        if not source_list or not target_list:
            return error_response("Favorite list not found.", status_code=404)

        # Get items to move
        items_to_move = Favorite.query.filter(
            Favorite.list_id == source_list_id,
            Favorite.product_id.in_(product_ids),
            Favorite.user_id == current_user.id  # Ensure items belong to current user
        ).all()

        if not items_to_move:
            return error_response("No matching items found in source list.", status_code=404)

        # Get existing items in target list to avoid duplicates
        existing_items = {
            item.product_id 
            for item in Favorite.query.filter_by(
                list_id=target_list_id,
                user_id=current_user.id
            )
            .filter(Favorite.product_id.in_(product_ids))
            .all()
        }

        moved_count = 0
        for item in items_to_move:
            if item.product_id not in existing_items:
                # Create new item in target list WITH USER_ID
                new_item = Favorite(
                    user_id=current_user.id,  # THIS WAS MISSING
                    list_id=target_list_id,
                    product_id=item.product_id
                )
                db.session.add(new_item)
                # Remove from source list
                db.session.delete(item)
                moved_count += 1

        if moved_count > 0:
            source_list.updated_at = func.now()
            target_list.updated_at = func.now()
            db.session.commit()

        return success_response(
            f"Moved {moved_count} products to new list.",
            data={'moved_count': moved_count}
        )
    except Exception as e:
        traceback.print_exc()
        db.session.rollback()
        return error_response(f"Error moving products: {str(e)}", status_code=500)
    
    
