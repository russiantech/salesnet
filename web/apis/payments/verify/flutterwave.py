import requests, traceback
from flask import current_app
from web.apis.models.orders import ORDER_STATUS
from web.apis.payments.verify import get_recommended_products
from web.apis.utils.serializers import error_response, success_response
from web.extensions import db

# Handles orders, subscriptions, or generic payments safely.
def verify_flutterwave_payment(payment, transaction_id):
    """Verify Flutterwave payment for orders, subscriptions, or other use cases"""
    try:
        headers = {
            "accept": "application/json",
            "Authorization": f"Bearer {current_app.config['FLUTTERWAVE_SECRET_KEY']}",
            "Content-Type": "application/json"
        }

        verify_endpoint = f"https://api.flutterwave.com/v3/transactions/{transaction_id}/verify"
        response = requests.get(verify_endpoint, headers=headers)

        current_app.logger.info(
            f"Verifying Flutterwave payment: tx_id={transaction_id}, "
            f"status={response.status_code}, body={response.text}"
        )

        if response.status_code != 200:
            return error_response(
                f'Flutterwave API error: {response.status_code} - {response.text}',
                status_code=response.status_code
            )

        response_data = response.json().get('data', {})

        # Convert amounts for comparison
        flutterwave_amount = float(response_data.get('amount', 0))
        expected_amount = float(payment.amount)

        verification_passed = (
            response_data.get('status') == "successful" and
            abs(flutterwave_amount - expected_amount) <= 1.0 and
            response_data.get('currency', '').lower() == payment.currency.lower() and
            response_data.get('tx_ref') == payment.reference_id
        )

        if not verification_passed:
            error_details = {
                'status_match': response_data.get('status') == "successful",
                'amount_match': f"{flutterwave_amount} == {expected_amount}",
                'currency_match': f"{response_data.get('currency')} == {payment.currency}",
                'reference_match': f"{response_data.get('tx_ref')} == {payment.reference_id}",
                'flutterwave_response': response_data
            }
            current_app.logger.error(f'Flutterwave verification failed: {error_details}')

            payment.status = 3  # failed
            payment.channel = response_data.get('payment_type', 'unknown')
            db.session.commit()

            return error_response(
                'Payment verification failed. Amount, currency or reference mismatch',
                status_code=400,
                data=error_details
            )

        # Payment passed
        payment.status = 2  # completed
        payment.transaction_id = response_data.get('id')
        payment.channel = response_data.get('payment_type', 'unknown')
        payment.payment_metadata = response_data

        response_payload = {
            'payment': {
                'id': payment.id,
                'reference': payment.reference_id,
                'status': payment.status,
                'amount': payment.amount,
                'currency': payment.currency
            },
            'gateway_data': response_data
        }

        # Handle associated entity
        if payment.orders:
            payment.orders.status = 6  # confirmed
            response_payload['order'] = {
                'id': payment.orders.id,
                'status': ORDER_STATUS[payment.orders.status],
            }
            response_payload['recommended_products'] = get_recommended_products(payment.orders)

        elif hasattr(payment, "subscription") and payment.subscription:
            payment.subscription.status = "active"  # adjust based on your enum/logic
            response_payload['subscription'] = {
                'id': payment.subscription.id,
                'status': payment.subscription.status
            }

        db.session.commit()

        return success_response('Payment verified successfully', data=response_payload)

    except requests.RequestException as e:
        traceback.print_exc()
        return error_response(f'Network error during Flutterwave verification: {str(e)}', status_code=502)
    except Exception as e:
        traceback.print_exc()
        current_app.logger.exception('Flutterwave verification error')
        return error_response(f'Flutterwave verification error: {str(e)}', status_code=500)

