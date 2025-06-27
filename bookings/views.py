from drf_yasg import openapi
from bookings.models import TestDrive
from rest_framework.views import APIView
from rest_framework.response import Response
from drf_yasg.utils import swagger_auto_schema
from bookings.serializer import TestDriveSerializer
from rest_framework.pagination import LimitOffsetPagination
from django.db.models import Q
from dealer_dashboard.constant import MediumChoices


class TestDriveAPIView(APIView):
    @swagger_auto_schema(
        operation_description="Book a test drive",
        # tags=["Test Drive"],
        manual_parameters=[
            openapi.Parameter(
                "sort_by",
                openapi.IN_QUERY,
                description="Sort by field (preferred_date_time or created_at) and for descending order use - before the field name",
                type=openapi.TYPE_STRING,
                enum=[
                    "preferred_date_time",
                    "created_at",
                    "-preferred_date_time",
                    "-created_at",
                ],
            ),
            openapi.Parameter(
                "preferred_date_time",
                openapi.IN_QUERY,
                description="Filter by preferred_date_time datetime format should be iso (YYYY-MM-DDTHH:MM:SS)",
                type=openapi.FORMAT_DATETIME,
            ),
            openapi.Parameter(
                "medium",
                openapi.IN_QUERY,
                description="booking medium",
                type=openapi.TYPE_STRING,
                required=False,
                enum=MediumChoices.values,
            ),
            openapi.Parameter(
                "limit",
                openapi.IN_QUERY,
                description="Maximum number of test drives to retrieve per page",
                type=openapi.TYPE_INTEGER,
                required=False,
            ),
            openapi.Parameter(
                "offset",
                openapi.IN_QUERY,
                description="Number of test drives to skip before starting the page",
                type=openapi.TYPE_INTEGER,
                required=False,
            ),
        ],
    )
    def get(self, request):
        sort_by_value = request.query_params.get("sort_by")
        preferred_date_time_value = request.query_params.get("preferred_date_time")
        medium = request.query_params.get("medium", None)
        dealer = request.user.dealer_details

        queryset = TestDrive.objects.filter(dealer=dealer)

        if sort_by_value:
            queryset = queryset.order_by(sort_by_value)

        if preferred_date_time_value:
            queryset = queryset.filter(start_at__gte=preferred_date_time_value)
        
        
        if not medium or medium == MediumChoices.TEXT:
            queryset = queryset.filter(Q(medium=MediumChoices.TEXT) | Q(medium="") | Q(medium__isnull=True))
        elif medium and medium == MediumChoices.CALL:
            queryset = queryset.filter(medium=MediumChoices.CALL)
        # add limit offset pagination
        paginator = LimitOffsetPagination()
        pagination_data = paginator.paginate_queryset(queryset, request)
        # Add your business logic here
        serialized_data = TestDriveSerializer(pagination_data, many=True).data
        # serialized_data.is_valid(raise_exception=True)
        return paginator.get_paginated_response(serialized_data)
