from flask import request, session
from flask_jwt_extended import current_user, jwt_required
from web.apis.models.products import Product
from web.apis.models.users import User
from web.apis.utils.serializers import PageSerializer, error_response, success_response
from web.extensions import db, limiter
from web.apis.models.baskets import Basket, BasketItem
from web.apis import api_bp as basket_bp

@basket_bp.route('/basket', methods=['GET'])
@jwt_required(optional=True)
@limiter.exempt
def get_basket():
    # Get user_id from query parameters or default to current_user.id if authenticated
    user_id = request.args.get('user_id') or (current_user.id if current_user else None)
    try:
        if user_id:
            # Authenticated user: retrieve from database
            basket = Basket.query.filter_by(user_id=user_id).first()
            # print(basket.basket_items)
            if basket:
                serializer = PageSerializer(items=basket.basket_items, resource_name='basket_items')
                return success_response('Basket fetched successfully', serializer.get_data(), 200)
            return success_response('Basket is empty', {'basket_items': []}, 200)
        else:
            # Non-authenticated user: retrieve from session
            basket = session.get('basket', [])
            return success_response('Basket fetched successfully', {'basket_items': basket}, 200)
    except Exception as e:
        return error_response(f"Error retrieving basket: {str(e)}", status_code=500)

# 
@basket_bp.route('/basket', methods=['POST', 'PUT'])
@jwt_required(optional=True)
@limiter.exempt
def add_to_basket():
    """
    Add one or multiple items to the basket.
    Expected payload format:
    - Single item: {'product_id': 123, 'quantity': 2}
    - Multiple items: {'items': [{'product_id': 123, 'quantity': 2}, {'product_id': 456, 'quantity': 1}]}
    """
    # Get user_id from query parameters or default to current_user.id if authenticated
    user_id = request.args.get('user_id') or (current_user.id if current_user else None)
    
    try:
        # Determine if it's a single item or multiple items request
        if 'items' in request.json:
            # Multiple items format
            items = request.json.get('items', [])
            if not items or not isinstance(items, list):
                return error_response("Invalid items format. Expected list of items.", status_code=400)
        else:
            # Single item format
            product_id = request.json.get('product_id')
            quantity = request.json.get('quantity', 1)
            if not product_id:
                return error_response("Missing product_id parameter", status_code=400)
            items = [{'product_id': product_id, 'quantity': quantity}]
        
        response_messages = []
        
        if user_id:
            # Authenticated user
            user = User.get_user(user_id)
            if not user:
                return error_response(f"User <{user_id}> not found.", status_code=404)
            
            basket = Basket.query.filter_by(user_id=user.id).first()
            
            if not basket:
                basket = Basket(user_id=user.id)
                db.session.add(basket)
                db.session.commit()
            
            # Process each item
            for item in items:
                product_id = item.get('product_id')
                quantity = item.get('quantity', 1)
                
                if quantity <= 0:
                    response_messages.append(f"Skipped product <{product_id}> due to invalid quantity.")
                    continue
                
                product = Product.get_product(product_id)
                if not product:
                    response_messages.append(f"Product <{product_id}> not found.")
                    continue
                
                # Check if item already exists in basket
                basket_item = BasketItem.query.filter_by(basket_id=basket.id, product_id=product_id).first()
                if basket_item:
                    basket_item.quantity += quantity
                else:
                    basket_item = BasketItem(basket_id=basket.id, product_id=product_id, quantity=quantity)
                    db.session.add(basket_item)
                
                response_messages.append(f"{product.name} added to basket successfully.")
            
            db.session.commit()
            
            if not response_messages:
                return error_response("No items were processed.", status_code=400)
            
            return success_response("; ".join(response_messages), status_code=201)
        else:
            # Non-authenticated user
            if 'basket' not in session:
                session['basket'] = []
            
            # Process each item
            for item in items:
                product_id = item.get('product_id')
                quantity = item.get('quantity', 1)
                
                if quantity <= 0:
                    response_messages.append(f"Skipped product <{product_id}> due to invalid quantity.")
                    continue
                
                product = Product.get_product(product_id)
                if not product:
                    response_messages.append(f"Product <{product_id}> not found.")
                    continue
                
                # Check if item already exists in session basket
                existing_item = next((i for i in session['basket'] if i['product_id'] == product_id), None)
                if existing_item:
                    existing_item['quantity'] += quantity
                else:
                    session['basket'].append({'product_id': product_id, 'quantity': quantity})
                
                response_messages.append(f"{product.name} added to session basket successfully.")
            
            if not response_messages:
                return error_response("No items were processed.", status_code=400)
            
            return success_response("; ".join(response_messages), status_code=201)
    except Exception as e:
        return error_response(f"Error adding items to basket: {str(e)}", status_code=500)
    


