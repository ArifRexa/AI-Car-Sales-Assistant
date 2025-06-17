from django.utils import timezone
from rest_framework.permissions import BasePermission
from django.db.models import Sum, ExpressionWrapper, F, FloatField


class SubscriptionRequired(BasePermission):
    message = "You must have an active subscription to use this feature."

    def has_permission(self, request, view):
        return request.user.dealer_details.has_active_subscription


class SubscriptionExpired(BasePermission):
    message = "Your subscription has expired. Please renew your subscription."

    def has_permission(self, request, view):
        today = timezone.now().date()
        subscription = request.user.dealer_details.active_subscription
        subscription_end_date = subscription.current_period_end

        return today > subscription_end_date


class CallingLimitExceeded(BasePermission):
    message = "You have exceeded your calling limit. Please renew your subscription."

    def get_total_call_duration(self, request):
        """Calculate the total call duration for the user."""

        calls = request.user.dealer_details.call_histories.aggregate(
            total_minutes=Sum(
                ExpressionWrapper(
                    F("call_duration") / 60.0,
                    output_field=FloatField()
                )
            ),
            total_calls=Sum("call_duration"),
        )

        return calls

    def has_permission(self, request, view):
        subscription_type = request.user.dealer_details.subscription_type
        subscription_limit = {
            "basic": 10*60,
            "enterprise": 5000*60,
        }
        total_call_duration = self.get_total_call_duration(request)
        
        return subscription_limit[subscription_type] <= total_call_duration.get("total_minutes")
