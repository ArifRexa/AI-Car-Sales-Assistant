# # admin_dashboard/views.py
import logging
from drf_yasg import openapi
from datetime import timedelta
from django.db.models import Sum
from django.utils import timezone
from authentication.models import Dealer
from rest_framework.views import APIView
from rest_framework.response import Response
from drf_yasg.utils import swagger_auto_schema
from rest_framework import status, permissions
from voice_assistant.models import CallHistory
from dateutil.relativedelta import relativedelta
from dealer_dashboard.models import DealerSupportTicket
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from dealer_dashboard.serializers import DealerSupportTicketSerializer
from .serializers import LastMonthDealersCountSerializer, AIPickedCallDurationSerializer


logger = logging.getLogger(__name__)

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
        tags=["Admin Dashboard"],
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
        tags=["Admin Dashboard"],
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
        



class AdminSupportTicketListView(APIView):
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]

    @swagger_auto_schema(
        tags=["Admin Dashboard"],
        operation_summary="List all support tickets",
        operation_description="Lists all support tickets with optional filtering by status. Accessible only to admin users.",
        manual_parameters=[
            openapi.Parameter(
                'status',
                openapi.IN_QUERY,
                description="Filter tickets by status (open, in_progress, resolved, closed)",
                type=openapi.TYPE_STRING,
                required=False
            )
        ],
        responses={
            200: DealerSupportTicketSerializer(many=True),
            400: openapi.Response("Bad Request", examples={
                "application/json": {"error": "Invalid status value."}
            }),
            401: openapi.Response("Unauthorized", examples={
                "application/json": {"detail": "Authentication credentials were not provided."}
            }),
            403: openapi.Response("Forbidden", examples={
                "application/json": {"detail": "You do not have permission to perform this action."}
            })
        },
        security=[{"Bearer": []}]
    )
    def get(self, request):
        status_filter = request.query_params.get('status', None)
        tickets = DealerSupportTicket.objects.all()

        # Apply status filter if provided
        if status_filter:
            valid_statuses = [choice[0] for choice in DealerSupportTicket.PROBLEM_STATUS]
            if status_filter not in valid_statuses:
                return Response(
                    {"error": "Invalid status value."},
                    status=status.HTTP_400_BAD_REQUEST
                )
            tickets = tickets.filter(status=status_filter)

        serializer = DealerSupportTicketSerializer(tickets, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class AdminSupportTicketStatusUpdateView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsAdminUser]

    @swagger_auto_schema(
        tags=["Admin Dashboard"],
        operation_summary="Update support ticket status",
        operation_description="Updates the status of a support ticket by its ticket_id. Accessible only to admin users.",
        manual_parameters=[
            openapi.Parameter(
                'ticket_id',
                openapi.IN_PATH,
                description="Unique 8-character alphanumeric ticket ID",
                type=openapi.TYPE_STRING,
                required=True
            )
        ],
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'status': openapi.Schema(
                    type=openapi.TYPE_STRING,
                    enum=[choice[0] for choice in DealerSupportTicket.PROBLEM_STATUS],
                    description="New status for the ticket (open, in_progress, resolved, closed)"
                )
            },
            required=['status']
        ),
        responses={
            200: DealerSupportTicketSerializer,
            400: openapi.Response("Bad Request", examples={
                "application/json": {"error": "Invalid status value."}
            }),
            404: openapi.Response("Not Found", examples={
                "application/json": {"error": "Ticket not found."}
            }),
            401: openapi.Response("Unauthorized", examples={
                "application/json": {"detail": "Authentication credentials were not provided."}
            }),
            403: openapi.Response("Forbidden", examples={
                "application/json": {"detail": "You do not have permission to perform this action."}
            })
        },
        security=[{"Bearer": []}]
    )
    def put(self, request, ticket_id):
        try:
            ticket = DealerSupportTicket.objects.get(ticket_id=ticket_id)
            status_value = request.data.get('status')
            valid_statuses = [choice[0] for choice in DealerSupportTicket.PROBLEM_STATUS]

            if status_value not in valid_statuses:
                return Response(
                    {"error": "Invalid status value."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            ticket.status = status_value
            ticket.save()
            serializer = DealerSupportTicketSerializer(ticket)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except DealerSupportTicket.DoesNotExist:
            return Response(
                {"error": "Ticket not found."},
                status=status.HTTP_404_NOT_FOUND
            )