# # Complete Backend Payment Routes - Enhanced

# import json
# import requests
# import traceback
# from datetime import datetime, timezone
# from flask import request, current_app
# from flask_jwt_extended import current_user, jwt_required
# from web.apis import api_bp as payment_bp
# from web.apis.models.orders import Order
# from web.apis.models.payments import Payment
# from web.apis.models.plans import Subscription
# from web.apis.payments.verify import get_success_page_data
# from web.apis.payments.verify.flutterwave import verify_flutterwave_payment
# from web.apis.payments.verify.opay import verify_opay_payment
# from web.apis.payments.verify.paypal import verify_paypal_payment
# from web.apis.payments.verify.paystack import verify_paystack_payment
# from web.apis.utils.serializers import error_response, success_response
# from web.extensions import limiter, db


# @payment_bp.route('/payments/verify', methods=['POST'])
# @jwt_required(optional=True)
# @limiter.exempt
# def verify_payment():
#     """
#     Unified payment verification endpoint for orders, subscriptions, and other payment types
#     """
#     try:
#         data = request.get_json()
#         if not data:
#             return error_response('No data provided', status_code=400)
        
#         print(f"verification data - {data}")
#         # Extract common parameters
#         payment_method = data.get('paymentMethod')
#         transaction_id = data.get('transactionId')
#         payment_reference = data.get('paymentReference')
#         order_id = data.get('orderId')
#         subscription_id = data.get('subscriptionId')
        
#         # Validate required parameters
#         if not payment_method or not transaction_id:
#             return error_response('Missing required payment verification parameters (paymentMethod, transactionId)', status_code=400)
        
#         # For subscriptions, paymentReference might not be provided - we can get it from the subscription
#         if subscription_id and not payment_reference:
#             subscription = Subscription.query.get(subscription_id)
#             if subscription and subscription.payments:
#                 payment_reference = subscription.payments.reference_id
        
#         # For orders, paymentReference is required
#         if order_id and not payment_reference:
#             return error_response('Missing paymentReference for order verification', status_code=400)
        
#         # Must have either order_id or subscription_id (or other payment types in future)
#         if not any([order_id, subscription_id]):
#             return error_response('Missing orderId or subscriptionId', status_code=400)
        
#         # Handle subscription verification
#         if subscription_id:
#             return handle_subscription_verification(
#                 subscription_id, payment_reference, payment_method, 
#                 transaction_id, data
#             )
        
#         # Handle order verification
#         elif order_id:
#             return handle_order_verification(
#                 order_id, payment_reference, payment_method, 
#                 transaction_id, data
#             )
            
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f'Payment verification failed: {str(e)}', status_code=500)


# def handle_subscription_verification(subscription_id, payment_reference, payment_method, transaction_id, request_data):
#     """Handle subscription payment verification"""
#     try:
#         # Get subscription record
#         subscription = Subscription.query.get(subscription_id)
#         if not subscription:
#             return error_response('Subscription not found', status_code=404)
            
#         # Verify user authorization
#         if current_user.id != subscription.user_id and not current_user.is_admin():
#             return error_response('Unauthorized access to subscription', status_code=403)
        
#         # Check if payment already exists and is successful
#         existing_payment = subscription.payments
#         if existing_payment and existing_payment.status == 1:  # 1 = succeeded
#             return success_response(
#                 messages='Payment already verified',
#                 data={
#                     'type': 'subscription',
#                     'subscription': subscription.get_summary(),
#                     'payment': existing_payment.get_summary()
#                 }
#             )
        
#         # Verify payment directly with gateway and create record only on success
#         return verify_subscription_payment_and_create_record(
#             subscription, transaction_id, payment_method, request_data, payment_reference
#         )
        
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f'Subscription verification failed: {str(e)}', status_code=500)


# def handle_order_verification(order_id, payment_reference, payment_method, transaction_id, request_data):
#     """Handle order payment verification"""
#     try:
#         # Get order record first
#         order = Order.query.get(order_id)
#         if not order:
#             return error_response('Order not found', status_code=404)
        
#         # Verify user authorization
#         if order.user_id != current_user.id and not current_user.is_admin():
#             return error_response('Unauthorized access to order', status_code=403)
        
#         # Get or create payment record
#         payment = Payment.query.filter_by(reference_id=payment_reference).first()
#         if not payment:
#             # Create payment record if missing
#             payment = create_order_payment_record(order, payment_reference, request_data)
#             if not payment:
#                 return error_response('Failed to create payment record for order', status_code=500)
        
#         # Verify payment belongs to this order
#         if payment.order_id != order.id:
#             return error_response('Payment record does not belong to this order', status_code=400)
        
#         # Prevent duplicate verification
#         if payment.status == 1:  # 1 = succeeded
#             return success_response(
#                 messages='Payment already verified',
#                 data=get_success_page_data(order, payment)
#             )

#         # Verify based on payment method using existing verification functions
#         if payment_method == 'paypal':
#             return verify_paypal_payment(payment, transaction_id)
#         elif payment_method == 'paystack':
#             return verify_paystack_payment(payment, transaction_id)
#         elif payment_method == 'flutterwave':
#             return verify_flutterwave_payment(payment, transaction_id)
#         elif payment_method == 'opay':
#             return verify_opay_payment(payment, transaction_id, order)
#         else:
#             return error_response('Unsupported payment method', status_code=400)
            
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f'Order verification failed: {str(e)}', status_code=500)


# def create_subscription_payment_record(subscription, payment_reference, request_data):
#     """Create payment record for subscription if missing"""
#     try:
#         # Generate payment reference if not provided
#         if not payment_reference:
#             payment_reference = f"SUB_{subscription.id}_{int(datetime.now().timestamp())}"
        
#         # Extract additional payment info from request
#         payment_method = request_data.get('paymentMethod', '')
#         amount = getattr(subscription.plan, 'amount', 0) if hasattr(subscription, 'plan') else 0
#         currency = request_data.get('currency', 'NGN')
        
#         payment = Payment(
#             reference_id=payment_reference,
#             amount=amount,
#             currency=currency,
#             payment_method=payment_method,
#             status=2,  # Pending
#             subscription_id=subscription.id,
#             user_id=subscription.user_id,
#             created_at=datetime.now(timezone.utc),
#             updated_at=datetime.now(timezone.utc)
#         )
        
#         db.session.add(payment)
#         db.session.commit()
        
#         # Update subscription relationship
#         subscription.payments = payment
#         db.session.commit()
        
#         print(f"Created payment record for subscription {subscription.id}: {payment_reference}")
#         return payment
        
#     except Exception as e:
#         db.session.rollback()
#         traceback.print_exc()
#         print(f"Failed to create payment record for subscription {subscription.id}: {str(e)}")
#         return None


# def create_order_payment_record(order, payment_reference, request_data):
#     """Create payment record for order if missing"""
#     try:
#         # Generate payment reference if not provided
#         if not payment_reference:
#             payment_reference = f"ORD_{order.id}_{int(datetime.now().timestamp())}"
        
#         # Extract additional payment info from request
#         payment_method = request_data.get('paymentMethod', '')
#         amount = getattr(order, 'total_amount', 0) or getattr(order, 'amount', 0)
#         currency = request_data.get('currency', 'NGN')
        
#         payment = Payment(
#             reference_id=payment_reference,
#             amount=amount,
#             currency=currency,
#             payment_method=payment_method,
#             status=2,  # Pending
#             order_id=order.id,
#             user_id=order.user_id,
#             created_at=datetime.now(timezone.utc),
#             updated_at=datetime.now(timezone.utc)
#         )
        
#         db.session.add(payment)
#         db.session.commit()
        
#         print(f"Created payment record for order {order.id}: {payment_reference}")
#         return payment
        
#     except Exception as e:
#         db.session.rollback()
#         traceback.print_exc()
#         print(f"Failed to create payment record for order {order.id}: {str(e)}")
#         return None


# def verify_subscription_payment_and_create_record(subscription, transaction_id, payment_method, request_data, payment_reference=None):
#     """Verify subscription payment and create record only on success"""
#     try:
#         if payment_method == 'paystack':
#             return verify_paystack_subscription_and_create(subscription, transaction_id, request_data, payment_reference)
#         elif payment_method == 'flutterwave':
#             return verify_flutterwave_subscription_and_create(subscription, transaction_id, request_data, payment_reference)
#         elif payment_method == 'paypal':
#             return verify_paypal_subscription_and_create(subscription, transaction_id, request_data, payment_reference)
#         elif payment_method == 'opay':
#             return verify_opay_subscription_and_create(subscription, transaction_id, request_data, payment_reference)
#         else:
#             return error_response('Unsupported payment method for subscriptions', status_code=400)
            
#     except Exception as e:
#         db.session.rollback()
#         traceback.print_exc()
#         return error_response(f'Subscription payment verification failed: {str(e)}', status_code=500)


# def verify_paystack_subscription_and_create(subscription, transaction_id, request_data, payment_reference=None):
#     """Verify Paystack subscription payment and create record on success"""
#     try:
#         verification_url = f"https://api.paystack.co/transaction/verify/{transaction_id}"
#         headers = {"Authorization": f"Bearer {current_app.config['PAYSTACK_SECRET_KEY']}"}
#         response = requests.get(verification_url, headers=headers)
        
#         if response.status_code == 200:
#             data = response.json()
#             if data['data']['status'] == 'success':
#                 # Generate payment reference if not provided
#                 if not payment_reference:
#                     payment_reference = f"SUB_{subscription.id}_{transaction_id}_{int(datetime.now().timestamp())}"
                
