# V_02
from datetime import datetime, timedelta, timezone
import traceback, time
from flask import request
from flask_caching import logger
from flask_jwt_extended import get_jwt_identity, jwt_required, current_user
from jsonschema import ValidationError, validate
from sqlalchemy import desc, and_, func, or_
from web.apis.models.addresses import Address
from web.apis.models.payments import Payment
from web.apis.models.stores import Store
from web.apis.payments.verify import get_success_page_data
from web.apis.utils.decorators import access_required
from web.extensions import db, fake, limiter
from web.apis.models.orders import ORDER_STATUS, Order, OrderItem
from web.apis.schemas.order import order_schema, order_update_schema
from web.apis.utils.serializers import PageSerializer
from web.apis.models.products import Product
from web.apis.utils.serializers import success_response, error_response
from web.apis import api_bp as order_bp

@order_bp.route('/orders/<int:order_id>/success-data', methods=['GET'])
@jwt_required(optional=True)
@limiter.exempt
def get_order_success_data(order_id: int):
    """Get complete data for order success page"""
    try:
        order = Order.query.get_or_404(order_id)
        payment = Payment.query.filter_by(order_id=order_id).first()
        
        if not payment:
            return error_response('Payment record not found', status_code=404)
            
        # Verify user authorization
        # current_user_id = get_jwt_identity()
        # if current_user_id and order.users.email != current_user_id:
        #     return error_response('Unauthorized access to this order', status_code=403)
        
        return success_response(
            messages='Order data retrieved',
            data=get_success_page_data(order, payment)
        )
            
    except Exception as e:
        return error_response(f'Failed to get order data: {str(e)}', status_code=500)
# v1
# @order_bp.route('/orders', methods=['POST'])
# @jwt_required(optional=True)
# @limiter.limit("100/second")
# def create_order():
#     try:
#         # Validate content type
#         if request.content_type not in ['application/json', 'multipart/form-data']:
#             return error_response("Content-Type must be application/json or multipart/form-data", 400)
        
#         # Get data based on content type
#         data = request.get_json() if request.content_type == 'application/json' else request.form.to_dict()
        
#         print('Received data:', data)
            
#         # Validate data against schema
#         try:
#             validate(instance=data, schema=order_schema)
#         except ValidationError as e:
#             print(f"Validation error: {e.message}")
#             return error_response(f"Validation error: {e.message}", 400)
        
#         # Get user and validate
#         user = current_user if current_user else None
#         if not user and not data.get('guest_checkout', False):
#             return error_response("Authentication required or enable guest checkout", 401)
        
#         # Process address based on delivery option
#         delivery_option = data.get('delivery_option')
#         address_id = data.get('address_id')
#         store_id = data.get('store_id')
        
#         if not address_id:
#             return error_response('Address ID is required', 400)
            
#         # Fetch and validate address
#         address = Address.query.filter_by(id=address_id).first()
#         if not address:
#             return error_response('Address not found', 404)
            
#         # For authenticated users, check address ownership (unless admin)
#         if user and address.user_id and address.user_id != user.id and not user.is_admin:
#             return error_response('Invalid address access', 403)
        
#         # For pickup orders, validate store
#         store = None
#         if delivery_option == 'pickup':
#             if not store_id:
#                 return error_response('Store ID is required for pickup orders', 400)
                
#             # Assuming you have a Store model
#             store = Store.query.filter_by(id=store_id).first()
#             if not store:
#                 return error_response('Store not found', 404)
        
#         # Process order items first to calculate totals
#         basket_items = data.get('basket_items', [])
#         if not basket_items:
#             return error_response("Cart cannot be empty", 400)
        
#         product_ids = [item['product_id'] for item in basket_items]
#         products = Product.query.filter(Product.id.in_(product_ids)).all()
        
#         if len(products) != len(basket_items):
#             return error_response("Some products are unavailable", 400)
        
#         # Create product lookup dict for efficiency
#         products_dict = {p.id: p for p in products}
        
#         # Calculate totals
#         calculated_subtotal = 0
#         order_items_data = []
        
#         for basket_item in basket_items:
#             product_id = basket_item['product_id']
#             quantity = basket_item.get('quantity', 1)
            
#             if quantity < 1:
#                 return error_response(f"Invalid quantity for product ID {product_id}", 400)
                
#             product = products_dict.get(product_id)
#             if not product:
#                 return error_response(f"Product with ID {product_id} not found", 400)
            
#             item_total = product.price * quantity
#             calculated_subtotal += item_total
            
#             order_items_data.append({
#                 'product': product,
#                 'quantity': quantity,
#                 'item_total': item_total
#             })
        
#         # Validate totals if provided (optional - helps catch frontend calculation errors)
#         frontend_subtotal = data.get('subtotal')
#         if frontend_subtotal is not None:
#             if abs(calculated_subtotal - float(frontend_subtotal)) > 0.01:
#                 print(f"Warning: Subtotal mismatch. Calculated: {calculated_subtotal}, Frontend: {frontend_subtotal}")
        
