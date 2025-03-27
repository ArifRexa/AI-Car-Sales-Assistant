import stripe
import os
from dotenv import load_dotenv
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny  # Example permission
from .serializers import SubscriptionSerializer
from drf_yasg.utils import swagger_auto_schema  # Import for Swagger
from drf_yasg import openapi
load_dotenv()

stripe.api_key = os.getenv("STRIPE_SECRET_KEY")

# Example price IDs from Stripe
PRICE_IDS = {
    "basic_monthly": "price_1R6mPpPB9pbNYRr0wDTxN12X",
    "enterprise_monthly": "price_1R6mPqPB9pbNYRr0yROgsOgA",
    "executive_monthly": "price_1R6mPqPB9pbNYRr0QJ4V2dm0",
    "basic_yearly": "price_1R6mPrPB9pbNYRr0hhSMLpEv",
    "enterprise_yearly": "price_1R6mPsPB9pbNYRr0eBnC1Aqm",
    "executive_yearly": "price_1R6mPsPB9pbNYRr0nqqLh6xo",
}

class CreateSubscriptionView(APIView):
    serializer_class = SubscriptionSerializer
    permission_classes = [AllowAny]  # Example permission

    @swagger_auto_schema(
        request_body=SubscriptionSerializer,  # Link the serializer for request body
        responses={
            status.HTTP_201_CREATED: openapi.Response(
                description="Subscription created successfully",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'subscriptionId': openapi.Schema(type=openapi.TYPE_STRING),
                        'clientSecret': openapi.Schema(type=openapi.TYPE_STRING),
                    }
                )
            ),
            status.HTTP_400_BAD_REQUEST: openapi.Response(
                description="Invalid request data or Stripe error",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'error': openapi.Schema(type=openapi.TYPE_STRING),
                    }
                )
            ),
        },
        operation_description="Create a Stripe subscription for a given plan."
    )
    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid():
            try:
                plan = serializer.validated_data["plan"]
                payment_method_id = serializer.validated_data["payment_method"]
                email = serializer.validated_data["email"]

                # Create a customer
                customer = stripe.Customer.create(
                    payment_method=payment_method_id,
                    email=email,
                    invoice_settings={"default_payment_method": payment_method_id},
                )

                # Create a subscription
                subscription = stripe.Subscription.create(
                    customer=customer.id,
                    items=[{"price": PRICE_IDS[plan]}],
                    expand=["latest_invoice.payment_intent"],
                )

                return Response({
                    "subscriptionId": subscription.id,
                    "clientSecret": subscription.latest_invoice.payment_intent.client_secret,
                }, status=status.HTTP_201_CREATED)
            except stripe.error.StripeError as e:
                return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

































# from django.shortcuts import render
# import stripe
# import os
# import json
# from django.conf import settings
# from django.http import JsonResponse
# from django.views.decorators.csrf import csrf_exempt
# from orders.models import VehicleItemOrder
# from payments.models import VehicleItemOrderPayment
# from utils.authentication.tools.contact_tools import load_contact_details
# from utils.payments.emails import send_inventory_item_payment_succesful_notification

# # Set the Stripe secret key
# stripe.api_key = settings.STRIPE_SECRET_KEY

# INVOICE_FOLDER = os.path.join(settings.BASE_DIR, "invoices")


# @csrf_exempt
# def inventory_item_stripe_webhook(request):
#     if request.method == "POST":
#         payload = request.body
#         sig_header = request.META.get("HTTP_STRIPE_SIGNATURE")

#         # Verify the webhook signature
#         try:
#             event = stripe.Webhook.construct_event(
#                 payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
#             )

#         except ValueError as e:
#             # Invalid payload
#             return JsonResponse({"error": str(e)}, status=400)
#         except stripe.error.SignatureVerificationError as e:
#             # Invalid signature
#             return JsonResponse({"error": str(e)}, status=400)

#         # Handle the event
#         if event["type"] == "payment_intent.succeeded":
#             try:
#                 stripe_intent = event["data"]["object"]
#                 metadata = stripe_intent["metadata"]

#                 # Get the paid amount (in cents)
#                 amount_received = stripe_intent["amount_received"]
#                 amount_received_usd = amount_received / 100

#                 order_id = metadata["order_id"]
#                 vehicle_item_order = VehicleItemOrder.objects.get(id=order_id)

#                 # Create a VehicleItemOrderPayment
#                 payment_obj = VehicleItemOrderPayment.objects.create(
#                     order=vehicle_item_order,
#                     payment_id=stripe_intent.id,
#                     total_paid_amount=amount_received_usd,
#                 )
#                 vehicle_item_order.order_status = "paid"
#                 vehicle_item_order.save()

#                 # Create Invoice
#                 contact_details = load_contact_details(vehicle_item_order.user.id)
#                 items_obj = vehicle_item_order.vehicle_order_details.all()

#                 items_list = [
#                     {
#                         "name": item.item.name,
#                         "quantity": item.quantity,
#                         "price": float(item.item.price),
#                     }
#                     for item in items_obj
#                 ]

#                 invoice_data = {
#                     "payment_id": stripe_intent.id,
#                     "contact_details": contact_details,
#                     "items": items_list,
#                     "total_price": amount_received_usd,
#                 }

#                 # ✅ Ensure `invoices/` directory exists
#                 # if not os.path.exists(INVOICE_FOLDER):
#                 #     os.makedirs(INVOICE_FOLDER)

#                 # # ✅ Save each invoice in a unique file
#                 # invoice_file_path = os.path.join(
#                 #     INVOICE_FOLDER, f"invoice_{stripe_intent.id}.json"
#                 # )

#                 # with open(invoice_file_path, "w") as f:
#                 #     json.dump(invoice_data, f, indent=4)

#                 # Send invoice and payment information in the email.
#                 if contact_details.get("email"):
#                     send_inventory_item_payment_succesful_notification(
#                         contact_details["email"], invoice_data
#                     )

#             except VehicleItemOrder.DoesNotExist:
#                 return JsonResponse({"error": "Order not found"}, status=404)
#             except Exception as e:
#                 return JsonResponse(
#                     {"error": f"Error processing payment intent: str{e}"}, status=500
#                 )

#         return JsonResponse({"status": "success"}, status=200)

#     return JsonResponse({"error": "Method not allowed"}, status=405)
