from drf_yasg import openapi
from .models import DealerSupportTicket
from rest_framework.views import APIView
from authentication.models import Dealer, User
from rest_framework.response import Response
from rest_framework import status, permissions
from drf_yasg.utils import swagger_auto_schema
from authentication.permissions import IsDealer
from .serializers import DealerSupportTicketSerializer, UserProfileSerializer
from inventory.models import VehicleDetails
from inventory.serializers import VehicleDetailsSerializer

class DealerSupportTicketCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsDealer]

    @swagger_auto_schema(
        tags=["Dealer Dashboard Support"],
        operation_summary="Create a new support ticket",
        operation_description="Creates a new support ticket for the authenticated dealer's user. The ticket_id is auto-generated, and status is set to 'open' by default.",
        request_body=DealerSupportTicketSerializer,
        responses={
            201: DealerSupportTicketSerializer,
            400: openapi.Response("Bad Request", examples={
                "application/json": {"error": "No dealer associated with this user."}
            }),
            401: openapi.Response("Unauthorized", examples={
                "application/json": {"detail": "Authentication credentials were not provided."}
            })
        },
        security=[{"Bearer": []}]
    )
    def post(self, request):
        serializer = DealerSupportTicketSerializer(data=request.data)
        if serializer.is_valid():
            try:
                # Link dealer to authenticated user
                dealer = Dealer.objects.get(user=request.user)  # Adjust based on your Dealer model
                serializer.save(dealer=dealer)  # Status defaults to "open"
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            except Dealer.DoesNotExist:
                return Response(
                    {"error": "No dealer associated with this user."},
                    status=status.HTTP_400_BAD_REQUEST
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
                'ticket_id',
                openapi.IN_PATH,
                description="Unique 6-character alphanumeric ticket ID",
                type=openapi.TYPE_STRING,
                required=True
            )
        ],
        responses={
            200: DealerSupportTicketSerializer,
            403: openapi.Response("Forbidden", examples={
                "application/json": {"error": "You do not have permission to view this ticket."}
            }),
            404: openapi.Response("Not Found", examples={
                "application/json": {"error": "Ticket not found."}
            }),
            401: openapi.Response("Unauthorized", examples={
                "application/json": {"detail": "Authentication credentials were not provided."}
            })
        },
        security=[{"Bearer": []}]
    )
    def get(self, request, ticket_id):
        try:
            ticket = DealerSupportTicket.objects.get(ticket_id=ticket_id)
            # Check if the ticket belongs to the user's dealer
            if ticket.dealer.user != request.user:  # Adjust based on your Dealer model
                return Response(
                    {"error": "You do not have permission to view this ticket."},
                    status=status.HTTP_403_FORBIDDEN
                )
            serializer = DealerSupportTicketSerializer(ticket)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except DealerSupportTicket.DoesNotExist:
            return Response(
                {"error": "Ticket not found."},
                status=status.HTTP_404_NOT_FOUND
            )

class DealerSupportTicketListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        tags=["Dealer Dashboard Support"],
        operation_summary="List all support tickets",
        operation_description="Lists all support tickets for the authenticated dealer's user.",
        responses={
            200: DealerSupportTicketSerializer(many=True),
            400: openapi.Response("Bad Request", examples={
                "application/json": {"error": "No dealer associated with this user."}
            }),
            401: openapi.Response("Unauthorized", examples={
                "application/json": {"detail": "Authentication credentials were not provided."}
            })
        },
        security=[{"Bearer": []}]
    )
    def get(self, request):
        try:
            dealer = Dealer.objects.get(user=request.user)  # Adjust based on your Dealer model
            tickets = DealerSupportTicket.objects.filter(dealer=dealer)
            serializer = DealerSupportTicketSerializer(tickets, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Dealer.DoesNotExist:
            return Response(
                {"error": "No dealer associated with this user."},
                status=status.HTTP_400_BAD_REQUEST
            )

class DealerSupportTicketUpdateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        tags=["Dealer Dashboard Support"],
        operation_summary="Update a support ticket",
        operation_description="Updates a support ticket's subject or description. Status cannot be updated by dealers. Only accessible to the dealer associated with the ticket.",
        manual_parameters=[
            openapi.Parameter(
                'ticket_id',
                openapi.IN_PATH,
                description="Unique 6-character alphanumeric ticket ID",
                type=openapi.TYPE_STRING,
                required=True
            )
        ],
        request_body=DealerSupportTicketSerializer,
        responses={
            200: DealerSupportTicketSerializer,
            400: openapi.Response("Bad Request", examples={
                "application/json": {
                    "error": "Status cannot be updated by dealers."
                }
            }),
            403: openapi.Response("Forbidden", examples={
                "application/json": {"error": "You do not have permission to update this ticket."}
            }),
            404: openapi.Response("Not Found", examples={
                "application/json": {"error": "Ticket not found."}
            }),
            401: openapi.Response("Unauthorized", examples={
                "application/json": {"detail": "Authentication credentials were not provided."}
            })
        },
        security=[{"Bearer": []}]
    )
    def put(self, request, ticket_id):
        try:
            ticket = DealerSupportTicket.objects.get(ticket_id=ticket_id)
            # Check if the ticket belongs to the user's dealer
            if ticket.dealer.user != request.user:  # Adjust based on your Dealer model
                return Response(
                    {"error": "You do not have permission to update this ticket."},
                    status=status.HTTP_403_FORBIDDEN
                )
            # Ensure status is not included in the update
            if 'status' in request.data:
                return Response(
                    {"error": "Status cannot be updated by dealers."},
                    status=status.HTTP_400_BAD_REQUEST
                )
            serializer = DealerSupportTicketSerializer(ticket, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data, status=status.HTTP_200_OK)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except DealerSupportTicket.DoesNotExist:
            return Response(
                {"error": "Ticket not found."},
                status=status.HTTP_404_NOT_FOUND
            )