#         # Use calculated total as the authoritative amount
#         total_amount = calculated_subtotal  # Add delivery fees, taxes, etc. here if needed
        
#         # Create order with proper field mapping
#         tracking_number = fake.uuid4()
#         tax_amount = None
#         shipping_cost = None
        
#         order = Order(
#             user_id=user.id if user else None,
#             status=0,  # pending
#             tracking_number=tracking_number,
#             address_id=address.id,
#             delivery_date=data.get('delivery_date'),
#             delivery_time_slot=data.get('delivery_time_slot'),
#             delivery_option=delivery_option,
#             subtotal=calculated_subtotal,
#             tax_amount=tax_amount,
#             shipping_cost=shipping_cost,
#             total_amount=total_amount,
#             notes=data.get('notes')
#         )

#         # Add items to the order - FORMER IN_SEED_ORDERS.PY
#         # for index, product in enumerate(products):
#         #     order.order_items.append(
#         #         OrderItem(
#         #             name=product.name,
#         #             slug=product.slug,
#         #             user_id=user_id,
#         #             price=product.price,
#         #             order_id=order.id, 
#         #             product_id=product.id, 
#         #             quantity=cart_items[index]['quantity'],
#         #             order=order,
#         #             user=user,
#         #             product=product,
#         #         )   
#         #     )
        
#         # Create order items
#         for item_data in order_items_data:
#             product = item_data['product']
#             quantity = item_data['quantity']
            
#             order_item = OrderItem(
#                 name=product.name,
#                 slug=product.slug,
#                 user_id=user.id if user else None,
#                 price=product.price,
#                 product_id=product.id,
#                 quantity=quantity,
#                 orders=order,
#                 products=product
#             )
            
#             # order.order_items.append(order_item)
#             order.order_items.append(order_item)
#             subtotal += price * quantity

#         # Calculate totals
#         order.subtotal = subtotal
#         order.tax_amount = round(subtotal * 0.08, 2)
#         order.shipping_cost = 5.99 if subtotal < 50 else 0
#         order.total_amount = order.subtotal + order.tax_amount + order.shipping_cost

        
#         # Save to database
#         db.session.add(order)
#         db.session.flush()
        
#         # Create initial payment record
#         payment = Payment(
#             order_id=order.id,
#             amount=total_amount,
#             currency=data.get('currency', 'USD'),
#             payment_method=data['payment_method'],
#             gateway=data.get('gateway', 'flutterwave'),
#             # status='pending' // already pending default
#             status=0, # // now 0 for pending and so on - see PAYMENT_STATUS in payment models for refference.
#             reference_id= tracking_number
#         )
        
#         db.session.add(payment)
#         db.session.commit()
        
#         # Handle pay-on-delivery orders
#         # if data['payment_method'] == 'pay_on_delivery':
#         #     order.status = OrderStatus.PAID.value  # Consider as paid for COD
#         #     payment.status = PaymentStatus.COMPLETED.value
#         #     payment.reference_id = f"cod_{order.id}"
#         #     db.session.commit()
        
#         # Handle pay-on-delivery orders - COMMENTED COS you can always update orders after they received and make payments. 
#         # if data['payment_method'] == 'pay_on_delivery':
#         #     order.status = 2  # Consider as paid for COD
#         #     payment.status = 2 # gives `completed` based on PAYMENT_STATUS in payment model`
#         #     payment.reference_id = f"cod_{order.id}"
#         #     db.session.commit()
#         message = f"Order created successfully: ID {order.id}, Status: {ORDER_STATUS[order.status]}"
#         print(message)

#         return success_response(
#             messages=message, 
#             data=order.get_summary(include_order_items=True, include_address=True),
#             status_code=201
#         )
    
#     except Exception as e:
#         print(f"Order creation error: {str(e)}")
#         traceback.print_exc()
#         db.session.rollback()
#         return error_response(f"An error occurred: {str(e)}", 500)

