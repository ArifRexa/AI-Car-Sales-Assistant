import os

import stripe
from djstripe.models import Customer, Price, Product, Subscription
from dotenv import load_dotenv
from drf_yasg.utils import swagger_auto_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny  # Example permission
from rest_framework.response import Response

from authentication import models
from authentication.permissions import IsDealer

from . import serializers

load_dotenv()

stripe.api_key = os.getenv("STRIPE_SECRET_KEY")
# endpoint_secret = os.getenv("STRIPE_WEBHOOK_SECRET")
# endpoint_secret = 'whsec_yVw7r5fsJTr2akL2mHVViPHGUeqocOHX'
# if not endpoint_secret:
#     raise ValueError("STRIPE_WEBHOOK_SECRET not found in environment")
# print(f"Loaded endpoint secret: {endpoint_secret}")
# # Example price IDs from Stripe
# PRICE_IDS = {
#     "basic_monthly": "price_1R6mPpPB9pbNYRr0wDTxN12X",
#     "enterprise_monthly": "price_1R6mPqPB9pbNYRr0yROgsOgA",
#     "executive_monthly": "price_1R6mPqPB9pbNYRr0QJ4V2dm0",
#     "basic_yearly": "price_1R6mPrPB9pbNYRr0hhSMLpEv",
#     "enterprise_yearly": "price_1R6mPsPB9pbNYRr0eBnC1Aqm",
#     "executive_yearly": "price_1R6mPsPB9pbNYRr0nqqLh6xo",
# }

# class CreateSubscriptionView(APIView):
#     serializer_class = SubscriptionSerializer
#     permission_classes = [AllowAny]  # Example permission

#     @swagger_auto_schema(
#         tags=["Payments"],  # Define the tag for the endpoint
#         request_body=SubscriptionSerializer,  # Link the serializer for request body
#         responses={
#             status.HTTP_201_CREATED: openapi.Response(
#                 description="Subscription created successfully",
#                 schema=openapi.Schema(
#                     type=openapi.TYPE_OBJECT,
#                     properties={
#                         'subscriptionId': openapi.Schema(type=openapi.TYPE_STRING),
#                         'clientSecret': openapi.Schema(type=openapi.TYPE_STRING),
#                     }
#                 )
#             ),
#             status.HTTP_400_BAD_REQUEST: openapi.Response(
#                 description="Invalid request data or Stripe error",
#                 schema=openapi.Schema(
#                     type=openapi.TYPE_OBJECT,
#                     properties={
#                         'error': openapi.Schema(type=openapi.TYPE_STRING),
#                     }
#                 )
#             ),
#         },
#         operation_description="Create a Stripe subscription for a given plan."
#     )
#     def post(self, request, *args, **kwargs):
#         serializer = self.serializer_class(data=request.data)
#         if serializer.is_valid():
#             try:
#                 plan = serializer.validated_data["plan"]
#                 payment_method_id = serializer.validated_data["payment_method"]
#                 email = serializer.validated_data["email"]

#                 # Create a customer
#                 customer = stripe.Customer.create(
#                     payment_method=payment_method_id,
#                     email=email,
#                     invoice_settings={"default_payment_method": payment_method_id},
#                 )

#                 # Create a subscription
#                 subscription = stripe.Subscription.create(
#                     customer=customer.id,
#                     items=[{"price": PRICE_IDS[plan]}],
#                     expand=["latest_invoice.payment_intent"],
#                 )

#                 return Response({
#                     "subscriptionId": subscription.id,
#                     "clientSecret": subscription.latest_invoice.payment_intent.client_secret,
#                 }, status=status.HTTP_201_CREATED)
#             except stripe.error.StripeError as e:
#                 return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# # class CreateCheckoutSessionView(APIView):
# #     serializer_class = CheckoutSessionSerializer
# #     permission_classes = [AllowAny]