#                 # Create payment record on successful verification
#                 amount = getattr(subscription.plan, 'amount', 0) if hasattr(subscription, 'plan') else 0
#                 currency = request_data.get('currency', 'NGN')
                
#                 payment = Payment(
#                     reference_id=payment_reference,
#                     amount=amount,
#                     currency=currency,
#                     payment_method='paystack',
#                     status=1,  # Success
#                     meta_data=json.dumps(data['data']),
#                     transaction_id=transaction_id,
#                     subscription_id=subscription.id,
#                     user_id=subscription.user_id,
#                     created_at=datetime.now(timezone.utc),
#                     updated_at=datetime.now(timezone.utc)
#                 )
                
#                 payment = Payment(
#                     user_id=current_user.id,
#                     order_id=order.id,
#                     amount=order.total_amount,  # Use calculated total from order
#                     currency=data.get('currency', 'NGN'),
#                     gateway=data.get('gateway', data['payment_method']),
#                     status=0,  # pending status
#                     reference_id=payment_reference,
#                     is_locked=data.get('is_payment_locked'),
#                     lock_reason=data.get('lock_reason'),
#                 )
                
#                 db.session.add(payment)
                
#                 # Activate subscription
#                 subscription.status = 'active'
#                 subscription.start_date = datetime.now(timezone.utc)
#                 subscription.updated_at = datetime.now(timezone.utc)
                
#                 db.session.commit()
                
#                 return success_response(
#                     messages='Subscription payment verified successfully',
#                     data={
#                         'type': 'subscription',
#                         'subscription': subscription.get_summary(),
#                         'payment': payment.get_summary()
#                     }
#                 )
#             else:
#                 return error_response(f"Payment failed: {data['data'].get('gateway_response', 'Payment unsuccessful')}", status_code=400)
#         else:
#             return error_response("Paystack verification failed", status_code=400)
            
#     except Exception as e:
#         db.session.rollback()
#         raise e


# def verify_flutterwave_subscription_and_create(subscription, transaction_id, request_data, payment_reference=None):
#     """Verify Flutterwave subscription payment and create record on success"""
#     try:
#         verification_url = f"https://api.flutterwave.com/v3/transactions/{transaction_id}/verify"
#         headers = {"Authorization": f"Bearer {current_app.config['FLUTTERWAVE_SECRET_KEY']}"}
        
#         response = requests.get(verification_url, headers=headers)
#         if response.status_code == 200:
#             data = response.json()
#             if data['status'] == 'success' and data['data']['status'] == 'successful':
#                 # Generate payment reference if not provided
#                 if not payment_reference:
#                     payment_reference = f"SUB_{subscription.id}_{transaction_id}_{int(datetime.now().timestamp())}"
                
#                 # Create payment record on successful verification
#                 amount = getattr(subscription.plan, 'amount', 0) if hasattr(subscription, 'plan') else 0
#                 currency = request_data.get('currency', 'NGN')
                
#                 payment = Payment(
#                     reference_id=payment_reference,
#                     amount=amount,
#                     currency=currency,
#                     payment_method='flutterwave',
#                     status=1,  # Success
#                     gateway_response=json.dumps(data['data']),
#                     transaction_id=transaction_id,
#                     subscription_id=subscription.id,
#                     user_id=subscription.user_id,
#                     created_at=datetime.now(timezone.utc),
#                     updated_at=datetime.now(timezone.utc)
#                 )
                
#                 db.session.add(payment)
                
#                 # Activate subscription
#                 subscription.status = 'active'
#                 subscription.start_date = datetime.now(timezone.utc)
#                 subscription.updated_at = datetime.now(timezone.utc)
                
#                 db.session.commit()
                
#                 return success_response(
#                     messages='Subscription payment verified successfully',
#                     data={
#                         'type': 'subscription',
#                         'subscription': subscription.get_summary(),
#                         'payment': payment.get_summary()
#                     }
#                 )
#             else:
#                 return error_response(f"Payment failed: {data['data'].get('processor_response', 'Payment unsuccessful')}", status_code=400)
#         else:
#             return error_response("Flutterwave verification failed", status_code=400)
            
#     except Exception as e:
#         db.session.rollback()
#         raise e


# def verify_paypal_subscription_and_create(subscription, transaction_id, request_data, payment_reference=None):
#     """Verify PayPal subscription payment and create record on success"""
#     try:
#         verification_url = f"https://api.paypal.com/v2/payments/payment/{transaction_id}"
#         headers = {
#             "Content-Type": "application/json",
#             "Authorization": f"Bearer {current_app.config['PAYPAL_ACCESS_TOKEN']}"
#         }
        
#         response = requests.get(verification_url, headers=headers)
#         if response.status_code == 200:
#             data = response.json()
#             if data['state'] == 'approved':
#                 # Generate payment reference if not provided
#                 if not payment_reference:
#                     payment_reference = f"SUB_{subscription.id}_{transaction_id}_{int(datetime.now().timestamp())}"
                
#                 # Create payment record on successful verification
#                 amount = getattr(subscription.plan, 'amount', 0) if hasattr(subscription, 'plan') else 0
#                 currency = request_data.get('currency', 'USD')
                
#                 payment = Payment(
#                     reference_id=payment_reference,
#                     amount=amount,
#                     currency=currency,
#                     payment_method='paypal',
#                     status=1,  # Success
#                     gateway_response=json.dumps(data),
#                     transaction_id=transaction_id,
#                     subscription_id=subscription.id,
#                     user_id=subscription.user_id,
#                     created_at=datetime.now(timezone.utc),
#                     updated_at=datetime.now(timezone.utc)
#                 )
                
#                 db.session.add(payment)
                
#                 # Activate subscription
#                 subscription.status = 'active'
#                 subscription.start_date = datetime.now(timezone.utc)
#                 subscription.updated_at = datetime.now(timezone.utc)
                
#                 db.session.commit()
                
#                 return success_response(
#                     messages='Subscription payment verified successfully',
#                     data={
#                         'type': 'subscription',
#                         'subscription': subscription.get_summary(),
#                         'payment': payment.get_summary()
#                     }
#                 )
#             else:
#                 return error_response(f"PayPal payment failed: {data.get('failure_reason', 'Unknown error')}", status_code=400)
#         else:
#             return error_response("PayPal verification failed", status_code=400)
            
#     except Exception as e:
#         db.session.rollback()
#         raise e


# def verify_opay_subscription_and_create(subscription, transaction_id, request_data, payment_reference=None):
#     """Verify OPay subscription payment and create record on success"""
#     try:
#         # Generate payment reference if not provided (needed for OPay verification)
#         if not payment_reference:
#             payment_reference = f"SUB_{subscription.id}_{transaction_id}_{int(datetime.now().timestamp())}"
        
#         verification_url = "https://payapi.opaycheckout.com/api/v1/international/transaction/status"
#         headers = {
#             "Authorization": f"Bearer {current_app.config['OPAY_SECRET_KEY']}",
#             "Content-Type": "application/json"
#         }
#         payload = {
#             "orderNo": payment_reference,
#             "reference": transaction_id
#         }
        
#         response = requests.post(verification_url, json=payload, headers=headers)
#         if response.status_code == 200:
#             data = response.json()
#             if data['code'] == '00000' and data['data']['status'] == 'SUCCESS':
#                 # Create payment record on successful verification
#                 amount = getattr(subscription.plan, 'amount', 0) if hasattr(subscription, 'plan') else 0
#                 currency = request_data.get('currency', 'NGN')
                
#                 payment = Payment(
#                     reference_id=payment_reference,
#                     amount=amount,
#                     currency=currency,
#                     payment_method='opay',
#                     status=1,  # Success
#                     gateway_response=json.dumps(data['data']),
#                     transaction_id=transaction_id,
#                     subscription_id=subscription.id,
#                     user_id=subscription.user_id,
#                     created_at=datetime.now(timezone.utc),
#                     updated_at=datetime.now(timezone.utc)
#                 )
                
#                 db.session.add(payment)
                
#                 # Activate subscription
#                 subscription.status = 'active'
#                 subscription.start_date = datetime.now(timezone.utc)
#                 subscription.updated_at = datetime.now(timezone.utc)
                
#                 db.session.commit()
                
#                 return success_response(
#                     messages='Subscription payment verified successfully',
#                     data={
#                         'type': 'subscription',
#                         'subscription': subscription.get_summary(),
#                         'payment': payment.get_summary()
#                     }
#                 )
#             else:
#                 return error_response(f"OPay payment failed: {data.get('message', 'Unknown error')}", status_code=400)
#         else:
#             return error_response("OPay verification failed", status_code=400)
            
#     except Exception as e:
#         db.session.rollback()
#         raise e


# # Additional utility endpoint for checking payment status
# @payment_bp.route('/payments/status/<payment_reference>', methods=['GET'])
# @jwt_required()
# @limiter.limit("10 per minute")
# def get_payment_status(payment_reference):
#     """Get payment status by reference"""
#     try:        
#         payment = Payment.query.filter_by(reference_id=payment_reference).first()
#         if not payment:
#             return error_response('Payment not found', status_code=404)
        
