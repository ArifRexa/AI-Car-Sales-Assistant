from datetime import datetime, time

from django.db.models import Count, F
from django.utils import timezone
from djstripe.models import Invoice, PaymentMethod
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import permissions, status
from rest_framework.pagination import LimitOffsetPagination
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db.models import Q

from admin_dashboard.utils.pagination import SupportTicketPagination
from authentication.models import Dealer, User
from authentication.permissions import IsDealer
from bookings.models import TestDrive
from bookings.serializer import TestDriveSerializer
from dealer_dashboard.constant import MediumChoices
from inventory.models import VehicleDetails
from inventory.serializers import VehicleDetailsSerializer
from talk_to_human.models import TalkToHumanBookings
from talk_to_human.serializers import TalkToHumanBookingsSerializer
from technical_assistance.models import TechnicalVisitBooking
from technical_assistance.serializers import TechnicalVisitBookingSerializer

from .models import DealerSupportTicket
from .serializers import (
    DealerPublicProfileListSerializer,
    DealerPublicProfileSerializer,
    DealerSupportTicketSerializer,
    DealerVoiceUpdateSerializer,
    InvoiceSerializer,
    TestDriveStatusUpdateSerializer,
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
    pagination_class = SupportTicketPagination

    @swagger_auto_schema(
        tags=["Dealer Dashboard Support"],
        operation_summary="List all support tickets",
        operation_description="Lists all support tickets for the authenticated dealer's user, with optional sorting by subject and/or created_at, filtering by status, and pagination. Sorting by subject and created_at can be applied independently using subject_sort and created_at_sort. Pagination is controlled by page and page_size parameters. If no parameters are provided, returns all tickets sorted by created_at descending, paginated with 10 items per page. The status_counter is always included, showing the count of tickets by status.",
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
                "search",
                openapi.IN_QUERY,
                description="Search term to filter tickets by subject or description (case-insensitive)",
                type=openapi.TYPE_STRING,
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
                        "results": openapi.Schema(
                            type=openapi.TYPE_ARRAY,
                            items=openapi.Schema(
                                type=openapi.TYPE_OBJECT,
                                description="List of support tickets",
                            ),
                        ),
                        "status_counter": openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            description="Count of tickets by status",
                            additional_properties=openapi.Schema(
                                type=openapi.TYPE_INTEGER
                            ),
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
            search_query = request.query_params.get("search")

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

            # Apply search filter if provided
            if search_query:
                tickets = tickets.filter(
                    Q(subject__icontains=search_query) |
                    Q(description__icontains=search_query)
                )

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

            # Calculate status counter (always included)
            status_counter = {
                status: DealerSupportTicket.objects.filter(
                    dealer=dealer, status=status
                ).count()
                for status, _ in DealerSupportTicket.PROBLEM_STATUS
            }

            # Apply pagination
            paginator = self.pagination_class()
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
            if ticket.status == "closed":
                return Response(
                    {"error": "Cannot update a closed ticket."},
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


class CardListView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsDealer]

    @swagger_auto_schema(
        tags=["Dealer Dashboard Support"],
        operation_summary="Get invoice list",
        operation_description="Retrieves a list of invoices for the authenticated dealer's dealership.",
        security=[{"Bearer": []}],
    )
    def get(self, request):
        dealer = getattr(request.user, "dealer_details", None)
        if not dealer:
            return Response(
                {"error": "Dealer not found"}, status=status.HTTP_404_NOT_FOUND
            )

        unique_cards = (
            PaymentMethod.objects.filter(customer=dealer.stripe_customer, type="card")
            .values("card__fingerprint")
            .annotate(
                count=Count("id"),
                brand=F("card__brand"),
                last4=F("card__last4"),
                exp_month=F("card__exp_month"),
                exp_year=F("card__exp_year"),
                display_brand=F("card__display_brand"),
            )
            .values("brand", "last4", "exp_month", "exp_year", "display_brand")
        )

        return Response(unique_cards, status=status.HTTP_200_OK)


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
        ],
    )
    def get(self, request, dealer_id=None):
        if dealer_id:
            try:
                dealer = Dealer.objects.get(id=dealer_id)
                serializer = DealerPublicProfileSerializer(
                    dealer.user, context={"request": request}
                )
                return Response(serializer.data)
            except Dealer.DoesNotExist:
                return Response(
                    {"error": "Dealer not found"}, status=status.HTTP_404_NOT_FOUND
                )
        else:
            dealer = Dealer.objects.all()
            serializer = DealerPublicProfileSerializer(
                dealer, many=True, context={"request": request}
            )
            return Response(serializer.data)


