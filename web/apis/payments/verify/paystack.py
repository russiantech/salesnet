import requests, traceback
from flask import current_app
from web.apis.models.orders import ORDER_STATUS
from web.apis.models.payments import PAYMENT_STATUS
# from web.apis.payments.verify.verify import get_recommended_products
from web.apis.payments.verify import get_recommended_products
from web.apis.utils.serializers import error_response, success_response
from web.extensions import db

def extract_merchant_reference(data: dict, fallback: str) -> str:
    """
    Recursively search Paystack response for 'merchant_reference'.
    If not found, fallback to our system's reference.
    """
    if not isinstance(data, dict):
        return None

    # Direct hit
    if "merchant_reference" in data:
        return data["merchant_reference"]

    # Dive into nested dicts/lists
    for _, value in data.items():
        if isinstance(value, dict):
            ref = extract_merchant_reference(value, fallback)
            if ref:
                return ref
        elif isinstance(value, list):
            for item in value:
                ref = extract_merchant_reference(item, fallback)
                if ref:
                    return ref

    return fallback

# Dynamically includes order/subscription info only when available:
def verify_paystack_payment(payment, transaction_id):
    """
        Verify Paystack payment for orders, subscriptions, or other payment types.
    """
    try:
        headers = {
            "accept": "application/json",
            "Authorization": f"Bearer {current_app.config['PAYSTACK_SECRET_KEY']}",
            "Content-Type": "application/json"
        }

        verify_endpoint = f"https://api.paystack.co/transaction/verify/{transaction_id}"
        response = requests.get(verify_endpoint, headers=headers)
        
        current_app.logger.error(f"verify response paystack: {response.json().get('data', {})}")

        if response.status_code == 200:
            response_data = response.json().get('data', {})
            
            # Extract merchant reference from metadata (fallback to reference)
            # merchant_reference = (
            #     response_data.get('metadata', {}).get('merchant_reference') 
            #     or response_data.get('reference', '')
            # )
            
            our_reference = payment.reference_id
            paystack_amount = int(response_data.get('amount', 0))  # in kobo
            expected_amount = int(round(float(payment.amount) * 100))  # convert to kobo
            
            # merchant_reference = extract_merchant_reference(response_data, our_reference)
            merchant_reference = extract_merchant_reference(response_data, 0)

            # Verification checks
            verification_passed = (
                response_data.get('status') == "success"
                and paystack_amount == expected_amount
                and response_data.get('currency', '').lower() == payment.currency.lower()
                and merchant_reference == our_reference
            )

            if verification_passed:
                # Update payment
                payment.status = 1  # success
                payment.transaction_id = transaction_id
                payment.meta_data = response_data
                payment.channel = response_data.get('channel', '')
                
                # Handle linked entity updates
                response_payload = {
                    'payment': {
                        'id': payment.id,
                        'reference': payment.reference_id,
                        'status': payment.status,
                        'amount': payment.amount,
                        'currency': payment.currency,
                    },
                    'gateway_data': response_data
                }

                # Attach order info if payment is for an order
                if payment.orders:
                    payment.orders.status = 6  # confirmed
                    response_payload['order'] = {
                        'id': payment.orders.id,
                        'tracking_number': payment.orders.tracking_number,
                        'status': ORDER_STATUS[payment.orders.status],
                    }
                    response_payload['recommended_products'] = get_recommended_products(payment.orders)

                # Attach subscription info if payment is for a subscription
                if hasattr(payment, "subscription") and payment.subscription:
                    payment.subscription.status = "active"
                    response_payload['subscription'] = {
                        'id': payment.subscription.id,
                        'plan': payment.subscription.plan_name,
                        'status': payment.subscription.status,
                    }

                db.session.commit()
                return success_response('Payment verified successfully', data=response_payload)

            else:
                # Log mismatch details
                error_details = {
                    'status_match': response_data.get('status') == "success",
                    'amount_match': f"{paystack_amount} == {expected_amount}",
                    'currency_match': f"{response_data.get('currency')} == {payment.currency}",
                    'reference_match': f"{merchant_reference} == {our_reference}",
                    'paystack_response': response_data
                }
                current_app.logger.error(f'Paystack verification failed: {error_details}')

                # Mark failed
                payment.status = 0  # failed
                payment.meta_data = response_data
                payment.channel = response_data.get('channel', '')
                db.session.commit()

                return error_response(
                    'Payment verification failed. Reference mismatch or amount discrepancy',
                    status_code=400,
                    data=error_details
                )
        else:
            return error_response(
                f'Paystack API error: {response.status_code} - {response.text}',
                status_code=502
            )

    except requests.RequestException as e:
        return error_response(f'Network error during Paystack verification: {str(e)}', status_code=502)
    except Exception as e:
        current_app.logger.exception('Paystack verification error')
        return error_response(f'Paystack verification error: {str(e)}', status_code=500)


