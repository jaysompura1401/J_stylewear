import razorpay, json
from django.conf import settings
from django.shortcuts import render
from django.http import JsonResponse, HttpResponseBadRequest
from django.views.decorators.csrf import csrf_exempt

# Initialize client using settings values; if keys are empty, Razorpay will throw authentication error.
_client = razorpay.Client(auth=(getattr(settings, "RAZORPAY_KEY_ID", ""), getattr(settings, "RAZORPAY_KEY_SECRET", "")))

@csrf_exempt
def create_order(request):
    if request.method != "POST":
        return HttpResponseBadRequest("POST required")
    try:
        data = json.loads(request.body.decode("utf-8") if isinstance(request.body, (bytes, bytearray)) else request.body)
        amount = int(float(data.get("amount", 0))) * 100
        if amount <= 0:
            return HttpResponseBadRequest("Invalid amount")
        order = _client.order.create({"amount": amount, "currency": "INR", "payment_capture": 1})
        return JsonResponse({"order_id": order["id"], "amount": order["amount"]})
    except Exception as e:
        return HttpResponseBadRequest(str(e))

@csrf_exempt
def payment_success(request):
    if request.method != "POST":
        return HttpResponseBadRequest("POST required")
    payment_id = request.POST.get("razorpay_payment_id")
    order_id = request.POST.get("razorpay_order_id")
    signature = request.POST.get("razorpay_signature")
    if not (payment_id and order_id and signature):
        return HttpResponseBadRequest("Missing parameters")
    params_dict = {
        "razorpay_order_id": order_id,
        "razorpay_payment_id": payment_id,
        "razorpay_signature": signature
    }
    try:
        _client.utility.verify_payment_signature(params_dict)
        # TODO: mark the order in DB as paid here if you have an order model
        return render(request, "payments/success.html")
    except Exception:
        return render(request, "payments/fail.html")