#         # Check if user has access to this payment
#         if payment.order:
#             if payment.order.user_id != current_user.id and not current_user.is_admin():
#                 return error_response('Unauthorized access', status_code=403)
#         elif payment.subscription:
#             if payment.subscription.user_id != current_user.id and not current_user.is_admin():
#                 return error_response('Unauthorized access', status_code=403)
        
#         return success_response(
#             messages='Payment status retrieved',
#             data={
#                 'payment': payment.get_summary(),
#                 'status_text': get_payment_status_text(payment.status)
#             }
#         )
        
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f'Failed to get payment status: {str(e)}', status_code=500)


# def get_payment_status_text(status_code):
#     """Convert payment status code to readable text"""
#     status_map = {
#         0: 'Failed',
#         1: 'Success',
#         2: 'Pending',
#         3: 'Cancelled',
#         4: 'Refunded'
#     }
#     return status_map.get(status_code, 'Unknown')


# # Additional endpoint for creating payment records manually if needed
# @payment_bp.route('/payments/create-record', methods=['POST'])
# @jwt_required()
# @limiter.limit("5 per minute")
# def create_payment_record():
#     """Create payment record manually - for admin use or recovery scenarios"""
#     try:
#         if not current_user.is_admin():
#             return error_response('Admin access required', status_code=403)
            
#         data = request.get_json()
#         if not data:
#             return error_response('No data provided', status_code=400)
            
#         order_id = data.get('orderId')
#         subscription_id = data.get('subscriptionId')
#         payment_reference = data.get('paymentReference')
        
#         if not payment_reference:
#             return error_response('paymentReference is required', status_code=400)
        
#         if not any([order_id, subscription_id]):
#             return error_response('Either orderId or subscriptionId is required', status_code=400)
        
#         # Check if payment record already exists
#         existing_payment = Payment.query.filter_by(reference_id=payment_reference).first()
#         if existing_payment:
#             return error_response('Payment record already exists', status_code=400)
        
#         if order_id:
#             order = Order.query.get(order_id)
#             if not order:
#                 return error_response('Order not found', status_code=404)
                
#             payment = create_order_payment_record(order, payment_reference, data)
#             if payment:
#                 return success_response(
#                     messages='Payment record created for order',
#                     data={'payment': payment.get_summary()}
#                 )
        
#         elif subscription_id:
#             subscription = Subscription.query.get(subscription_id)
#             if not subscription:
#                 return error_response('Subscription not found', status_code=404)
                
#             payment = create_subscription_payment_record(subscription, payment_reference, data)
#             if payment:
#                 return success_response(
#                     messages='Payment record created for subscription',
#                     data={'payment': payment.get_summary()}
#                 )
        
#         return error_response('Failed to create payment record', status_code=500)
        
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f'Failed to create payment record: {str(e)}', status_code=500)
    


# # V2

# # Complete Backend Payment Routes - Fixed

# import json
# import requests
# import traceback
# from datetime import datetime, timezone
# from flask import request, current_app
# from flask_jwt_extended import current_user, jwt_required
# from web.apis import api_bp as payment_bp
# from web.apis.models.orders import Order
# from web.apis.models.payments import Payment
# from web.apis.models.plans import Subscription
# from web.apis.payments.verify import get_success_page_data
# from web.apis.payments.verify.flutterwave import verify_flutterwave_payment
# from web.apis.payments.verify.opay import verify_opay_payment
# from web.apis.payments.verify.paypal import verify_paypal_payment
# from web.apis.payments.verify.paystack import verify_paystack_payment
# from web.apis.utils.serializers import error_response, success_response
# from web.extensions import limiter, db


# @payment_bp.route('/payments/verify', methods=['POST'])
# @jwt_required(optional=True)
# @limiter.exempt
# def verify_payment():
#     """
#     Unified payment verification endpoint for orders, subscriptions, and other payment types
#     """
#     try:
#         data = request.get_json()
#         if not data:
#             return error_response('No data provided', status_code=400)
        
#         print(f"verification data - {data}")
#         # Extract common parameters
#         payment_method = data.get('paymentMethod')
#         transaction_id = data.get('transactionId')
#         payment_reference = data.get('paymentReference')
#         order_id = data.get('orderId')
#         subscription_id = data.get('subscriptionId')
        
#         # Validate required parameters
#         if not payment_method or not transaction_id:
#             return error_response('Missing required payment verification parameters (paymentMethod, transactionId)', status_code=400)
        
#         # For subscriptions, paymentReference might not be provided - we can get it from the subscription
#         if subscription_id and not payment_reference:
#             subscription = Subscription.query.get(subscription_id)
#             if subscription and subscription.payments:
#                 payment_reference = subscription.payments.reference_id
        
#         # For orders, paymentReference is required
#         if order_id and not payment_reference:
#             return error_response('Missing paymentReference for order verification', status_code=400)
        
#         # Must have either order_id or subscription_id (or other payment types in future)
#         if not any([order_id, subscription_id]):
#             return error_response('Missing orderId or subscriptionId', status_code=400)
        
#         # Handle subscription verification
#         if subscription_id:
#             return handle_subscription_verification(
#                 subscription_id, payment_reference, payment_method, 
#                 transaction_id, data
#             )
        
#         # Handle order verification
#         elif order_id:
#             return handle_order_verification(
#                 order_id, payment_reference, payment_method, 
#                 transaction_id, data
#             )
            
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f'Payment verification failed: {str(e)}', status_code=500)


# def handle_subscription_verification(subscription_id, payment_reference, payment_method, transaction_id, request_data):
#     """Handle subscription payment verification"""
#     try:
#         # Get subscription record
#         subscription = Subscription.query.get(subscription_id)
#         if not subscription:
#             return error_response('Subscription not found', status_code=404)
            
#         # Verify user authorization
#         if current_user.id != subscription.user_id and not current_user.is_admin():
#             return error_response('Unauthorized access to subscription', status_code=403)
        
#         # Check if payment already exists and is successful
#         existing_payment = subscription.payments
#         if existing_payment and existing_payment.status == 1:  # 1 = succeeded
#             return success_response(
#                 messages='Payment already verified',
#                 data={
#                     'type': 'subscription',
#                     'subscription': subscription.get_summary(),
#                     'payment': existing_payment.get_summary()
#                 }
#             )
        
#         # Verify payment directly with gateway and create record only on success
#         return verify_subscription_payment_and_create_record(
#             subscription, transaction_id, payment_method, request_data, payment_reference
#         )
        
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f'Subscription verification failed: {str(e)}', status_code=500)


# def handle_order_verification(order_id, payment_reference, payment_method, transaction_id, request_data):
#     """Handle order payment verification"""
#     try:
#         # Get order record first
#         order = Order.query.get(order_id)
#         if not order:
#             return error_response('Order not found', status_code=404)
        
#         # Verify user authorization
#         if order.user_id != current_user.id and not current_user.is_admin():
#             return error_response('Unauthorized access to order', status_code=403)
        
#         # Get or create payment record
#         payment = Payment.query.filter_by(reference_id=payment_reference).first()
#         if not payment:
#             # Create payment record if missing
#             payment = create_order_payment_record(order, payment_reference, request_data)
#             if not payment:
#                 return error_response('Failed to create payment record for order', status_code=500)
        
#         # Verify payment belongs to this order
#         if payment.order_id != order.id:
#             return error_response('Payment record does not belong to this order', status_code=400)
        
#         # Prevent duplicate verification
#         if payment.status == 1:  # 1 = succeeded
#             return success_response(
#                 messages='Payment already verified',
#                 data=get_success_page_data(order, payment)
#             )

#         # Verify based on payment method using existing verification functions
#         if payment_method == 'paypal':
#             return verify_paypal_payment(payment, transaction_id)
#         elif payment_method == 'paystack':
#             return verify_paystack_payment(payment, transaction_id)
#         elif payment_method == 'flutterwave':
#             return verify_flutterwave_payment(payment, transaction_id)
#         elif payment_method == 'opay':
#             return verify_opay_payment(payment, transaction_id, order)
#         else:
#             return error_response('Unsupported payment method', status_code=400)
            
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f'Order verification failed: {str(e)}', status_code=500)


# def create_subscription_payment_record(subscription, payment_reference, request_data):
#     """Create payment record for subscription if missing"""
#     try:
#         # Generate payment reference if not provided
#         if not payment_reference:
#             payment_reference = f"SUB_{subscription.id}_{int(datetime.now().timestamp())}"
        
#         # Extract additional payment info from request
#         payment_method = request_data.get('paymentMethod', '')
#         amount = getattr(subscription.plan, 'amount', 0) if hasattr(subscription, 'plan') else 0
#         currency = request_data.get('currency', 'NGN')
        
#         payment = Payment(
#             reference_id=payment_reference,
#             amount=amount,
#             currency=currency,
#             gateway=payment_method,  # Use gateway instead of payment_method
#             status=2,  # Pending
#             subscription_id=subscription.id,
#             user_id=subscription.user_id,
#             created_at=datetime.now(timezone.utc),
#             updated_at=datetime.now(timezone.utc)
#         )
        
#         db.session.add(payment)
#         db.session.commit()
        
#         # Update subscription relationship
#         subscription.payments = payment
#         db.session.commit()
        
#         print(f"Created payment record for subscription {subscription.id}: {payment_reference}")
#         return payment
        
#     except Exception as e:
#         db.session.rollback()
#         traceback.print_exc()
#         print(f"Failed to create payment record for subscription {subscription.id}: {str(e)}")
#         return None


