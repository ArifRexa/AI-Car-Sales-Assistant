import os
from datetime import timedelta

import stripe
from django.core.exceptions import MultipleObjectsReturned
from django_celery_beat.models import ClockedSchedule, PeriodicTask
from djstripe.models import Customer, Price, Product, Subscription
from dotenv import load_dotenv
from drf_yasg.utils import swagger_auto_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny  # Example permission
from rest_framework.response import Response

from authentication import models
from authentication.permissions import IsDealer
from dealer_dashboard.models import (
    TalkTimeBalance,
    TalkTimeBalanceType,
    TalkTimeTransaction,
)
from datetime import datetime

from . import serializers

load_dotenv()

stripe.api_key = os.getenv("STRIPE_SECRET_KEY")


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

        active_subscription = Subscription.objects.filter(
            customer=dealer.stripe_customer, 
            canceled_at__isnull=False
        ).first()
        
        if active_subscription and active_subscription.canceled_at:
            # Calculate days until current_period_end
            current_date = datetime.now().date()
            period_end = active_subscription.current_period_end.date()
            days_until_end = (period_end - current_date).days
            
            if days_until_end > 0:
                return Response(
                    {
                        "error": (
                            f"Your subscription is already cancelled. "
                            f"You must wait {days_until_end} day(s) until "
                            f"{period_end.strftime('%Y-%m-%d')} to create a new subscription."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
            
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
            return Response({"error": f"{str(e)}"}, status=status.HTTP_400_BAD_REQUEST)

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
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(
        request_body=serializers.CreateSubscriptionSerializer,
        tags=["Stripe APIs"],
    )
    @action(detail=False, methods=["post"])
    def create_minute_subscription(self, request):
        dealer = models.Dealer.objects.get(user=request.user)
        if not dealer.has_active_subscription:
            return Response(
                {"error": "You don't have an active Plan"},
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
            return Response({"error": f"{str(e)}"}, status=status.HTTP_400_BAD_REQUEST)

        if not dealer.stripe_customer:
            return Response(
                {"error": "You don't have an active Plan"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        customer = dealer.stripe_customer

        try:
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
                mode="payment",
                success_url=request.data.get("success_url"),
                cancel_url=request.data.get("cancel_url"),
            )

            return Response({"checkout_url": checkout_session.url})

        except stripe.error.StripeError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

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

        # cleanup_phone_number.delay(dealer.id)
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
        time, _ = ClockedSchedule.objects.get_or_create(
            clocked_time=subscription.current_period_end
        )
        name = f"clean_up_phone_number_{dealer.id}"
        PeriodicTask.objects.update_or_create(
            name=name,
            enabled=True,
            defaults={
                "task": "voice_assistant.tasks.cleanup_phone_number",
                "args": [dealer.id],
                "clocked": time,
                "one_off": True,
            },
        )

        return Response(
            {"message": "Subscription will be canceled at the end of the period"},
            status=status.HTTP_202_ACCEPTED,
        )

    @staticmethod
    def _update_talk_time(subscription, dealer):
        try:
            talk_time = TalkTimeTransaction.objects.get(
                type=TalkTimeBalanceType.CHANGE_SUBSCRIPTION,
                subscription=subscription,
                created_at__date=subscription.created.date(),
                dealer=dealer,
            )
        except MultipleObjectsReturned:
            talk_time = (
                TalkTimeTransaction.objects.filter(
                    type=TalkTimeBalanceType.CHANGE_SUBSCRIPTION,
                    subscription=subscription,
                    created_at__date=subscription.created.date(),
                    dealer=dealer,
                )
                .order_by("-created_at")
                .first()
            )
        except TalkTimeTransaction.DoesNotExist:
            talk_time = TalkTimeTransaction.objects.create(
                type=TalkTimeBalanceType.CHANGE_SUBSCRIPTION,
                subscription=subscription,
                created_at=subscription.created,
                dealer=dealer,
                minutes=timedelta(minutes=0),
            )
        talk_time.minutes = timedelta(minutes=0)
        talk_time.save()
        balance, _ = TalkTimeBalance.objects.get_or_create(
            dealer=subscription.customer.dealer,
        )
        balance.pre_minutes = balance.remain_minutes
        balance.last_transaction_minutes = timedelta(minutes=0)
        balance.remain_minutes = balance.remain_minutes - talk_time.minutes
        balance.save()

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
        if dealer.subscription_type == "enterprise":
            return Response(
                {
                    "error": "You are already on the enterprise plan. Can't upgrade. Please try after expiration."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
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
            return Response({"error": f"{str(e)}"}, status=status.HTTP_400_BAD_REQUEST)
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

            self._update_talk_time(subscription, dealer)

            Subscription.sync_from_stripe_data(updated_subscription)
            serializer = serializers.SubscriptionSerializer(subscription)
            return Response(
                {
                    "subscription": serializer.data,
                    "subscription_type": dealer.subscription_type,
                }
            )
        except Exception as e:
            return Response({"error": f"{str(e)}"}, status=status.HTTP_400_BAD_REQUEST)