def verify_flutterwave_payment_0(payment, transaction_id):
    """Verify Flutterwave payment"""
    try:
        headers = {
            "accept": "application/json",
            "Authorization": f"Bearer {current_app.config['FLUTTERWAVE_SECRET_KEY']}",
            "Content-Type": "application/json"
        }

        verify_endpoint = f"https://api.flutterwave.com/v3/payments/{transaction_id}/verify"
        response = requests.get(verify_endpoint, headers=headers)
        print('response json', response.json())
        if response.status_code == 200:
            response_data = response.json().get('data', {})
            print('payment response_data', response_data)
            # Convert amounts to float for safe comparison
            flutterwave_amount = float(response_data.get('amount', 0))
            expected_amount = float(payment.amount)
            
            # Use tolerance-based comparison for floating points
            if (
                response_data.get('status') == "successful"
                and abs(flutterwave_amount - expected_amount) <= 1.0  # Allow 1 kobo difference
                and response_data.get('currency', '').lower() == payment.currency.lower()
                and response_data.get('tx_ref') == payment.reference_id
            ):
            # if (
            #     response_data.get('status') == "successful"
            #     and response_data.get('amount') >= payment.amount
            #     and response_data.get('currency') == payment.currency
            #     and response_data.get('tx_ref') == payment.reference_id
            # ):
                # Update payment status
                payment.status = 2
                payment.transaction_id = transaction_id
                payment.payment_metadata = response_data
                
                # Update order status
                # order.payment_status = 'completed'
                # order.status = 'confirmed'
                payment.orders.status = 6
                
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
                            'id': payment.order.id,
                            'status': ORDER_STATUS[payment.orders.status],
                            # 'payment_status': order.payment_status
                        },
                        'gateway_data': response_data
                    }
                )
            else:
                print(dict(payment))
                print(
                    {
                    'mismatch': {
                        'amount': f"{flutterwave_amount} != {expected_amount}",
                        'currency': f"{response_data.get('currency')} != {payment.currency}",
                        'reference': f"{response_data.get('reference')} != {payment.reference_id}"
                    }
                }
                )
                payment.status = 3
                payment.channel = response_data['payment_type']
                db.session.commit()
                return error_response(
                    f'Payment verification failed: {response_data.get("processor_response", "Invalid payment data")}',
                    status_code=400
                )
        else:
            return error_response('Failed to verify transaction with Flutterwave', status_code=502)

    except requests.RequestException as e:
        return error_response(f'Network error during Flutterwave verification: {str(e)}', status_code=502)
    
    except Exception as e:
        traceback.print_exc()
        return error_response(f'Flutterwave verification error: {str(e)}', status_code=500)

def verify_flutterwave_payment_1(payment, transaction_id):
    try:
        
        headers = {
            "accept": "application/json",
            "Authorization": f"Bearer {current_app.config['FLUTTERWAVE_SECRET_KEY']}",
            "Content-Type": "application/json"
        }

        # verify_endpoint = f"https://api.flutterwave.com/v3/transactions/288200108/verify"
        verify_endpoint = f"https://api.flutterwave.com/v3/transactions/{transaction_id}/verify"
        # verify_endpoint = "https://api.flutterwave.com/v3/transactions/verify_by_reference?tx_ref=DevRef002156"
        # response = requests.get(verify_endpoint, headers=headers)
        
        # verify_endpoint = f"https://api.flutterwave.com/v3/transactions/verify_by_reference?tx_ref={transaction_id}"
        response = requests.get(verify_endpoint, headers=headers)
        
        print(f"id: {transaction_id}, url: {verify_endpoint}, resp: {response.text}")
        
        # verify_endpoint = f"https://api.flutterwave.com/v3/transactions/{payment.reference_id}/verify"
        # response = requests.get(verify_endpoint, headers=headers, timeout=30)
        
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
            paystack_amount = float(response_data.get('amount', 0))
            expected_amount = float(payment.amount)
            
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
                        'status': ORDER_STATUS[payment.orders.status],
                    },
                    'gateway_data': response_data
                })
                
            else:
                # Detailed error logging
                error_details = {
                    'status_match': response_data.get('status') == "successful",
                    'amount_match': f"{paystack_amount} == {expected_amount}",
                    'currency_match': f"{response_data.get('currency')} == {payment.currency}",
                    'reference_match': f"{merchant_reference} == {our_reference}",
                    'paystack_response': response_data
                }
                current_app.logger.error(f'Flutterwave verification failed: {error_details}')

                # Update payment as failed
                payment.status = 3
                payment.meta_data = response_data
                payment.channel = response_data['payment_type']
                db.session.commit()
            
                return error_response(
                    'Payment verification failed. Reference mismatch or amount discrepancy',
                    status_code=400,
                    data=error_details
                )
        else:
            return error_response(
                f'Flutterwave API error: {response.status_code} - {response.text}',
                status_code=502
            )

    except requests.RequestException as e:
        return error_response(f'Network error during Flutterwave verification: {str(e)}', status_code=502)
    except Exception as e:
        current_app.logger.exception('Flutterwave verification error')
        return error_response(f'Flutterwave verification error: {str(e)}', status_code=500)