class DealerPublicProfileListView(APIView):
    permission_classes = [permissions.AllowAny]

    @swagger_auto_schema(
        tags=["Dealer Dashboard Support"],
    )
    def get(self, request):
        dealer = Dealer.objects.all()
        serializer = DealerPublicProfileListSerializer(
            dealer, many=True, context={"request": request}
        )
        return Response(serializer.data)


# class CombinedBookingsView(APIView):
#     permission_classes = [IsDealer]

#     @swagger_auto_schema(
#         tags=["Combined Bookings"],
#         operation_summary="List Bookings by Date",
#         operation_description="Retrieve all TalkToHumanBookings, TechnicalVisitBooking, and TestDrive records for a given date, filtered by the authenticated dealer. The date is provided in YYYY-MM-DD format.",
#         manual_parameters=[
#             openapi.Parameter(
#                 name='date',
#                 in_=openapi.IN_QUERY,
#                 description="Date to filter bookings (YYYY-MM-DD)",
#                 type=openapi.TYPE_STRING,
#                 required=True,
#             ),
#         ],
#         responses={
#             200: openapi.Response(
#                 description="List of bookings",
#                 schema=openapi.Schema(
#                     type=openapi.TYPE_OBJECT,
#                     properties={
#                         'talk_to_human': openapi.Schema(
#                             type=openapi.TYPE_ARRAY,
#                             items=openapi.Schema(
#                                 type=openapi.TYPE_OBJECT,
#                                 ref="#/components/schemas/TalkToHumanBooking",
#                                 description="A single Talk to Human booking"
#                             ),
#                             description="Talk to Human bookings"
#                         ),
#                         'technical_visits': openapi.Schema(
#                             type=openapi.TYPE_ARRAY,
#                             items=openapi.Schema(
#                                 type=openapi.TYPE_OBJECT,
#                                 ref="#/components/schemas/TechnicalVisitBooking",
#                                 description="A single Technical Visit booking"
#                             ),
#                             description="Technical Visit bookings"
#                         ),
#                         'test_drives': openapi.Schema(
#                             type=openapi.TYPE_ARRAY,
#                             items=openapi.Schema(
#                                 type=openapi.TYPE_OBJECT,
#                                 ref="#/components/schemas/TestDrive",
#                                 description="A single Test Drive booking"
#                             ),
#                             description="Test Drive bookings"
#                         ),
#                     }
#                 )
#             ),
#             400: openapi.Response(
#                 description="Bad Request",
#                 examples={"application/json": {"status": "error", "message": "Invalid date format. Use YYYY-MM-DD."}}
#             ),
#             403: openapi.Response(
#                 description="Forbidden",
#                 examples={"application/json": {"status": "error", "message": "Not a dealer"}}
#             ),
#             404: openapi.Response(
#                 description="Not Found",
#                 examples={"application/json": {"status": "error", "message": "No dealer associated with this user."}}
#             ),
#             401: openapi.Response(
#                 description="Unauthorized",
#                 examples={"application/json": {"detail": "Authentication required"}}
#             ),
#         },
#         security=[{"Bearer": []}]
#     )
#     def get(self, request):
#         try:
#             # Ensure the user is associated with a dealer
#             dealer = Dealer.objects.filter(user=request.user).first()
#             if not dealer:
#                 return Response({
#                     'status': 'error',
#                     'message': 'No dealer associated with this user.'
#                 }, status=status.HTTP_404_NOT_FOUND)