# def create_order_payment_record(order, payment_reference, request_data):
#     """Create payment record for order if missing"""
#     try:
#         # Generate payment reference if not provided
#         if not payment_reference:
#             payment_reference = f"ORD_{order.id}_{int(datetime.now().timestamp())}"
        
#         # Extract additional payment info from request
#         payment_method = request_data.get('paymentMethod', '')
#         amount = getattr(order, 'total_amount', 0) or getattr(order, 'amount', 0)
#         currency = request_data.get('currency', 'NGN')
        
#         payment = Payment(
#             reference_id=payment_reference,
#             amount=amount,
#             currency=currency,
#             gateway=payment_method,  # Use gateway instead of payment_method
#             status=2,  # Pending
#             order_id=order.id,
#             user_id=order.user_id,
#             created_at=datetime.now(timezone.utc),
#             updated_at=datetime.now(timezone.utc)
#         )
        
#         db.session.add(payment)
#         db.session.commit()
        
#         print(f"Created payment record for order {order.id}: {payment_reference}")
#         return payment
        
#     except Exception as e:
#         db.session.rollback()
#         traceback.print_exc()
#         print(f"Failed to create payment record for order {order.id}: {str(e)}")
#         return None


# def verify_subscription_payment_and_create_record(subscription, transaction_id, payment_method, request_data, payment_reference=None):
#     """Verify subscription payment and create record only on success"""
#     try:
#         if payment_method == 'paystack':
#             return verify_paystack_subscription_and_create(subscription, transaction_id, request_data, payment_reference)
#         elif payment_method == 'flutterwave':
#             return verify_flutterwave_subscription_and_create(subscription, transaction_id, request_data, payment_reference)
#         elif payment_method == 'paypal':
#             return verify_paypal_subscription_and_create(subscription, transaction_id, request_data, payment_reference)
#         elif payment_method == 'opay':
#             return verify_opay_subscription_and_create(subscription, transaction_id, request_data, payment_reference)
#         else:
#             return error_response('Unsupported payment method for subscriptions', status_code=400)
            
#     except Exception as e:
#         db.session.rollback()
#         traceback.print_exc()
#         return error_response(f'Subscription payment verification failed: {str(e)}', status_code=500)


# def verify_paystack_subscription_and_create(subscription, transaction_id, request_data, payment_reference=None):
#     """Verify Paystack subscription payment and create record on success"""
#     try:
#         verification_url = f"https://api.paystack.co/transaction/verify/{transaction_id}"
#         headers = {"Authorization": f"Bearer {current_app.config['PAYSTACK_SECRET_KEY']}"}
#         response = requests.get(verification_url, headers=headers)
        
#         if response.status_code == 200:
#             data = response.json()
#             if data['data']['status'] == 'success':
#                 # Generate payment reference if not provided
#                 if not payment_reference:
#                     payment_reference = f"SUB_{subscription.id}_{transaction_id}_{int(datetime.now().timestamp())}"
                
#                 # Create payment record on successful verification
#                 amount = getattr(subscription.plan, 'amount', 0) if hasattr(subscription, 'plan') else 0
#                 currency = request_data.get('currency', 'NGN')
                
#                 payment = Payment(
#                     reference_id=payment_reference,
#                     amount=amount,
#                     currency=currency,
#                     gateway='paystack',  # Use gateway field instead of payment_method
#                     channel=data['data'].get('channel'),  # Add channel information
#                     status=1,  # Success
#                     meta_data=data['data'],  # Store the response data
#                     transaction_id=transaction_id,
#                     subscription_id=subscription.id,
#                     user_id=subscription.user_id,
#                     created_at=datetime.now(timezone.utc),
#                     updated_at=datetime.now(timezone.utc)
#                 )
                
#                 db.session.add(payment)
                
#                 # Activate subscription
#                 subscription.status = 'active'
#                 subscription.start_date = datetime.now(timezone.utc)
#                 subscription.updated_at = datetime.now(timezone.utc)
                
#                 db.session.commit()
                
#                 return success_response(
#                     messages='Subscription payment verified successfully',
#                     data={
#                         'type': 'subscription',
#                         'subscription': subscription.get_summary(),
#                         'payment': payment.get_summary()
#                     }
#                 )
#             else:
#                 return error_response(f"Payment failed: {data['data'].get('gateway_response', 'Payment unsuccessful')}", status_code=400)
#         else:
#             return error_response("Paystack verification failed", status_code=400)
            
#     except Exception as e:
#         db.session.rollback()
#         raise e


# def verify_flutterwave_subscription_and_create(subscription, transaction_id, request_data, payment_reference=None):
#     """Verify Flutterwave subscription payment and create record on success"""
#     try:
#         verification_url = f"https://api.flutterwave.com/v3/transactions/{transaction_id}/verify"
#         headers = {"Authorization": f"Bearer {current_app.config['FLUTTERWAVE_SECRET_KEY']}"}
        
#         response = requests.get(verification_url, headers=headers)
#         if response.status_code == 200:
#             data = response.json()
#             if data['status'] == 'success' and data['data']['status'] == 'successful':
#                 # Generate payment reference if not provided
#                 if not payment_reference:
#                     payment_reference = f"SUB_{subscription.id}_{transaction_id}_{int(datetime.now().timestamp())}"
                
#                 # Create payment record on successful verification
#                 amount = getattr(subscription.plan, 'amount', 0) if hasattr(subscription, 'plan') else 0
#                 currency = request_data.get('currency', 'NGN')
                
#                 payment = Payment(
#                     reference_id=payment_reference,
#                     amount=amount,
#                     currency=currency,
#                     gateway='flutterwave',  # Use gateway field
#                     channel=data['data'].get('payment_type'),  # Add channel information
#                     status=1,  # Success
#                     meta_data=data['data'],  # Store response data
#                     transaction_id=transaction_id,
#                     subscription_id=subscription.id,
#                     user_id=subscription.user_id,
#                     created_at=datetime.now(timezone.utc),
#                     updated_at=datetime.now(timezone.utc)
#                 )
                
#                 db.session.add(payment)
                
#                 # Activate subscription
#                 subscription.status = 'active'
#                 subscription.start_date = datetime.now(timezone.utc)
#                 subscription.updated_at = datetime.now(timezone.utc)
                
#                 db.session.commit()
                
#                 return success_response(
#                     messages='Subscription payment verified successfully',
#                     data={
#                         'type': 'subscription',
#                         'subscription': subscription.get_summary(),
#                         'payment': payment.get_summary()
#                     }
#                 )
#             else:
#                 return error_response(f"Payment failed: {data['data'].get('processor_response', 'Payment unsuccessful')}", status_code=400)
#         else:
#             return error_response("Flutterwave verification failed", status_code=400)
            
#     except Exception as e:
#         db.session.rollback()
#         raise e


# def verify_paypal_subscription_and_create(subscription, transaction_id, request_data, payment_reference=None):
#     """Verify PayPal subscription payment and create record on success"""
#     try:
#         verification_url = f"https://api.paypal.com/v2/payments/payment/{transaction_id}"
#         headers = {
#             "Content-Type": "application/json",
#             "Authorization": f"Bearer {current_app.config['PAYPAL_ACCESS_TOKEN']}"
#         }
        
#         response = requests.get(verification_url, headers=headers)
#         if response.status_code == 200:
#             data = response.json()
#             if data['state'] == 'approved':
#                 # Generate payment reference if not provided
#                 if not payment_reference:
#                     payment_reference = f"SUB_{subscription.id}_{transaction_id}_{int(datetime.now().timestamp())}"
                
#                 # Create payment record on successful verification
#                 amount = getattr(subscription.plan, 'amount', 0) if hasattr(subscription, 'plan') else 0
#                 currency = request_data.get('currency', 'USD')
                
#                 payment = Payment(
#                     reference_id=payment_reference,
#                     amount=amount,
#                     currency=currency,
#                     gateway='paypal',  # Use gateway field
#                     status=1,  # Success
#                     meta_data=data,  # Store response data
#                     transaction_id=transaction_id,
#                     subscription_id=subscription.id,
#                     user_id=subscription.user_id,
#                     created_at=datetime.now(timezone.utc),
#                     updated_at=datetime.now(timezone.utc)
#                 )
                
#                 db.session.add(payment)
                
#                 # Activate subscription
#                 subscription.status = 'active'
#                 subscription.start_date = datetime.now(timezone.utc)
#                 subscription.updated_at = datetime.now(timezone.utc)
                
#                 db.session.commit()
                
#                 return success_response(
#                     messages='Subscription payment verified successfully',
#                     data={
#                         'type': 'subscription',
#                         'subscription': subscription.get_summary(),
#                         'payment': payment.get_summary()
#                     }
#                 )
#             else:
#                 return error_response(f"PayPal payment failed: {data.get('failure_reason', 'Unknown error')}", status_code=400)
#         else:
#             return error_response("PayPal verification failed", status_code=400)
            
#     except Exception as e:
#         db.session.rollback()
#         raise e


# def verify_opay_subscription_and_create(subscription, transaction_id, request_data, payment_reference=None):
#     """Verify OPay subscription payment and create record on success"""
#     try:
#         # Generate payment reference if not provided (needed for OPay verification)
#         if not payment_reference:
#             payment_reference = f"SUB_{subscription.id}_{transaction_id}_{int(datetime.now().timestamp())}"
        
