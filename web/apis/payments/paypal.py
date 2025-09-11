from flask_jwt_extended import jwt_required
import requests
from flask import current_app, request
from web.apis.models.payments import Payment
from web.apis.payments.verify.paypal import get_paypal_access_token
from web.apis.utils.serializers import error_response, success_response
from web.extensions import limiter
from web.apis import api_bp as payment_bp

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
    