#             # Get and validate date parameter
#             date_str = request.query_params.get('date')
#             if not date_str:
#                 return Response({
#                     'status': 'error',
#                     'message': 'Date parameter is required.'
#                 }, status=status.HTTP_400_BAD_REQUEST)

#             try:
#                 target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
#             except ValueError:
#                 return Response({
#                     'status': 'error',
#                     'message': 'Invalid date format. Use YYYY-MM-DD.'
#                 }, status=status.HTTP_400_BAD_REQUEST)

#             # Define start and end of the day
#             start_datetime = timezone.make_aware(datetime.combine(target_date, time.min))
#             end_datetime = timezone.make_aware(datetime.combine(target_date, time.max))

#             # Query TalkToHumanBookings
#             talk_to_human = TalkToHumanBookings.objects.filter(
#                 dealer=dealer,
#                 preferred_date_time__range=[start_datetime, end_datetime]
#             ).select_related('customer', 'department')

#             # Query TechnicalVisitBooking
#             technical_visits = TechnicalVisitBooking.objects.filter(
#                 dealer=dealer,
#                 prefered_time__range=[start_datetime, end_datetime]
#             ).select_related('customer')

#             # Query TestDrive
#             test_drives = TestDrive.objects.filter(
#                 dealer=dealer,
#                 start_at__range=[start_datetime, end_datetime]
#             ).select_related('customer', 'vehicle')

#             # Serialize data
#             talk_to_human_serializer = TalkToHumanBookingsSerializer(talk_to_human, many=True)
#             technical_visits_serializer = TechnicalVisitBookingSerializer(technical_visits, many=True)
#             test_drives_serializer = TestDriveSerializer(test_drives, many=True)

#             # Combine results
#             response_data = {
#                 'talk_to_human': talk_to_human_serializer.data,
#                 'technical_visits': technical_visits_serializer.data,
#                 'test_drives': test_drives_serializer.data
#             }

#             return Response({
#                 'status': 'success',
#                 'data': response_data
#             }, status=status.HTTP_200_OK)


