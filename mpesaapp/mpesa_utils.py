import requests
from requests.auth import HTTPBasicAuth
import base64
from datetime import datetime
import json


def get_access_token():
    """Get OAuth access token from M-Pesa API"""
    consumer_key = "PGuEzThn9v1xSi7LFIDiDaemfmq5EIVlv5LFuAXxJiGP01Fd"
    consumer_secret = "duzu0r6AfrukGxt7LAebtN33qTQflSHsMdY5Qzp2ArEF2KjOupfK8m5w5UaCBrRu"
    api_URL = "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"
    try:
        r = requests.get(api_URL, auth=HTTPBasicAuth(consumer_key, consumer_secret))
        r.raise_for_status()
        access_token = r.json()['access_token']
        return access_token
    except requests.exceptions.RequestException as e:
        print(f"Error getting access token: {e}")
        return None


def lipa_na_mpesa(phone_number, amount, account_reference=None, transaction_desc=None):
    """Initiate STK push request to M-Pesa API"""
    access_token = get_access_token()
    if not access_token:
        return {"error": "Failed to get access token"}
    api_url = "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"
    headers = {
        "Authorization": "Bearer {}".format(access_token),
        "Content-Type": "application/json"
    }

    business_short_code = "174379"
    passkey = "bfb279f9aa9bdbcf158e97dd71a467cd2e0c893059b10f78e6b72ada1ed2c919"


    if phone_number.startswith('0'):
        phone_number = "254" + phone_number[1:]
    elif not phone_number.startswith('254'):
        phone_number = "254" + phone_number


    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")


    password_string = business_short_code + passkey + timestamp
    password_bytes = password_string.encode("ascii")
    base64_encoded_password = base64.b64encode(password_bytes).decode("utf-8")


    account_ref = account_reference if account_reference else "CompanyXLTD"
    trans_desc = transaction_desc if transaction_desc else "Payment of X"


    payload = {
        "BusinessShortCode": business_short_code,
        "Password": base64_encoded_password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": int(amount),
        "PartyA": phone_number,
        "PartyB": business_short_code,
        "PhoneNumber": phone_number,
        "CallBackURL": "https://yourdomain.com/callback/",
        "AccountReference": account_ref,
        "TransactionDesc": trans_desc
    }

    print(f"Sending payload: {json.dumps(payload)}")

    try:
        response = requests.post(api_url, json=payload, headers=headers)
        print(f"Response status: {response.status_code}")
        print(f"Response text: {response.text}")
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error in STK push request: {e}")
        return {"error": str(e)}