# v2
@order_bp.route('/orders', methods=['POST'])
@jwt_required(optional=True)
@limiter.limit("100/second")
def create_order():
    try:
        # Validate content type
        if request.content_type not in ['application/json', 'multipart/form-data']:
            return error_response("Content-Type must be application/json or multipart/form-data", 400)
        
        # Get data based on content type
        data = request.get_json() if request.content_type == 'application/json' else request.form.to_dict()
        
        print('Received order data:', data)
            
        # Validate data against schema
        try:
            validate(instance=data, schema=order_schema)
        except ValidationError as e:
            print(f"Validation error: {e.message}")
            return error_response(f"Validation error: {e.message}", 400)
        
        # Get user and validate
        user = current_user if current_user else None
        if not user and not data.get('guest_checkout', False):
            return error_response("Authentication required or enable guest checkout", 401)
        
        # Process address based on delivery option
        delivery_option = data.get('delivery_option')
        address_id = data.get('address_id')
        store_id = data.get('store_id')
        
        if not address_id:
            return error_response('Address is required for this order', 400)
            
        # Fetch and validate address
        address = Address.query.filter_by(id=address_id).first()
        if not address:
            return error_response('Address not found', 404)
            
        # For authenticated users, check address ownership (unless admin)
        if user and address.user_id and address.user_id != user.id and not user.is_admin:
            return error_response('Invalid address access', 403)
            
        # For pickup orders, validate store
        store = None
        if delivery_option == 'pickup':
            if not store_id:
                return error_response('Store ID is required for pickup orders', 400)

            store = Store.query.filter_by(id=store_id).first()
            if not store:
                return error_response('Store not found', 404)
        
        # Process order items first to calculate totals
        basket_items = data.get('basket_items', [])
        if not basket_items:
            return error_response("Cart cannot be empty", 400)
        
        product_ids = [item['product_id'] for item in basket_items]
        products = Product.query.filter(Product.id.in_(product_ids)).all()
        
        if len(products) != len(basket_items):
            return error_response("Some products are unavailable", 400)
        
        # Create product lookup dict for efficiency
        products_dict = {p.id: p for p in products}
        
        # Validate quantities and prepare order items data
        order_items_data = []
        
        for basket_item in basket_items:
            product_id = basket_item['product_id']
            quantity = basket_item.get('quantity', 1)
            
            if quantity < 1:
                return error_response(f"Invalid quantity for product ID {product_id}", 400)
                
            product = products_dict.get(product_id)
            if not product:
                return error_response(f"Product with ID {product_id} not found", 400)
            
            order_items_data.append({
                'product': product,
                'quantity': quantity
            })
        
        # Validate frontend subtotal if provided (optional - helps catch frontend calculation errors)
        frontend_subtotal = data.get('subtotal')
        
        # Generate tracking number
        tracking_number = fake.uuid4()
        
        # Create order with basic info (totals will be calculated after items are added)
        # Also note: user's(making the order), have their email and maybe phone stored in address already weather for guest checout or authenticated
        order = Order(
            user_id=user.id if user else None,
            status=0,  # pending (index 0 in ORDER_STATUS)
            tracking_number=tracking_number,
            address_id=address.id,
            delivery_date=data.get('delivery_date'),
            delivery_time_slot=data.get('delivery_time_slot'),
            delivery_option=delivery_option,
            notes=data.get('notes'),
            created_at=func.now()
        )
        
        # Add items to the order and calculate subtotal (following seed_orders pattern)
        subtotal = 0
        
        for item_data in order_items_data:
            product = item_data['product']
            quantity = item_data['quantity']
            price = float(product.price) if product.price else 10.0
            
            # Get image URL following seed_orders pattern
            summary = product.get_summary()
            image_url = summary['image_urls'][0] if summary.get('image_urls') else None
            
            order_item = OrderItem(
                name=product.name,
                slug=product.slug,
                user_id=user.id if user else None,
                price=price,
                product_id=product.id,
                quantity=quantity,
                image_url=image_url,
            )
            
            order.order_items.append(order_item)
            subtotal += price * quantity
        
        # Validate frontend subtotal after calculation
        if frontend_subtotal is not None:
            if abs(subtotal - float(frontend_subtotal)) > 0.01:
                print(f"Warning: Subtotal mismatch. Calculated: {subtotal}, Frontend: {frontend_subtotal}")
        
        # Calculate totals (following exact seed_orders pattern)
        order.subtotal = subtotal
        order.tax_amount = round(subtotal * 0.08, 2)
        order.shipping_cost = 5.99 if subtotal < 50 else 0
        order.total_amount = order.subtotal + order.tax_amount + order.shipping_cost
        
        # Save order to database
        db.session.add(order)
        db.session.flush()  # Flush to get order ID
        
        # Create initial payment record
        # Generate payment reference BEFORE payment initiation
        payment_reference = f"ORD_{order.id}_{int(time.time() * 1000)}"
        
        payment = Payment(
            user_id=current_user.id,
            order_id=order.id,
            amount=order.total_amount,  # Use calculated total from order
            currency=data.get('currency', 'NGN'),
            gateway=data.get('gateway', data['payment_method']),
            status=0,  # pending status
            reference_id=payment_reference,
            is_locked=data.get('is_payment_locked'),
            lock_reason=data.get('lock_reason'),
        )
        
        # In order creation endpoint
        # payment = Payment(
        #     user_id=current_user.id,
        #     order_id=order.id,
        #     amount=order.total_amount,
        #     currency=data.get('currency', 'NGN'),
        #     gateway=data.get('gateway', data['payment_method']),
        #     status=0,  # pending status
        #     reference_id=payment_reference,  # Our reference (ORD_xxx)
        #     transaction_id=transaction_id,   # Paystack reference (Txxx)
        #     is_locked=data.get('is_payment_locked'),
        #     lock_reason=data.get('lock_reason'),
        # )
        
        db.session.add(payment)
        db.session.commit()

        message = f"Order created successfully: ID {order.id}, Status: {ORDER_STATUS[order.status]}"
        
        # Get summary and inject email & phone (from address)
        order_summary = order.get_summary()
        if order.addresses or current_user:
            order_summary['email'] = order.addresses.customer_email or current_user.email
            order_summary['phone'] = order.addresses.phone_number or current_user.phone
            order_summary['payment_reference'] = payment_reference

        # return success_response(
        #     messages="Order created successfully",
        #     data={
        #         **order.get_summary(),
        #         "payment_reference": payment_reference
        #     },
        #     status_code=201
        #     )
        
        return success_response(
            messages=message,
            data=order_summary,
            status_code=201
        )
    
    except Exception as e:
        print(f"Order creation error: {str(e)}")
        traceback.print_exc()
        db.session.rollback()
        return error_response(f"An error occurred: {str(e)}", 500)


