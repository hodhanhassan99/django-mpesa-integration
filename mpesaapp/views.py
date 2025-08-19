from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.contrib import messages
from .mpesa_utils import lipa_na_mpesa
from .models import MpesaTransaction
import json


def home(request):
    return render(request, 'home.html')


def stk_push(request):
    if request.method == 'POST':

        phone = request.POST.get('phone')
        amount = request.POST.get('amount')
        account_ref = request.POST.get('account_ref')
        description = request.POST.get('description')


        if not phone:
            messages.error(request, "Phone number is required")
            return redirect('stk_push')
        if not amount:
            messages.error(request, "Amount is required")
            return redirect('stk_push')


        phone = ''.join(filter(str.isdigit, phone))
        if phone.startswith('0'):
            phone = '254' + phone[1:]
        elif not phone.startswith('254'):
            phone = '254' + phone

        print(f"Formatted phone: {phone}, Amount: {amount}")


        try:
            transaction = MpesaTransaction.objects.create(
                phone_number=phone,
                amount=amount,
                account_ref=account_ref,
                description=description
            )
            print("Transaction created successfully")
        except Exception as e:
            messages.error(request, f"Error creating transaction: {str(e)}")
            return redirect('stk_push')


        try:
            response = lipa_na_mpesa(
                phone_number=phone,
                amount=amount,
                account_reference=account_ref,
                transaction_desc=description
            )
            print(f"M-Pesa API response: {response}")
        except Exception as e:
            print(f"Error calling M-Pesa API: {str(e)}")
            messages.error(request, f"Error calling M-Pesa API: {str(e)}")
            return redirect('stk_push')


        if 'CheckoutRequestID' in response:
            transaction.checkout_request_id = response['CheckoutRequestID']
            transaction.save()


        if response.get('ResponseCode') == '0':
            messages.success(request, 'Sent successfully!')
        else:

            error_message = response.get('errorMessage', 'Failed to send STK Push')
            if 'error' in response:
                error_message = response['error']
            messages.error(request, f"Error: {error_message}")

        return redirect('stk_push')
    return render(request, 'stk_push.html')


def stk_push_api(request):
    phone = request.GET.get('phone', '254708374149')
    amount = request.GET.get('amount', '100')

    transaction = MpesaTransaction.objects.create(phone_number=phone, amount=amount)

    response = lipa_na_mpesa(phone, amount)

    if 'CheckoutRequestID' in response:
        transaction.checkout_request_id = response['CheckoutRequestID']
        transaction.save()
    else:
        transaction.status = 'Failed'
        transaction.result_desc = response.get('error', 'Unknown error')
        transaction.save()
    return JsonResponse(response)


@csrf_exempt
def mpesa_callback(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            stk_callback = data.get('Body', {}).get('stkCallback', {})
            checkout_request_id = stk_callback.get('CheckoutRequestID')
            result_code = stk_callback.get('ResultCode')
            result_desc = stk_callback.get('ResultDesc')
            try:
                transaction = MpesaTransaction.objects.get(checkout_request_id=checkout_request_id)
                transaction.result_code = result_code
                transaction.result_desc = result_desc
                if result_code == 0:
                    transaction.status = 'Completed'
                    callback_metadata = stk_callback.get('CallbackMetadata', {}).get('Item', [])
                    for item in callback_metadata:
                        if item.get('Name') == 'MpesaReceiptNumber':
                            transaction.mpesa_receipt_number = item.get('Value')
                else:
                    transaction.status = 'Failed'
                transaction.save()
                print(f"Transaction {checkout_request_id} updated: {transaction.status}")
            except MpesaTransaction.DoesNotExist:
                print(f"Transaction with CheckoutRequestID {checkout_request_id} not found")
            return JsonResponse({"ResultCode": 0, "ResultDesc": "Accepted"})
        except Exception as e:
            print(f"Error processing callback: {str(e)}")
            return JsonResponse({"ResultCode": 1, "ResultDesc": "Rejected"}, status=400)
    return JsonResponse({"ResultCode": 1, "ResultDesc": "Invalid request method"}, status=405)