# #     @swagger_auto_schema(
# #         tags=["Payments"],
# #         request_body=CheckoutSessionSerializer,
# #         responses={
# #             status.HTTP_200_OK: openapi.Response(
# #                 description='Checkout session created',
# #                 schema=openapi.Schema(
# #                     type=openapi.TYPE_OBJECT,
# #                     properties={'sessionId': openapi.Schema(type=openapi.TYPE_STRING)}
# #                 )
# #             ),
# #             status.HTTP_400_BAD_REQUEST: openapi.Response(
# #                 description='Invalid request data or Stripe error',
# #                 schema=openapi.Schema(
# #                     type=openapi.TYPE_OBJECT,
# #                     properties={'error': openapi.Schema(type=openapi.TYPE_STRING)}
# #                 )
# #             ),
# #         }
# #     )
# #     def post(self, request, *args, **kwargs):
# #         serializer = self.serializer_class(data=request.data)
# #         if serializer.is_valid():
# #             plan = serializer.validated_data["plan"]
# #             currency = serializer.validated_data["currency"]

# #             try:
# #                 session = stripe.checkout.Session.create(
# #                     payment_method_types=['card'],
# #                     line_items=[{
# #                         'price': PRICE_IDS[plan],
# #                         'quantity': 1,
# #                     }],
# #                     mode='subscription',
# #                     success_url='http://127.0.0.1:5500/success.html?session_id={CHECKOUT_SESSION_ID}',
# #                     cancel_url='http://127.0.0.1:5500/index.html',
# #                     currency=currency,
# #                     metadata={'plan': plan},  # Store plan in metadata for webhook
# #                 )
# #                 return Response({"sessionId": session.id}, status=status.HTTP_200_OK)
# #             except stripe.error.StripeError as e:
# #                 return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
# #         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# # Simple IP-to-currency mapping (expand with a geolocation service in production)
# REGION_CURRENCY_MAP = {
#     'US': 'usd',
#     'GB': 'gbp',
#     'EU': 'eur',  # Simplified, refine with specific countries
#     'CA': 'cad',
#     'AU': 'aud',
#     'JP': 'jpy',
#     'IN': 'inr',
# }

# def get_user_currency(request):
#     # For demo, use a header or IP (in production, use geoip2 or similar)
#     # Example: X-Forwarded-For for IP (via ngrok or proxy)
#     user_ip = request.META.get('HTTP_X_FORWARDED_FOR', request.META.get('REMOTE_ADDR'))
#     # Mock region detection (replace with real geolocation)
#     if '127.0.0.1' in user_ip:  # Localhost test
#         return 'usd'
#     # Add logic for real IP-to-region mapping here
#     return 'usd'  # Default fallback

# class CreateCheckoutSessionView(APIView):
#     serializer_class = CheckoutSessionSerializer
#     permission_classes = [AllowAny]

#     @swagger_auto_schema(
#         tags=["Payments"],
#         request_body=CheckoutSessionSerializer,
#         responses={
#             status.HTTP_200_OK: openapi.Response(
#                 description='Checkout session created',
#                 schema=openapi.Schema(
#                     type=openapi.TYPE_OBJECT,
#                     properties={'sessionId': openapi.Schema(type=openapi.TYPE_STRING)}
#                 )
#             ),
#             status.HTTP_400_BAD_REQUEST: openapi.Response(
#                 description='Invalid request data or Stripe error',
#                 schema=openapi.Schema(
#                     type=openapi.TYPE_OBJECT,
#                     properties={'error': openapi.Schema(type=openapi.TYPE_STRING)}
#                 )
#             ),
#         }
#     )
#     def post(self, request, *args, **kwargs):
#         serializer = self.serializer_class(data=request.data)
#         if serializer.is_valid():
#             plan = serializer.validated_data["plan"]
#             currency = serializer.validated_data["currency"]  # Use frontend-provided currency