# v3
# @order_bp.route('/orders', methods=['POST'])
# @jwt_required(optional=True)
# @limiter.limit("100/second")
# def create_order():
#     try:
#         # Validate content type
#         if request.content_type not in ['application/json', 'multipart/form-data']:
#             return error_response("Content-Type must be application/json or multipart/form-data", 400)
        
#         # Extract data based on content type
#         data = request.get_json() if request.content_type == 'application/json' else request.form.to_dict()
#         logger.info(f'Received order data: {data}')
        
#         # Validate against schema
#         try:
#             validate(instance=data, schema=order_schema)
#         except ValidationError as e:
#             logger.error(f"Validation error: {e.message}")
#             return error_response(f"Validation error: {e.message}", 400)
        
#         # Authentication handling
#         user = current_user if current_user else None
#         is_guest = data.get('guest_checkout', False)
#         if not user and not is_guest:
#             return error_response("Authentication required or enable guest checkout", 401)
        
#         # Address validation
#         address_id = data.get('address_id')
#         if not address_id:
#             return error_response('Address is required for this order', 400)
            
#         address = Address.query.get(address_id)
#         if not address:
#             return error_response('Address not found', 404)
            
#         # Authorization check
#         if user and address.user_id and address.user_id != user.id and not user.is_admin:
#             return error_response('Invalid address access', 403)
            
#         # Store validation for pickup orders
#         store = None
#         if data.get('delivery_option') == 'pickup':
#             store_id = data.get('store_id')
#             if not store_id:
#                 return error_response('Store ID is required for pickup orders', 400)

#             store = Store.query.get(store_id)
#             if not store:
#                 return error_response('Store not found', 404)
        
#         # Process basket items
#         basket_items = data.get('basket_items', [])
#         if not basket_items:
#             return error_response("Cart cannot be empty", 400)
        
#         # Fetch products and validate availability
#         product_ids = [item['product_id'] for item in basket_items]
#         products = Product.query.filter(Product.id.in_(product_ids)).all()
#         products_dict = {p.id: p for p in products}
        
#         if len(products) != len(set(product_ids)):
#             return error_response("Some products are unavailable", 400)
        
#         # Prepare order items and calculate subtotal
#         order_items_data = []
#         subtotal = 0.0
        
#         for item in basket_items:
#             product = products_dict.get(item['product_id'])
#             quantity = item.get('quantity', 1)
            
#             if not product:
#                 return error_response(f"Product with ID {item['product_id']} not found", 400)
#             if quantity < 1:
#                 return error_response(f"Invalid quantity for product ID {item['product_id']}", 400)
                
#             price = float(product.price) if product.price else 10.0
#             summary = product.get_summary()
#             image_url = summary['image_urls'][0] if summary.get('image_urls') else None
            
#             order_items_data.append({
#                 'product': product,
#                 'quantity': quantity,
#                 'price': price,
#                 'image_url': image_url
#             })
#             subtotal += price * quantity
        
#         # Validate frontend subtotal if provided
#         frontend_subtotal = data.get('subtotal')
#         if frontend_subtotal and abs(subtotal - float(frontend_subtotal)) > 0.01:
#             logger.warning(f"Subtotal mismatch. Backend: {subtotal}, Frontend: {frontend_subtotal}")
        
#         # Create order instance
#         order = Order(
#             user_id=user.id if user else None,
#             status=0,  # pending
#             tracking_number=fake.uuid4(),
#             address_id=address.id,
#             delivery_date=data.get('delivery_date'),
#             delivery_time_slot=data.get('delivery_time_slot'),
#             delivery_option=data.get('delivery_option'),
#             notes=data.get('notes'),
#             subtotal=subtotal,
#             tax_amount=round(subtotal * 0.08, 2),
#             shipping_cost=5.99 if subtotal < 50 else 0,
#             created_at=func.now()
#         )
#         order.total_amount = order.subtotal + order.tax_amount + order.shipping_cost
        
