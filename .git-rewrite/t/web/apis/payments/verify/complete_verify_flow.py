# Complete Backend Payment Routes - Fixed and Enhanced

import traceback
import time
from flask import request
from flask_jwt_extended import get_jwt_identity, jwt_required
from web.apis import api_bp as payment_bp
from web.apis.models.orders import Order, ORDER_STATUS
from web.apis.models.payments import Payment, PAYMENT_STATUS
from web.apis.payments.verify.flutterwave import verify_flutterwave_payment
from web.apis.payments.verify.opay import verify_opay_payment
from web.apis.payments.verify.paystack import verify_paystack_payment
from web.apis.utils.serializers import error_response, success_response
from web.extensions import limiter

# Frontend Payment Verification Endpoints
@payment_bp.route('/payments/verify', methods=['POST'])
@jwt_required(optional=True)
@limiter.exempt
def verify_payment():
    """
    Unified payment verification endpoint for frontend-initiated payments
    """
    try:
        data = request.get_json()
        print("Payment verification request:", data)
        
        # Get reference from multiple possible sources
        reference = (
            request.args.get('reference') or 
            data.get('reference') or 
            data.get('trxref') or

            data.get('paymentReference') or
            data.get('transactionId')
        )
        
        if not reference:
            return error_response('Payment reference is required', status_code=400)
        
        # Get payment record using the reference
        payment = Payment.get_payment(reference)
        if not payment:
            return error_response('Payment record not found', status_code=404)
        
        # Get gateway from payment record or request data
        gateway = payment.gateway or data.get('gateway') or data.get('paymentMethod')
        
        if not gateway:
            return error_response('Payment gateway not specified', status_code=400)
        
        # Optional: Verify user authorization for authenticated requests
        current_user_id = get_jwt_identity()
        if current_user_id and payment.orders and payment.orders.user_id:
            if str(payment.orders.user_id) != str(current_user_id):
                return error_response('Unauthorized access to payment', status_code=403)
        
        # Verify based on gateway
        gateway_lower = gateway.lower()
        if gateway_lower == 'paystack':
            return verify_paystack_payment(payment)
        elif gateway_lower == 'flutterwave':
            return verify_flutterwave_payment(payment)
        elif gateway_lower == 'opay':
            return verify_opay_payment(payment)
        else:
            return error_response(f'Unsupported payment gateway: {gateway}', status_code=400)
            
    except Exception as e:
        traceback.print_exc()
        return error_response(f'Payment verification failed: {str(e)}', status_code=500)


# Enhanced Paystack Verification
import requests
from flask import current_app
from web.extensions import db

def verify_paystack_payment(payment):
    """Verify Paystack payment with comprehensive error handling"""
    try:
        headers = {
            "accept": "application/json",
            "Authorization": f"Bearer {current_app.config['PAYSTACK_SECRET_KEY']}",
            "Content-Type": "application/json"
        }

        verify_endpoint = f"https://api.paystack.co/transaction/verify/{payment.reference_id}"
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


def verify_flutterwave_payment(payment):
    """Verify Flutterwave payment"""
    try:
        headers = {
            "Authorization": f"Bearer {current_app.config['FLUTTERWAVE_SECRET_KEY']}",
            "Content-Type": "application/json"
        }

        verify_endpoint = f"https://api.flutterwave.com/v3/transactions/{payment.reference_id}/verify"
        response = requests.get(verify_endpoint, headers=headers, timeout=30)
        
        print(f"Flutterwave API Response: {response.status_code} - {response.text}")
        
        if response.status_code != 200:
            return error_response('Failed to verify transaction with Flutterwave', status_code=502)
            
        response_data = response.json()
        
        if response_data.get('status') != 'success':
            return error_response('Invalid response from Flutterwave', status_code=502)
            
        transaction_data = response_data.get('data', {})
        
        # Verification checks for Flutterwave
        verification_checks = {
            'status': transaction_data.get('status') == 'successful',
            'amount': float(transaction_data.get('amount', 0)) >= float(payment.amount),
            'currency': transaction_data.get('currency', '').upper() == payment.currency.upper(),
            'tx_ref': transaction_data.get('tx_ref') == payment.reference_id
        }
        
        print(f"Flutterwave verification checks: {verification_checks}")
        
        if all(verification_checks.values()):
            # Payment successful
            payment.status = 2  # completed
            payment.channel = transaction_data.get('payment_type', 'card')
            payment.meta_data = transaction_data
            
            if payment.order_id and payment.orders:
                payment.orders.status = 6  # confirmed
            
            db.session.commit()
            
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
            # Payment failed
            payment.status = 3  # failed
            payment.channel = transaction_data.get('payment_type', 'unknown')
            payment.meta_data = transaction_data
            
            if payment.order_id and payment.orders:
                payment.orders.status = 7  # failed
                
            db.session.commit()
            
            failed_checks = [k for k, v in verification_checks.items() if not v]
            return error_response(
                f'Payment verification failed. Issues: {", ".join(failed_checks)}',
                status_code=400
            )

    except requests.RequestException as e:
        print(f"Flutterwave API request error: {str(e)}")
        return error_response(f'Network error during Flutterwave verification: {str(e)}', status_code=502)
    except Exception as e:
        traceback.print_exc()
        return error_response(f'Flutterwave verification error: {str(e)}', status_code=500)