def verify_paystack_payment_3(payment, transaction_id):
    """
    Verify Paystack payment for orders
    """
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
            
            # Extract merchant reference from metadata (where we store it)
            merchant_reference = response_data.get('metadata', {}).get(
                'merchant_reference', 
                response_data.get('reference', '')
            )
            
            # Get payment reference from our system
            our_reference = payment.reference_id
            
            # Convert amounts to integers for accurate comparison
            paystack_amount = int(response_data.get('amount', 0))
            expected_amount = int(round(float(payment.amount) * 100))  # Convert to kobo
            
            if (
                response_data.get('status') == "success"
                and paystack_amount == expected_amount
                and response_data.get('currency', '').lower() == payment.currency.lower()
                and merchant_reference == our_reference
            ):
                # Update payment status to success
                payment.status = 1  # Success
                payment.transaction_id = transaction_id
                payment.meta_data = response_data
                payment.channel = response_data.get('channel', '')
                
                # Update associated order status
                if payment.order_id and payment.orders:
                    payment.orders.status = 6  # confirmed payment status
                
                db.session.commit()
                
                print(f"Order payment verified successfully: {transaction_id}")
                
                return success_response('Payment verified successfully', data={
                    'payment': {
                        'id': payment.id,
                        'reference': payment.reference_id,
                        'status': payment.status,
                        'amount': payment.amount,
                        'currency': payment.currency
                    },
                    'order': {
                        'id': payment.orders.id,
                        'tracking_number': payment.orders.tracking_number,
                        'status': ORDER_STATUS[payment.orders.status],
                    },
                    'gateway_data': response_data,
                    'recommended_products': get_recommended_products(payment.orders)
                })
            else:
                # Detailed error logging
                error_details = {
                    'status_match': response_data.get('status') == "success",
                    'amount_match': f"{paystack_amount} == {expected_amount}",
                    'currency_match': f"{response_data.get('currency')} == {payment.currency}",
                    'reference_match': f"{merchant_reference} == {our_reference}",
                    'paystack_response': response_data
                }
                current_app.logger.error(f'Paystack verification failed: {error_details}')

                # Update payment as failed
                payment.status = 0  # Failed
                payment.meta_data = response_data
                payment.channel = response_data.get('channel', '')
                db.session.commit()
            
                return error_response(
                    'Payment verification failed. Reference mismatch or amount discrepancy',
                    status_code=400
                )
        else:
            return error_response(
                f'Paystack API error: {response.status_code} - {response.text}',
                status_code=502
            )

    except requests.RequestException as e:
        return error_response(f'Network error during Paystack verification: {str(e)}', status_code=502)
    except Exception as e:
        current_app.logger.exception('Paystack verification error')
        return error_response(f'Paystack verification error: {str(e)}', status_code=500)