@basket_bp.route('/basket', methods=['DELETE', 'PUT'])
@basket_bp.route('/basket/<int:product_id>', methods=['DELETE', 'PUT'])
@jwt_required(optional=True)
@limiter.exempt
def remove_from_basket(product_id=None):
    """
    Remove one or multiple items from the basket or reduce their quantities.
    Expected payload format:
    - Single product (remove completely): {'product_id': 123}
    - Single product (reduce quantity): {'product_id': 123, 'quantity': 2}
    - Multiple products: {'items': [{'product_id': 123, 'quantity': 1}, {'product_id': 456}]}
    - Clear all: {} (empty payload)
    
    If quantity is specified:
    - The item quantity will be reduced by the specified amount
    - If resulting quantity <= 0, the item will be removed completely
    If quantity is not specified, the item will be removed completely
    """
    # Get user_id from query parameters or default to current_user.id if authenticated
    user_id = request.args.get('user_id') or (current_user.id if current_user else None)
    
    try:
        # Handle empty payload (clear basket)
        if not request.json or request.json == {}:
            return clear_basket_logic(user_id)
        
        # Determine if it's a single item or multiple items request
        if 'items' in request.json:
            # Multiple items format
            items = request.json.get('items', [])
            if not items or not isinstance(items, list):
                return error_response("Invalid items format. Expected list of items.", status_code=400)
        else:
            # Single item format
            product_id = request.json.get('product_id') or product_id or request.args.get('product_id')
            quantity = request.json.get('quantity')  # Optional quantity to reduce
            if not product_id:
                return error_response("Missing product_id parameter", status_code=400)
            
            item = {'product_id': product_id}
            if quantity is not None:
                item['quantity'] = quantity
            items = [item]
        
        # Validate items
        valid_items = []
        for item in items:
            product_id = item.get('product_id')
            quantity = item.get('quantity')
            
            if not product_id:
                continue
                
            # Validate quantity if provided
            if quantity is not None:
                try:
                    quantity = int(quantity)
                    if quantity <= 0:
                        return error_response(f"Invalid quantity {quantity} for product {product_id}. Must be positive.", status_code=400)
                except (ValueError, TypeError):
                    return error_response(f"Invalid quantity format for product {product_id}. Must be a number.", status_code=400)
            
            valid_items.append({'product_id': product_id, 'quantity': quantity})
        
        if not valid_items:
            return error_response("No valid product IDs provided", status_code=400)
        
        response_messages = []
        
        if user_id:
            # Authenticated user
            basket = Basket.query.filter_by(user_id=user_id).first()
            if not basket:
                return error_response('Basket not found', status_code=404)
            
            items_processed = 0
            for item in valid_items:
                product_id = item['product_id']
                quantity_to_remove = item['quantity']
                
                basket_item = BasketItem.query.filter_by(basket_id=basket.id, product_id=product_id).first()
                if not basket_item:
                    response_messages.append(f"Product {product_id} not found in basket.")
                    continue
                
                if quantity_to_remove is None:
                    # Remove item completely
                    db.session.delete(basket_item)
                    response_messages.append(f"Product {product_id} removed from basket completely.")
                    items_processed += 1
                else:
                    # Reduce quantity
                    if basket_item.quantity <= quantity_to_remove:
                        # Remove item completely if quantity would be <= 0
                        db.session.delete(basket_item)
                        response_messages.append(f"Product {product_id} removed from basket completely (quantity reduced to 0).")
                    else:
                        # Reduce quantity
                        basket_item.quantity -= quantity_to_remove
                        response_messages.append(f"Product {product_id} quantity reduced by {quantity_to_remove}. New quantity: {basket_item.quantity}.")
                    items_processed += 1
            
            if items_processed > 0:
                db.session.commit()
                return success_response("; ".join(response_messages), status_code=200)
            else:
                return error_response("No items were processed.", status_code=404)
        else:
            # Non-authenticated user (session-based)
            if 'basket' not in session or not session['basket']:
                return error_response('No items in basket', status_code=404)
            
            items_processed = 0
            
            for item in valid_items:
                product_id = item['product_id']
                quantity_to_remove = item['quantity']
                
                # Find the item in session basket
                basket_item = next((i for i in session['basket'] if i['product_id'] == product_id), None)
                if not basket_item:
                    response_messages.append(f"Product {product_id} not found in basket.")
                    continue
                
                if quantity_to_remove is None:
                    # Remove item completely
                    session['basket'] = [i for i in session['basket'] if i['product_id'] != product_id]
                    response_messages.append(f"Product {product_id} removed from session basket completely.")
                    items_processed += 1
                else:
                    # Reduce quantity
                    if basket_item['quantity'] <= quantity_to_remove:
                        # Remove item completely if quantity would be <= 0
                        session['basket'] = [i for i in session['basket'] if i['product_id'] != product_id]
                        response_messages.append(f"Product {product_id} removed from session basket completely (quantity reduced to 0).")
                    else:
                        # Reduce quantity
                        basket_item['quantity'] -= quantity_to_remove
                        response_messages.append(f"Product {product_id} quantity reduced by {quantity_to_remove}. New quantity: {basket_item['quantity']}.")
                    items_processed += 1
            
            # Mark session as modified to ensure it gets saved
            if items_processed > 0:
                session.modified = True
                return success_response("; ".join(response_messages), status_code=200)
            else:
                return error_response('No matching items found in basket', status_code=404)
                
    except Exception as e:
        db.session.rollback() if user_id else None
        return error_response(f"Error removing items from basket: {str(e)}", status_code=500)


