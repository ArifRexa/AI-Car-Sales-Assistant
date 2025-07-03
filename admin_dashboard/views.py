# # admin_dashboard/views.py
import calendar
import logging
import uuid
from datetime import date, datetime, timedelta
from typing import Any, Dict

from dateutil.relativedelta import relativedelta
from django.db.models import (
    Case,
    Count,
    DecimalField,
    ExpressionWrapper,
    F,
    Func,
    OuterRef,
    Prefetch,
    Q,
    QuerySet,
    Subquery,
    Sum,
    Value,
    When,
)
from django.db.models.functions import ExtractMonth, Round, TruncMonth
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from djstripe.models import Charge
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import permissions, status
from rest_framework.decorators import action
from rest_framework.filters import SearchFilter
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import GenericViewSet, ModelViewSet

from admin_dashboard.filters import DealerFilterSet
from admin_dashboard.models import ChatHistory, NewsLetter
from admin_dashboard.serializers import DealerSupportTicketSerializer
from admin_dashboard.tasks import send_news_letter_email_task
from admin_dashboard.utils.pagination import SupportTicketPagination
from admin_dashboard.utils.utils import pdf_agent
from authentication.models import Dealer, User, Visitor
from authentication.serializers import (
    DealerBusinessInformationUpdateSerializer,
    DealerInformationSerializer,
)
from dealer_dashboard.models import DealerSupportTicket
from utils.decorators import swagger_auto_tags_viewset
from voice_assistant.models import CallHistory

from .serializers import (
    AIPickedCallDurationSerializer,
    ChatbotSerializer,
    ChatHistorySerializer,
    DealerSerializer,
    LastMonthDealersCountSerializer,
    NewsLetterSerializer,
)

logger = logging.getLogger(__name__)


class AdminDashboard(APIView):
    # permission_classes = [IsAuthenticated, IsAdminUser]

    def get_month_start_end_date(self, offset: int = 1) -> tuple[date, date]:
        """
        Returns the start and end date of the month that is `offset` months ago.
        offset=1 means last month, offset=2 means two months ago, etc.
        """
        today = timezone.now().date()
        start_date = today.replace(day=1) - relativedelta(months=offset)
        end_date = start_date + relativedelta(months=1) - relativedelta(days=1)
        return start_date, end_date

    def get_filter_date_range(
        self, month: int = 0, date_field_name: str = "created_at", **kwargs
    ):
        if kwargs:
            return kwargs

        last_month = self.get_month_start_end_date(month)

        month_filter: Dict[str, Any] = {}
        grater_filter = f"{date_field_name}__gte"
        less_filter = f"{date_field_name}__lte"

        month_filter[grater_filter] = last_month[0]
        month_filter[less_filter] = last_month[1]

        return month_filter

    def calculate_percentage(self, new_value: float, old_value: float) -> float:
        """Calculates the percentage change between two values.

        Args:
        old_value: The starting value.
        new_value: The ending value.

        Returns:
        The percentage change, or 0 if old_value is zero.
        """
        if old_value == 0:
            return 0
        change = new_value - old_value
        percentage_change = (change / abs(old_value)) * 100
        return percentage_change

    def get_query_params(self, request, field_name="created_at"):
        query_params = request.query_params.copy()
        params = dict()
        if query_params and "created_at_after" in query_params:
            params[f"{field_name}__date__gte"] = query_params.get("created_at_after")

        if query_params and "created_at_before" in query_params:
            params[f"{field_name}__date__lte"] = query_params.get("created_at_before")

        return params

    def calculate_growth_percentage(
        self, queryset: QuerySet, date_field_name: str = "created_at", **kwargs
    ) -> Dict[str, Any]:
        """Calculate month-over-month count and growth percentage"""
        # queryset = queryset.filter(**kwargs)
        last_month_filter = self.get_filter_date_range(date_field_name=date_field_name)
        before_last_month_filter = self.get_filter_date_range(
            month=1, date_field_name=date_field_name
        )
        total_count = (
            queryset.filter(**kwargs).aggregate(total=Count("id"))["total"] or 0
        )
        last_month_dealer = (
            queryset.filter(**last_month_filter).aggregate(total=Count("id"))["total"]
            or 0
        )

        before_last_month_dealer = (
            queryset.filter(**before_last_month_filter).aggregate(total=Count("id"))[
                "total"
            ]
            or 0
        )


        return {
            "last_month_total": total_count,
            "growth": self.calculate_percentage(
                last_month_dealer, before_last_month_dealer
            ),
        }
        
        
    def call_history(
            self, queryset: QuerySet, date_field_name: str = "created_at", **kwargs
        ) -> Dict[str, Any]:
            """Calculate month-over-month count and growth percentage"""
            last_month_filter = self.get_filter_date_range(month=1, date_field_name=date_field_name)
            before_last_month_filter = self.get_filter_date_range(
                month=2, date_field_name=date_field_name
            )

            last_month_dealer = (
                queryset.filter(**last_month_filter).aggregate(total=Sum("call_duration"))["total"] or 0
            )

            before_last_month_dealer = (
                queryset.filter(**before_last_month_filter).aggregate(total=Sum("call_duration"))[
                    "total"
                ]
                or 0
            )

            return {
                "last_month_total": last_month_dealer.hour if isinstance(last_month_dealer, timedelta) else last_month_dealer,
                "growth": self.calculate_percentage(
                    last_month_dealer, before_last_month_dealer
                ),
            }

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter(
                "created_at_before",
                openapi.IN_QUERY,
                description="select date before which dealers are to be fetched (e.g 2022-01-01)",
                type=openapi.FORMAT_DATE,
            ),
            openapi.Parameter(
                "created_at_after",
                openapi.IN_QUERY,
                description="select date after which dealers are to be fetched (e.g 2022-01-01)",
                type=openapi.FORMAT_DATE,
            ),
        ],
    )
    def get(self, request, *args, **kwargs):
        call_history = CallHistory.objects.filter(
            call_picked_up_by="ai_picked_up", call_duration__isnull=False
        )
        params = self.get_query_params(request)

        def get_monthly_counts(queryset):
            grouped = (
                queryset.annotate(month=TruncMonth("created_at"))
                .values("month")
                .annotate(count=Count("id"))
            )
            return {entry["month"].month: entry["count"] for entry in grouped}

        if params:
            dealer = Dealer.objects.filter(**params)
            visitor = Visitor.objects.filter(**params)
        else:
            dealer = Dealer.objects.all()
            visitor = Visitor.objects.all()
        dealer_month_data = get_monthly_counts(dealer)
        visitor_month_data = get_monthly_counts(visitor)

        data = [
            {
                "month": calendar.month_abbr[i],
                "reach": visitor_month_data.get(i, 0),
                "engagement": dealer_month_data.get(i, 0),
            }
            for i in range(1, 13)
        ]
        return Response(
            {
                "dealer": self.calculate_growth_percentage(
                    queryset=Dealer.objects.all(), **params
                ),
                "payment": self.calculate_growth_percentage(
                    Charge.objects.all(),
                    date_field_name="created",
                    **self.get_query_params(request, field_name="created"),
                ),
                "visitor": self.calculate_growth_percentage(
                    Visitor.objects.all(), **self.get_query_params(request)
                ),
                "call_history": self.call_history(
                    call_history, **self.get_query_params(request)
                ),
                "graph_data": list(data),
            }
        )