def verify_paystack_payment_2(payment, transaction_id):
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
            
            # Extract merchant reference from metadata (where we store it)
            merchant_reference = response_data.get('metadata', {}).get(
                'merchant_reference', 
                response_data.get('reference', '')
            )
            
            # Get payment reference from our system
            our_reference = payment.reference_id
            
            # Convert amounts to integers for accurate comparison
            paystack_amount = int(response_data.get('amount', 0))
            expected_amount = int(round(float(payment.amount) * 100))  # Convert to kobo
            
            if (
                response_data.get('status') == "success"
                and paystack_amount == expected_amount
                and response_data.get('currency', '').lower() == payment.currency.lower()
                and merchant_reference == our_reference
            ):
                # Update payment status
                # payment.status = response_data.get('status')
                # payment.status = PAYMENT_STATUS[response_data['status']] or 7
                payment.status = 2
                payment.transaction_id = transaction_id
                payment.meta_data = response_data
                
                # Update associated order status
                if payment.order_id and payment.orders:
                    payment.orders.status = 6  # confirmed payment status
                
                db.session.commit()
                
                # print(f"response_data -> {response_data}")
                
                return success_response('Payment verified successfully', data={
                    'payment': {
                        'id': payment.id,
                        'reference': payment.reference_id,
                        'status': payment.status,
                        'amount': payment.amount,
                        'currency': payment.currency
                    },
                    'order': {
                        'id': payment.orders.id,
                        'tracking_number': payment.orders.tracking_number,
                        'status': ORDER_STATUS[payment.orders.status],
                    },
                    'gateway_data': response_data,
                     'recommended_products': get_recommended_products(payment.orders)
                })
            else:
                # Detailed error logging
                error_details = {
                    'status_match': response_data.get('status') == "success",
                    'amount_match': f"{paystack_amount} == {expected_amount}",
                    'currency_match': f"{response_data.get('currency')} == {payment.currency}",
                    'reference_match': f"{merchant_reference} == {our_reference}",
                    'paystack_response': response_data
                }
                current_app.logger.error(f'Paystack verification failed: {error_details}')

                # Update payment as failed
                payment.status = 3
                payment.meta_data = response_data
                payment.channel = response_data['channel']
                db.session.commit()
            
                return error_response(
                    'Payment verification failed. Reference mismatch or amount discrepancy',
                    status_code=400,
                    data=error_details
                )
        else:
            return error_response(
                f'Paystack API error: {response.status_code} - {response.text}',
                status_code=502
            )

    except requests.RequestException as e:
        return error_response(f'Network error during Paystack verification: {str(e)}', status_code=502)
    except Exception as e:
        current_app.logger.exception('Paystack verification error')
        return error_response(f'Paystack verification error: {str(e)}', status_code=500)

def verify_paystack_payment_0(payment, transaction_id):
    """Verify Paystack payment"""
    try:
        headers = {
            "accept": "application/json",
            "Authorization": f"Bearer {current_app.config['PAYSTACK_SECRET_KEY']}",
            "Content-Type": "application/json"
        }

        verify_endpoint = f"https://api.paystack.co/transaction/verify/{transaction_id}"
        response = requests.get(verify_endpoint, headers=headers)
        # print(response.json())
        if response.status_code == 200:
            response_data = response.json().get('data', {})
            
            # print(
                
            #     response_data.get('amount'), payment.amount * 100,  # Amount in kobo
            #     response_data.get('currency'), payment.currency,
            #     response_data.get('reference'), payment.reference_id
            # )
            
            # Convert amounts to float for safe comparison
            paystack_amount = float(response_data.get('amount', 0))
            expected_amount = float(payment.amount) * 100  # Payment amount in kobo
            
            # Use tolerance-based comparison for floating points
            if (
                response_data.get('status') == "success"
                and abs(paystack_amount - expected_amount) <= 1.0  # Allow 1 kobo difference
                and response_data.get('currency', '').lower() == payment.currency.lower()
                and response_data.get('reference') == payment.reference_id
            ):
                
            # if (
            #     response_data.get('status') == "success"
            #     and response_data.get('amount', 0) >= (payment.amount * 100)  # Amount in kobo
            #     and response_data.get('currency', '').lower() == payment.currency.lower()
            #     and response_data.get('reference') == payment.reference_id
            # ):
                # Update payment status
                payment.status = 2 # -> succeeded
                # payment.status = response_data.get('status')
                # payment.transaction_id = transaction_id
                # payment.gateway_response = response_data
                payment.meta_data = response_data
                
                # Update order status
                # order.payment_status = 'completed'
                # order.status = 'confirmed'
                # order.status = 6 # //-> 'confirmed'
                # Update associated order status
                if payment.order_id and payment.orders:
                    payment.orders.status = 6  # confirmed payment status
                
                db.session.commit()
                
                return success_response(
                    'Payment verified successfully', 
                    data={
                        'payment': {
                            'id': payment.id,
                            'reference': payment.reference_id,
                            'status': payment.status,
                            'amount': payment.amount,
                            'currency': payment.currency
                        },
                        'order': {
                            'id': payment.orders.id,
                            'status': ORDER_STATUS[payment.orders.status],
                            # 'status': order.status,
                            # 'payment_status': order.payment_status
                        },
                        'gateway_data': response_data
                    }
                )
            else:
                print(
                    {
                    'mismatch': {
                        'amount': f"{paystack_amount} != {expected_amount}",
                        'currency': f"{response_data.get('currency')} != {payment.currency}",
                        'reference': f"{response_data.get('reference')} != {payment.reference_id}"
                    }
                }
                )
                # Payment failed verification
                payment.status = 3  # failed (index 3 in PAYMENT_STATUS)
                payment.channel = response_data.get('channel', 'unknown')
                payment.meta_data = response_data
                
                # Update order status to failed if exists
                if payment.order_id and payment.orders:
                    payment.orders.status = 7  # failed payment status
                    
                db.session.commit()
            
                return error_response(
                    f'Payment verification failed: {response_data.get("processor_response", "Invalid payment data")}',
                    status_code=400
                )
        else:
            return error_response('Failed to verify transaction with Paystack', status_code=502)

    except requests.RequestException as e:
        return error_response(f'Network error during Paystack verification: {str(e)}', status_code=502)
    except Exception as e:
        traceback.print_exc()
        return error_response(f'Paystack verification error: {str(e)}', status_code=500)