#             try:
#                 session = stripe.checkout.Session.create(
#                     payment_method_types=['card'],
#                     line_items=[{
#                         'price': PRICE_IDS[plan],
#                         'quantity': 1,
#                     }],
#                     mode='subscription',
#                     success_url='http://127.0.0.1:5500/success.html?session_id={CHECKOUT_SESSION_ID}',
#                     cancel_url='http://127.0.0.1:5500/index.html',
#                     currency=currency.lower(),  # Ensure lowercase for Stripe
#                     metadata={'plan': plan, 'currency': currency},
#                 )
#                 return Response({"sessionId": session.id}, status=status.HTTP_200_OK)
#             except stripe.error.StripeError as e:
#                 return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# class UpdateSubscriptionView(APIView):
#     serializer_class = UpdateSubscriptionSerializer
#     permission_classes = [AllowAny]

#     @swagger_auto_schema(
#         tags=["Payments"],
#         request_body=UpdateSubscriptionSerializer,
#         responses={
#             status.HTTP_200_OK: "Subscription updated",
#             status.HTTP_400_BAD_REQUEST: "Invalid request or Stripe error"
#         }
#     )
#     def post(self, request, *args, **kwargs):
#         serializer = self.serializer_class(data=request.data)
#         if serializer.is_valid():
#             subscription_id = serializer.validated_data["subscription_id"]
#             new_plan = serializer.validated_data["new_plan"]

#             try:
#                 subscription = stripe.Subscription.retrieve(subscription_id)
#                 updated_subscription = stripe.Subscription.modify(
#                     subscription_id,
#                     items=[{
#                         'id': subscription['items']['data'][0]['id'],
#                         'price': PRICE_IDS[new_plan],
#                     }],
#                     proration_behavior='create_prorations',
#                 )
#                 # Update database
#                 sub = Subscription.objects.get(subscription_id=subscription_id)
#                 sub.plan = new_plan
#                 sub.save()
#                 print(f"User notified: Subscription {subscription_id} updated to {new_plan}")
#                 return Response({"message": "Subscription updated", "subscription": updated_subscription}, status=status.HTTP_200_OK)
#             except stripe.error.StripeError as e:
#                 return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# @csrf_exempt
# def stripe_webhook(request):
#     payload = request.body
#     sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')

#     # Debug prints
#     print(f"Received payload: {payload}")
#     print(f"Received signature header: {sig_header}")
#     print(f"Expected endpoint secret: {endpoint_secret}")

#     try:
#         event = stripe.Webhook.construct_event(payload, sig_header, endpoint_secret)
#         print(f"Event constructed successfully: {event['type']}")
#     except ValueError as e:
#         print(f"ValueError in webhook: {e}")
#         return HttpResponse(status=400)
#     except stripe.error.SignatureVerificationError as e:
#         print(f"SignatureVerificationError in webhook: {e}")
#         return HttpResponse(status=400)

#     # Rest of your webhook logic...
#     if event['type'] == 'checkout.session.completed':
#         session = event['data']['object']
#         subscription_id = session['subscription']
#         plan = session['metadata'].get('plan', 'unknown')
#         customer_email = session['customer_details']['email'] if session['customer_details'] else 'test@example.com'
#         Subscription.objects.update_or_create(
#             subscription_id=subscription_id,
#             defaults={'plan': plan, 'email': customer_email, 'status': 'active'}
#         )
#         send_mail(
#             'Subscription Created',
#             f'Your subscription {subscription_id} for {plan} is active!',
#             settings.DEFAULT_FROM_EMAIL,
#             [customer_email],
#             fail_silently=False,
#         )
#         print(f"User notified: Subscription {subscription_id} created for {customer_email} with plan {plan}")

#     elif event['type'] == 'invoice.payment_succeeded':
#         invoice = event['data']['object']
#         subscription_id = invoice['subscription']
#         try:
#             sub = Subscription.objects.get(subscription_id=subscription_id)
#             print(f"User notified: Payment succeeded for {sub.email} - Subscription: {subscription_id}")
#         except Subscription.DoesNotExist:
#             print(f"Subscription {subscription_id} not found in database")