#         # Add order items
#         for item in order_items_data:
#             order.order_items.append(OrderItem(
#                 name=item['product'].name,
#                 slug=item['product'].slug,
#                 user_id=user.id if user else None,
#                 price=item['price'],
#                 product_id=item['product'].id,
#                 quantity=item['quantity'],
#                 image_url=item['image_url']
#             ))
        
#         # Generate payment reference
#         payment_reference = f"order_{order.id}_{int(time.time() * 1000)}"
        
#         # Create payment record
#         payment = Payment(
#             order_id=order.id,
#             amount=order.total_amount,
#             currency=data.get('currency', 'USD'),
#             payment_method=data['payment_method'],
#             gateway=data.get('gateway', 'flutterwave'),
#             status=0,  # pending
#             reference_id=payment_reference
#         )
        
#         # Database transaction
#         db.session.add(order)
#         db.session.add(payment)
#         db.session.commit()

#         # Prepare response
#         order_summary = order.get_summary()
#         order_summary['email'] = address.customer_email or (user.email if user else None)
#         order_summary['phone'] = address.phone_number or (user.phone if user else None)
#         order_summary['payment_reference'] = payment_reference

#         return success_response(
#             messages=f"Order created: ID {order.id}, Status: {ORDER_STATUS[order.status]}",
#             data=order_summary,
#             status_code=201
#         )
    
#     except Exception as e:
#         logger.exception(f"Order creation error - {e}")
#         db.session.rollback()
#         return error_response(f"An error occurred: {str(e)}", 500)

# @order_bp.route('/orders', methods=['GET'])
# @jwt_required(optional=True)
# @limiter.limit("10/second")
# @access_required('dev', 'user', 'admin')
# def orders():
#     try:
#         # If not admin/dev, redirect to user-specific endpoint
#         if not (current_user.is_admin or current_user.is_dev):
#             return my_orders(current_user.id)

#         # Admin/dev logic
#         page = request.args.get('page', 1, type=int)
#         page_size = request.args.get('page_size', 5, type=int)
#         status = request.args.get('status')
#         timeframe = request.args.get('timeframe', 'all-time')
        
#         query = Order.query.order_by(desc(Order.created_at))
        
#         # Apply filters
#         if status:
#             query = query.filter(Order.status == status)
        
#         # Apply timeframe
#         now = func.now()
#         if timeframe == 'last-year':
#             query = query.filter(Order.created_at >= now - timedelta(days=365))
#         elif timeframe == 'last-3-months':
#             query = query.filter(Order.created_at >= now - timedelta(days=90))
#         elif timeframe == 'last-30-days':
#             query = query.filter(Order.created_at >= now - timedelta(days=30))
#         elif timeframe == 'last-week':
#             query = query.filter(Order.created_at >= now - timedelta(days=7))
        
#         orders_paginated = query.paginate(page=page, per_page=page_size, error_out=False)
        
#         data = PageSerializer(
#             pagination_obj=orders_paginated,
#             resource_name="orders",
#             include_order_items=True,
#             include_users=True
#         ).get_data()
        
#         return success_response("Orders fetched successfully", data=data)
    
#     except Exception as e:
#         traceback.print_exception(e)
#         db.session.rollback()
#         return error_response(f"An error occurred: {str(e)}", 500)


# @order_bp.route('/orders', methods=['GET'])
# @jwt_required(optional=True)
# @limiter.limit("10/second")
# @access_required('dev', 'user', 'admin')
# def orders():
#     try:
#         page = request.args.get('page', 1, type=int)
#         page_size = request.args.get('page_size', 5, type=int)
#         status = request.args.get('status')
#         timeframe = request.args.get('timeframe', 'all-time')

#         # ✅ Check user role
#         if current_user.is_admin or current_user.is_dev:
#             query = Order.query.order_by(desc(Order.created_at))
#         else:
#             # ✅ Regular users only see their own orders
#             query = Order.query.filter(Order.user_id == current_user.id).order_by(desc(Order.created_at))

#         # Apply filters
#         if status:
#             query = query.filter(Order.status == status)

#         now = func.now()
#         if timeframe == 'last-year':
#             query = query.filter(Order.created_at >= now - timedelta(days=365))
#         elif timeframe == 'last-3-months':
#             query = query.filter(Order.created_at >= now - timedelta(days=90))
#         elif timeframe == 'last-30-days':
#             query = query.filter(Order.created_at >= now - timedelta(days=30))
#         elif timeframe == 'last-week':
#             query = query.filter(Order.created_at >= now - timedelta(days=7))

#         orders_paginated = query.paginate(page=page, per_page=page_size, error_out=False)

#         data = PageSerializer(
#             pagination_obj=orders_paginated,
#             resource_name="orders",
#             include_order_items=True,
#             include_users=True
#         ).get_data()

#         return success_response("Orders fetched successfully", data=data)

#     except Exception as e:
#         traceback.print_exception(e)
#         db.session.rollback()
#         return error_response(f"An error occurred: {str(e)}", 500)