def verify_paystack_payment_1(payment, transaction_id):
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
            
            # Extract merchant reference from metadata (where we store it)
            merchant_reference = response_data.get('metadata', {}).get(
                'merchant_reference', 
                response_data.get('reference', '')
            )
            
            # Get payment reference from our system
            our_reference = payment.reference_id
            
            # Convert amounts to integers for accurate comparison
            paystack_amount = int(response_data.get('amount', 0))
            expected_amount = int(round(float(payment.amount) * 100))  # Convert to kobo
            
            if (
                response_data.get('status') == "success"
                and paystack_amount == expected_amount
                and response_data.get('currency', '').lower() == payment.currency.lower()
                and merchant_reference == our_reference
            ):
                # Update payment status
                # payment.status = response_data.get('status')
                # payment.status = PAYMENT_STATUS[response_data['status']] or 7
                payment.status = 2
                payment.transaction_id = transaction_id
                payment.meta_data = response_data
                
                # Update associated order status
                if payment.order_id and payment.orders:
                    payment.orders.status = 6  # confirmed payment status
                
                db.session.commit()
                
                print(f"response_data -> {response_data}")
                
                return success_response('Payment verified successfully', data={
                    'payment': {
                        'id': payment.id,
                        'reference': payment.reference_id,
                        'status': payment.status,
                        'amount': payment.amount,
                        'currency': payment.currency
                    },
                    'order': {
                        'id': payment.orders.id,
                        'tracking_number': payment.orders.tracking_number,
                        'status': ORDER_STATUS[payment.orders.status],
                    },
                    'gateway_data': response_data,
                     'recommended_products': recommended_products
                })
            else:
                # Detailed error logging
                error_details = {
                    'status_match': response_data.get('status') == "success",
                    'amount_match': f"{paystack_amount} == {expected_amount}",
                    'currency_match': f"{response_data.get('currency')} == {payment.currency}",
                    'reference_match': f"{merchant_reference} == {our_reference}",
                    'paystack_response': response_data
                }
                current_app.logger.error(f'Paystack verification failed: {error_details}')

                # Update payment as failed
                payment.status = 3
                payment.meta_data = response_data
                payment.channel = response_data['channel']
                db.session.commit()
            
                return error_response(
                    'Payment verification failed. Reference mismatch or amount discrepancy',
                    status_code=400,
                    data=error_details
                )
        else:
            return error_response(
                f'Paystack API error: {response.status_code} - {response.text}',
                status_code=502
            )

    except requests.RequestException as e:
        return error_response(f'Network error during Paystack verification: {str(e)}', status_code=502)
    except Exception as e:
        current_app.logger.exception('Paystack verification error')
        return error_response(f'Paystack verification error: {str(e)}', status_code=500)
    

