import traceback
from flask import request, session
from flask_jwt_extended import current_user, jwt_required
from web.apis.models.products import Product
from web.apis.models.users import User
from web.apis.utils.serializers import PageSerializer, error_response, success_response
from web.extensions import db, limiter
from web.apis.models.compares import Compare
from web.apis import api_bp as compare_bp

@compare_bp.route('/compares', methods=['GET'])
@jwt_required(optional=True)
@limiter.exempt
def get_compare():
    # Get user_id from query parameters or default to current_user.id if authenticated
    user_id = request.args.get('user_id') or (current_user.id if current_user else None)
    try:
        if user_id:
            # Authenticated user: retrieve from database
            compare = Compare.query.filter_by(user_id=user_id).first()
            if compare:
                serializer = PageSerializer(items=compare.items, resource_name='compare_items')
                return success_response('Compare list fetched successfully', serializer.get_data(), 200)
            return success_response('Compare list is empty', {'compare_items': []}, 200)
        else:
            # Non-authenticated user: retrieve from session
            compare_list = session.get('compares', [])
            return success_response('Compare list fetched successfully', {'compare_items': compare_list}, 200)
    except Exception as e:
        return error_response(f"Error retrieving compare list: {str(e)}", status_code=500)

    
@compare_bp.route('/compares', methods=['POST'])
@jwt_required(optional=True)
@limiter.exempt
def add_to_compare():
    # Get user_id from query parameters or default to current_user.id if authenticated
    user_id = request.args.get('user_id') or (current_user.id if current_user else None)
    product_id = request.json.get('product_id')

    # print(request.json)
    try:
        product = Product.get_product(product_id)
        if not product:
            return error_response(f"Product <{product_id}> not found.", status_code=404)
        
        if user_id:
            # Authenticated user
            user = User.get_user(user_id)
            if not user:
                return error_response(f"User <{user_id}> not found.", status_code=404)


            # Check if item already exists in compare list
            compare_item = Compare.query.filter_by(user_id=user_id, product_id=product_id).first()
            if compare_item:
                return success_response(f'{product.name} is already in compare list', status_code=200)
            else:
                compare_item = Compare(user_id=user_id, product_id=product_id)
                db.session.add(compare_item)

            db.session.commit()
            return success_response(f'{product.name} added to compare list successfully', status_code=201)
        else:
            # Non-authenticated user
            if 'compare' not in session:
                session['compare'] = []

            # Check if item already exists in session compare list
            existing_item = next((item for item in session['compare'] if item['product_id'] == product_id), None)
            if existing_item:
                return success_response('Item is already in compare list', status_code=200)
            else:
                session['compare'].append({'product_id': product_id})

            return success_response('Item added to compare list successfully', status_code=201)
    except Exception as e:
        traceback.print_exc()
        return error_response(f"Error adding item to compare list: {str(e)}", status_code=500)

@compare_bp.route('/compare/<int:product_id>', methods=['DELETE'])
@jwt_required(optional=True)
@limiter.exempt
def remove_from_compare(product_id):
    # Get user_id from query parameters or default to current_user.id if authenticated
    user_id = request.args.get('user_id') or (current_user.id if current_user else None)
    try:
        if user_id:
            # Authenticated user
            compare_item = Compare.query.filter_by(user_id=user_id, product_id=product_id).first()
            if compare_item:
                db.session.delete(compare_item)
                db.session.commit()
                return success_response('Item removed from compare list successfully', status_code=200)
            return error_response(f'Item <{product_id}> not found in compare list', status_code=404)
        else:
            # Non-authenticated user
            if 'compare' in session:
                session['compare'] = [item for item in session['compare'] if item['product_id'] != product_id]
                return success_response('Item removed from session compare list successfully', status_code=200)
            return error_response('No items in compare list', status_code=404)
    except Exception as e:
        return error_response(f"Error removing item from compare list: {str(e)}", status_code=500)

@compare_bp.route('/compares', methods=['DELETE'])
@jwt_required(optional=True)
@limiter.exempt
def clear_compare():
    # Get user_id from query parameters or default to current_user.id if authenticated
    user_id = request.args.get('user_id') or (current_user.id if current_user else None)
    try:
        if user_id:
            # Authenticated user
            compare = Compare.query.filter_by(user_id=user_id).first()
            # compare = Compare.query.filter_by(user_id=user_id, product_id=product_id)
            if compare:
                Compare.query.filter_by(user_id=user_id).delete()
                db.session.commit()
                return success_response('Compare list cleared successfully', status_code=200)
            return success_response('Compare list is already empty', status_code=200)
        else:
            # Non-authenticated user
            if 'compare' in session:
                session['compare'] = []
                return success_response('Session compare list cleared successfully', status_code=200)
            return success_response('Compare list is already empty', status_code=200)
    except Exception as e:
        return error_response(f"Error clearing compare list: {str(e)}", status_code=500)