# @order_bp.route('/orders/<int:user_id>/user', methods=['GET'])
# @jwt_required()
# @limiter.limit("10/second")
# def my_orders(user_id):
#     try:
#         # Check permissions
#         if not current_user.is_admin and user_id != current_user.id:
#             return error_response("Permission denied.", 403)
        
#         # Get query parameters
#         page = request.args.get('page', 1, type=int)
#         page_size = request.args.get('page_size', 5, type=int)
#         status = request.args.get('status', type=str)
#         timeframe = request.args.get('timeframe', 'all-time', type=str)
        
#         # Base query
#         query = Order.query.filter_by(user_id=user_id).order_by(desc(Order.created_at))
        
#         # Apply status filter if provided
#         if status and status.lower() != 'all':
#             query = query.filter(Order.status.ilike(f'%{status}%'))
        
#         # Apply timeframe filter
#         # now = datetime.utcnow()
#         now = datetime.now(datetime.timezone.utc)
#         if timeframe == 'last-year':
#             query = query.filter(Order.created_at >= now - timedelta(days=365))
#         elif timeframe == 'last-3-months':
#             query = query.filter(Order.created_at >= now - timedelta(days=90))
#         elif timeframe == 'last-30-days':
#             query = query.filter(Order.created_at >= now - timedelta(days=30))
#         elif timeframe == 'last-week':
#             query = query.filter(Order.created_at >= now - timedelta(days=7))
        
#         # Paginate results
#         orders_paginated = query.paginate(page=page, per_page=page_size, error_out=False)
        
#         # Serialize response
#         data = PageSerializer(
#             pagination_obj=orders_paginated, 
#             resource_name="orders", 
#             include_order_items=True
#         ).get_data()
        
#         return success_response("Orders fetched successfully", data=data)
    
#     except Exception as e:
#         db.session.rollback()
#         return error_response(f"An error occurred: {str(e)}", 500)

def query_orders(base_query, status=None, timeframe="all-time", page=1, page_size=5):
    # Apply status
    if status:
        base_query = base_query.filter(Order.status == status)

    # Apply timeframe
    now = datetime.now(timezone.utc)
    if timeframe == 'last-year':
        base_query = base_query.filter(Order.created_at >= now - timedelta(days=365))
    elif timeframe == 'last-3-months':
        base_query = base_query.filter(Order.created_at >= now - timedelta(days=90))
    elif timeframe == 'last-30-days':
        base_query = base_query.filter(Order.created_at >= now - timedelta(days=30))
    elif timeframe == 'last-week':
        base_query = base_query.filter(Order.created_at >= now - timedelta(days=7))

    return base_query.paginate(page=page, per_page=page_size, error_out=False)

@order_bp.route('/orders', methods=['GET'])
@jwt_required()
@access_required('dev', 'admin')
@limiter.exempt
def all_orders():
    try:
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 5, type=int)
        status = request.args.get('status')
        timeframe = request.args.get('timeframe', 'all-time')

        orders_paginated = query_orders(Order.query.order_by(desc(Order.created_at)), status, timeframe, page, page_size)

        data = PageSerializer(orders_paginated, resource_name="orders", include_order_items=True, include_users=True).get_data()
        return success_response("Orders fetched successfully", data=data)

    except Exception as e:
        traceback.print_exception(e)
        db.session.rollback()
        return error_response(f"An error occurred: {str(e)}", 500)


@order_bp.route('/orders/me', methods=['GET'])
@jwt_required()
@limiter.exempt
def my_orders():
    try:
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 5, type=int)
        status = request.args.get('status')
        timeframe = request.args.get('timeframe', 'all-time')

        base_query = Order.query.filter_by(user_id=current_user.id).order_by(desc(Order.created_at))
        orders_paginated = query_orders(base_query, status, timeframe, page, page_size)

        data = PageSerializer(orders_paginated, resource_name="orders", include_order_items=True).get_data()
        return success_response("Orders fetched successfully", data=data)

    except Exception as e:
        traceback.print_exception(e)
        db.session.rollback()
        return error_response(f"An error occurred: {str(e)}", 500)



@order_bp.route('/orders/<order_id>', methods=['GET'])
@jwt_required()
@limiter.limit("10/second")
def order_details(order_id):
    try:
        order = Order.query.get_or_404(order_id)
        
        # Check permissions
        if order.user_id != current_user.id and not current_user.is_admin:
            return error_response('Access denied', 403)
        
        return success_response(
            f"Order {order_id} fetched successfully", 
            data=order.get_summary(include_order_items=True, include_address=True)
        )
    except Exception as e:
        db.session.rollback()
        return error_response(f"An error occurred: {str(e)}", 500)

# @order_bp.route('/orders/<int:order_id>', methods=['PUT'])
# @jwt_required()
# @limiter.limit("10/second")
# def update_order(order_id):
#     try:
#         # Validate content type
#         if request.content_type not in ['application/json', 'multipart/form-data']:
#             return error_response("Content-Type must be application/json or multipart/form-data", 400)
        
#         # Get order
#         order = Order.query.get_or_404(order_id)
        
#         # Check permissions
#         if order.user_id != current_user.id and not current_user.is_admin:
#             return error_response('Permission denied', 403)
        
#         # Get data based on content type
#         data = request.get_json() if request.content_type == 'application/json' else request.form.to_dict()
        
#         # Validate data against schema
#         try:
#             validate(instance=data, schema=order_schema)
#         except ValidationError as e:
#             return error_response(f"Validation error: {e.message}", 400)
        
#         # Update order status if provided
#         if 'status' in data:
#             if current_user.is_admin:  # Only admin can change status
#                 order.status = data['status']
#             else:
#                 return error_response('Only admins can update order status', 403)
        
#         # Update address if provided
#         if 'address_id' in data:
#             address = Address.query.filter_by(id=data['address_id']).first()
#             if not address or (address.user_id and address.user_id != current_user.id):
#                 return error_response('Invalid address', 403)
#             order.address_id = data['address_id']
        
#         # Commit changes
#         db.session.commit()
        
#         return success_response(
#             "Order updated successfully", 
#             data=order.get_summary(include_order_items=True)
#         )
    
#     except Exception as e:
#         db.session.rollback()
#         return error_response(f"An error occurred: {str(e)}", 500)


@order_bp.route('/orders/<int:order_id>', methods=['PUT'])
@jwt_required()
@limiter.limit("10/second")
def update_order(order_id):
    try:
        # Validate content type
        if request.content_type not in ['application/json', 'multipart/form-data']:
            return error_response("Content-Type must be application/json or multipart/form-data", 400)
        
        # Get order
        order = Order.query.get_or_404(order_id)
        
        # Check permissions
        if order.user_id != current_user.id and not current_user.is_admin:
            return error_response('Permission denied', 403)
        
        # Get data based on content type
        data = request.get_json() if request.content_type == 'application/json' else request.form.to_dict()
        
        print(f'Update order {order_id} data:', data)
        
        # Validate data against update schema
        try:
            validate(instance=data, schema=order_update_schema)
        except ValidationError as e:
            print(f"Validation error: {e.message}")
            return error_response(f"Validation error: {e.message}", 400)
        
        # Check if order can be updated based on current status
        non_updatable_statuses = ['shipped', 'delivered', 'cancelled']
        if order.status in non_updatable_statuses and not current_user.is_admin:
            return error_response(f'Orders with status "{order.status}" cannot be updated', 400)
        
        # Track what fields are being updated
        updated_fields = []
        
        # Update order status if provided (admin only for certain transitions)
        if 'status' in data:
            new_status = data['status']
            
            # Define status transition rules
            allowed_transitions = {
                'pending': ['confirmed', 'cancelled'],
                'confirmed': ['processing', 'cancelled'],
                'processing': ['shipped', 'cancelled'],
                'shipped': ['delivered'],
                'delivered': [],  # Final state
                'cancelled': []   # Final state
            }
            
            if current_user.is_admin:
                # Admins can make any valid transition
                if new_status in allowed_transitions.get(order.status, []) or new_status == order.status:
                    order.status = new_status
                    updated_fields.append('status')
                else:
                    return error_response(f'Invalid status transition from "{order.status}" to "{new_status}"', 400)
            else:
                # Regular users can only cancel pending/confirmed orders
                if order.status in ['pending', 'confirmed'] and new_status == 'cancelled':
                    order.status = new_status
                    updated_fields.append('status')
                else:
                    return error_response('You can only cancel pending or confirmed orders', 403)
        
        # Update delivery option if provided (only for pending orders)
        if 'delivery_option' in data:
            if order.status != 'pending':
                return error_response('Delivery option can only be changed for pending orders', 400)
            
            new_delivery_option = data['delivery_option']
            if new_delivery_option != order.delivery_option:
                order.delivery_option = new_delivery_option
                updated_fields.append('delivery_option')
                
                # Clear incompatible fields when switching delivery options
                if new_delivery_option == 'pickup':
                    order.delivery_date = None
                    order.delivery_time_slot = None
                    updated_fields.extend(['delivery_date', 'delivery_time_slot'])
                else:  # delivery
                    order.store_id = None
                    updated_fields.append('store_id')
        
        # Update address if provided
        if 'address_id' in data:
            if order.status not in ['pending', 'confirmed']:
                return error_response('Address can only be changed for pending or confirmed orders', 400)
                
            new_address_id = data['address_id']
            if new_address_id != order.address_id:
                address = Address.query.filter_by(id=new_address_id).first()
                if not address:
                    return error_response('Address not found', 404)
                    
                # Check address ownership (unless admin)
                if address.user_id and address.user_id != current_user.id and not current_user.is_admin:
                    return error_response('Invalid address access', 403)
                    
                order.address_id = new_address_id
                updated_fields.append('address_id')
        
        # Update store for pickup orders
        if 'store_id' in data:
            if order.delivery_option != 'pickup':
                return error_response('Store can only be set for pickup orders', 400)
            if order.status not in ['pending', 'confirmed']:
                return error_response('Store can only be changed for pending or confirmed orders', 400)
                
            new_store_id = data['store_id']
            if new_store_id != order.store_id:
                if new_store_id:
                    store = Store.query.filter_by(id=new_store_id).first()
                    if not store:
                        return error_response('Store not found', 404)
                        
                order.store_id = new_store_id
                updated_fields.append('store_id')
        
        # Update delivery schedule for delivery orders
        if 'delivery_date' in data or 'delivery_time_slot' in data:
            if order.delivery_option != 'delivery':
                return error_response('Delivery schedule can only be set for delivery orders', 400)
            if order.status not in ['pending', 'confirmed']:
                return error_response('Delivery schedule can only be changed for pending or confirmed orders', 400)
                
            if 'delivery_date' in data:
                new_date = data['delivery_date']
                if new_date != order.delivery_date:
                    # Validate date is in the future
                    if new_date:
                        delivery_date = datetime.strptime(new_date, '%Y-%m-%d').date()
                        if delivery_date < datetime.now().date():
                            return error_response('Delivery date cannot be in the past', 400)
                    
                    order.delivery_date = new_date
                    updated_fields.append('delivery_date')
            
            if 'delivery_time_slot' in data:
                new_time_slot = data['delivery_time_slot']
                if new_time_slot != order.delivery_time_slot:
                    order.delivery_time_slot = new_time_slot
                    updated_fields.append('delivery_time_slot')
        
        # Update payment method (only for pending orders with pending payment)
        if 'payment_method' in data:
            if order.status != 'pending' or order.payment_status != 'pending':
                return error_response('Payment method can only be changed for pending orders with pending payment', 400)
                
            new_payment_method = data['payment_method']
            if new_payment_method != order.payment_method:
                order.payment_method = new_payment_method
                updated_fields.append('payment_method')
        
        # Update payment status (admin only)
        if 'payment_status' in data:
            if not current_user.is_admin:
                return error_response('Only admins can update payment status', 403)
                
            new_payment_status = data['payment_status']
            if new_payment_status != order.payment_status:
                order.payment_status = new_payment_status
                updated_fields.append('payment_status')
        
        # Update customer contact info (only for pending orders)
        if 'customer_email' in data:
            if order.status not in ['pending', 'confirmed']:
                return error_response('Customer email can only be changed for pending or confirmed orders', 400)
                
            new_email = data['customer_email']
            if new_email != order.customer_email:
                order.customer_email = new_email
                updated_fields.append('customer_email')
        
        if 'customer_phone' in data:
            if order.status not in ['pending', 'confirmed']:
                return error_response('Customer phone can only be changed for pending or confirmed orders', 400)
                
            new_phone = data['customer_phone']
            if new_phone != order.customer_phone:
                order.customer_phone = new_phone
                updated_fields.append('customer_phone')
        
        # Update tracking number (admin only)
        if 'tracking_number' in data:
            if not current_user.is_admin:
                return error_response('Only admins can update tracking number', 403)
                
            new_tracking = data['tracking_number']
            if new_tracking != order.tracking_number:
                order.tracking_number = new_tracking
                updated_fields.append('tracking_number')
        
        # Add notes (admin only)
        if 'notes' in data:
            if not current_user.is_admin:
                return error_response('Only admins can add notes', 403)
                
            # Assuming you have a notes field in your Order model
            order.notes = data['notes']
            updated_fields.append('notes')
        
        # Check if any fields were actually updated
        if not updated_fields:
            return success_response(
                "No changes detected", 
                data=order.get_summary(include_order_items=True, include_address=True)
            )
        
        # Update the updated_at timestamp
        order.updated_at = datetime.utcnow()
        
        # Commit changes
        db.session.commit()
        
        print(f"Order {order_id} updated successfully. Fields: {updated_fields}")
        
        return success_response(
            f"Order updated successfully. Updated fields: {', '.join(updated_fields)}", 
            data=order.get_summary(include_order_items=True, include_address=True)
        )
    
    except Exception as e:
        print(f"Order update error: {str(e)}")
        traceback.print_exc()
        db.session.rollback()
        return error_response(f"An error occurred: {str(e)}", 500)
    
@order_bp.route('/orders/<int:order_id>', methods=['DELETE'])
@jwt_required()
@limiter.limit("10/second")
def delete_order(order_id):
    try:
        order = Order.query.get_or_404(order_id)
        
        # Check permissions
        if order.user_id != current_user.id and not current_user.is_admin:
            return error_response('Permission denied', 403)
        
        # Delete order items first
        OrderItem.query.filter_by(order_id=order_id).delete()
        
        # Delete order
        db.session.delete(order)
        db.session.commit()
        
        return success_response("Order deleted successfully")
    
    except Exception as e:
        db.session.rollback()
        return error_response(f"An error occurred: {str(e)}", 500)