def verify_opay_payment(payment):
    """Verify OPay payment"""
    try:
        # OPay verification endpoint and authentication
        headers = {
            "Authorization": f"Bearer {current_app.config['OPAY_SECRET_KEY']}",
            "Content-Type": "application/json",
            "MerchantId": current_app.config['OPAY_MERCHANT_ID']
        }

        verify_endpoint = f"https://api.opay.com/api/v1/international/transaction/status"
        payload = {
            "reference": payment.reference_id,
            "country": "NG"  # Adjust as needed
        }
        
        response = requests.post(verify_endpoint, json=payload, headers=headers, timeout=30)
        
        print(f"OPay API Response: {response.status_code} - {response.text}")
        
        if response.status_code != 200:
            return error_response('Failed to verify transaction with OPay', status_code=502)
            
        response_data = response.json()
        
        if response_data.get('code') != '00000':  # OPay success code
            return error_response('Invalid response from OPay', status_code=502)
            
        transaction_data = response_data.get('data', {})
        
        # Verification checks for OPay
        verification_checks = {
            'status': transaction_data.get('status') == 'SUCCESS',
            'amount': float(transaction_data.get('amount', 0)) >= float(payment.amount),
            'currency': transaction_data.get('currency', '').upper() == payment.currency.upper(),
            'reference': transaction_data.get('reference') == payment.reference_id
        }
        
        print(f"OPay verification checks: {verification_checks}")
        
        if all(verification_checks.values()):
            # Payment successful
            payment.status = 2  # completed
            payment.channel = transaction_data.get('payMethod', 'wallet')
            payment.meta_data = transaction_data
            
            if payment.order_id and payment.orders:
                payment.orders.status = 6  # confirmed
            
            db.session.commit()
            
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
            # Payment failed
            payment.status = 3  # failed
            payment.channel = transaction_data.get('payMethod', 'unknown')
            payment.meta_data = transaction_data
            
            if payment.order_id and payment.orders:
                payment.orders.status = 7  # failed
                
            db.session.commit()
            
            failed_checks = [k for k, v in verification_checks.items() if not v]
            return error_response(
                f'Payment verification failed. Issues: {", ".join(failed_checks)}',
                status_code=400
            )

    except requests.RequestException as e:
        print(f"OPay API request error: {str(e)}")
        return error_response(f'Network error during OPay verification: {str(e)}', status_code=502)
    except Exception as e:
        traceback.print_exc()
        return error_response(f'OPay verification error: {str(e)}', status_code=500)


# Additional utility endpoint for payment status check
@payment_bp.route('/payments/<payment_id>/status', methods=['GET'])
@jwt_required(optional=True)
@limiter.limit("50/minute")
def get_payment_status(payment_id):
    """Get current payment status"""
    try:
        payment = Payment.query.get(payment_id)
        if not payment:
            return error_response('Payment not found', status_code=404)
        
        # Optional authorization check
        current_user_id = get_jwt_identity()
        if current_user_id and payment.orders and payment.orders.user_id:
            if str(payment.orders.user_id) != str(current_user_id):
                return error_response('Unauthorized access', status_code=403)
        
        return success_response(
            messages="Payment status retrieved",
            data={
                'payment': {
                    'id': payment.id,
                    'reference_id': payment.reference_id,
                    'status': PAYMENT_STATUS[payment.status],
                    'amount': float(payment.amount),
                    'currency': payment.currency,
                    'channel': payment.channel,
                    'gateway': payment.gateway,
                    'created_at': payment.created_at.isoformat() if payment.created_at else None,
                    'updated_at': payment.updated_at.isoformat() if payment.updated_at else None
                }
            }
        )
        
    except Exception as e:
        traceback.print_exc()
        return error_response(f'Error retrieving payment status: {str(e)}', status_code=500)