#     elif event['type'] == 'customer.subscription.deleted':
#         subscription = event['data']['object']
#         subscription_id = subscription['id']
#         try:
#             sub = Subscription.objects.get(subscription_id=subscription_id)
#             sub.status = 'canceled'
#             sub.save()
#             print(f"User notified: Subscription {subscription_id} canceled for {sub.email}")
#         except Subscription.DoesNotExist:
#             print(f"Subscription {subscription_id} not found in database")

#     elif event['type'] == 'charge.refunded':
#         refund = event['data']['object']
#         payment_intent_id = refund['payment_intent']
#         subscription = stripe.Subscription.list(payment_intent=payment_intent_id, limit=1)
#         if subscription['data']:
#             subscription_id = subscription['data'][0]['id']
#             try:
#                 sub = Subscription.objects.get(subscription_id=subscription_id)
#                 print(f"User notified: Refund of {refund['amount']} processed for {sub.email} - Subscription: {subscription_id}")
#             except Subscription.DoesNotExist:
#                 print(f"Subscription {subscription_id} not found in database")
#         else:
#             print(f"Refund processed but no subscription linked to Payment Intent: {payment_intent_id}")

#     return HttpResponse(status=200)


# @csrf_exempt
# def stripe_webhook(request):
#     payload = request.body
#     sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')

#     # Debug prints
#     print(f"Received payload: {payload}")
#     print(f"Received signature header: {sig_header}")
#     print(f"Expected endpoint secret: {endpoint_secret}")

#     # Ignore invalid requests
#     if not payload or not sig_header:
#         print("Invalid request: Empty payload or missing signature header")
#         return HttpResponse(status=400)

#     try:
#         event = stripe.Webhook.construct_event(payload, sig_header, endpoint_secret)
#         print(f"Event constructed successfully: {event['type']}")
#     except ValueError as e:
#         print(f"ValueError in webhook: {e}")
#         return HttpResponse(status=400)
#     except stripe.error.SignatureVerificationError as e:
#         print(f"SignatureVerificationError in webhook: {e}")
#         return HttpResponse(status=400)

#     # Rest of your webhook logic...
#     if event['type'] == 'checkout.session.completed':
#         session = event['data']['object']
#         subscription_id = session['subscription']
#         plan = session['metadata'].get('plan', 'unknown')
#         customer_email = session['customer_details']['email'] if session['customer_details'] else 'test@example.com'
#         Subscription.objects.update_or_create(
#             subscription_id=subscription_id,
#             defaults={'plan': plan, 'email': customer_email, 'status': 'active'}
#         )
#         send_mail(
#             'Subscription Created',
#             f'Your subscription {subscription_id} for {plan} is active!',
#             settings.DEFAULT_FROM_EMAIL,
#             [customer_email],
#             fail_silently=False,
#         )
#         print(f"User notified: Subscription {subscription_id} created for {customer_email} with plan {plan}")

#     elif event['type'] == 'invoice.payment_succeeded':
#         invoice = event['data']['object']
#         subscription_id = invoice['subscription']
#         try:
#             sub = Subscription.objects.get(subscription_id=subscription_id)
#             print(f"User notified: Payment succeeded for {sub.email} - Subscription: {subscription_id}")
#         except Subscription.DoesNotExist:
#             print(f"Subscription {subscription_id} not found in database")

#     elif event['type'] == 'customer.subscription.deleted':
#         subscription = event['data']['object']
#         subscription_id = subscription['id']
#         try:
#             sub = Subscription.objects.get(subscription_id=subscription_id)
#             sub.status = 'canceled'
#             sub.save()
#             print(f"User notified: Subscription {subscription_id} canceled for {sub.email}")
#         except Subscription.DoesNotExist:
#             print(f"Subscription {subscription_id} not found in database")

#     elif event['type'] == 'charge.refunded':
#         refund = event['data']['object']
#         payment_intent_id = refund['payment_intent']
#         subscription = stripe.Subscription.list(payment_intent=payment_intent_id, limit=1)
#         if subscription['data']:
#             subscription_id = subscription['data'][0]['id']
#             try:
#                 sub = Subscription.objects.get(subscription_id=subscription_id)
#                 print(f"User notified: Refund of {refund['amount']} processed for {sub.email} - Subscription: {subscription_id}")
#             except Subscription.DoesNotExist:
#                 print(f"Subscription {subscription_id} not found in database")
#         else:
#             print(f"Refund processed but no subscription linked to Payment Intent: {payment_intent_id}")