class DealerOverviewDashboard(GenericViewSet):
    # permission_classes = [IsAuthenticated, IsAdminUser]
    queryset = (
        Dealer.objects.annotate(
            status=Case(
                When(user__is_active=True, then=Value("active")),
                When(user__is_active=False, then=Value("Deactivate")),
            )
        )
        .select_related("user")
        .all()
    )
    search_fields = ("user__name", "business_name")
    serializer_class = DealerSerializer
    filter_class = DealerFilterSet
    filter_backends = (DjangoFilterBackend, SearchFilter)

    def get_month_start_end_date(self, offset: int = 1) -> tuple[date, date]:
        """
        Returns the start and end date of the month that is `offset` months ago.
        offset=1 means last month, offset=2 means two months ago, etc.
        """
        today = timezone.now().date()
        start_date = today.replace(day=1) - relativedelta(months=offset)
        end_date = start_date + relativedelta(months=1) - relativedelta(days=1)
        return start_date, end_date

    def get_filter_date_range(
        self, month: int = 1, date_field_name: str = "created_at", **kwargs
    ):
        if kwargs:
            return kwargs

        last_month = self.get_month_start_end_date(month)

        month_filter: Dict[str, Any] = {}
        grater_filter = f"{date_field_name}__gte"
        less_filter = f"{date_field_name}__lte"

        month_filter[grater_filter] = last_month[0]
        month_filter[less_filter] = last_month[1]

        return month_filter

    def calculate_percentage(self, a: float, b: float) -> float:
        """
        Returns the percentage of `a` out of `b`.
        Example: calculate_percentage(50, 200) => 25.0
        """
        if b == 0:
            return 0.0
        return (a / b) * 100

    def calculate_growth_percentage(
        self, queryset: QuerySet, date_field_name: str = "created_at", **kwargs
    ) -> Dict[str, Any]:
        """Calculate month-over-month count and growth percentage"""
        last_month_filter = self.get_filter_date_range(date_field_name=date_field_name)
        before_last_month_filter = self.get_filter_date_range(
            month=2, date_field_name=date_field_name
        )

        last_month_dealer = (
            queryset.filter(**last_month_filter).aggregate(total=Count("id"))["total"]
            or 0
        )

        before_last_month_dealer = (
            queryset.filter(**before_last_month_filter).aggregate(total=Count("id"))[
                "total"
            ]
            or 0
        )

        return {
            "last_month_total": last_month_dealer,
            "growth": self.calculate_percentage(
                last_month_dealer, before_last_month_dealer
            ),
        }
    
    def call_history(
        self, queryset: QuerySet, date_field_name: str = "created_at", **kwargs
    ) -> Dict[str, Any]:
        """Calculate month-over-month count and growth percentage"""
        last_month_filter = self.get_filter_date_range(date_field_name=date_field_name)
        before_last_month_filter = self.get_filter_date_range(
            month=2, date_field_name=date_field_name
        )

        last_month_dealer = (
            queryset.filter(**last_month_filter).aggregate(total=Sum("call_duration"))["total"]
            or 0
        )

        before_last_month_dealer = (
            queryset.filter(**before_last_month_filter).aggregate(total=Sum("call_duration"))[
                "total"
            ]
            or 0
        )

        return {
            "last_month_total": last_month_dealer.hour if isinstance(last_month_dealer, timedelta) else last_month_dealer,
            "growth": self.calculate_percentage(
                last_month_dealer, before_last_month_dealer
            ),
        }

    @swagger_auto_schema(tags=["Dashboard"])
    @action(methods=["GET"], detail=False, url_path="dashboard")
    def get_dashboard_data(self, request, *args, **kwargs):
        call_history = CallHistory.objects.filter(
            call_picked_up_by="ai_picked_up", call_duration__isnull=False
        )
        return Response(
            {
                "dealer": self.calculate_growth_percentage(Dealer.objects.all()),
                "payment": self.calculate_growth_percentage(
                    Charge.objects.all(), date_field_name="created"
                ),
                "call_history": self.call_history(call_history),
            }
        )

    @swagger_auto_schema(tags=["Dashboard"])
    @action(methods=["GET"], detail=False, url_path="dealer-overview")
    def get_dealer_overview(self, request):
        user_spend = (
            Charge.objects.filter(
                customer=Func(
                    OuterRef("stripe_customer"),
                    function="CAST",
                    template="%(function)s(%(expressions)s AS varchar)",
                )
            )
            .values("customer")
            .annotate(total=Sum("amount"))
            .values("total")[:1]
        )
        qs = self.filter_queryset(self.queryset)
        dealer_count = qs.aggregate(
            total_dealer=Count("id"),
            paid_dealer=Count("id", filter=Q(stripe_customer__isnull=False)),
            unpaid_dealer=Count("id", filter=Q(stripe_customer__isnull=True)),
        )
        dealer = self.calculate_growth_percentage(qs)
        paid_dealer = self.calculate_growth_percentage(
            qs.filter(Q(stripe_customer__isnull=False))
        )

        total = dealer_count.get("total_dealer", 1)
        country = (
            qs.values("user__country")
            .annotate(
                count=Count("id"),
                percentage=Round(
                    ExpressionWrapper(
                        100.0 * Count("id") / total, output_field=DecimalField()
                    ),
                    precision=2,
                ),
                country=F("user__country"),
            )
            .values(
                "country",
                "percentage",
            )
            .order_by("-percentage")
        )
        top_dealer = qs.annotate(total_spend_amount=Subquery(user_spend)).order_by(
            "-total_spend_amount", "-created_at"
        )[:10]
        return Response(
            {
                "country": country,
                "dealer": dealer,
                "paid_dealer": paid_dealer,
                "top_dealer": DealerBusinessInformationUpdateSerializer(
                    top_dealer, many=True
                ).data,
            }
        )

    @swagger_auto_schema(
        tags=["Dashboard"],
        manual_parameters=[
            openapi.Parameter(
                "subscription_name",
                openapi.IN_QUERY,
                description="user current subscription name from date",
                type=openapi.TYPE_STRING,
            ),
        ],
    )
    @action(methods=["GET"], detail=False, url_path="dealers")
    def get_dealers(self, request):
        qs = self.filter_queryset(self.queryset)
        val = request.query_params.get("subscription_name")
        filter_data = (  # noqa: F841
            qs.filter(
                stripe_customer__subscriptions__plan__product__name__icontains=val
            ).distinct()
            if val
            else qs
        )
        dealer = self.calculate_growth_percentage(qs)
        paid_dealer = self.calculate_growth_percentage(
            qs.filter(Q(stripe_customer__isnull=False))
        )
        return Response(
            {
                "data": {
                    "dealers": self.serializer_class(qs, many=True).data,
                    "stats": {"dealers": dealer, "paid_dealer": paid_dealer},
                }
            }
        )


