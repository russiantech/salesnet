from flask_jwt_extended import jwt_required
import requests
from flask import current_app, request
from web.apis.models.orders import ORDER_STATUS
from web.apis.models.payments import Payment
from web.apis.payments.verify import get_recommended_products
from web.apis.utils.serializers import error_response, success_response
from web.extensions import db, limiter
from web.apis import api_bp as payment_bp

def verify_paypal_payment(payment, transaction_id):
    """
    Verify PayPal payment using PayPal REST API
    """
    try:
        # Get PayPal access token
        access_token = get_paypal_access_token()
        if not access_token:
            return error_response('Failed to authenticate with PayPal', status_code=502)

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {access_token}",
        }

        # Verify payment details with PayPal
        verify_endpoint = f"https://api.paypal.com/v2/checkout/orders/{transaction_id}"
        response = requests.get(verify_endpoint, headers=headers)
        
        if response.status_code == 200:
            response_data = response.json()
            
            # Extract payment details
            purchase_units = response_data.get('purchase_units', [])
            if not purchase_units:
                return error_response('Invalid PayPal response: no purchase units', status_code=400)
            
            purchase_unit = purchase_units[0]
            payments = purchase_unit.get('payments', {})
            captures = payments.get('captures', [])
            
            if not captures:
                return error_response('Payment not captured yet', status_code=400)
            
            capture = captures[0]
            capture_amount = capture.get('amount', {})
            
            # Get our payment reference from custom_id or reference_id
            our_reference = purchase_unit.get('custom_id') or purchase_unit.get('reference_id', '')
            
            # Convert amounts for comparison
            paypal_amount = float(capture_amount.get('value', 0))
            expected_amount = float(payment.amount)
            
            # Verify payment details
            if (
                response_data.get('status') == 'COMPLETED'
                and capture.get('status') == 'COMPLETED'
                and abs(paypal_amount - expected_amount) < 0.01  # Allow for minor floating point differences
                and capture_amount.get('currency_code', '').upper() == payment.currency.upper()
                and our_reference == payment.reference_id
            ):
                # Update payment status
                payment.status = 2  # completed
                payment.transaction_id = transaction_id
                payment.meta_data = response_data
                payment.channel = 'paypal'
                
                # Update associated order status
                if payment.order_id and payment.orders:
                    payment.orders.status = 6  # confirmed payment status
                
                db.session.commit()
                
                current_app.logger.info(f"PayPal payment verified successfully: {transaction_id}")
                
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
                    'order_status': response_data.get('status'),
                    'capture_status': capture.get('status') if captures else 'No captures',
                    'amount_match': f"{paypal_amount} == {expected_amount}",
                    'currency_match': f"{capture_amount.get('currency_code')} == {payment.currency}",
                    'reference_match': f"{our_reference} == {payment.reference_id}",
                    'paypal_response': response_data
                }
                current_app.logger.error(f'PayPal verification failed: {error_details}')

                # Update payment as failed
                payment.status = 3  # failed
                payment.meta_data = response_data
                payment.channel = 'paypal'
                db.session.commit()
            
                return error_response(
                    'Payment verification failed. Reference mismatch or amount discrepancy',
                    status_code=400,
                    data=error_details
                )
        else:
            error_msg = f'PayPal API error: {response.status_code} - {response.text}'
            current_app.logger.error(error_msg)
            return error_response(error_msg, status_code=502)

    except requests.RequestException as e:
        current_app.logger.error(f'Network error during PayPal verification: {str(e)}')
        return error_response(f'Network error during PayPal verification: {str(e)}', status_code=502)
    except Exception as e:
        current_app.logger.exception('PayPal verification error')
        return error_response(f'PayPal verification error: {str(e)}', status_code=500)

def get_paypal_access_token():
    """
    Get PayPal access token for API calls
    """
    try:
        client_id = current_app.config['PAYPAL_CLIENT_ID']
        client_secret = current_app.config['PAYPAL_CLIENT_SECRET']
        paypal_base_url = current_app.config.get('PAYPAL_BASE_URL', 'https://api.paypal.com')
        
        auth_url = f"{paypal_base_url}/v1/oauth2/token"
        
        headers = {
            'Accept': 'application/json',
            'Accept-Language': 'en_US',
        }
        
        data = 'grant_type=client_credentials'
        
        response = requests.post(
            auth_url, 
            headers=headers, 
            data=data, 
            auth=(client_id, client_secret)
        )
        
        if response.status_code == 200:
            return response.json().get('access_token')
        else:
            current_app.logger.error(f'PayPal auth failed: {response.status_code} - {response.text}')
            return None
            
    except Exception as e:
        current_app.logger.error(f'PayPal authentication error: {str(e)}')
        return None

# PAYSTACK capture payment endpoint
@payment_bp.route('/payments/paypal/capture', methods=['POST'])
@jwt_required()
@limiter.exempt
def capture_paypal_payment():
    """
    Capture PayPal payment after user approval
    """
    try:
        data = request.get_json()
        paypal_order_id = data.get('paypal_order_id')
        payer_id = data.get('payer_id')
        
        if not paypal_order_id:
            return error_response('Missing PayPal order ID', status_code=400)
        
        # Get PayPal access token
        access_token = get_paypal_access_token()
        if not access_token:
            return error_response('Failed to authenticate with PayPal', status_code=502)

        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {access_token}',
        }

        # Capture the payment
        paypal_base_url = current_app.config.get('PAYPAL_BASE_URL', 'https://api.paypal.com')
        capture_url = f'{paypal_base_url}/v2/checkout/orders/{paypal_order_id}/capture'
        
        response = requests.post(capture_url, headers=headers)
        
        if response.status_code == 201:
            capture_data = response.json()
            
            # Extract payment reference from the order
            purchase_units = capture_data.get('purchase_units', [])
            if purchase_units:
                payment_reference = purchase_units[0].get('reference_id') or purchase_units[0].get('custom_id')
                
                # Find the payment record to get order ID
                payment = Payment.query.filter_by(reference_id=payment_reference).first()
                
                if payment:
                    return success_response('Payment captured successfully', data={
                        'payment_reference': payment_reference,
                        'order_id': payment.order_id,
                        'paypal_capture_data': capture_data
                    })
                else:
                    return error_response('Payment record not found', status_code=404)
            else:
                return error_response('Invalid PayPal capture response', status_code=400)
        else:
            error_msg = f'PayPal capture failed: {response.status_code} - {response.text}'
            current_app.logger.error(error_msg)
            return error_response(error_msg, status_code=502)
            
    except Exception as e:
        current_app.logger.exception('PayPal capture error')
        return error_response(f'PayPal capture error: {str(e)}', status_code=500)
    