def clear_basket_logic(user_id):
    """Helper function to clear entire basket"""
    try:
        if user_id:
            # Authenticated user - clear database basket
            basket = Basket.query.filter_by(user_id=user_id).first()
            if not basket:
                return error_response('Basket not found', status_code=404)
            
            # Delete all basket items
            BasketItem.query.filter_by(basket_id=basket.id).delete()
            db.session.commit()
            return success_response("Basket cleared successfully", status_code=200)
        else:
            # Non-authenticated user - clear session basket
            if 'basket' not in session or not session['basket']:
                return error_response('No items in basket', status_code=404)
            
            session['basket'] = []
            session.modified = True
            return success_response("Session basket cleared successfully", status_code=200)
            
    except Exception as e:
        db.session.rollback() if user_id else None
        return error_response(f"Error clearing basket: {str(e)}", status_code=500)


# Keep this endpoint for backward compatibility
@basket_bp.route('/basket/<int:product_id>', methods=['DELETE', 'PUT'])
@jwt_required(optional=True)
@limiter.exempt
def remove_single_from_basket(product_id):
    """
    Remove a single item from basket by product_id (backward compatibility)
    Supports optional quantity parameter in request body to reduce quantity instead of removing completely
    """
    # Get user_id from query parameters or default to current_user.id if authenticated
    user_id = request.args.get('user_id') or (current_user.id if current_user else None)
    
    try:
        # Check if quantity is specified in request body
        quantity_to_remove = None
        if request.json and 'quantity' in request.json:
            try:
                quantity_to_remove = int(request.json['quantity'])
                if quantity_to_remove <= 0:
                    return error_response(f"Invalid quantity {quantity_to_remove}. Must be positive.", status_code=400)
            except (ValueError, TypeError):
                return error_response("Invalid quantity format. Must be a number.", status_code=400)
        
        if user_id:
            # Authenticated user
            basket = Basket.query.filter_by(user_id=user_id).first()
            if not basket:
                return error_response('Basket not found', status_code=404)
            
            basket_item = BasketItem.query.filter_by(basket_id=basket.id, product_id=product_id).first()
            if not basket_item:
                return error_response(f'Product {product_id} not found in basket', status_code=404)
            
            if quantity_to_remove is None:
                # Remove item completely
                db.session.delete(basket_item)
                db.session.commit()
                return success_response(f"Product {product_id} removed from basket successfully", status_code=200)
            else:
                # Reduce quantity
                if basket_item.quantity <= quantity_to_remove:
                    # Remove item completely if quantity would be <= 0
                    db.session.delete(basket_item)
                    db.session.commit()
                    return success_response(f"Product {product_id} removed from basket completely (quantity reduced to 0)", status_code=200)
                else:
                    # Reduce quantity
                    basket_item.quantity -= quantity_to_remove
                    db.session.commit()
                    return success_response(f"Product {product_id} quantity reduced by {quantity_to_remove}. New quantity: {basket_item.quantity}", status_code=200)
        else:
            # Non-authenticated user
            if 'basket' not in session or not session['basket']:
                return error_response('No items in basket', status_code=404)
            
            basket_item = next((i for i in session['basket'] if i['product_id'] == product_id), None)
            if not basket_item:
                return error_response(f'Product {product_id} not found in basket', status_code=404)
            
            if quantity_to_remove is None:
                # Remove item completely
                session['basket'] = [item for item in session['basket'] if item['product_id'] != product_id]
                session.modified = True
                return success_response(f"Product {product_id} removed from session basket successfully", status_code=200)
            else:
                # Reduce quantity
                if basket_item['quantity'] <= quantity_to_remove:
                    # Remove item completely if quantity would be <= 0
                    session['basket'] = [item for item in session['basket'] if item['product_id'] != product_id]
                    session.modified = True
                    return success_response(f"Product {product_id} removed from session basket completely (quantity reduced to 0)", status_code=200)
                else:
                    # Reduce quantity
                    basket_item['quantity'] -= quantity_to_remove
                    session.modified = True
                    return success_response(f"Product {product_id} quantity reduced by {quantity_to_remove}. New quantity: {basket_item['quantity']}", status_code=200)
            
    except Exception as e:
        db.session.rollback() if user_id else None
        return error_response(f"Error removing item from basket: {str(e)}", status_code=500)
    