@swagger_auto_tags_viewset(
    "__all__",
    decorator=swagger_auto_schema(
        # tags=["Admin Dashboard"],
        manual_parameters=[
            openapi.Parameter(
                "subscription_name",
                openapi.IN_QUERY,
                description="user current subscription name from date (e.g 'basic', 'enterprise')",
                type=openapi.TYPE_STRING,
            ),
        ],
    ),
)
class DealerViewSet(ModelViewSet):
    queryset = (
        Dealer.objects.annotate(
            status=Case(
                When(user__is_active=True, then=Value("active")),
                When(user__is_active=False, then=Value("Deactivate")),
            )
        )
        .select_related("user")
        .all()
    )
    serializer_class = DealerSerializer
    permission_classes = [IsAuthenticated, IsAdminUser]
    search_fields = ("user__name", "business_name")
    filter_class = DealerFilterSet
    filter_backends = (DjangoFilterBackend, SearchFilter)

    def get_queryset(self):
        if subscription_name := self.request.query_params.get("subscription_name"):
            return self.queryset.filter(
                stripe_customer__subscriptions__plan__product__name__icontains=subscription_name
            ).distinct("id")
        return super().get_queryset()

    def get_current_and_growth_data(self, queryset: QuerySet) -> dict:
        # Get last month and previous month filters
        last_month_filter = self.get_filter_date_range(month=1)
        prev_month_filter = self.get_filter_date_range(month=2)

        # Total Dealers
        current_total = queryset.filter(**last_month_filter).count()
        prev_total = queryset.filter(**prev_month_filter).count()
        total_growth = self.calculate_percentage(current_total, prev_total)

        # Paid Dealers
        current_paid = queryset.filter(
            stripe_customer__isnull=False, **last_month_filter
        ).count()
        prev_paid = queryset.filter(
            stripe_customer__isnull=False, **prev_month_filter
        ).count()
        paid_growth = self.calculate_percentage(current_paid, prev_paid)

        # Paid Conversion Rate
        current_conversion_rate = (
            round((current_paid / current_total) * 100, 2) if current_total > 0 else 0
        )
        prev_conversion_rate = (
            round((prev_paid / prev_total) * 100, 2) if prev_total > 0 else 0
        )
        conversion_growth = self.calculate_percentage(
            current_conversion_rate, prev_conversion_rate
        )

        # Log all dealer IDs and emails
        dealer_info_for_logger = queryset.filter(**last_month_filter).values_list(
            "id", "user__email"
        )
        # main_dealer_info = 
        # logger.info(f" Dealer Details: {dealer_info}")
        mail_dealer = Dealer.objects.filter(**last_month_filter).values_list("user__email", flat=True)

        # Convert querysets to lists for comparison
        dealer_info_list = list(dealer_info_for_logger)  # List of tuples [(id, email), ...]
        mail_dealer_list = set(mail_dealer)  # Set of emails for faster lookup

        # Find dealers whose emails are in dealer_info_for_logger but not in mail_dealer
        non_matching_dealers = [
            {"id": dealer_id, "email": email}
            for dealer_id, email in dealer_info_list
            if email and email not in mail_dealer_list
        ]

        # Log the required information
        logger.info(
            f"Dealer Details: "
            f"Length of dealer_info_for_logger: {len(dealer_info_list)}, "
            f"Length of mail_dealer: {len(mail_dealer_list)}, "
            f"Non-matching dealers (ID, Email): {non_matching_dealers}"
            f"date range: {str(last_month_filter)}, {str(prev_month_filter)}"
        )
        

        return {
            "total_dealers": {
                "count": current_total,
                "growth": round(total_growth, 2),
            },
            "paid_dealers": {
                "count": current_paid,
                "growth": round(paid_growth, 2),
            },
            "paid_conversion_rate": {
                "count": current_conversion_rate,
                "growth": round(conversion_growth, 2),
            },
        }

    def get_month_start_end_date(self, offset: int = 1) -> tuple[date, date]:
        """
        Returns the start and end date of the month that is `offset` months ago.
        offset=1 means last month, offset=2 means two months ago, etc.
        """
        today = timezone.now().date()
        print("*"*100)
        print("today", today)
        start_date = today.replace(day=1) - relativedelta(months=offset)
        print("start_date", start_date)
        end_date = start_date + relativedelta(months=1) - relativedelta(days=1)
        return start_date, end_date

    def get_filter_date_range(
        self, month: int = 1, date_field_name: str = "created_at", **kwargs
    ):
        if kwargs:
            return kwargs

        last_month = self.get_month_start_end_date(month)

        month_filter: Dict[str, Any] = {}
        grater_filter = f"{date_field_name}__gte"
        less_filter = f"{date_field_name}__lte"

        month_filter[grater_filter] = last_month[0]
        month_filter[less_filter] = last_month[1]

        return month_filter

    def calculate_percentage(self, a: float, b: float) -> float:
        """
        Returns the percentage of `a` out of `b`.
        Example: calculate_percentage(50, 200) => 25.0
        """
        if b == 0:
            return 0.0
        return ((a - b) / b) * 100

    def calculate_growth_percentage(
        self, queryset: QuerySet, date_field_name: str = "created_at", **kwargs
    ) -> Dict[str, Any]:
        """Calculate month-over-month count and growth percentage"""
        last_month_filter = self.get_filter_date_range(date_field_name=date_field_name)
        before_last_month_filter = self.get_filter_date_range(
            month=2, date_field_name=date_field_name
        )

        last_month_dealer = (
            queryset.filter(**last_month_filter).aggregate(total=Count("id"))["total"]
            or 0
        )

        before_last_month_dealer = (
            queryset.filter(**before_last_month_filter).aggregate(total=Count("id"))[
                "total"
            ]
            or 0
        )

        return {
            "last_month_total": last_month_dealer,
            "growth": self.calculate_percentage(
                last_month_dealer, before_last_month_dealer
            ),
        }

    #     return Response(self.get_current_and_growth_data(qs))
    @action(methods=["GET"], detail=False, url_path="subscription/statistics")
    @swagger_auto_schema(
        # tags=["Admin Dashboard"],
        operation_description="Retrieve dealer statistics including total dealers, paid dealers, paid conversion rate, and monthly registration counts by registration source (by_ai, organic) for a specific year. All months (January to December) are included with abbreviated month names (Jan, Feb, etc.), with a count of 0 for months with no registrations. Without a registration_source filter, returns both by_ai and organic counts. With a registration_source filter (by_ai or organic), returns only the specified source's counts. If no year is provided, defaults to the current year. Optionally filter by subscription_name.",
        manual_parameters=[
            openapi.Parameter(
                "subscription_name",
                openapi.IN_QUERY,
                description="Filter by user current subscription name (e.g., 'basic', 'enterprise')",
                type=openapi.TYPE_STRING,
                required=False,
            ),
            openapi.Parameter(
                "year",
                openapi.IN_QUERY,
                description="Year to filter registrations (e.g., 2025). Defaults to current year.",
                type=openapi.TYPE_INTEGER,
                required=False,
            ),
            openapi.Parameter(
                "registration_source",
                openapi.IN_QUERY,
                description="Filter by registration source (by_ai or organic)",
                type=openapi.TYPE_STRING,
                enum=["by_ai", "organic"],
                required=False,
            ),
        ],
        responses={
            200: openapi.Response(
                description="Dealer statistics with monthly registration counts",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "total_dealers": openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            properties={
                                "count": openapi.Schema(
                                    type=openapi.TYPE_INTEGER,
                                    description="Total dealers in the last month",
                                ),
                                "growth": openapi.Schema(
                                    type=openapi.TYPE_NUMBER,
                                    description="Growth percentage from previous month",
                                ),
                            },
                        ),
                        "paid_dealers": openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            properties={
                                "count": openapi.Schema(
                                    type=openapi.TYPE_INTEGER,
                                    description="Paid dealers in the last month",
                                ),
                                "growth": openapi.Schema(
                                    type=openapi.TYPE_NUMBER,
                                    description="Growth percentage from previous month",
                                ),
                            },
                        ),
                        "paid_conversion_rate": openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            properties={
                                "count": openapi.Schema(
                                    type=openapi.TYPE_NUMBER,
                                    description="Paid conversion rate in the last month",
                                ),
                                "growth": openapi.Schema(
                                    type=openapi.TYPE_NUMBER,
                                    description="Growth percentage from previous month",
                                ),
                            },
                        ),
                        "monthly_registrations": openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            oneOf=[
                                # Default response (no registration_source filter)
                                openapi.Schema(
                                    type=openapi.TYPE_OBJECT,
                                    properties={
                                        "year": openapi.Schema(
                                            type=openapi.TYPE_INTEGER,
                                            description="Requested or current year",
                                        ),
                                        "counts": openapi.Schema(
                                            type=openapi.TYPE_ARRAY,
                                            items=openapi.Schema(
                                                type=openapi.TYPE_OBJECT,
                                                properties={
                                                    "month": openapi.Schema(
                                                        type=openapi.TYPE_STRING,
                                                        description="Abbreviated month name (e.g., Jan, Feb)",
                                                    ),
                                                    "organic": openapi.Schema(
                                                        type=openapi.TYPE_INTEGER,
                                                        description="Number of dealers registered organically",
                                                    ),
                                                    "by_ai": openapi.Schema(
                                                        type=openapi.TYPE_INTEGER,
                                                        description="Number of dealers registered via AI",
                                                    ),
                                                },
                                            ),
                                            description="Monthly counts for both registration sources",
                                        ),
                                    },
                                ),
                                # Filtered response (registration_source=by_ai)
                                openapi.Schema(
                                    type=openapi.TYPE_OBJECT,
                                    properties={
                                        "year": openapi.Schema(
                                            type=openapi.TYPE_INTEGER,
                                            description="Requested or current year",
                                        ),
                                        "by_ai": openapi.Schema(
                                            type=openapi.TYPE_ARRAY,
                                            items=openapi.Schema(
                                                type=openapi.TYPE_OBJECT,
                                                properties={
                                                    "month": openapi.Schema(
                                                        type=openapi.TYPE_STRING,
                                                        description="Abbreviated month name (e.g., Jan, Feb)",
                                                    ),
                                                    "count": openapi.Schema(
                                                        type=openapi.TYPE_INTEGER,
                                                        description="Number of dealers registered via AI",
                                                    ),
                                                },
                                            ),
                                            description="Monthly counts for AI registrations",
                                        ),
                                    },
                                ),
                                # Filtered response (registration_source=organic)
                                openapi.Schema(
                                    type=openapi.TYPE_OBJECT,
                                    properties={
                                        "year": openapi.Schema(
                                            type=openapi.TYPE_INTEGER,
                                            description="Requested or current year",
                                        ),
                                        "organic": openapi.Schema(
                                            type=openapi.TYPE_ARRAY,
                                            items=openapi.Schema(
                                                type=openapi.TYPE_OBJECT,
                                                properties={
                                                    "month": openapi.Schema(
                                                        type=openapi.TYPE_STRING,
                                                        description="Abbreviated month name (e.g., Jan, Feb)",
                                                    ),
                                                    "count": openapi.Schema(
                                                        type=openapi.TYPE_INTEGER,
                                                        description="Number of dealers registered organically",
                                                    ),
                                                },
                                            ),
                                            description="Monthly counts for organic registrations",
                                        ),
                                    },
                                ),
                            ],
                        ),
                    },
                ),
            ),
            400: openapi.Response(
                description="Invalid year or registration_source parameter"
            ),
            500: openapi.Response(description="Internal server error"),
        },
    )
    def get_subscription_statistics(self, request, *args, **kwargs):
        try:
            # Get the filtered queryset
            qs = self.filter_queryset(self.queryset)

            # Get year parameter, default to current year
            year = request.query_params.get("year")
            if year:
                try:
                    year = int(year)
                    if year < 1900 or year > datetime.now().year + 1:
                        return Response(
                            {"error": "Invalid year value"},
                            status=status.HTTP_400_BAD_REQUEST,
                        )
                except ValueError:
                    return Response(
                        {"error": "Year must be a valid integer"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
            else:
                year = datetime.now().year  # Default to current year (e.g., 2025)

            # Get registration_source filter, if provided
            registration_source = request.query_params.get("registration_source")
            if registration_source and registration_source not in ["by_ai", "organic"]:
                return Response(
                    {
                        "error": "Invalid registration_source. Must be 'by_ai' or 'organic'"
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Query to count dealers by month and registration source
            dealer_counts = (
                qs.filter(created_at__year=year)
                .annotate(month=ExtractMonth("created_at"))
                .values("month", "registration_source")
                .annotate(count=Count("id"))
                .order_by("month")
            )

            # Initialize counts for all months (1–12)
            by_ai_counts = {month: 0 for month in range(1, 13)}
            organic_counts = {month: 0 for month in range(1, 13)}

            # Populate counts from query results
            for entry in dealer_counts:
                month = entry["month"]
                count = entry["count"]
                source = entry["registration_source"]
                if source == "by_ai":
                    by_ai_counts[month] = count
                elif source == "organic":
                    organic_counts[month] = count

            # Map month numbers to abbreviated month names
            month_names = {
                i: calendar.month_abbr[i] for i in range(1, 13)
            }  # {1: 'Jan', 2: 'Feb', ..., 12: 'Dec'}

            # Build monthly registrations response
            if registration_source:
                # Filtered response for by_ai or organic
                source_key = registration_source
                counts = (
                    by_ai_counts if registration_source == "by_ai" else organic_counts
                )
                monthly_registrations = {
                    "year": year,
                    source_key: [
                        {"month": month_names[month], "count": count}
                        for month, count in counts.items()
                    ],
                }
            else:
                # Default response with both sources
                monthly_registrations = {
                    "year": year,
                    "counts": [
                        {
                            "month": month_names[month],
                            "organic": organic_counts[month],
                            "by_ai": by_ai_counts[month],
                        }
                        for month in range(1, 13)
                    ],
                }

            # Get existing statistics from get_current_and_growth_data
            response_data = self.get_current_and_growth_data(qs)

            # Add monthly registrations to the response
            response_data["monthly_registrations"] = monthly_registrations

            return Response(response_data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(
                f"Error in get_subscription_statistics: {str(e)}", exc_info=True
            )
            return Response(
                {"error": "Internal server error"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @action(methods=["GET"], detail=False, url_path="dealer-overview")
    def get_dealer_overview(self, request, *args, **kwargs):
        user_spend = (
            Charge.objects.filter(
                customer=Func(
                    OuterRef("stripe_customer"),
                    function="CAST",
                    template="%(function)s(%(expressions)s AS varchar)",
                )
            )
            .values("customer")
            .annotate(total=Sum("amount"))
            .values("total")[:1]
        )
        qs = self.filter_queryset(self.queryset)
        dealer_count = qs.aggregate(
            total_dealer=Count("id"),
            paid_dealer=Count("id", filter=Q(stripe_customer__isnull=False)),
            unpaid_dealer=Count("id", filter=Q(stripe_customer__isnull=True)),
        )
        self.calculate_growth_percentage(qs)
        self.calculate_growth_percentage(
            qs.filter(Q(stripe_customer__isnull=False))
        )

        total = dealer_count.get("total_dealer", 1)
        country = (
            qs.values("user__country")
            .annotate(
                count=Count("id"),
                percentage=Round(
                    ExpressionWrapper(
                        100.0 * Count("id") / total, output_field=DecimalField()
                    ),
                    precision=2,
                ),
                country=F("user__country"),
                lattitude=F("user__lat"),
                longitude=F("user__lng"),
            )
            .values("country", "percentage", "count", "lattitude", "longitude")
            .order_by("-percentage")
        )
        top_dealer = qs.annotate(total_spend_amount=Subquery(user_spend)).order_by(
            "-total_spend_amount", "-created_at"
        )[:10]
        return Response(
            {
                "country": country,
                # "dealer": dealer,
                # "paid_dealer": paid_dealer,
                "dealer_statistics": self.get_current_and_growth_data(qs),
                "top_dealer": DealerInformationSerializer(
                    top_dealer, many=True, context={"request": request}
                ).data,
            }
        )


class DealerRegistrationCountView(APIView):
    permission_classes = [IsAdminUser]

    @swagger_auto_schema(
        # tags=["Admin Dashboard"],
        operation_description="Retrieve the count of dealers registered in a specific year, grouped by registration source (by_ai, organic) for each month. All months (January to December) are included with abbreviated month names (Jan, Feb, etc.), with a count of 0 for months with no registrations. Without a registration_source filter, returns both by_ai and organic counts. With a registration_source filter (by_ai or organic), returns only the specified source's counts. If no year is provided, defaults to the current year.",
        manual_parameters=[
            openapi.Parameter(
                "year",
                openapi.IN_QUERY,
                description="Year to filter registrations (e.g., 2025). Defaults to current year.",
                type=openapi.TYPE_INTEGER,
                required=False,
            ),
            openapi.Parameter(
                "registration_source",
                openapi.IN_QUERY,
                description="Filter by registration source (by_ai or organic)",
                type=openapi.TYPE_STRING,
                enum=["by_ai", "organic"],
            ),
        ],
        responses={
            200: openapi.Response(
                description="Monthly dealer registration counts by registration source",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    oneOf=[
                        # Default response (no registration_source filter)
                        openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            properties={
                                "year": openapi.Schema(
                                    type=openapi.TYPE_INTEGER,
                                    description="Requested or current year",
                                ),
                                "counts": openapi.Schema(
                                    type=openapi.TYPE_ARRAY,
                                    items=openapi.Schema(
                                        type=openapi.TYPE_OBJECT,
                                        properties={
                                            "month": openapi.Schema(
                                                type=openapi.TYPE_STRING,
                                                description="Abbreviated month name (e.g., Jan, Feb)",
                                            ),
                                            "organic": openapi.Schema(
                                                type=openapi.TYPE_INTEGER,
                                                description="Number of dealers registered organically",
                                            ),
                                            "by_ai": openapi.Schema(
                                                type=openapi.TYPE_INTEGER,
                                                description="Number of dealers registered via AI",
                                            ),
                                        },
                                    ),
                                    description="Monthly counts for both registration sources",
                                ),
                            },
                        ),
                        # Filtered response (registration_source=by_ai)
                        openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            properties={
                                "year": openapi.Schema(
                                    type=openapi.TYPE_INTEGER,
                                    description="Requested or current year",
                                ),
                                "by_ai": openapi.Schema(
                                    type=openapi.TYPE_ARRAY,
                                    items=openapi.Schema(
                                        type=openapi.TYPE_OBJECT,
                                        properties={
                                            "month": openapi.Schema(
                                                type=openapi.TYPE_STRING,
                                                description="Abbreviated month name (e.g., Jan, Feb)",
                                            ),
                                            "count": openapi.Schema(
                                                type=openapi.TYPE_INTEGER,
                                                description="Number of dealers registered via AI",
                                            ),
                                        },
                                    ),
                                    description="Monthly counts for AI registrations",
                                ),
                            },
                        ),
                        # Filtered response (registration_source=organic)
                        openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            properties={
                                "year": openapi.Schema(
                                    type=openapi.TYPE_INTEGER,
                                    description="Requested or current year",
                                ),
                                "organic": openapi.Schema(
                                    type=openapi.TYPE_ARRAY,
                                    items=openapi.Schema(
                                        type=openapi.TYPE_OBJECT,
                                        properties={
                                            "month": openapi.Schema(
                                                type=openapi.TYPE_STRING,
                                                description="Abbreviated month name (e.g., Jan, Feb)",
                                            ),
                                            "count": openapi.Schema(
                                                type=openapi.TYPE_INTEGER,
                                                description="Number of dealers registered organically",
                                            ),
                                        },
                                    ),
                                    description="Monthly counts for organic registrations",
                                ),
                            },
                        ),
                    ],
                ),
            ),
            400: openapi.Response(
                description="Invalid year or registration_source parameter"
            ),
            500: openapi.Response(description="Internal server error"),
        },
    )
    def get(self, request):
        try:
            # Get year parameter, default to current year
            year = request.query_params.get("year")
            if year:
                try:
                    year = int(year)
                    if year < 1900 or year > datetime.now().year + 1:
                        return Response(
                            {"error": "Invalid year value"},
                            status=status.HTTP_400_BAD_REQUEST,
                        )
                except ValueError:
                    return Response(
                        {"error": "Year must be a valid integer"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
            else:
                year = datetime.now().year  # Default to current year (e.g., 2025)

            # Get registration_source filter, if provided
            registration_source = request.query_params.get("registration_source")
            if registration_source and registration_source not in ["by_ai", "organic"]:
                return Response(
                    {
                        "error": "Invalid registration_source. Must be 'by_ai' or 'organic'"
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Query to count dealers by month and registration source
            dealer_counts = (
                Dealer.objects.filter(created_at__year=year)
                .annotate(month=ExtractMonth("created_at"))
                .values("month", "registration_source")
                .annotate(count=Count("id"))
                .order_by("month")
            )

            # Initialize counts for all months (1–12)
            by_ai_counts = {month: 0 for month in range(1, 13)}
            organic_counts = {month: 0 for month in range(1, 13)}

            # Populate counts from query results
            for entry in dealer_counts:
                month = entry["month"]
                count = entry["count"]
                source = entry["registration_source"]
                if source == "by_ai":
                    by_ai_counts[month] = count
                elif source == "organic":
                    organic_counts[month] = count

            # Map month numbers to abbreviated month names
            month_names = {
                i: calendar.month_abbr[i] for i in range(1, 13)
            }  # {1: 'Jan', 2: 'Feb', ..., 12: 'Dec'}

            # Build response based on filter
            if registration_source:
                # Filtered response for by_ai or organic
                source_key = registration_source
                counts = (
                    by_ai_counts if registration_source == "by_ai" else organic_counts
                )
                response_data = {
                    "year": year,
                    source_key: [
                        {"month": month_names[month], "count": count}
                        for month, count in counts.items()
                    ],
                }
            else:
                # Default response with both sources
                response_data = {
                    "year": year,
                    "counts": [
                        {
                            "month": month_names[month],
                            "organic": organic_counts[month],
                            "by_ai": by_ai_counts[month],
                        }
                        for month in range(1, 13)
                    ],
                }

            return Response(response_data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(
                f"Error in DealerRegistrationCountView: {str(e)}", exc_info=True
            )
            return Response(
                {"error": "Internal server error"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class LastMonthDealersCountAPIView(APIView):
    """
    API endpoint to get the number of dealers added last month.
    Only accessible to authenticated admin users.
    """

    permission_classes = [IsAuthenticated, IsAdminUser]

    @swagger_auto_schema(
        tags=["Admin Dashboard"],
        operation_description="Get the number of dealers added last month.",
        responses={
            200: LastMonthDealersCountSerializer,
            401: openapi.Response("Unauthorized"),
            403: openapi.Response("Forbidden"),
            500: openapi.Response("Server error"),
        },
    )
    def get(self, request):
        try:
            # Get the current date and calculate the start/end of last month
            now = timezone.now()
            last_month_start = (now - relativedelta(months=1)).replace(
                day=1, hour=0, minute=0, second=0, microsecond=0
            )
            last_month_end = (
                last_month_start + relativedelta(months=1) - timedelta(seconds=1)
            )

            # Count dealers created last month
            dealer_count = Dealer.objects.filter(
                created_at__gte=last_month_start, created_at__lte=last_month_end
            ).count()

            # Prepare response data
            response_data = {
                "status": "success",
                "message": f"Number of dealers added last month: {dealer_count}",
                "dealer_count": dealer_count,
                "period": {
                    "start": last_month_start.strftime("%Y-%m-%d"),
                    "end": last_month_end.strftime("%Y-%m-%d"),
                },
            }

            # Serialize the response
            serializer = LastMonthDealersCountSerializer(data=response_data)
            if serializer.is_valid():
                logger.info(
                    f"User {request.user.email} fetched last month's dealer count: {dealer_count}"
                )
                return Response(serializer.data, status=status.HTTP_200_OK)
            else:
                logger.error(f"Serializer errors: {serializer.errors}")
                return Response(
                    {"status": "error", "message": "Invalid response data"},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )

        except Exception as e:
            logger.error(f"Error fetching dealer count: {str(e)}")
            return Response(
                {"status": "error", "message": f"An error occurred: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class TotalDealersCountAPIView(APIView):
    """
    API endpoint to get the total number of dealers.
    Only accessible to authenticated admin users.
    """

    permission_classes = [IsAuthenticated, IsAdminUser]

    @swagger_auto_schema(
        tags=["Admin Dashboard"],
        operation_description="Get the total number of dealers.",
        responses={
            200: LastMonthDealersCountSerializer,
            401: openapi.Response("Unauthorized"),
            403: openapi.Response("Forbidden"),
            500: openapi.Response("Server error"),
        },
    )
    def get(self, request):
        try:
            dealer_count = Dealer.objects.count()
            return Response(
                {
                    "status": "success",
                    "message": f"Total dealers: {dealer_count}",
                    "dealer_count": dealer_count,
                },
                status=status.HTTP_200_OK,
            )
        except Exception as e:
            return Response(
                {"status": "error", "message": f"An error occurred: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class AIPickedCallDurationAPIView(APIView):
    """
    API endpoint to get the total call duration of calls picked up by AI.
    Only accessible to authenticated admin users.
    """

    permission_classes = [IsAuthenticated, IsAdminUser]

    @swagger_auto_schema(
        tags=["Admin Dashboard"],
        operation_description="Get the total duration of calls picked up by AI (in minutes).",
        responses={
            200: AIPickedCallDurationSerializer,
            401: openapi.Response("Unauthorized"),
            403: openapi.Response("Forbidden"),
            500: openapi.Response("Server error"),
        },
    )
    def get(self, request):
        try:
            # Query CallHistory for AI-picked calls and sum call_duration
            result = CallHistory.objects.filter(
                call_picked_up_by="ai_picked_up", call_duration__isnull=False
            ).aggregate(total_duration=Sum("call_duration"))

            # Handle case where no calls exist or total_duration is None
            total_duration = result["total_duration"] or 0.0
            call_count = CallHistory.objects.filter(
                call_picked_up_by="ai_picked_up", call_duration__isnull=False
            ).count()

            # Prepare response data
            response_data = {
                "status": "success",
                "message": f"Total duration of AI-picked calls: {total_duration} minutes",
                "total_duration": total_duration,
                "call_count": call_count,
            }

            # Serialize the response
            serializer = AIPickedCallDurationSerializer(data=response_data)
            if serializer.is_valid():
                logger.info(
                    f"User {request.user.email} fetched AI-picked call duration: {total_duration} minutes, {call_count} calls"
                )
                return Response(serializer.data, status=status.HTTP_200_OK)
            else:
                logger.error(f"Serializer errors: {serializer.errors}")
                return Response(
                    {"status": "error", "message": "Invalid response data"},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )

        except Exception as e:
            logger.error(f"Error fetching AI-picked call duration: {str(e)}")
            return Response(
                {"status": "error", "message": f"An error occurred: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class AdminSupportTicketListView(APIView):
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]
    pagination_class = SupportTicketPagination

    @swagger_auto_schema(
        operation_summary="List all support tickets",
        operation_description="Lists all support tickets with optional filtering by status and ordering by created_at. Results are paginated with a maximum of 10 items per page. Includes a status_counter summarizing ticket counts by status. Accessible only to admin users.",
        manual_parameters=[
            openapi.Parameter(
                "status",
                openapi.IN_QUERY,
                description="Filter tickets by status (open, in_progress, resolved, closed)",
                type=openapi.TYPE_STRING,
                required=False,
            ),
            openapi.Parameter(
                "sort_by",
                openapi.IN_QUERY,
                description="Sort tickets by created_at. Use 'created_at' for ascending or '-created_at' for descending.",
                type=openapi.TYPE_STRING,
                required=False,
            ),
            openapi.Parameter(
                "page",
                openapi.IN_QUERY,
                description="Page number for pagination",
                type=openapi.TYPE_INTEGER,
                required=False,
            ),
            openapi.Parameter(
                "page_size",
                openapi.IN_QUERY,
                description="Number of items per page (max 10)",
                type=openapi.TYPE_INTEGER,
                required=False,
            ),
        ],
        responses={
            200: openapi.Response(
                description="Successful response with paginated results and status counts",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "count": openapi.Schema(
                            type=openapi.TYPE_INTEGER,
                            description="Total number of tickets",
                        ),
                        "next": openapi.Schema(
                            type=openapi.TYPE_STRING,
                            description="URL for the next page",
                            nullable=True,
                        ),
                        "previous": openapi.Schema(
                            type=openapi.TYPE_STRING,
                            description="URL for the previous page",
                            nullable=True,
                        ),
                        "status_counter": openapi.Schema(
                            type=openapi.TYPE_ARRAY,
                            description="Summary of ticket counts by status",
                            items=openapi.Schema(
                                type=openapi.TYPE_OBJECT,
                                properties={
                                    "open": openapi.Schema(
                                        type=openapi.TYPE_INTEGER,
                                        description="Number of open tickets",
                                    ),
                                    "in_progress": openapi.Schema(
                                        type=openapi.TYPE_INTEGER,
                                        description="Number of in_progress tickets",
                                    ),
                                    "resolved": openapi.Schema(
                                        type=openapi.TYPE_INTEGER,
                                        description="Number of resolved tickets",
                                    ),
                                    "closed": openapi.Schema(
                                        type=openapi.TYPE_INTEGER,
                                        description="Number of closed tickets",
                                    ),
                                },
                            ),
                        ),
                        "results": openapi.Schema(
                            type=openapi.TYPE_ARRAY,
                            items=openapi.Schema(
                                type=openapi.TYPE_OBJECT,
                                ref="#/components/schemas/admin_dashboard_ticket",
                            ),
                        ),
                    },
                ),
            ),
            400: openapi.Response(
                description="Bad Request",
                examples={
                    "application/json": {
                        "error": "Invalid status, sort_by, or pagination parameters."
                    }
                },
            ),
            401: openapi.Response(
                description="Unauthorized",
                examples={
                    "application/json": {
                        "detail": "Authentication credentials were not provided."
                    }
                },
            ),
            403: openapi.Response(
                description="Forbidden",
                examples={
                    "application/json": {
                        "detail": "You do not have permission to perform this action."
                    }
                },
            ),
        },
        security=[{"Bearer": []}],
    )
    def get(self, request):
        try:
            status_filter = request.query_params.get("status", None)
            sort_by = request.query_params.get("sort_by", "-created_at")

            # Validate sort_by
            valid_sort_fields = ["created_at", "-created_at"]
            if sort_by not in valid_sort_fields:
                return Response(
                    {
                        "error": "Invalid sort_by value. Must be 'created_at' or '-created_at'."
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            tickets = DealerSupportTicket.objects.all()
            tickets_counter = tickets.aggregate(
                open_count=Count("id", filter=Q(status="open")),
                in_progress_count=Count("id", filter=Q(status="in_progress")),
                resolved_count=Count("id", filter=Q(status="resolved")),
                closed_count=Count("id", filter=Q(status="closed")),
            )
            # Filter by status
            if status_filter:
                valid_statuses = [
                    choice[0] for choice in DealerSupportTicket.PROBLEM_STATUS
                ]
                if status_filter not in valid_statuses:
                    return Response(
                        {"error": "Invalid status value."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                tickets = tickets.filter(status=status_filter)

            # Apply sorting
            tickets = tickets.order_by(sort_by)

            # Apply pagination
            paginator = self.pagination_class()
            paginator.set_status_counter(
                tickets_counter
            )  # Pass status counts to paginator
            paginated_tickets = paginator.paginate_queryset(tickets, request)

            serializer = DealerSupportTicketSerializer(
                paginated_tickets, many=True, context={"request": request}
            )
            return paginator.get_paginated_response(serializer.data)

        except ValueError as e:
            # Handle pagination errors (e.g., invalid page number)
            return Response(
                {"error": f"Invalid pagination parameters: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as e:
            # Log unexpected errors
            print(f"Error in AdminSupportTicketListView: {str(e)}")
            return Response(
                {"error": "An unexpected error occurred."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class AdminSupportTicketStatusUpdateView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsAdminUser]

    @swagger_auto_schema(
        # tags=["Admin Dashboard"],
        operation_summary="Update support ticket status",
        operation_description="Updates the status of a support ticket by its ticket_id. Accessible only to admin users.",
        manual_parameters=[
            openapi.Parameter(
                "ticket_id",
                openapi.IN_PATH,
                description="Unique 8-character alphanumeric ticket ID",
                type=openapi.TYPE_STRING,
                required=True,
            )
        ],
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                "status": openapi.Schema(
                    type=openapi.TYPE_STRING,
                    enum=[choice[0] for choice in DealerSupportTicket.PROBLEM_STATUS],
                    description="New status for the ticket (open, in_progress, resolved, closed)",
                )
            },
            required=["status"],
        ),
        responses={
            200: DealerSupportTicketSerializer,
            400: openapi.Response(
                "Bad Request",
                examples={"application/json": {"error": "Invalid status value."}},
            ),
            404: openapi.Response(
                "Not Found",
                examples={"application/json": {"error": "Ticket not found."}},
            ),
            401: openapi.Response(
                "Unauthorized",
                examples={
                    "application/json": {
                        "detail": "Authentication credentials were not provided."
                    }
                },
            ),
            403: openapi.Response(
                "Forbidden",
                examples={
                    "application/json": {
                        "detail": "You do not have permission to perform this action."
                    }
                },
            ),
        },
        security=[{"Bearer": []}],
    )
    def put(self, request, ticket_id):
        try:
            ticket = DealerSupportTicket.objects.get(ticket_id=ticket_id)
            status_value = request.data.get("status")
            valid_statuses = [
                choice[0] for choice in DealerSupportTicket.PROBLEM_STATUS
            ]

            if status_value not in valid_statuses:
                return Response(
                    {"error": "Invalid status value."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            
            if status_value == "closed":
                return Response(
                    {"error": "Cannot update status to closed."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            ticket.status = status_value
            ticket.save()
            serializer = DealerSupportTicketSerializer(ticket)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except DealerSupportTicket.DoesNotExist:
            return Response(
                {"error": "Ticket not found."}, status=status.HTTP_404_NOT_FOUND
            )
            serializer = DealerSupportTicketSerializer(ticket)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except DealerSupportTicket.DoesNotExist:
            return Response(
                {"error": "Ticket not found."}, status=status.HTTP_404_NOT_FOUND
            )


class AdminSupportTicketDeleteView(APIView):
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]

    @swagger_auto_schema(
        operation_summary="Delete support ticket",
        operation_description="Deletes a support ticket by its ticket_id. Accessible only to admin users.",
        manual_parameters=[
            openapi.Parameter(
                "ticket_id",
                openapi.IN_PATH,
                description="ticket ID",
                type=openapi.TYPE_STRING,
                required=True,
            )
        ],
        responses={
            204: openapi.Response(description="Ticket deleted successfully."),
            404: openapi.Response(
                description="Ticket not found.",
                examples={"application/json": {"error": "Ticket not found."}},
            ),
            401: openapi.Response(
                description="Unauthorized",
                examples={
                    "application/json": {
                        "detail": "Authentication credentials were not provided."
                    }
                },
            ),
            403: openapi.Response(
                description="Forbidden",
                examples={
                    "application/json": {
                        "detail": "You do not have permission to perform this action."
                    }
                },
            ),
        },
    )
    def delete(self, request, ticket_id):
        try:
            ticket = DealerSupportTicket.objects.get(ticket_id=ticket_id)
            ticket.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        except DealerSupportTicket.DoesNotExist:
            return Response(
                {"error": "Ticket not found."}, status=status.HTTP_404_NOT_FOUND
            )


class ChatbotView(APIView):
    permission_classes = [AllowAny]
    serializer_class = ChatbotSerializer

    @swagger_auto_schema(
        operation_summary="Teez AI Chatbot API",
        operation_description="Interact with the Teez AI chatbot. Provide a question and receive an answer based on the active PDF document, including a registration link for dealers.",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                "question": openapi.Schema(
                    type=openapi.TYPE_STRING,
                    description="The question to ask the Teez AI chatbot",
                    max_length=500,
                ),
            },
            required=["question"],
        ),
        responses={
            200: openapi.Response(
                description="Successful response",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "question": openapi.Schema(
                            type=openapi.TYPE_STRING, description="The asked question"
                        ),
                        "answer": openapi.Schema(
                            type=openapi.TYPE_STRING, description="The chatbot response"
                        ),
                        "session_id": openapi.Schema(
                            type=openapi.TYPE_STRING,
                            description="Unique session ID for the chat",
                        ),
                    },
                ),
            ),
            400: "Invalid input",
        },
    )
    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid():
            question = serializer.validated_data["question"]
            # Get or create session_id from session
            session_id = request.session.get("chat_session_id", str(uuid.uuid4()))
            request.session["chat_session_id"] = session_id
            answer = pdf_agent(question, session_id)
            return Response(
                {"question": question, "answer": answer, "session_id": session_id},
                status=status.HTTP_200_OK,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ChatHistoryView(APIView):
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter(
                "session_id",
                openapi.IN_QUERY,
                description="Session ID for unauthenticated users",
                type=openapi.TYPE_STRING,
            ),
            openapi.Parameter(
                "email",
                openapi.IN_QUERY,
                description="Email address to filter chat history (requires authentication and authorization)",
                type=openapi.TYPE_STRING,
            ),
        ],
        responses={
            200: openapi.Response(
                description="List of chat messages",
                schema=ChatHistorySerializer(many=True),
            ),
            400: "Invalid input or missing parameters",
            401: "Unauthorized access",
            404: "No chat history found",
        },
    )
    def get(self, request):
        user = request.user if request.user.is_authenticated else None
        session_id = request.query_params.get("session_id")
        email = request.query_params.get("email")
        print(f"Session ID: {session_id}, Email: {email}")

        # Handle email-based filtering (authenticated users only)
        if email:
            if not user:
                return Response(
                    {"detail": "Authentication required to filter by email"},
                    status=status.HTTP_401_UNAUTHORIZED,
                )
            # Allow users to access their own chat history or admins to access any
            if user.email != email and not user.is_admin:
                return Response(
                    {"detail": "You can only access your own chat history"},
                    status=status.HTTP_401_UNAUTHORIZED,
                )
            try:
                target_user = User.objects.get(email=email)
                chat_history = ChatHistory.objects.filter(user=target_user)
            except User.DoesNotExist:
                return Response(
                    {"detail": "User with this email not found"},
                    status=status.HTTP_404_NOT_FOUND,
                )
        # Handle session_id or authenticated user
        else:
            if not user and not session_id:
                return Response(
                    {"detail": "Either authentication or session_id is required"},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if user:
                print("*" * 100)
                print(f"User: {user} ami ekhane")
                # Authenticated user: get their chat history
                chat_history = ChatHistory.objects.filter(user=user)
            else:
                print("*" * 100)
                print(f"Session ID: {session_id} ami ekhane 2")
                # Unauthenticated user: get chat history by session_id
                chat_history = ChatHistory.objects.filter(session_id=session_id)

        if not chat_history.exists():
            return Response(
                {"detail": "No chat history found"}, status=status.HTTP_404_NOT_FOUND
            )

        serializer = ChatHistorySerializer(chat_history, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class NewsLetterViewSet(ModelViewSet):
    queryset = NewsLetter.objects.prefetch_related(
        Prefetch("dealer", queryset=Dealer.objects.select_related("user")),
        "attachments",
    )
    serializer_class = NewsLetterSerializer
    permission_classes = [IsAdminUser]
    parser_classes = [FormParser, MultiPartParser, JSONParser]
    # http_method_names = ["post"]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        data = serializer.data.pop("files")
        headers = self.get_success_headers(data)
        send_news_letter_email_task.delay(serializer.instance.id)
        return Response(
            serializer.data, status=status.HTTP_201_CREATED, headers=headers
        )
