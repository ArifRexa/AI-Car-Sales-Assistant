from djstripe.models import Invoice
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import permissions, status
from rest_framework.pagination import LimitOffsetPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from admin_dashboard.utils.pagination import SupportTicketPagination
from authentication.models import Dealer, User
from authentication.permissions import IsDealer
from inventory.models import VehicleDetails
from inventory.serializers import VehicleDetailsSerializer

from .models import DealerSupportTicket
from .serializers import (
    DealerPublicProfileSerializer,
    DealerSupportTicketSerializer,
    InvoiceSerializer,
    UserProfileSerializer,
)


class DealerSupportTicketCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsDealer]

    @swagger_auto_schema(
        tags=["Dealer Dashboard Support"],
        operation_summary="Create a new support ticket",
        operation_description="Creates a new support ticket for the authenticated dealer's user. The ticket_id is auto-generated, and status is set to 'open' by default.",
        request_body=DealerSupportTicketSerializer,
        responses={
            201: DealerSupportTicketSerializer,
            400: openapi.Response(
                "Bad Request",
                examples={
                    "application/json": {
                        "error": "No dealer associated with this user."
                    }
                },
            ),
            401: openapi.Response(
                "Unauthorized",
                examples={
                    "application/json": {
                        "detail": "Authentication credentials were not provided."
                    }
                },
            ),
        },
        security=[{"Bearer": []}],
    )
    def post(self, request):
        serializer = DealerSupportTicketSerializer(data=request.data)
        if serializer.is_valid():
            try:
                # Link dealer to authenticated user
                dealer = Dealer.objects.get(
                    user=request.user
                )  # Adjust based on your Dealer model
                serializer.save(dealer=dealer)  # Status defaults to "open"
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            except Dealer.DoesNotExist:
                return Response(
                    {"error": "No dealer associated with this user."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class DealerSupportTicketRetrieveView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        tags=["Dealer Dashboard Support"],
        operation_summary="Retrieve a support ticket",
        operation_description="Retrieves a support ticket by its ticket_id. Only accessible to the dealer associated with the ticket.",
        manual_parameters=[
            openapi.Parameter(
                "ticket_id",
                openapi.IN_PATH,
                description="Unique 6-character alphanumeric ticket ID",
                type=openapi.TYPE_STRING,
                required=True,
            )
        ],
        responses={
            200: DealerSupportTicketSerializer,
            403: openapi.Response(
                "Forbidden",
                examples={
                    "application/json": {
                        "error": "You do not have permission to view this ticket."
                    }
                },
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
        },
        security=[{"Bearer": []}],
    )
    def get(self, request, ticket_id):
        try:
            ticket = DealerSupportTicket.objects.get(ticket_id=ticket_id)
            # Check if the ticket belongs to the user's dealer
            if ticket.dealer.user != request.user:  # Adjust based on your Dealer model
                return Response(
                    {"error": "You do not have permission to view this ticket."},
                    status=status.HTTP_403_FORBIDDEN,
                )
            serializer = DealerSupportTicketSerializer(ticket)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except DealerSupportTicket.DoesNotExist:
            return Response(
                {"error": "Ticket not found."}, status=status.HTTP_404_NOT_FOUND
            )


# class DealerSupportTicketListView(APIView):
#     permission_classes = [permissions.IsAuthenticated]

#     @swagger_auto_schema(
#         tags=["Dealer Dashboard Support"],
#         operation_summary="List all support tickets",
#         operation_description="Lists all support tickets for the authenticated dealer's user.",
#         responses={
#             200: DealerSupportTicketSerializer(many=True),
#             400: openapi.Response("Bad Request", examples={
#                 "application/json": {"error": "No dealer associated with this user."}
#             }),
#             401: openapi.Response("Unauthorized", examples={
#                 "application/json": {"detail": "Authentication credentials were not provided."}
#             })
#         },
#         security=[{"Bearer": []}]
#     )
#     def get(self, request):
#         try:
#             dealer = Dealer.objects.get(user=request.user)  # Adjust based on your Dealer model
#             tickets = DealerSupportTicket.objects.filter(dealer=dealer)
#             serializer = DealerSupportTicketSerializer(tickets, many=True)
#             return Response(serializer.data, status=status.HTTP_200_OK)
#         except Dealer.DoesNotExist:
#             return Response(
#                 {"error": "No dealer associated with this user."},
#                 status=status.HTTP_400_BAD_REQUEST
#             )


class DealerSupportTicketListView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = SupportTicketPagination  # Set the pagination class

    @swagger_auto_schema(
        tags=["Dealer Dashboard Support"],
        operation_summary="List all support tickets",
        operation_description="Lists all support tickets for the authenticated dealer's user, with optional sorting by subject and/or created_at, filtering by status, and pagination. Sorting by subject and created_at can be applied independently using subject_sort and created_at_sort. Pagination is controlled by page and page_size parameters. If no parameters are provided, returns all tickets sorted by created_at descending, paginated with 10 items per page.",
        manual_parameters=[
            openapi.Parameter(
                "subject_sort",
                openapi.IN_QUERY,
                description="Sort direction for subject (asc or desc)",
                type=openapi.TYPE_STRING,
                enum=["asc", "desc"],
            ),
            openapi.Parameter(
                "created_at_sort",
                openapi.IN_QUERY,
                description="Sort direction for created_at (asc or desc)",
                type=openapi.TYPE_STRING,
                enum=["asc", "desc"],
            ),
            openapi.Parameter(
                "status_filter",
                openapi.IN_QUERY,
                description="Filter by status",
                type=openapi.TYPE_STRING,
                enum=["open", "in_progress", "resolved", "closed"],
            ),
            openapi.Parameter(
                "page",
                openapi.IN_QUERY,
                description="Page number for pagination",
                type=openapi.TYPE_INTEGER,
            ),
            openapi.Parameter(
                "page_size",
                openapi.IN_QUERY,
                description="Number of items per page (max 10)",
                type=openapi.TYPE_INTEGER,
            ),
        ],
        responses={
            200: openapi.Response(
                description="Paginated list of support tickets",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "count": openapi.Schema(type=openapi.TYPE_INTEGER, description="Total number of tickets"),
                        "next": openapi.Schema(type=openapi.TYPE_STRING, description="URL for the next page", nullable=True),
                        "previous": openapi.Schema(type=openapi.TYPE_STRING, description="URL for the previous page", nullable=True),
                        "results": openapi.Schema(
                            type=openapi.TYPE_ARRAY,
                            items=openapi.Schema(
                                type=openapi.TYPE_OBJECT,
                            description="List of support tickets"
                        ),
                            ),
                        "status_counter": openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            description="Count of tickets by status (optional)",
                            nullable=True,
                            additional_properties=openapi.Schema(type=openapi.TYPE_INTEGER)
                        ),
                    
                    },
                ),
            ),
            400: openapi.Response(
                description="Bad Request",
                examples={
                    "application/json": {
                        "error": "Invalid subject_sort. Must be 'asc' or 'desc'."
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
            404: openapi.Response(
                description="Not Found",
                examples={
                    "application/json": {
                        "error": "No dealer associated with this user."
                    }
                },
            ),
            500: openapi.Response(
                description="Internal Server Error",
                examples={
                    "application/json": {"error": "An unexpected error occurred."}
                },
            ),
        },
        security=[{"Bearer": []}],
    )
    def get(self, request):
        try:
            # Ensure the user is associated with a dealer
            dealer = Dealer.objects.get(user=request.user)

            # Get query parameters
            subject_sort = request.query_params.get("subject_sort")
            created_at_sort = request.query_params.get("created_at_sort")
            status_filter = request.query_params.get("status_filter")

            # Validate subject_sort
            if subject_sort and subject_sort not in ["asc", "desc"]:
                return Response(
                    {"error": "Invalid subject_sort. Must be 'asc' or 'desc'."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Validate created_at_sort
            if created_at_sort and created_at_sort not in ["asc", "desc"]:
                return Response(
                    {"error": "Invalid created_at_sort. Must be 'asc' or 'desc'."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Validate status_filter
            valid_statuses = [
                choice[0] for choice in DealerSupportTicket.PROBLEM_STATUS
            ]
            if status_filter and status_filter not in valid_statuses:
                return Response(
                    {
                        "error": f"Invalid status_filter. Must be one of {valid_statuses}."
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Fetch tickets for the dealer
            tickets = DealerSupportTicket.objects.filter(dealer=dealer)

            # Apply status filter if provided
            if status_filter:
                tickets = tickets.filter(status=status_filter)

            # Apply sorting
            sort_fields = []
            if subject_sort:
                sort_fields.append("subject" if subject_sort == "asc" else "-subject")
            if created_at_sort:
                sort_fields.append(
                    "created_at" if created_at_sort == "asc" else "-created_at"
                )

            # Default sort by created_at descending if no sort parameters provided
            if not sort_fields:
                sort_fields.append("-created_at")

            tickets = tickets.order_by(*sort_fields)

            # Calculate status counter (optional)
            status_counter = None
            if not status_filter:  # Only include status_counter if no status filter is applied
                status_counter = {
                    status: DealerSupportTicket.objects.filter(dealer=dealer, status=status).count()
                    for status, _ in DealerSupportTicket.PROBLEM_STATUS
                }

            # Apply pagination
            paginator = self.pagination_class()
            if status_counter is not None:
                paginator.set_status_counter(status_counter)
            page = paginator.paginate_queryset(tickets, request)
            serializer = DealerSupportTicketSerializer(page, many=True)
            return paginator.get_paginated_response(serializer.data)

        except Dealer.DoesNotExist:
            return Response(
                {"error": "No dealer associated with this user."},
                status=status.HTTP_404_NOT_FOUND,
            )
        except Exception as e:
            # Log the error for debugging
            print(f"Error in DealerSupportTicketListView: {str(e)}")
            return Response(
                {"error": "An unexpected error occurred."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class DealerSupportTicketUpdateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        tags=["Dealer Dashboard Support"],
        operation_summary="Update a support ticket",
        operation_description="Updates a support ticket's subject or description. Status cannot be updated by dealers. Only accessible to the dealer associated with the ticket.",
        manual_parameters=[
            openapi.Parameter(
                "ticket_id",
                openapi.IN_PATH,
                description="Unique 6-character alphanumeric ticket ID",
                type=openapi.TYPE_STRING,
                required=True,
            )
        ],
        request_body=DealerSupportTicketSerializer,
        responses={
            200: DealerSupportTicketSerializer,
            400: openapi.Response(
                "Bad Request",
                examples={
                    "application/json": {
                        "error": "Status cannot be updated by dealers."
                    }
                },
            ),
            403: openapi.Response(
                "Forbidden",
                examples={
                    "application/json": {
                        "error": "You do not have permission to update this ticket."
                    }
                },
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
        },
        security=[{"Bearer": []}],
    )
    def put(self, request, ticket_id):
        try:
            ticket = DealerSupportTicket.objects.get(ticket_id=ticket_id)
            # Check if the ticket belongs to the user's dealer
            if ticket.dealer.user != request.user:  # Adjust based on your Dealer model
                return Response(
                    {"error": "You do not have permission to update this ticket."},
                    status=status.HTTP_403_FORBIDDEN,
                )
            # Ensure status is not included in the update
            if "status" in request.data:
                return Response(
                    {"error": "Status cannot be updated by dealers."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            serializer = DealerSupportTicketSerializer(
                ticket, data=request.data, partial=True
            )
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data, status=status.HTTP_200_OK)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except DealerSupportTicket.DoesNotExist:
            return Response(
                {"error": "Ticket not found."}, status=status.HTTP_404_NOT_FOUND
            )


class DealerSupportTicketDeleteView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        tags=["Dealer Dashboard Support"],
        operation_summary="Delete a support ticket",
        operation_description="Deletes a support ticket by its ticket_id. Only accessible to the dealer associated with the ticket.",
        manual_parameters=[
            openapi.Parameter(
                "ticket_id",
                openapi.IN_PATH,
                description="Unique 6-character alphanumeric ticket ID",
                type=openapi.TYPE_STRING,
                required=True,
            )
        ],
        responses={
            204: openapi.Response("No Content"),
            403: openapi.Response(
                "Forbidden",
                examples={
                    "application/json": {
                        "error": "You do not have permission to delete this ticket."
                    }
                },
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
        },
        security=[{"Bearer": []}],
    )
    def delete(self, request, ticket_id):
        try:
            ticket = DealerSupportTicket.objects.get(ticket_id=ticket_id)
            # Check if the ticket belongs to the user's dealer
            if ticket.dealer.user != request.user:  # Adjust based on your Dealer model
                return Response(
                    {"error": "You do not have permission to delete this ticket."},
                    status=status.HTTP_403_FORBIDDEN,
                )
            ticket.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        except DealerSupportTicket.DoesNotExist:
            return Response(
                {"error": "Ticket not found."}, status=status.HTTP_404_NOT_FOUND
            )


class DealerProfileView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        tags=["Dealer Dashboard Support"],
        operation_summary="Get dealer profile",
        operation_description="Retrieves the authenticated dealer's profile.",
        responses={
            200: UserProfileSerializer,
            403: openapi.Response(
                "Forbidden",
                examples={
                    "application/json": {
                        "error": "Authenticated user is not an active dealer."
                    }
                },
            ),
            401: openapi.Response(
                "Unauthorized",
                examples={
                    "application/json": {
                        "detail": "Authentication credentials were not provided."
                    }
                },
            ),
        },
        security=[{"Bearer": []}],
    )
    def get(self, request):
        try:
            # Fetch the authenticated user's profile, ensuring they are an active dealer
            user = (
                User.objects.filter(
                    id=request.user.id, user_type="dealer", is_active=True
                )
                .select_related("dealer_details")
                .first()
            )

            if not user:
                return Response(
                    {
                        "status": "error",
                        "message": "Authenticated user is not an active dealer",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            serializer = UserProfileSerializer(user, context={"request": request})
            return Response(
                {"status": "success", "data": serializer.data},
                status=status.HTTP_200_OK,
            )

        except Exception as e:
            return Response(
                {"status": "error", "message": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class VehicleDetailsByVINView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        tags=["Dealer Dashboard Support"],
        operation_summary="Get vehicle details by VIN",
        operation_description="Retrieves detailed information for a vehicle by its VIN, accessible only to the dealer who owns the vehicle.",
        manual_parameters=[
            openapi.Parameter(
                "vin",
                openapi.IN_PATH,
                description="Vehicle Identification Number (VIN)",
                type=openapi.TYPE_STRING,
                required=True,
            ),
        ],
        responses={
            200: VehicleDetailsSerializer,
            403: openapi.Response(
                description="Forbidden",
                examples={
                    "application/json": {
                        "status": "error",
                        "message": "Authenticated user is not an active dealer or does not own this vehicle",
                    }
                },
            ),
            404: openapi.Response(
                description="Not Found",
                examples={
                    "application/json": {
                        "status": "error",
                        "message": "Vehicle not found",
                    }
                },
            ),
            401: openapi.Response(
                description="Unauthorized",
                examples={
                    "application/json": {
                        "detail": "Authentication credentials were not provided"
                    }
                },
            ),
        },
        security=[{"Bearer": []}],
    )
    def get(self, request, vin):
        try:
            # Ensure the user is an active dealer
            if not (
                request.user.is_authenticated
                and request.user.user_type == "dealer"
                and request.user.is_active
            ):
                return Response(
                    {
                        "status": "error",
                        "message": "Authenticated user is not an active dealer",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            # Fetch the vehicle by VIN, ensuring it belongs to the authenticated dealer's dealership
            vehicle = (
                VehicleDetails.objects.filter(vin=vin, dealer__user=request.user)
                .select_related("dealer", "dealer__user")
                .first()
            )

            if not vehicle:
                return Response(
                    {"status": "error", "message": "Vehicle not found"},
                    status=status.HTTP_404_NOT_FOUND,
                )

            serializer = VehicleDetailsSerializer(vehicle)
            return Response(
                {"status": "success", "data": serializer.data},
                status=status.HTTP_200_OK,
            )

        except Exception as e:
            return Response(
                {"status": "error", "message": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class InvoiceListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        tags=["Dealer Dashboard Support"],
        operation_summary="Get invoice list",
        operation_description="Retrieves a list of invoices for the authenticated dealer's dealership.",
        manual_parameters=[
            openapi.Parameter(
                "limit",
                openapi.IN_QUERY,
                description="Maximum number of invoices to retrieve per page",
                type=openapi.TYPE_INTEGER,
                required=False,
            ),
            openapi.Parameter(
                "offset",
                openapi.IN_QUERY,
                description="Number of invoices to skip before starting the page",
                type=openapi.TYPE_INTEGER,
                required=False,
            ),
        ],
        responses={
            200: InvoiceSerializer(many=True),
            401: openapi.Response(
                "Unauthorized",
                examples={
                    "application/json": {
                        "detail": "Authentication credentials were not provided."
                    }
                },
            ),
        },
        security=[{"Bearer": []}],
    )
    def get(self, request):
        dealer = getattr(request.user, "dealer_details", None)
        if not dealer:
            return Response(
                {"error": "Dealer not found"}, status=status.HTTP_404_NOT_FOUND
            )
        invoices = Invoice.objects.filter(
            customer=request.user.dealer_details.stripe_customer
        )
        paginator = LimitOffsetPagination()
        invoices = paginator.paginate_queryset(invoices, request)
        serializer = InvoiceSerializer(invoices, many=True)
        return paginator.get_paginated_response(serializer.data)


class DealerPublicProfileView(APIView):
    permission_classes = [permissions.AllowAny]
    
    @swagger_auto_schema(
        tags=["Dealer Dashboard Support"],
        manual_parameters=[
            openapi.Parameter(
                "dealer_id",
                openapi.IN_PATH,
                description="Unique dealer ID",
                type=openapi.TYPE_STRING,
                required=True,
            )
        ]
    )
    def get(self, request, dealer_id):
        try:
            dealer = Dealer.objects.get(id=dealer_id)
            serializer = DealerPublicProfileSerializer(dealer.user, context={"request": request})
            return Response(serializer.data)
        except Dealer.DoesNotExist:
            return Response({"error": "Dealer not found"}, status=status.HTTP_404_NOT_FOUND)