#         verification_url = "https://payapi.opaycheckout.com/api/v1/international/transaction/status"
#         headers = {
#             "Authorization": f"Bearer {current_app.config['OPAY_SECRET_KEY']}",
#             "Content-Type": "application/json"
#         }
#         payload = {
#             "orderNo": payment_reference,
#             "reference": transaction_id
#         }
        
#         response = requests.post(verification_url, json=payload, headers=headers)
#         if response.status_code == 200:
#             data = response.json()
#             if data['code'] == '00000' and data['data']['status'] == 'SUCCESS':
#                 # Create payment record on successful verification
#                 amount = getattr(subscription.plan, 'amount', 0) if hasattr(subscription, 'plan') else 0
#                 currency = request_data.get('currency', 'NGN')
                
#                 payment = Payment(
#                     reference_id=payment_reference,
#                     amount=amount,
#                     currency=currency,
#                     gateway='opay',  # Use gateway field
#                     status=1,  # Success
#                     meta_data=data['data'],  # Store response data
#                     transaction_id=transaction_id,
#                     subscription_id=subscription.id,
#                     user_id=subscription.user_id,
#                     created_at=datetime.now(timezone.utc),
#                     updated_at=datetime.now(timezone.utc)
#                 )
                
#                 db.session.add(payment)
                
#                 # Activate subscription
#                 subscription.status = 'active'
#                 subscription.start_date = datetime.now(timezone.utc)
#                 subscription.updated_at = datetime.now(timezone.utc)
                
#                 db.session.commit()
                
#                 return success_response(
#                     messages='Subscription payment verified successfully',
#                     data={
#                         'type': 'subscription',
#                         'subscription': subscription.get_summary(),
#                         'payment': payment.get_summary()
#                     }
#                 )
#             else:
#                 return error_response(f"OPay payment failed: {data.get('message', 'Unknown error')}", status_code=400)
#         else:
#             return error_response("OPay verification failed", status_code=400)
            
#     except Exception as e:
#         db.session.rollback()
#         raise e


# # Additional utility endpoint for checking payment status
# @payment_bp.route('/payments/status/<payment_reference>', methods=['GET'])
# @jwt_required()
# @limiter.limit("10 per minute")
# def get_payment_status(payment_reference):
#     """Get payment status by reference"""
#     try:        
#         payment = Payment.query.filter_by(reference_id=payment_reference).first()
#         if not payment:
#             return error_response('Payment not found', status_code=404)
        
#         # Check if user has access to this payment
#         if payment.order_id:
#             order = Order.query.get(payment.order_id)
#             if order and order.user_id != current_user.id and not current_user.is_admin():
#                 return error_response('Unauthorized access', status_code=403)
#         elif payment.subscription_id:
#             subscription = Subscription.query.get(payment.subscription_id) 
#             if subscription and subscription.user_id != current_user.id and not current_user.is_admin():
#                 return error_response('Unauthorized access', status_code=403)
        
#         return success_response(
#             messages='Payment status retrieved',
#             data={
#                 'payment': payment.get_summary(),
#                 'status_text': get_payment_status_text(payment.status)
#             }
#         )
        
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f'Failed to get payment status: {str(e)}', status_code=500)


# def get_payment_status_text(status_code):
#     """Convert payment status code to readable text"""
#     status_map = {
#         0: 'Failed',
#         1: 'Success', 
#         2: 'Pending',
#         3: 'Cancelled',
#         4: 'Refunded'
#     }
#     return status_map.get(status_code, 'Unknown')

# # Additional endpoint for creating payment records manually if needed
# @payment_bp.route('/payments/create-record', methods=['POST'])
# @jwt_required()
# @limiter.limit("5 per minute")
# def create_payment_record():
#     """Create payment record manually - for admin use or recovery scenarios"""
#     try:
#         if not current_user.is_admin():
#             return error_response('Admin access required', status_code=403)
            
#         data = request.get_json()
#         if not data:
#             return error_response('No data provided', status_code=400)
            
#         order_id = data.get('orderId')
#         subscription_id = data.get('subscriptionId')
#         payment_reference = data.get('paymentReference')
        
#         if not payment_reference:
#             return error_response('paymentReference is required', status_code=400)
        
#         if not any([order_id, subscription_id]):
#             return error_response('Either orderId or subscriptionId is required', status_code=400)
        
#         # Check if payment record already exists
#         existing_payment = Payment.query.filter_by(reference_id=payment_reference).first()
#         if existing_payment:
#             return error_response('Payment record already exists', status_code=400)
        
#         if order_id:
#             order = Order.query.get(order_id)
#             if not order:
#                 return error_response('Order not found', status_code=404)
                
#             payment = create_order_payment_record(order, payment_reference, data)
#             if payment:
#                 return success_response(
#                     messages='Payment record created for order',
#                     data={'payment': payment.get_summary()}
#                 )
        
#         elif subscription_id:
#             subscription = Subscription.query.get(subscription_id)
#             if not subscription:
#                 return error_response('Subscription not found', status_code=404)
                
#             payment = create_subscription_payment_record(subscription, payment_reference, data)
#             if payment:
#                 return success_response(
#                     messages='Payment record created for subscription',
#                     data={'payment': payment.get_summary()}
#                 )
        
#         return error_response('Failed to create payment record', status_code=500)
        
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f'Failed to create payment record: {str(e)}', status_code=500)
    


# # V3
# # Fixed Payment Verification - Using Existing Working Functions

# import json
# import requests
# import traceback
# from datetime import datetime, timezone
# from flask import request, current_app
# from flask_jwt_extended import current_user, jwt_required
# from web.apis import api_bp as payment_bp
# from web.apis.models.orders import Order
# from web.apis.models.payments import Payment
# from web.apis.models.plans import Subscription
# from web.apis.payments.verify import get_success_page_data
# from web.apis.payments.verify.flutterwave import verify_flutterwave_payment
# from web.apis.payments.verify.opay import verify_opay_payment
# from web.apis.payments.verify.paypal import verify_paypal_payment
# from web.apis.payments.verify.paystack import verify_paystack_payment
# from web.apis.utils.serializers import error_response, success_response
# from web.extensions import limiter, db


# @payment_bp.route('/payments/verify', methods=['POST'])
# @jwt_required(optional=True)
# @limiter.exempt
# def verify_payment():
#     """
#     Unified payment verification endpoint for orders, subscriptions, and other payment types
#     """
#     try:
#         data = request.get_json()
#         if not data:
#             return error_response('No data provided', status_code=400)
        
#         print(f"verification data - {data}")
#         # Extract common parameters
#         payment_method = data.get('paymentMethod')
#         transaction_id = data.get('transactionId')
#         payment_reference = data.get('paymentReference')
#         order_id = data.get('orderId')
#         subscription_id = data.get('subscriptionId')
        
#         # Validate required parameters
#         if not payment_method or not transaction_id:
#             return error_response('Missing required payment verification parameters (paymentMethod, transactionId)', status_code=400)
        
#         # For subscriptions, paymentReference might not be provided - we can get it from the subscription
#         if subscription_id and not payment_reference:
#             subscription = Subscription.query.get(subscription_id)
#             if subscription and subscription.payments:
#                 payment_reference = subscription.payments.reference_id
        
#         # For orders, paymentReference is required
#         if order_id and not payment_reference:
#             return error_response('Missing paymentReference for order verification', status_code=400)
        
#         # Must have either order_id or subscription_id (or other payment types in future)
#         if not any([order_id, subscription_id]):
#             return error_response('Missing orderId or subscriptionId', status_code=400)
        
#         # Handle subscription verification
#         if subscription_id:
#             return handle_subscription_verification(
#                 subscription_id, payment_reference, payment_method, 
#                 transaction_id, data
#             )
        
#         # Handle order verification
#         elif order_id:
#             return handle_order_verification(
#                 order_id, payment_reference, payment_method, 
#                 transaction_id, data
#             )
            
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f'Payment verification failed: {str(e)}', status_code=500)


# def handle_subscription_verification(subscription_id, payment_reference, payment_method, transaction_id, request_data):
#     """Handle subscription payment verification using existing payment functions"""
#     try:
#         # Get subscription record
#         subscription = Subscription.query.get(subscription_id)
#         if not subscription:
#             return error_response('Subscription not found', status_code=404)
            
#         # Verify user authorization
#         if current_user.id != subscription.user_id and not current_user.is_admin():
#             return error_response('Unauthorized access to subscription', status_code=403)
        
#         # Check if payment already exists and is successful
#         existing_payment = subscription.payments
#         if existing_payment and existing_payment.status == 1:  # 1 = succeeded
#             return success_response(
#                 messages='Payment already verified',
#                 data={
#                     'type': 'subscription',
#                     'subscription': subscription.get_summary(),
#                     'payment': existing_payment.get_summary()
#                 }
#             )
        
#         # Get or create payment record for subscription
#         payment = get_or_create_subscription_payment_record(subscription, payment_reference, request_data, transaction_id)
#         if not payment:
#             return error_response('Failed to create payment record for subscription', status_code=500)
        
#         # Prevent duplicate verification
#         if payment.status == 1:  # 1 = succeeded
#             return success_response(
#                 messages='Payment already verified',
#                 data={
#                     'type': 'subscription',
#                     'subscription': subscription.get_summary(),
#                     'payment': payment.get_summary()
#                 }
#             )

