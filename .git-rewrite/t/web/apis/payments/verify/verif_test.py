
from os import getenv
from dotenv import load_dotenv
import requests

load_dotenv()
# Flutterwave secret key
FLW_SECRET_KEY = getenv('FLUTTERWAVE_TEST_SK') 
PAYSTACK_SECRET_KEY = getenv('PAYSTACK_TEST_SK') 
# print(FLW_SECRET_KEY)
# Transaction ID to verify
transaction_id = '9460642'
transaction_id = '9550125'
transaction_id = '9552006'
transaction_id = '9552302'
transaction_id = '9552318'

# Endpoint
# verify_endpoint = f"https://api.flutterwave.com/v3/transactions/{transaction_id}/verify"

# # Headers
# headers = {
#     "Authorization": f"Bearer {FLW_SECRET_KEY}",
#     "Content-Type": "application/json"
# }

headers = {
    "accept": "application/json",
    "Authorization": f"Bearer {PAYSTACK_SECRET_KEY}",
    "Content-Type": "application/json"
}

transaction_id = 'T973767319179551'
transaction_id = 'T706137086209273'

verify_endpoint = f"https://api.paystack.co/transaction/verify/{transaction_id}"


def verify_transaction():
    try:
        response = requests.get(verify_endpoint, headers=headers)
        response.raise_for_status()  # Raise HTTPError for bad responses (4xx or 5xx)

        data = response.json()
        print("✅ Verification successful!")
        print(f"status -> {response.status_code}")
        print("Status:", data.get("status"))
        print("Payment Info:", data.get("data"))

    except requests.exceptions.HTTPError as http_err:
        print(f"HTTP error occurred: {http_err}")
        if response.content:
            print("Response:", "SECRET_KEY", response.status_code, response.text)
    except Exception as err:
        print(f"Other error occurred: {err}")


if __name__ == "__main__":
    verify_transaction()