def verify_paystack_payment_bak(payment, transaction_id):
    """Verify Paystack payment with comprehensive error handling"""
    try:
        headers = {
            "accept": "application/json",
            "Authorization": f"Bearer {current_app.config['PAYSTACK_SECRET_KEY']}",
            "Content-Type": "application/json"
        }

        verify_endpoint = f"https://api.paystack.co/transaction/verify/{transaction_id}"
        response = requests.get(verify_endpoint, headers=headers, timeout=30)
        
        print(f"Paystack API Response: {response.status_code} - {response.text}")
        
        if response.status_code != 200:
            return error_response('Failed to verify transaction with Paystack', status_code=502)
            
        response_data = response.json()
        
        if not response_data.get('status'):
            return error_response('Invalid response from Paystack', status_code=502)
            
        transaction_data = response_data.get('data', {})
        
        # Comprehensive verification checks
        verification_checks = {
            'status': transaction_data.get('status') == 'success',
            'amount': transaction_data.get('amount', 0) >= (payment.amount * 100),  # Amount in kobo
            'currency': transaction_data.get('currency', '').upper() == payment.currency.upper(),
            'reference': transaction_data.get('reference') == payment.reference_id
        }
        
        print(f"Paystack verification checks: {verification_checks}")
        
        if all(verification_checks.values()):
            # Payment successful - update records
            payment.status = 2  # completed (index 2 in PAYMENT_STATUS)
            payment.channel = transaction_data.get('channel', 'card')  # e.g., 'card', 'bank_transfer'
            payment.meta_data = transaction_data
            
            # Update associated order status
            if payment.order_id and payment.orders:
                payment.orders.status = 6  # confirmed payment status
            
            db.session.commit()
            
            # Prepare response data
            order_data = None
            if payment.orders:
                order_data = {
                    'id': payment.orders.id,
                    'status': ORDER_STATUS[payment.orders.status],
                    'tracking_number': payment.orders.tracking_number,
                    'total_amount': float(payment.orders.total_amount)
                }
            
            return success_response(
                messages="Payment verified successfully", 
                data={
                    'payment': {
                        'id': payment.id,
                        'reference_id': payment.reference_id,
                        'status': PAYMENT_STATUS[payment.status],
                        'amount': float(payment.amount),
                        'currency': payment.currency,
                        'channel': payment.channel,
                        'gateway': payment.gateway
                    },
                    'order': order_data,
                    'gateway_data': transaction_data
                }
            )
        else:
            # Payment failed verification
            payment.status = 3  # failed (index 3 in PAYMENT_STATUS)
            payment.channel = transaction_data.get('channel', 'unknown')
            payment.meta_data = transaction_data
            
            # Update order status to failed if exists
            if payment.order_id and payment.orders:
                payment.orders.status = 7  # failed payment status
                
            db.session.commit()
            
            failed_checks = [k for k, v in verification_checks.items() if not v]
            return error_response(
                f'Payment verification failed. Issues: {", ".join(failed_checks)}',
                status_code=400
            )

    except requests.RequestException as e:
        print(f"Paystack API request error: {str(e)}")
        return error_response(f'Network error during Paystack verification: {str(e)}', status_code=502)
    except Exception as e:
        traceback.print_exc()
        return error_response(f'Paystack verification error: {str(e)}', status_code=500)


# def get_success_page_data(order: Order, payment: Payment) -> dict:
#     """Prepare complete success page data structure"""
#     # Get order delivery details
#     address = order.addresses
#     delivery_details = {
#         'address': f"{address.street_address}, {address.city}, {address.state}",
#         'time': f"{order.delivery_date} | {order.delivery_time_slot}"
#     }
    
#     # Get recommended products
#     recommended_products = get_recommended_products(order)
    
#     # Format payment method
#     payment_method = f"{payment.channel} ({payment.gateway})" if payment.channel else payment.gateway
    
#     return {
#         'order': {
#             'id': order.id,
#             'tracking_number': order.tracking_number,
#             'status': ORDER_STATUS[order.status],
#             'total_amount': float(order.total_amount),
#             'currency': order.currency,
#             'delivery_option': order.delivery_option,
#             'delivery_details': delivery_details,
#             'created_at': order.created_at.isoformat(),
#             'items': [{
#                 'name': item.name,
#                 'price': float(item.price),
#                 'quantity': item.quantity,
#                 'image_url': item.image_url
#             } for item in order.order_items]
#         },
#         'payment': {
#             'id': payment.id,
#             'reference': payment.reference_id,
#             'status': PAYMENT_STATUS[payment.status],
#             'amount': float(payment.amount),
#             'currency': payment.currency,
#             'method': payment_method,
#             'gateway_data': payment.meta_data
#         },
#         'recommended_products': recommended_products
#     }

# def get_recommended_products(order: Order, limit: int = 4) -> list:
#     """Get recommended products based on order items"""
#     try:
#         # Get categories from ordered products
#         category_ids = [item.product.category_id for item in order.order_items]
        
#         if not category_ids:
#             return []
            
#         # Get top products from these categories
#         return Product.query.filter(
#             Product.category_id.in_(category_ids),
#             Product.id.notin_([item.product_id for item in order.order_items])
#         ).order_by(func.random()).limit(limit).all()
        
#     except Exception:
#         # Fallback to featured products if recommendation fails
#         return Product.query.filter_by(is_featured=True).limit(limit).all()