#         # Use existing verification functions - they work perfectly!
#         if payment_method == 'paystack':
#             result = verify_paystack_payment(payment, transaction_id)
#         elif payment_method == 'flutterwave':
#             result = verify_flutterwave_payment(payment, transaction_id)
#         elif payment_method == 'paypal':
#             result = verify_paypal_payment(payment, transaction_id)
#         elif payment_method == 'opay':
#             # For OPay, we need to create a dummy order-like object for compatibility
#             result = verify_opay_payment(payment, transaction_id, subscription)
#         else:
#             return error_response('Unsupported payment method', status_code=400)
        
#         # If verification was successful, activate the subscription
#         if result and hasattr(result, 'json') and result.json.get('success'):
#             activate_subscription_after_payment(subscription)
            
#             # Modify the result to include subscription data instead of order data
#             result_data = result.json.get('data', {})
#             result_data['type'] = 'subscription'
#             result_data['subscription'] = subscription.get_summary()
            
#             return success_response(
#                 messages='Subscription payment verified successfully',
#                 data=result_data
#             )
        
#         return result  # Return the original result if not successful
        
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f'Subscription verification failed: {str(e)}', status_code=500)


# def handle_order_verification(order_id, payment_reference, payment_method, transaction_id, request_data):
#     """Handle order payment verification"""
#     try:
#         # Get order record first
#         order = Order.query.get(order_id)
#         if not order:
#             return error_response('Order not found', status_code=404)
        
#         # Verify user authorization
#         if order.user_id != current_user.id and not current_user.is_admin():
#             return error_response('Unauthorized access to order', status_code=403)
        
#         # Get or create payment record
#         payment = Payment.query.filter_by(reference_id=payment_reference).first()
#         if not payment:
#             # Create payment record if missing
#             payment = create_order_payment_record(order, payment_reference, request_data)
#             if not payment:
#                 return error_response('Failed to create payment record for order', status_code=500)
        
#         # Verify payment belongs to this order
#         if payment.order_id != order.id:
#             return error_response('Payment record does not belong to this order', status_code=400)
        
#         # Prevent duplicate verification
#         if payment.status == 1:  # 1 = succeeded
#             return success_response(
#                 messages='Payment already verified',
#                 data=get_success_page_data(order, payment)
#             )

#         # Verify based on payment method using existing verification functions
#         if payment_method == 'paypal':
#             return verify_paypal_payment(payment, transaction_id)
#         elif payment_method == 'paystack':
#             return verify_paystack_payment(payment, transaction_id)
#         elif payment_method == 'flutterwave':
#             return verify_flutterwave_payment(payment, transaction_id)
#         elif payment_method == 'opay':
#             return verify_opay_payment(payment, transaction_id, order)
#         else:
#             return error_response('Unsupported payment method', status_code=400)
            
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f'Order verification failed: {str(e)}', status_code=500)


# def get_or_create_subscription_payment_record(subscription, payment_reference, request_data, transaction_id):
#     """Get existing or create new payment record for subscription"""
#     try:
#         # Try to find existing payment record first
#         if payment_reference:
#             payment = Payment.query.filter_by(reference_id=payment_reference).first()
#             if payment:
#                 return payment
        
#         # Try to find by transaction_id
#         payment = Payment.query.filter_by(transaction_id=transaction_id).first()
#         if payment:
#             return payment
        
#         # Create new payment record if none found
#         return create_subscription_payment_record(subscription, payment_reference, request_data, transaction_id)
        
#     except Exception as e:
#         traceback.print_exc()
#         return None


# def create_subscription_payment_record(subscription, payment_reference, request_data, transaction_id):
#     """Create payment record for subscription"""
#     try:
#         # Generate payment reference if not provided
#         if not payment_reference:
#             payment_reference = f"SUB_{subscription.id}_{transaction_id}_{int(datetime.now().timestamp())}"
        
#         # Extract additional payment info from request
#         payment_method = request_data.get('paymentMethod', '')
#         amount = getattr(subscription.plan, 'amount', 0) if hasattr(subscription, 'plan') else 0
#         currency = request_data.get('currency', 'NGN')
        
#         payment = Payment(
#             reference_id=payment_reference,
#             amount=amount,
#             currency=currency,
#             gateway=payment_method,
#             status=2,  # Pending
#             subscription_id=subscription.id,
#             user_id=subscription.user_id,
#             transaction_id=transaction_id,
#             created_at=datetime.now(timezone.utc),
#             updated_at=datetime.now(timezone.utc)
#         )
        
#         db.session.add(payment)
#         db.session.commit()
        
#         print(f"Created payment record for subscription {subscription.id}: {payment_reference}")
#         return payment
        
#     except Exception as e:
#         db.session.rollback()
#         traceback.print_exc()
#         print(f"Failed to create payment record for subscription {subscription.id}: {str(e)}")
#         return None


# def create_order_payment_record(order, payment_reference, request_data):
#     """Create payment record for order if missing"""
#     try:
#         # Generate payment reference if not provided
#         if not payment_reference:
#             payment_reference = f"ORD_{order.id}_{int(datetime.now().timestamp())}"
        
#         # Extract additional payment info from request
#         payment_method = request_data.get('paymentMethod', '')
#         amount = getattr(order, 'total_amount', 0) or getattr(order, 'amount', 0)
#         currency = request_data.get('currency', 'NGN')
#         transaction_id = request_data.get('transactionId', '')
        
#         payment = Payment(
#             reference_id=payment_reference,
#             amount=amount,
#             currency=currency,
#             gateway=payment_method,
#             status=2,  # Pending
#             order_id=order.id,
#             user_id=order.user_id,
#             transaction_id=transaction_id,
#             created_at=datetime.now(timezone.utc),
#             updated_at=datetime.now(timezone.utc)
#         )
        
#         db.session.add(payment)
#         db.session.commit()
        
#         print(f"Created payment record for order {order.id}: {payment_reference}")
#         return payment
        
#     except Exception as e:
#         db.session.rollback()
#         traceback.print_exc()
#         print(f"Failed to create payment record for order {order.id}: {str(e)}")
#         return None


# def activate_subscription_after_payment(subscription):
#     """Activate subscription after successful payment verification"""
#     try:
#         subscription.status = 'active'
#         subscription.start_date = datetime.now(timezone.utc)
#         subscription.updated_at = datetime.now(timezone.utc)
        
#         db.session.commit()
#         print(f"Activated subscription {subscription.id}")
        
#     except Exception as e:
#         db.session.rollback()
#         traceback.print_exc()
#         print(f"Failed to activate subscription {subscription.id}: {str(e)}")


# # Additional utility endpoint for checking payment status
# @payment_bp.route('/payments/status/<payment_reference>', methods=['GET'])
# @jwt_required()
# @limiter.limit("10 per minute")
# def get_payment_status(payment_reference):
#     """Get payment status by reference"""
#     try:        
#         payment = Payment.query.filter_by(reference_id=payment_reference).first()
#         if not payment:
#             return error_response('Payment not found', status_code=404)
        
#         # Check if user has access to this payment
#         if payment.order_id:
#             order = Order.query.get(payment.order_id)
#             if order and order.user_id != current_user.id and not current_user.is_admin():
#                 return error_response('Unauthorized access', status_code=403)
#         elif payment.subscription_id:
#             subscription = Subscription.query.get(payment.subscription_id) 
#             if subscription and subscription.user_id != current_user.id and not current_user.is_admin():
#                 return error_response('Unauthorized access', status_code=403)
        
#         return success_response(
#             messages='Payment status retrieved',
#             data={
#                 'payment': payment.get_summary(),
#                 'status_text': get_payment_status_text(payment.status)
#             }
#         )
        
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f'Failed to get payment status: {str(e)}', status_code=500)


# def get_payment_status_text(status_code):
#     """Convert payment status code to readable text"""
#     status_map = {
#         0: 'Failed',
#         1: 'Success', 
#         2: 'Pending',
#         3: 'Cancelled',
#         4: 'Refunded'
#     }
#     return status_map.get(status_code, 'Unknown')


# # Additional endpoint for creating payment records manually if needed
# @payment_bp.route('/payments/create-record', methods=['POST'])
# @jwt_required()
# @limiter.limit("5 per minute")
# def create_payment_record():
#     """Create payment record manually - for admin use or recovery scenarios"""
#     try:
#         if not current_user.is_admin():
#             return error_response('Admin access required', status_code=403)
            
#         data = request.get_json()
#         if not data:
#             return error_response('No data provided', status_code=400)
            
#         order_id = data.get('orderId')
#         subscription_id = data.get('subscriptionId')
#         payment_reference = data.get('paymentReference')
#         transaction_id = data.get('transactionId', '')
        
#         if not payment_reference:
#             return error_response('paymentReference is required', status_code=400)
        
#         if not any([order_id, subscription_id]):
#             return error_response('Either orderId or subscriptionId is required', status_code=400)
        
#         # Check if payment record already exists
#         existing_payment = Payment.query.filter_by(reference_id=payment_reference).first()
#         if existing_payment:
#             return error_response('Payment record already exists', status_code=400)
        
#         if order_id:
#             order = Order.query.get(order_id)
#             if not order:
#                 return error_response('Order not found', status_code=404)
                
#             payment = create_order_payment_record(order, payment_reference, data)
#             if payment:
#                 return success_response(
#                     messages='Payment record created for order',
#                     data={'payment': payment.get_summary()}
#                 )
        
#         elif subscription_id:
#             subscription = Subscription.query.get(subscription_id)
#             if not subscription:
#                 return error_response('Subscription not found', status_code=404)
                