class DealerSupportTicketDeleteView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        tags=["Dealer Dashboard Support"],
        operation_summary="Delete a support ticket",
        operation_description="Deletes a support ticket by its ticket_id. Only accessible to the dealer associated with the ticket.",
        manual_parameters=[
            openapi.Parameter(
                'ticket_id',
                openapi.IN_PATH,
                description="Unique 6-character alphanumeric ticket ID",
                type=openapi.TYPE_STRING,
                required=True
            )
        ],
        responses={
            204: openapi.Response("No Content"),
            403: openapi.Response("Forbidden", examples={
                "application/json": {"error": "You do not have permission to delete this ticket."}
            }),
            404: openapi.Response("Not Found", examples={
                "application/json": {"error": "Ticket not found."}
            }),
            401: openapi.Response("Unauthorized", examples={
                "application/json": {"detail": "Authentication credentials were not provided."}
            })
        },
        security=[{"Bearer": []}]
    )
    def delete(self, request, ticket_id):
        try:
            ticket = DealerSupportTicket.objects.get(ticket_id=ticket_id)
            # Check if the ticket belongs to the user's dealer
            if ticket.dealer.user != request.user:  # Adjust based on your Dealer model
                return Response(
                    {"error": "You do not have permission to delete this ticket."},
                    status=status.HTTP_403_FORBIDDEN
                )
            ticket.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        except DealerSupportTicket.DoesNotExist:
            return Response(
                {"error": "Ticket not found."},
                status=status.HTTP_404_NOT_FOUND
            )
        

class DealerProfileView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    @swagger_auto_schema(
        tags=["Dealer Dashboard Support"],
        operation_summary="Get dealer profile",
        operation_description="Retrieves the authenticated dealer's profile.",
        responses={
            200: UserProfileSerializer,
            403: openapi.Response("Forbidden", examples={
                "application/json": {"error": "Authenticated user is not an active dealer."}
            }),
            401: openapi.Response("Unauthorized", examples={
                "application/json": {"detail": "Authentication credentials were not provided."}
            })
        },
        security=[{"Bearer": []}]
    )
    
    def get(self, request):
        try:
            # Fetch the authenticated user's profile, ensuring they are an active dealer
            user = User.objects.filter(
                id=request.user.id,
                user_type='dealer',
                is_active=True
            ).select_related('dealer_details').first()
            
            if not user:
                return Response({
                    'status': 'error',
                    'message': 'Authenticated user is not an active dealer'
                }, status=status.HTTP_403_FORBIDDEN)
                
            serializer = UserProfileSerializer(user)
            return Response({
                'status': 'success',
                'data': serializer.data
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'status': 'error',
                'message': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        

class VehicleDetailsByVINView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        tags=["Dealer Dashboard Support"],
        operation_summary="Get vehicle details by VIN",
        operation_description="Retrieves detailed information for a vehicle by its VIN, accessible only to the dealer who owns the vehicle.",
        manual_parameters=[
            openapi.Parameter(
                'vin',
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
                        "message": "Authenticated user is not an active dealer or does not own this vehicle"
                    }
                }
            ),
            404: openapi.Response(
                description="Not Found",
                examples={
                    "application/json": {
                        "status": "error",
                        "message": "Vehicle not found"
                    }
                }
            ),
            401: openapi.Response(
                description="Unauthorized",
                examples={
                    "application/json": {"detail": "Authentication credentials were not provided"}
                }
            )
        },
        security=[{"Bearer": []}]
    )
    def get(self, request, vin):
        try:
            # Ensure the user is an active dealer
            if not (request.user.is_authenticated and request.user.user_type == 'dealer' and request.user.is_active):
                return Response({
                    'status': 'error',
                    'message': 'Authenticated user is not an active dealer'
                }, status=status.HTTP_403_FORBIDDEN)

            # Fetch the vehicle by VIN, ensuring it belongs to the authenticated dealer's dealership
            vehicle = VehicleDetails.objects.filter(
                vin=vin,
                dealer__user=request.user
            ).select_related('dealer', 'dealer__user').first()

            if not vehicle:
                return Response({
                    'status': 'error',
                    'message': 'Vehicle not found'
                }, status=status.HTTP_404_NOT_FOUND)

            serializer = VehicleDetailsSerializer(vehicle)
            return Response({
                'status': 'success',
                'data': serializer.data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                'status': 'error',
                'message': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)