def verify_flutterwave_payment_2(payment, transaction_id):
    """Verify Flutterwave payment using flw_ref"""
    try:
        headers = {
            "accept": "application/json",
            "Authorization": f"Bearer {current_app.config['FLUTTERWAVE_SECRET_KEY']}",
            "Content-Type": "application/json"
        }

        print(f'flutterwave-verification transaction id -> {transaction_id} | {current_app.config['FLUTTERWAVE_SECRET_KEY']} ')
        
        # Use the correct endpoint with flw_ref
        # verify_endpoint = f"https://api.flutterwave.com/v3/transactions/{flw_ref}/verify"
        # verify_endpoint = f"https://api.flutterwave.com/v3/transactions/verify_by_reference?tx_ref={tx_ref}"
        
        # verify_by_txref_endpoint = f"https://api.flutterwave.com/v3/transactions/{tx_ref}"
        # verify_by_txid_endpoint = f"https://api.flutterwave.com/v3/transactions/{transaction_id}/verify"
        # response = requests.get(verify_by_txid_endpoint, headers=headers)
        
        verify_endpoint = f"https://api.flutterwave.com/v3/transactions/{transaction_id}/verify"
        
        response = requests.get(verify_endpoint, headers=headers)
        
        print(f"Verifying flutterwave-payment with transaction_id: {transaction_id}, status: {response.status_code}, {response.text}")
        
        if response.status_code == 200:
            response_data = response.json().get('data', {})
            
            # Convert amounts for comparison
            flutterwave_amount = float(response_data.get('amount', 0))
            expected_amount = float(payment.amount)
            
            # Check verification criteria
            verification_passed = (
                response_data.get('status') == "successful" and
                abs(flutterwave_amount - expected_amount) <= 1.0 and
                response_data.get('currency', '').lower() == payment.currency.lower() and
                response_data.get('tx_ref') == payment.reference_id
            )
            
            if verification_passed:
                # Update payment status
                payment.status = 2  # completed
                payment.transaction_id = response_data.get('id')
                payment.payment_metadata = response_data
                
                # Update order status
                if payment.orders:
                    payment.orders.status = 6  # confirmed
                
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
                        },
                        'gateway_data': response_data,
                        'recommended_products': get_recommended_products(payment.orders)
                    }
                )
                
            else:
                # Detailed error logging
                error_details = {
                    'status_match': response_data.get('status') == "successful",
                    'amount_match': f"{flutterwave_amount} == {expected_amount}",
                    'currency_match': f"{response_data.get('currency')} == {payment.currency}",
                    'reference_match': f"{response_data.get('tx_ref')} == {payment.reference_id}",
                    'flutterwave_response': response_data
                }
                current_app.logger.error(f'Flutterwave verification failed: {error_details}')

                payment.status = 3  # failed
                payment.channel = response_data.get('payment_type', 'unknown')
                db.session.commit()
                
                return error_response(
                    'Payment verification failed. Amount or currency mismatch',
                    status_code=400,
                    data=error_details
                )
        else:
            return error_response(
                f'Flutterwave API error: {response.status_code} - {response.text}',
                status_code=response.status_code
            )

    except requests.RequestException as e:
        traceback.print_exc()
        return error_response(f'Network error during Flutterwave verification: {str(e)}', status_code=502)
    except Exception as e:
        traceback.print_exc()
        current_app.logger.exception('Flutterwave verification error')
        return error_response(f'Flutterwave verification error: {str(e)}', status_code=500)