#             payment = create_subscription_payment_record(subscription, payment_reference, data, transaction_id)
#             if payment:
#                 return success_response(
#                     messages='Payment record created for subscription',
#                     data={'payment': payment.get_summary()}
#                 )
        
#         return error_response('Failed to create payment record', status_code=500)
        
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f'Failed to create payment record: {str(e)}', status_code=500)
    

# V4
# Fixed Payment Verification - All Issues Resolved

import json
import requests
import traceback
from datetime import datetime, timezone
from flask import request, current_app
from flask_jwt_extended import current_user, jwt_required
from web.apis import api_bp as payment_bp
from web.apis.models.orders import Order
from web.apis.models.payments import Payment
from web.apis.models.plans import Subscription
from web.apis.payments.verify import get_success_page_data
from web.apis.payments.verify.flutterwave import verify_flutterwave_payment
from web.apis.payments.verify.opay import verify_opay_payment
from web.apis.payments.verify.paypal import verify_paypal_payment
from web.apis.payments.verify.paystack import verify_paystack_payment
from web.apis.utils.serializers import error_response, success_response
from web.extensions import limiter, db


@payment_bp.route('/payments/verify', methods=['POST'])
@jwt_required(optional=True)
@limiter.exempt
def verify_payment():
    """
    Unified payment verification endpoint for orders, subscriptions, and other payment types
    """
    try:
        data = request.get_json()
        if not data:
            return error_response('No data provided', status_code=400)
        
        print(f"verification data - {data}")
        # Extract common parameters
        payment_method = data.get('paymentMethod')
        transaction_id = data.get('transactionId')
        payment_reference = data.get('paymentReference')
        order_id = data.get('orderId')
        subscription_id = data.get('subscriptionId')
        
        # Validate required parameters
        if not payment_method or not transaction_id:
            return error_response('Missing required payment verification parameters (paymentMethod, transactionId)', status_code=400)
        
        # For subscriptions, paymentReference might not be provided - we can get it from the subscription
        if subscription_id and not payment_reference:
            subscription = Subscription.query.get(subscription_id)
            if subscription and subscription.payments:
                payment_reference = subscription.payments.reference_id
        
        # For orders, paymentReference is required
        if order_id and not payment_reference:
            return error_response('Missing paymentReference for order verification', status_code=400)
        
        # Must have either order_id or subscription_id (or other payment types in future)
        if not any([order_id, subscription_id]):
            return error_response('Missing orderId or subscriptionId', status_code=400)
        
        # Handle subscription verification
        if subscription_id:
            return handle_subscription_verification(
                subscription_id, payment_reference, payment_method, 
                transaction_id, data
            )
        
        # Handle order verification
        elif order_id:
            return handle_order_verification(
                order_id, payment_reference, payment_method, 
                transaction_id, data
            )
            
    except Exception as e:
        traceback.print_exc()
        return error_response(f'Payment verification failed: {str(e)}', status_code=500)

def handle_subscription_verification(subscription_id, payment_reference, payment_method, transaction_id, request_data):
    """Handle subscription payment verification using existing payment functions"""
    try:
        # Get subscription record
        subscription = Subscription.query.get(subscription_id)
        if not subscription:
            return error_response('Subscription not found', status_code=404)
            
        # Verify user authorization
        if current_user and current_user.id != subscription.user_id and not current_user.is_admin():
            return error_response('Unauthorized access to subscription', status_code=403)
        
        # Check if payment already exists and is successful
        existing_payment = subscription.payments
        if existing_payment and existing_payment.status == 1:  # 1 = succeeded
            return success_response(
                'Payment already verified',
                data={
                    'type': 'subscription',
                    'subscription': subscription.get_summary(),
                    'payment': existing_payment.get_summary()
                }
            )
        
        # Get or create payment record for subscription
        payment = get_or_create_subscription_payment_record(subscription, payment_reference, request_data, transaction_id)
        if not payment:
            return error_response('Failed to create payment record for subscription', status_code=500)
        
        # Prevent duplicate verification
        if payment.status == 1:  # 1 = succeeded
            return success_response(
                'Payment already verified',
                data={
                    'type': 'subscription',
                    'subscription': subscription.get_summary(),
                    'payment': payment.get_summary()
                }
            )

        # Use existing verification functions - but customize for subscriptions
        if payment_method == 'paystack':
            result = verify_paystack_subscription_payment(payment, transaction_id, subscription)
        elif payment_method == 'flutterwave':
            result = verify_flutterwave_subscription_payment(payment, transaction_id, subscription)
        elif payment_method == 'paypal':
            result = verify_paypal_subscription_payment(payment, transaction_id, subscription)
        elif payment_method == 'opay':
            result = verify_opay_subscription_payment(payment, transaction_id, subscription)
        else:
            return error_response('Unsupported payment method', status_code=400)
        
        return result
        
    except Exception as e:
        traceback.print_exc()
        return error_response(f'Subscription verification failed: {str(e)}', status_code=500)

def handle_order_verification(order_id, payment_reference, payment_method, transaction_id, request_data):
    """Handle order payment verification"""
    try:
        # Get order record first
        order = Order.query.get(order_id)
        if not order:
            return error_response('Order not found', status_code=404)
        
        # Verify user authorization
        if current_user and order.user_id != current_user.id and not current_user.is_admin():
            return error_response('Unauthorized access to order', status_code=403)
        
        # Get or create payment record
        payment = Payment.query.filter_by(reference_id=payment_reference).first()
        if not payment:
            # Create payment record if missing
            payment = create_order_payment_record(order, payment_reference, request_data)
            if not payment:
                return error_response('Failed to create payment record for order', status_code=500)
        
        # Verify payment belongs to this order
        if payment.order_id != order.id:
            return error_response('Payment record does not belong to this order', status_code=400)
        
        # Prevent duplicate verification
        if payment.status == 1:  # 1 = succeeded
            return success_response(
                'Payment already verified',
                data=get_success_page_data(order, payment)
            )

        # Verify based on payment method using existing verification functions
        if payment_method == 'paypal':
            return verify_paypal_payment(payment, transaction_id)
        elif payment_method == 'paystack':
            return verify_paystack_payment(payment, transaction_id)
        elif payment_method == 'flutterwave':
            return verify_flutterwave_payment(payment, transaction_id)
        elif payment_method == 'opay':
            return verify_opay_payment(payment, transaction_id, order)
        else:
            return error_response('Unsupported payment method', status_code=400)
            
    except Exception as e:
        traceback.print_exc()
        return error_response(f'Order verification failed: {str(e)}', status_code=500)


def get_or_create_subscription_payment_record(subscription, payment_reference, request_data, transaction_id):
    """Get existing or create new payment record for subscription"""
    try:
        # For Paystack, the transaction_id IS the reference, so check both
        payment = None
        
        # First, try to find by payment_reference if provided
        if payment_reference:
            payment = Payment.query.filter_by(reference_id=payment_reference).first()
        
        # If not found and we have transaction_id, try that as reference (for Paystack)
        if not payment and transaction_id:
            payment = Payment.query.filter_by(reference_id=transaction_id).first()
        
        # If still not found, try transaction_id field
        if not payment and transaction_id:
            payment = Payment.query.filter_by(transaction_id=transaction_id).first()
        
        if payment:
            return payment
        
        # Create new payment record if none found
        return create_subscription_payment_record(subscription, payment_reference or transaction_id, request_data, transaction_id)
        
    except Exception as e:
        traceback.print_exc()
        return None


def create_subscription_payment_record(subscription, payment_reference, request_data, transaction_id):
    """Create payment record for subscription"""
    try:
        # Use transaction_id as reference for Paystack compatibility
        if not payment_reference:
            payment_reference = transaction_id
        
        # Get the correct amount from subscription plan
        amount = 0
        if hasattr(subscription, 'plans') and subscription.plans:
            amount = subscription.plans.amount
        elif hasattr(subscription, 'promotion_plans') and subscription.promotion_plans:
            amount = subscription.promotion_plans.price
        
        # Extract additional payment info from request
        payment_method = request_data.get('paymentMethod', '')
        currency = request_data.get('currency', 'NGN')
        
        payment = Payment(
            reference_id=payment_reference,
            amount=amount,
            currency=currency,
            gateway=payment_method,
            status=2,  # Pending
            subscription_id=subscription.id,
            user_id=subscription.user_id,
            transaction_id=transaction_id,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        )
        
        db.session.add(payment)
        db.session.commit()
        
        print(f"Created payment record for subscription {subscription.id}: {payment_reference} (Amount: {amount})")
        return payment
        
    except Exception as e:
        db.session.rollback()
        traceback.print_exc()
        print(f"Failed to create payment record for subscription {subscription.id}: {str(e)}")
        return None


def create_order_payment_record(order, payment_reference, request_data):
    """Create payment record for order if missing"""
    try:
        # Use transaction_id as reference for Paystack compatibility
        transaction_id = request_data.get('transactionId', '')
        if not payment_reference:
            payment_reference = transaction_id
        
        # Extract additional payment info from request
        payment_method = request_data.get('paymentMethod', '')
        amount = getattr(order, 'total_amount', 0) or getattr(order, 'amount', 0)
        currency = request_data.get('currency', 'NGN')
        
        payment = Payment(
            reference_id=payment_reference,
            amount=amount,
            currency=currency,
            gateway=payment_method,
            status=2,  # Pending
            order_id=order.id,
            user_id=order.user_id,
            transaction_id=transaction_id,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        )
        
        db.session.add(payment)
        db.session.commit()
        
        print(f"Created payment record for order {order.id}: {payment_reference}")
        return payment
        
    except Exception as e:
        db.session.rollback()
        traceback.print_exc()
        print(f"Failed to create payment record for order {order.id}: {str(e)}")
        return None


