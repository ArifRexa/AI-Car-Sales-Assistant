from django.utils import timezone
from authentication.models import Dealer
from rest_framework import viewsets, permissions, response
from drf_yasg.utils import swagger_auto_schema
from authentication.permissions import IsDealer
from utils.decorators import swagger_auto_tags_viewset
from djstripe.models import Subscription


# @swagger_auto_tags_viewset(
#     "__all__",
#     decorator=swagger_auto_schema(
#         tags=["Dealer Dashboard Support"],
#     ),
# )
class DealerOverviewViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated, IsDealer]
    http_method_names = ["get"]

    def get_queryset(self):
        return Dealer.objects.filter(user=self.request.user)

    def list(self, request, *args, **kwargs):
        dealer = self.get_queryset().first()
        if not dealer:
            return response.Response({"details": "dealer not found"})

        subscription = dealer.active_subscription
        if not subscription:
            return response.Response(
                {"details": "dealer have not active subscription"}
            )

        today = timezone.now()
        remain_days = (
            subscription.current_period_end - today
        ).days
        return response.Response(
            {
                "subscription": {
                    "start_date": subscription.current_period_start,
                    "end_date": subscription.current_period_end,
                    "status": subscription.status,
                    "remain_days": remain_days,
                }
            }
        )