def verify_flutterwave_payment_3(payment, transaction_id):
    """Verify Flutterwave payment using transaction_id or tx_ref with retry logic"""
    import time
    
    try:
        
        headers = {
            "accept": "application/json",
            "Authorization": f"Bearer {current_app.config['FLUTTERWAVE_SECRET_KEY']}",
            "Content-Type": "application/json"
        }

        # Retry configuration
        max_retries = 3
        retry_delay = 5  # seconds
        
        for attempt in range(max_retries):
            print(f"Attempt {attempt + 1}/{max_retries} - Verifying transaction_id: {transaction_id}")
            
            # First, try to verify using the transaction_id (Flutterwave's ID)
            verify_endpoint = f"https://api.flutterwave.com/v3/transactions/{transaction_id}/verify"
            response = requests.get(verify_endpoint, headers=headers)
            
            print(f"Attempt {attempt + 1} - transaction_id response: status {response.status_code}")
            
            # If transaction_id fails, try using tx_ref (your reference)
            if response.status_code == 400 and "No transaction was found" in response.text:
                print(f"Transaction ID {transaction_id} not found, trying with tx_ref: {payment.reference_id}")
                
                # Try using the reference-based endpoint
                verify_by_ref_endpoint = f"https://api.flutterwave.com/v3/transactions/verify_by_reference?tx_ref={payment.reference_id}"
                response = requests.get(verify_by_ref_endpoint, headers=headers)
                print(f"Attempt {attempt + 1} - tx_ref response: status {response.status_code}")
            
            # If successful, break out of retry loop
            if response.status_code == 200:
                print(f"Verification successful on attempt {attempt + 1}")
                break
            
            # If this is not the last attempt and we got a "not found" error, wait before retry
            if attempt < max_retries - 1 and response.status_code == 400 and "No transaction was found" in response.text:
                print(f"Transaction not found yet, waiting {retry_delay} seconds before retry...")
                time.sleep(retry_delay)
                retry_delay *= 1.5  # Exponential backoff
            else:
                # For other errors, don't retry
                break
        
        print(f"Final response: status: {response.status_code}, {response.text}")
        
        if response.status_code == 200:
            response_data = response.json().get('data', {})
            
            # Convert amounts for comparison
            flutterwave_amount = float(response_data.get('amount', 0))
            expected_amount = float(payment.amount)
            
            # Check verification criteria
            verification_passed = (
                response_data.get('status') == "successful" and
                abs(flutterwave_amount - expected_amount) <= 1.0 and
                response_data.get('currency', '').lower() == payment.currency.lower() and
                response_data.get('tx_ref') == payment.reference_id
            )
            
            if verification_passed:
                # Update payment status
                payment.status = 2  # completed
                payment.transaction_id = response_data.get('id')  # Store Flutterwave's actual transaction ID
                payment.payment_metadata = response_data
                
                # Update order status
                if payment.orders:
                    payment.orders.status = 6  # confirmed
                
                db.session.commit()
                
                return success_response(
                    'Payment verified successfully', 
                    data={
                        'payment': {
                            'id': payment.id,
                            'reference': payment.reference_id,
                            'status': payment.status,
                            'amount': payment.amount,
                            'currency': payment.currency,
                            'flutterwave_transaction_id': response_data.get('id')
                        },
                        'order': {
                            'id': payment.orders.id,
                            'status': ORDER_STATUS[payment.orders.status],
                        },
                        'gateway_data': response_data,
                        'recommended_products': get_recommended_products(payment.orders)
                    }
                )
                
            else:
                # Detailed error logging
                error_details = {
                    'status_match': response_data.get('status') == "successful",
                    'amount_match': f"{flutterwave_amount} == {expected_amount}",
                    'currency_match': f"{response_data.get('currency')} == {payment.currency}",
                    'reference_match': f"{response_data.get('tx_ref')} == {payment.reference_id}",
                    'flutterwave_response': response_data
                }
                current_app.logger.error(f'Flutterwave verification failed: {error_details}')

                payment.status = 3  # failed
                payment.channel = response_data.get('payment_type', 'unknown')
                db.session.commit()
                
                return error_response(
                    'Payment verification failed. Amount or currency mismatch',
                    status_code=400,
                    data=error_details
                )
        else:
            return error_response(
                f'Flutterwave API error: {response.status_code} - {response.text}',
                status_code=response.status_code
            )

    except requests.RequestException as e:
        traceback.print_exc()
        return error_response(f'Network error during Flutterwave verification: {str(e)}', status_code=502)
    except Exception as e:
        traceback.print_exc()
        current_app.logger.exception('Flutterwave verification error')
        return error_response(f'Flutterwave verification error: {str(e)}', status_code=500)