def activate_subscription_after_payment(subscription):
    """Activate subscription after successful payment verification"""
    try:
        subscription.status = 'active'
        subscription.start_date = datetime.now(timezone.utc)
        subscription.updated_at = datetime.now(timezone.utc)
        
        db.session.commit()
        print(f"Activated subscription {subscription.id}")
        
    except Exception as e:
        db.session.rollback()
        traceback.print_exc()
        print(f"Failed to activate subscription {subscription.id}: {str(e)}")


# Subscription-specific verification functions
def verify_paystack_subscription_payment_0(payment, transaction_id, subscription):
    """Verify Paystack payment specifically for subscriptions"""
    try:
        headers = {
            "accept": "application/json",
            "Authorization": f"Bearer {current_app.config['PAYSTACK_SECRET_KEY']}",
            "Content-Type": "application/json"
        }

        verify_endpoint = f"https://api.paystack.co/transaction/verify/{transaction_id}"
        response = requests.get(verify_endpoint, headers=headers)
        
        if response.status_code == 200:
            response_data = response.json().get('data', {})
            
            # For subscriptions, we match against the transaction reference directly
            paystack_reference = response_data.get('reference', '')
            our_reference = payment.reference_id
            
            # Convert amounts to integers for accurate comparison
            paystack_amount = int(response_data.get('amount', 0))
            expected_amount = int(round(float(payment.amount) * 100))  # Convert to kobo
            
            if (
                response_data.get('status') == "success"
                and paystack_amount == expected_amount
                and response_data.get('currency', '').lower() == payment.currency.lower()
                and paystack_reference == our_reference
            ):
                # Update payment status to success
                payment.status = 1  # Success
                payment.transaction_id = transaction_id
                payment.meta_data = response_data
                payment.channel = response_data.get('channel', '')
                
                # Activate the subscription
                activate_subscription_after_payment(subscription)
                
                db.session.commit()
                
                print(f"Subscription payment verified successfully: {transaction_id}")
                
                return success_response('Subscription payment verified successfully', data={
                    'type': 'subscription',
                    'payment': {
                        'id': payment.id,
                        'reference': payment.reference_id,
                        'status': payment.status,
                        'amount': payment.amount,
                        'currency': payment.currency
                    },
                    'subscription': {
                        'id': subscription.id,
                        'status': subscription.status,
                        'plan': subscription.plan.get_summary() if hasattr(subscription, 'plan') and subscription.plan else None,
                        'promotion_plan': subscription.promotion_plan.get_summary() if hasattr(subscription, 'promotion_plan') and subscription.promotion_plan else None
                    },
                    'gateway_data': response_data
                })
            else:
                # Payment verification failed
                payment.status = 0  # Failed
                payment.meta_data = response_data
                payment.channel = response_data.get('channel', '')
                db.session.commit()
                
                # Log detailed error
                error_details = {
                    'status_match': response_data.get('status') == "success",
                    'amount_match': f"{paystack_amount} == {expected_amount}",
                    'currency_match': f"{response_data.get('currency')} == {payment.currency}",
                    'reference_match': f"{paystack_reference} == {our_reference}"
                }
                current_app.logger.error(f'Subscription payment verification failed: {error_details}')
            
                return error_response('Payment verification failed. Transaction details do not match expected values', status_code=400)
        else:
            return error_response(f'Paystack API error: {response.status_code} - {response.text}', status_code=502)

    except requests.RequestException as e:
        return error_response(f'Network error during Paystack verification: {str(e)}', status_code=502)
    except Exception as e:
        current_app.logger.exception('Paystack subscription verification error')
        return error_response(f'Paystack verification error: {str(e)}', status_code=500)

def verify_paystack_subscription_payment(payment, transaction_id, subscription):
    """Verify Paystack payment for subscriptions"""
    # Leverage existing generic Paystack verification
    result = verify_paystack_payment(payment, transaction_id)

    if result and hasattr(result, 'json') and result.json.get('status'):
        # If Paystack confirms success, activate subscription
        activate_subscription_after_payment(subscription)

        # Enrich response with subscription details
        result_data = result.json.get('data', {})
        result_data['type'] = 'subscription'
        result_data['subscription'] = subscription.get_summary()

        # Remove order data if not needed in subscription context
        result_data.pop('order', None)

    return result

def verify_flutterwave_subscription_payment(payment, transaction_id, subscription):
    """Verify Flutterwave payment for subscriptions"""
    # Similar implementation for Flutterwave - customize for subscription response
    result = verify_flutterwave_payment(payment, transaction_id)
    if result and hasattr(result, 'json') and result.json.get('success'):
        activate_subscription_after_payment(subscription)
        # Modify response for subscription
        result_data = result.json.get('data', {})
        result_data['type'] = 'subscription'
        result_data['subscription'] = subscription.get_summary()
        # Remove order data if present
        result_data.pop('order', None)
    return result


def verify_paypal_subscription_payment(payment, transaction_id, subscription):
    """Verify PayPal payment for subscriptions"""
    result = verify_paypal_payment(payment, transaction_id)
    if result and hasattr(result, 'json') and result.json.get('success'):
        activate_subscription_after_payment(subscription)
        # Modify response for subscription
        result_data = result.json.get('data', {})
        result_data['type'] = 'subscription'
        result_data['subscription'] = subscription.get_summary()
        # Remove order data if present
        result_data.pop('order', None)
    return result


def verify_opay_subscription_payment(payment, transaction_id, subscription):
    """Verify OPay payment for subscriptions"""
    result = verify_opay_payment(payment, transaction_id, subscription)
    if result and hasattr(result, 'json') and result.json.get('success'):
        activate_subscription_after_payment(subscription)
        # Modify response for subscription
        result_data = result.json.get('data', {})
        result_data['type'] = 'subscription'
        result_data['subscription'] = subscription.get_summary()
        # Remove order data if present
        result_data.pop('order', None)
    return result


# Additional utility endpoint for checking payment status
@payment_bp.route('/payments/status/<payment_reference>', methods=['GET'])
@jwt_required()
@limiter.limit("10 per minute")
def get_payment_status(payment_reference):
    """Get payment status by reference"""
    try:        
        payment = Payment.query.filter_by(reference_id=payment_reference).first()
        if not payment:
            return error_response('Payment not found', status_code=404)
        
        # Check if user has access to this payment
        if payment.order_id:
            order = Order.query.get(payment.order_id)
            if order and order.user_id != current_user.id and not current_user.is_admin():
                return error_response('Unauthorized access', status_code=403)
        elif payment.subscription_id:
            subscription = Subscription.query.get(payment.subscription_id) 
            if subscription and subscription.user_id != current_user.id and not current_user.is_admin():
                return error_response('Unauthorized access', status_code=403)
        
        return success_response(
            'Payment status retrieved',
            data={
                'payment': payment.get_summary(),
                'status_text': get_payment_status_text(payment.status)
            }
        )
        
    except Exception as e:
        traceback.print_exc()
        return error_response(f'Failed to get payment status: {str(e)}', status_code=500)

def get_payment_status_text(status_code):
    """Convert payment status code to readable text"""
    status_map = {
        0: 'Failed',
        1: 'Success', 
        2: 'Pending',
        3: 'Cancelled',
        4: 'Refunded'
    }
    return status_map.get(status_code, 'Unknown')


# Additional endpoint for creating payment records manually if needed
@payment_bp.route('/payments/create-record', methods=['POST'])
@jwt_required()
@limiter.limit("5 per minute")
def create_payment_record():
    """Create payment record manually - for admin use or recovery scenarios"""
    try:
        if not current_user.is_admin():
            return error_response('Admin access required', status_code=403)
            
        data = request.get_json()
        if not data:
            return error_response('No data provided', status_code=400)
            
        order_id = data.get('orderId')
        subscription_id = data.get('subscriptionId')
        payment_reference = data.get('paymentReference')
        transaction_id = data.get('transactionId', '')
        
        if not payment_reference:
            return error_response('paymentReference is required', status_code=400)
        
        if not any([order_id, subscription_id]):
            return error_response('Either orderId or subscriptionId is required', status_code=400)
        
        # Check if payment record already exists
        existing_payment = Payment.query.filter_by(reference_id=payment_reference).first()
        if existing_payment:
            return error_response('Payment record already exists', status_code=400)
        
        if order_id:
            order = Order.query.get(order_id)
            if not order:
                return error_response('Order not found', status_code=404)
                
            payment = create_order_payment_record(order, payment_reference, data)
            if payment:
                return success_response(
                    'Payment record created for order',
                    data={'payment': payment.get_summary()}
                )
        
        elif subscription_id:
            subscription = Subscription.query.get(subscription_id)
            if not subscription:
                return error_response('Subscription not found', status_code=404)
                
            payment = create_subscription_payment_record(subscription, payment_reference, data, transaction_id)
            if payment:
                return success_response(
                    'Payment record created for subscription',
                    data={'payment': payment.get_summary()}
                )
        
        return error_response('Failed to create payment record', status_code=500)
        
    except Exception as e:
        traceback.print_exc()
        return error_response(f'Failed to create payment record: {str(e)}', status_code=500)

