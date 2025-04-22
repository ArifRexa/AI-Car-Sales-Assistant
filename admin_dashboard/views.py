# # admin_dashboard/views.py
from django.db.models import Sum
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from authentication.models import Dealer
from django.utils import timezone
from datetime import timedelta, datetime
from dateutil.relativedelta import relativedelta

from voice_assistant.models import CallHistory
from .serializers import LastMonthDealersCountSerializer, AIPickedCallDurationSerializer
import logging

logger = logging.getLogger(__name__)

class LastMonthDealersCountAPIView(APIView):
    """
    API endpoint to get the number of dealers added last month.
    Only accessible to authenticated admin users.
    """
    permission_classes = [IsAuthenticated, IsAdminUser]

    @swagger_auto_schema(
        operation_description="Get the number of dealers added last month.",
        responses={
            200: LastMonthDealersCountSerializer,
            401: openapi.Response("Unauthorized"),
            403: openapi.Response("Forbidden"),
            500: openapi.Response("Server error")
        }
    )
    def get(self, request):
        try:
            # Get the current date and calculate the start/end of last month
            now = timezone.now()
            last_month_start = (now - relativedelta(months=1)).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            last_month_end = last_month_start + relativedelta(months=1) - timedelta(seconds=1)

            # # Hardcoded dates for testing (April 2025)
            # last_month_start_str = '2025-04-01 00:00:00+00:00'
            # last_month_end_str = '2025-04-21 23:59:59+00:00'
            # # Parse strings to datetime objects
            # last_month_start = datetime.strptime(last_month_start_str, '%Y-%m-%d %H:%M:%S%z')
            # last_month_end = datetime.strptime(last_month_end_str, '%Y-%m-%d %H:%M:%S%z')

            # Count dealers created last month
            dealer_count = Dealer.objects.filter(
                created_at__gte=last_month_start,
                created_at__lte=last_month_end
            ).count()

            # Prepare response data
            response_data = {
                "status": "success",
                "message": f"Number of dealers added last month: {dealer_count}",
                "dealer_count": dealer_count,
                "period": {
                    "start": last_month_start.strftime("%Y-%m-%d"),
                    "end": last_month_end.strftime("%Y-%m-%d")
                }
            }

            # Serialize the response
            serializer = LastMonthDealersCountSerializer(data=response_data)
            if serializer.is_valid():
                logger.info(f"User {request.user.email} fetched last month's dealer count: {dealer_count}")
                return Response(serializer.data, status=status.HTTP_200_OK)
            else:
                logger.error(f"Serializer errors: {serializer.errors}")
                return Response(
                    {"status": "error", "message": "Invalid response data"},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )

        except Exception as e:
            logger.error(f"Error fetching dealer count: {str(e)}")
            return Response(
                {
                    "status": "error",
                    "message": f"An error occurred: {str(e)}"
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class TotalDealersCountAPIView(APIView):
    """
    API endpoint to get the total number of dealers.
    Only accessible to authenticated admin users.
    """
    permission_classes = [IsAuthenticated, IsAdminUser]

    @swagger_auto_schema(
        operation_description="Get the total number of dealers.",
        responses={
            200: LastMonthDealersCountSerializer,
            401: openapi.Response("Unauthorized"),
            403: openapi.Response("Forbidden"),
            500: openapi.Response("Server error")
        }
    )
    def get(self, request):
        try:
            dealer_count = Dealer.objects.count()
            return Response({"status": "success", "message": f"Total dealers: {dealer_count}", "dealer_count": dealer_count}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"status": "error", "message": f"An error occurred: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)



class AIPickedCallDurationAPIView(APIView):
    """
    API endpoint to get the total call duration of calls picked up by AI.
    Only accessible to authenticated admin users.
    """
    permission_classes = [IsAuthenticated, IsAdminUser]

    @swagger_auto_schema(
        operation_description="Get the total duration of calls picked up by AI (in minutes).",
        responses={
            200: AIPickedCallDurationSerializer,
            401: openapi.Response("Unauthorized"),
            403: openapi.Response("Forbidden"),
            500: openapi.Response("Server error")
        }
    )
    def get(self, request):
        try:
            # Query CallHistory for AI-picked calls and sum call_duration
            result = CallHistory.objects.filter(
                call_picked_up_by="ai_picked_up",
                call_duration__isnull=False
            ).aggregate(
                total_duration=Sum('call_duration')
            )

            # Handle case where no calls exist or total_duration is None
            total_duration = result['total_duration'] or 0.0
            call_count = CallHistory.objects.filter(
                call_picked_up_by="ai_picked_up",
                call_duration__isnull=False
            ).count()

            # Prepare response data
            response_data = {
                "status": "success",
                "message": f"Total duration of AI-picked calls: {total_duration} minutes",
                "total_duration": total_duration,
                "call_count": call_count
            }

            # Serialize the response
            serializer = AIPickedCallDurationSerializer(data=response_data)
            if serializer.is_valid():
                logger.info(f"User {request.user.email} fetched AI-picked call duration: {total_duration} minutes, {call_count} calls")
                return Response(serializer.data, status=status.HTTP_200_OK)
            else:
                logger.error(f"Serializer errors: {serializer.errors}")
                return Response(
                    {"status": "error", "message": "Invalid response data"},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )

        except Exception as e:
            logger.error(f"Error fetching AI-picked call duration: {str(e)}")
            return Response(
                {
                    "status": "error",
                    "message": f"An error occurred: {str(e)}"
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )