import calendar
from django.db.models import Sum
from django.utils import timezone
from rest_framework import decorators, permissions, response, viewsets

from authentication.models import Dealer
from authentication.permissions import IsDealer
from dealer_dashboard.models import TalkTimeBalance
from dealer_dashboard.serializers import DealerOverviewSerializer
from django.db.models.functions import TruncMonth
from rest_framework import decorators, response, viewsets, permissions




# @swagger_auto_tags_viewset(
#     "__all__",
#     decorator=swagger_auto_schema(
#         tags=["Dealer Dashboard Support"],
#     ),
# )
class DealerOverviewViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated, IsDealer]
    http_method_names = ["get"]
    serializer_class = DealerOverviewSerializer

    def get_queryset(self):
        return Dealer.objects.filter(user=self.request.user)

    def list(self, request, *args, **kwargs):
        dealer = self.get_queryset().first()
        if not dealer:
            return response.Response({"details": "dealer not found"})

        subscription = dealer.active_subscription
        if not subscription:
            return response.Response({"details": "dealer have not active subscription"})

        today = timezone.now()
        remain_days = (subscription.current_period_end - today).days
        talk_time_balance = (
            TalkTimeBalance.objects.filter(dealer=dealer)
            .first()
        )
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
                "talk_time": {
                    "remaining": talk_time_balance.remaining_minutes,
                    "used": talk_time_balance.used_minutes,
                    "total": talk_time_balance.total_minutes,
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

        return response.Response(
            {
                "current_month": {
                    "total_calls": dealer.call_histories.filter(
                        call_at__month=now.month
                    ).count(),
                    "total_duration": dealer.call_histories.filter(
                        call_at__month=now.month
                    ).aggregate(Sum("call_duration"))["call_duration__sum"]
                    or 0,
                    "growth_percentage": self._get_growth_percentage(dealer, now),
                },
                "last_month": {
                    "total_calls": dealer.call_histories.filter(
                        call_at__month=now.month - 1
                    ).count(),
                    "total_duration": dealer.call_histories.filter(
                        call_at__month=now.month - 1
                    ).aggregate(Sum("call_duration"))["call_duration__sum"]
                    or 0,
                },
                "call_history": history,
            }
        )

    def _get_growth_percentage(self, dealer, now):
        current_month = now.month
        current_year = now.year
        last_month = current_month - 1
        last_month_year = current_year

        if last_month == 0:
            last_month = 12
            last_month_year -= 1

        current_total = (
            dealer.call_histories.filter(
                call_at__year=current_year, call_at__month=current_month
            ).aggregate(Sum("call_duration"))["call_duration__sum"]
            or 0
        )

        last_total = (
            dealer.call_histories.filter(
                call_at__year=last_month_year, call_at__month=last_month
            ).aggregate(Sum("call_duration"))["call_duration__sum"]
            or 0
        )

        if last_total == 0:
            return 100 if current_total > 0 else 0

        growth = ((current_total - last_total) / last_total) * 100
        return int(growth) if growth >= 0 else 0
        if last_total == 0:
            return 100 if current_total > 0 else 0

        growth = ((current_total - last_total) / last_total) * 100
        return int(growth) if growth >= 0 else 0