#         except Exception as e:
#             return Response({
#                 'status': 'error',
#                 'message': str(e)
#             }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
class CombinedBookingsView(APIView):
    permission_classes = [IsDealer]

    @swagger_auto_schema(
        tags=["Dealer Dashboard Support"],
        operation_summary="List Bookings by Date",
        operation_description="Retrieve all TalkToHumanBookings, TechnicalVisitBooking, and TestDrive records for a given date, filtered by the authenticated dealer. The date is provided in YYYY-MM-DD format. Results are sorted by their respective date-time fields (preferred_date_time, prefered_time, start_at). Sort order defaults to ascending ('asc') and can be set to descending ('desc') via the sort_order parameter.",
        manual_parameters=[
            openapi.Parameter(
                name="date",
                in_=openapi.IN_QUERY,
                description="Date to filter bookings (YYYY-MM-DD)",
                type=openapi.TYPE_STRING,
                required=True,
            ),
            openapi.Parameter(
                name="medium",
                in_=openapi.IN_QUERY,
                description="appointment medium",
                type=openapi.TYPE_STRING,
                required=True,
                enum=MediumChoices.values,
            ),
            openapi.Parameter(
                name="sort_order",
                in_=openapi.IN_QUERY,
                description="Sort order for date-time fields (asc or desc)",
                type=openapi.TYPE_STRING,
                enum=["asc", "desc"],
                required=False,
                default="asc",
            ),
        ],
        responses={
            200: openapi.Response(
                description="List of bookings",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "talk_to_human": openapi.Schema(
                            type=openapi.TYPE_ARRAY,
                            items=openapi.Schema(
                                type=openapi.TYPE_OBJECT,
                                ref="#/components/schemas/TalkToHumanBooking",
                                description="A single Talk to Human booking",
                            ),
                            description="Talk to Human bookings, sorted by preferred_date_time",
                        ),
                        "technical_visits": openapi.Schema(
                            type=openapi.TYPE_ARRAY,
                            items=openapi.Schema(
                                type=openapi.TYPE_OBJECT,
                                ref="#/components/schemas/TechnicalVisitBooking",
                                description="A single Technical Visit booking",
                            ),
                            description="Technical Visit bookings, sorted by prefered_time",
                        ),
                        "test_drives": openapi.Schema(
                            type=openapi.TYPE_ARRAY,
                            items=openapi.Schema(
                                type=openapi.TYPE_OBJECT,
                                ref="#/components/schemas/TestDrive",
                                description="A single Test Drive booking",
                            ),
                            description="Test Drive bookings, sorted by start_at",
                        ),
                    },
                ),
            ),
            400: openapi.Response(
                description="Bad Request",
                examples={
                    "application/json": {
                        "status": "error",
                        "message": "Invalid date format. Use YYYY-MM-DD.",
                    }
                },
            ),
            403: openapi.Response(
                description="Forbidden",
                examples={
                    "application/json": {"status": "error", "message": "Not a dealer"}
                },
            ),
            404: openapi.Response(
                description="Not Found",
                examples={
                    "application/json": {
                        "status": "error",
                        "message": "No dealer associated with this user.",
                    }
                },
            ),
            401: openapi.Response(
                description="Unauthorized",
                examples={"application/json": {"detail": "Authentication required"}},
            ),
        },
        security=[{"Bearer": []}],
    )
    def get(self, request):
        try:
            # Ensure the user is associated with a dealer
            dealer = Dealer.objects.filter(user=request.user).first()
            if not dealer:
                return Response(
                    {
                        "status": "error",
                        "message": "No dealer associated with this user.",
                    },
                    status=status.HTTP_404_NOT_FOUND,
                )

            # Get and validate date parameter
            date_str = request.query_params.get("date")
            if not date_str:
                return Response(
                    {"status": "error", "message": "Date parameter is required."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            try:
                target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            except ValueError:
                return Response(
                    {
                        "status": "error",
                        "message": "Invalid date format. Use YYYY-MM-DD.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Get and validate sort_order parameter
            sort_order = request.query_params.get("sort_order", "asc")
            if sort_order not in ["asc", "desc"]:
                return Response(
                    {
                        "status": "error",
                        "message": "Invalid sort_order. Must be 'asc' or 'desc'.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
            medium = request.query_params.get("medium", None)
            # Define sort direction
            sort_prefix = "" if sort_order == "asc" else "-"

            # Define start and end of the day
            start_datetime = timezone.make_aware(
                datetime.combine(target_date, time.min)
            )
            end_datetime = timezone.make_aware(datetime.combine(target_date, time.max))

            # Query TalkToHumanBookings with sorting
            talk_to_human = (
                TalkToHumanBookings.objects.filter(
                    dealer=dealer,
                    preferred_date_time__range=[start_datetime, end_datetime],
                )
                .select_related("customer", "department")
                .order_by(f"{sort_prefix}preferred_date_time")
            )

            # Query TechnicalVisitBooking with sorting
            if medium and medium == MediumChoices.CALL:
                technical_visits = (
                    TechnicalVisitBooking.objects.filter(
                        dealer=dealer,
                        prefered_time__range=[start_datetime, end_datetime],
                        medium=MediumChoices.CALL,
                    )
                    .select_related("customer")
                    .order_by(f"{sort_prefix}prefered_time")
                )
            elif not medium or medium == MediumChoices.TEXT:
                technical_visits = (
                    TechnicalVisitBooking.objects.filter(
                        dealer=dealer,
                        prefered_time__range=[start_datetime, end_datetime],
                    )
                    .select_related("customer")
                    .order_by(f"{sort_prefix}prefered_time")
                )

            # Query TestDrive with sorting
            if medium and medium == MediumChoices.CALL:
                test_drives = (
                    TestDrive.objects.filter(
                        dealer=dealer,
                        start_at__range=[start_datetime, end_datetime],
                        medium=MediumChoices.CALL,
                    )
                    .select_related("customer", "vehicle")
                    .order_by(f"{sort_prefix}start_at")
                )
            elif not medium or medium == MediumChoices.TEXT:
                test_drives = (
                    TestDrive.objects.filter(
                        dealer=dealer, start_at__range=[start_datetime, end_datetime]
                    )
                    .select_related("customer", "vehicle")
                    .order_by(f"{sort_prefix}start_at")
                )

            # Serialize data
            talk_to_human_serializer = TalkToHumanBookingsSerializer(
                talk_to_human, many=True
            )
            technical_visits_serializer = TechnicalVisitBookingSerializer(
                technical_visits, many=True
            )
            test_drives_serializer = TestDriveSerializer(test_drives, many=True)

            # Combine results
            response_data = {
                "talk_to_human": talk_to_human_serializer.data,
                "technical_visits": technical_visits_serializer.data,
                "test_drives": test_drives_serializer.data,
            }

            return Response(
                {"status": "success", "data": response_data}, status=status.HTTP_200_OK
            )

        except Exception as e:
            return Response(
                {"status": "error", "message": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class TestDriveStatusUpdateView(APIView):
    permission_classes = [IsDealer]

    def get_object(self, pk):
        try:
            return TestDrive.objects.get(pk=pk)
        except TestDrive.DoesNotExist:
            return None

    @swagger_auto_schema(
        tags=["Dealer Dashboard Support"],
        operation_summary="Update test drive booking status",
        operation_description="Updates the booking status of a test drive identified by ID. Accessible to dealers (for their own test drives) and admin users. Valid statuses are 'approved', 'failed', or 'completed'.",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                "booking_status": openapi.Schema(
                    type=openapi.TYPE_STRING,
                    description="Status of the test drive booking",
                    enum=["approved", "failed", "completed"],
                    example="completed",
                )
            },
            required=["booking_status"],
        ),
        responses={
            200: TestDriveStatusUpdateSerializer,
            400: openapi.Response(
                description="Bad Request",
                examples={"application/json": {"error": "Invalid booking status."}},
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
            404: openapi.Response(
                description="Not Found",
                examples={"application/json": {"error": "Test drive not found."}},
            ),
        },
        security=[{"Bearer": []}],
    )
    def patch(self, request, pk):
        test_drive = self.get_object(pk)
        if not test_drive:
            return Response(
                {"error": "Test drive not found."}, status=status.HTTP_404_NOT_FOUND
            )

        # Check permissions
        user = request.user
        if not user.is_staff:
            try:
                dealer = Dealer.objects.get(user=user)
                if test_drive.dealer != dealer:
                    return Response(
                        {
                            "detail": "You do not have permission to perform this action."
                        },
                        status=status.HTTP_403_FORBIDDEN,
                    )
            except Dealer.DoesNotExist:
                return Response(
                    {"detail": "You do not have permission to perform this action."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        serializer = TestDriveStatusUpdateSerializer(
            test_drive, data=request.data, partial=True
        )
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(
            {
                "error": serializer.errors.get(
                    "booking_status", "Invalid booking status."
                )
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


class DealerVoiceChangeView(APIView):
    permission_classes = [IsDealer]

    @swagger_auto_schema(
        tags=["Dealer Dashboard Support"],
        operation_summary="Change dealer voice",
        operation_description="Allows dealers to change their voice settings. Only accessible to the dealer associated with the user.",
        request_body=DealerVoiceUpdateSerializer,
        responses={
            200: DealerVoiceUpdateSerializer,
            400: openapi.Response(
                description="Bad Request",
                examples={
                    "application/json": {
                        "error": "No dealer associated with this user."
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
        },
        security=[{"Bearer": []}],
    )
    def patch(self, request, *args, **kwargs):
        """
        Update the voice field for the authenticated user's Dealer instance.
        """
        try:
            dealer = request.user.dealer_details
        except Dealer.DoesNotExist:
            return Response(
                {"error": "Dealer profile not found."}, status=status.HTTP_404_NOT_FOUND
            )

        serializer = DealerVoiceUpdateSerializer(
            dealer, data=request.data, partial=True
        )
        if serializer.is_valid():
            serializer.save()
            return Response(
                {
                    "message": "Voice updated successfully",
                    "voice": serializer.data["voice"],
                },
                status=status.HTTP_200_OK,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
