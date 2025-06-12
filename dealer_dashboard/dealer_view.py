import calendar
from email.policy import default

from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone
from rest_framework import decorators, response, viewsets

from authentication.models import Dealer


# @swagger_auto_tags_viewset(
#     "__all__",
#     decorator=swagger_auto_schema(
#         tags=["Dealer Dashboard Support"],
#     ),
# )
class DealerOverviewViewSet(viewsets.ModelViewSet):
    # permission_classes = [permissions.IsAuthenticated, IsDealer]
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
        remain_days = (subscription.current_period_end - today).days
        return response.Response(
            {
                "subscription": {
                    "start_date": subscription.current_period_start,
                    "end_date": subscription.current_period_end,
                    "status": subscription.status,
                    "remain_days": remain_days,
                },
                "phone_number": dealer.twilio_number,
                "voice": dealer.voice,
                # TODO : remove static data
                "talk_time": {
                    "remaining": 215,
                    "used": 285,
                    "total": 500,
                },
            }
        )

    @decorators.action(detail=False, methods=["get"], url_path="call-history")
    def call_history(self, request, *args, **kwargs):
        dealer = self.get_queryset().first()
        if not dealer:
            return response.Response({"detail": "dealer not found"}, status=404)

        now = timezone.now()
        year = now.year

        qs = (
            dealer.call_histories.filter(call_at__year=year)
            .annotate(month=TruncMonth("call_at"))
            .values("month")
            .annotate(total=Sum("call_duration", default=0))
            .order_by("month")
        )

        month_abbr = list(calendar.month_abbr)[1:]

        history = {m: 0 for m in month_abbr}

        for entry in qs:
            mon_idx = entry["month"].month
            history[calendar.month_abbr[mon_idx]] = entry.get("total", 0)

        return response.Response(history)
