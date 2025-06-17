from django.utils import timezone
from rest_framework.permissions import BasePermission
from django.db.models import Sum, ExpressionWrapper, F, FloatField

from dealer_dashboard.models import TalkTimeBalance


class SubscriptionRequired(BasePermission):
    message = "You must have an active subscription to use this feature."

    def has_permission(self, request, view):
        return request.user.dealer_details.has_active_subscription


class SubscriptionExpired(BasePermission):
    message = "Your subscription has expired. Please renew your subscription."

    def has_permission(self, request, view):
        today = timezone.now().date()
        subscription = request.user.dealer_details.active_subscription
        subscription_end_date = subscription.current_period_end.date()

        return today < subscription_end_date


class CallingLimitExceeded(BasePermission):
    message = "You have exceeded your calling limit. Please renew your subscription."

    def has_permission(self, request, view):
        talk_time, _ = TalkTimeBalance.objects.get_or_create(
            dealer=request.user.dealer_details
        )

        return talk_time.remaining_minutes > 0