#     return HttpResponse(status=200)

# @csrf_exempt
# def stripe_webhook(request):
#     payload = request.body
#     sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')

#     if not payload or not sig_header:
#         print("Invalid request: Empty payload or missing signature header")
#         return HttpResponse(status=400)

#     try:
#         event = stripe.Webhook.construct_event(payload, sig_header, endpoint_secret)
#         print(f"Event constructed successfully: {event['type']}")
#     except ValueError as e:
#         print(f"ValueError in webhook: {e}")
#         return HttpResponse(status=400)
#     except stripe.error.SignatureVerificationError as e:
#         print(f"SignatureVerificationError in webhook: {e}")
#         return HttpResponse(status=400)

#     if event['type'] == 'checkout.session.completed':
#         session = event['data']['object']
#         subscription_id = session['subscription']
#         plan = session['metadata'].get('plan', 'unknown')
#         currency = session['metadata'].get('currency', 'usd')  # Get currency from metadata
#         customer_email = session['customer_details']['email'] if session['customer_details'] else 'test@example.com'
#         Subscription.objects.update_or_create(
#             subscription_id=subscription_id,
#             defaults={'plan': plan, 'email': customer_email, 'status': 'active', 'currency': currency}
#         )
#         send_mail(
#             'Subscription Created',
#             f'Your subscription {subscription_id} for {plan} is active! Amount in {currency.upper()}',
#             settings.DEFAULT_FROM_EMAIL,
#             [customer_email],
#             fail_silently=False,
#         )
#         print(f"User notified: Subscription {subscription_id} created for {customer_email} with plan {plan}")
#     # Rest unchanged...

#     return HttpResponse(status=200)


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


class SubscriptionViewSets(viewsets.ViewSet):
    permission_classes = [IsDealer]

    def get_permissions(self):
        if self.action == "available_plans":
            return [AllowAny()]
        if self.action == "available_minute_plans":
            return [AllowAny()]
        return super().get_permissions()

    @swagger_auto_schema(tags=["Stripe APIs"])
    @action(detail=False, methods=["get"])
    def available_plans(self, request):
        products = Product.objects.filter(
            active=True,
            prices__type="recurring",
            prices__recurring__isnull=False,
        )
        serializer = serializers.ProductSerializer(products, many=True)
        return Response(serializer.data)

    @swagger_auto_schema(tags=["Stripe APIs"])
    @action(detail=False, methods=["get"])
    def available_minute_plans(self, request):
        products = Product.objects.filter(
            active=True, prices__type="one_time", prices__recurring__isnull=True
        )
        serializer = serializers.ProductSerializer(products, many=True)
        return Response(serializer.data)

    @swagger_auto_schema(
        request_body=serializers.CreateSubscriptionSerializer,
        tags=["Stripe APIs"],
    )
    @action(detail=False, methods=["post"])
    def create_subscription(self, request):
        dealer = models.Dealer.objects.get(user=request.user)
        if dealer.has_active_subscription:
            return Response(
                {"error": "You already have an active subscription"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        price_id = request.data.get("price_id")
        if not price_id:
            return Response(
                {"error": "Price ID is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            price_obj = Price.objects.get(id=price_id, active=True)
            dealer = request.user.dealer_details

        except Price.DoesNotExist:
            return Response(
                {"error": "Price object does not exist"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        except Exception as e:
            return Response(
                {"error": f"{str(e)}"}, status=status.HTTP_400_BAD_REQUEST
            )

        if dealer.stripe_customer:
            print("Customer Exists!")
            customer = dealer.stripe_customer
        else:
            # Create stripe customer, for the dealer
            print("Customer Created")
            stripe_customer = stripe.Customer.create(
                email=request.user.email,
                name=request.user.name,
                metadata={"user_id": request.user.id, "dealer_id": dealer.id},
            )

            # sync customer to the db.
            customer = Customer.sync_from_stripe_data(stripe_customer)

            dealer.stripe_customer = customer
            dealer.save()

        # create subscription
        # Create checkout session
        try:
            # Prevent creating multiple subscriptions for the same customer
            # if dealer.active_subscription:
            #     return Response(
            #         {
            #             "error": "You already have an active subscription",
            #         }
            #     )

            # Create Subscriptions
            checkout_session = stripe.checkout.Session.create(
                customer=customer.id,
                payment_method_types=["card"],
                line_items=[
                    {
                        "price": price_obj.id,
                        "quantity": 1,
                    }
                ],
                mode="subscription",
                success_url=request.data.get("success_url"),
                cancel_url=request.data.get("cancel_url"),
            )

            return Response({"checkout_url": checkout_session.url})

        except stripe.error.StripeError as e:
            return Response(
                {"error": str(e)}, status=status.HTTP_400_BAD_REQUEST
            )

    @swagger_auto_schema(tags=["Stripe APIs"])
    @action(detail=False, methods=["get"])
    def current_subscription(self, request):
        user = request.user

        dealer, created = models.Dealer.objects.get_or_create(user=user)
        subscription = dealer.active_subscription

        if not subscription:
            return Response({"subscription": None})

        serializer = serializers.SubscriptionSerializer(subscription)
        return Response(
            {
                "subscription": serializer.data,
                "subscription_type": dealer.subscription_type,
            }
        )

    @swagger_auto_schema(tags=["Stripe APIs"])
    @action(detail=False, methods=["post"])
    def cancel_subscription(self, request):
        """
        Cancel the dealer subscription at the end of the subscription date.
        """
        dealer, created = models.Dealer.objects.get_or_create(user=request.user)
        subscription = dealer.active_subscription

        if not subscription:
            return Response(
                {"error": "No active subscription found"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        update_subscription = stripe.Subscription.modify(
            id=subscription.id,
            cancel_at_period_end=True,
        )

        Subscription.sync_from_stripe_data(update_subscription)

        return Response(
            {
                "message": "Subscription will be cancaled at the end of the period"
            },
            status=status.HTTP_202_ACCEPTED,
        )

    @swagger_auto_schema(
        request_body=serializers.UpdateSubscriptionSerializer,
        tags=["Stripe APIs"],
    )
    @action(detail=False, methods=["patch"])
    def upgrade_subscription(self, request):
        price_id = request.data.get("new_price_id")
        dealer, created = models.Dealer.objects.get_or_create(user=request.user)
        subscription = dealer.active_subscription

        if not subscription:
            return Response(
                {"error": "No active subscription found"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        subscription_item = subscription.items.first()
        if not price_id:
            return Response(
                {"error": "Price ID is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            price_obj = Price.objects.get(id=price_id, active=True)
            dealer: models.Dealer = request.user.dealer_details

        except Price.DoesNotExist:
            return Response(
                {"error": "Price object does not exist"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        except Exception as e:
            return Response(
                {"error": f"{str(e)}"}, status=status.HTTP_400_BAD_REQUEST
            )
        current_price = subscription_item.price
        if current_price.id == price_obj.id:
            return Response(
                {"error": "You are already use this subscription plan"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            updated_subscription = stripe.Subscription.modify(
                subscription.id,
                items=[
                    {
                        "id": subscription_item.id,
                        "price": price_obj.id,
                    }
                ],
                proration_behavior="create_prorations",
            )

            Subscription.sync_from_stripe_data(updated_subscription)
            serializer = serializers.SubscriptionSerializer(subscription)
            return Response(
                {
                    "subscription": serializer.data,
                    "subscription_type": dealer.subscription_type,
                }
            )
        except Exception as e:
            return Response(
                {"error": f"{str(e)}"}, status=status.HTTP_400_BAD_REQUEST
            )
