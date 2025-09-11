import requests, traceback
from flask import current_app
from web.apis.models.orders import ORDER_STATUS
from web.apis.models.payments import PAYMENT_STATUS
from web.apis.utils.serializers import error_response, success_response
from web.extensions import db

# def verify_opay_payment(payment, transaction_id, order):
#     """Verify OPay payment"""
#     try:
#         headers = {
#             "accept": "application/json",
#             "Authorization": f"Bearer {current_app.config['OPAY_SECRET_KEY']}",
#             "Content-Type": "application/json",
#             "MerchantId": current_app.config['OPAY_MERCHANT_ID']
#         }

#         verify_endpoint = f"https://sandboxapi.opaycheckout.com/api/v1/international/transaction/status"
        
#         payload = {
#             "orderNo": transaction_id,
#             "reference": payment.reference
#         }
        
#         response = requests.post(verify_endpoint, json=payload, headers=headers)

#         if response.status_code == 200:
#             response_data = response.json().get('data', {})
#             if (
#                 response_data.get('status') == "SUCCESS"
#                 and response_data.get('amount') >= payment.amount * 100  # Amount in cents
#                 and response_data.get('currency') == payment.currency
#                 and response_data.get('reference') == payment.reference
#             ):
#                 # Update payment status
#                 payment.status = 'successful'
#                 payment.transaction_id = transaction_id
#                 payment.gateway_response = response_data
                
#                 # Update order status
#                 order.payment_status = 'completed'
#                 order.status = 'confirmed'
                
#                 db.session.commit()
                
#                 return success_response(
#                     'Payment verified successfully', 
#                     data={
#                         'payment': {
#                             'id': payment.id,
#                             'reference': payment.reference,
#                             'status': payment.status,
#                             'amount': payment.amount,
#                             'currency': payment.currency
#                         },
#                         'order': {
#                             'id': order.id,
#                             'status': order.status,
#                             'payment_status': order.payment_status
#                         },
#                         'gateway_data': response_data
#                     }
#                 )
#             else:
#                 payment.status = 'failed'
#                 db.session.commit()
#                 return error_response(
#                     f'Payment verification failed: {response_data.get("message", "Invalid payment data")}',
#                     status_code=400
#                 )
#         else:
#             return error_response('Failed to verify transaction with OPay', status_code=502)

#     except requests.RequestException as e:
#         return error_response(f'Network error during OPay verification: {str(e)}', status_code=502)
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f'OPay verification error: {str(e)}', status_code=500)
    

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

