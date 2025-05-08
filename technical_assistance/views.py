# technical_assistance/views.py
from drf_yasg import openapi
from rest_framework.views import APIView
from rest_framework import generics, status, permissions
from rest_framework.response import Response

from authentication.permissions import IsDealer
from talk_to_human.serializers import ChatRequestSerializer, ChatResponseSerializer
from rest_framework.permissions import AllowAny
from drf_yasg.utils import swagger_auto_schema
from authentication.models import Dealer, Customer
from django.core.exceptions import ObjectDoesNotExist
from .models import TechnicalVisitBooking
from django.shortcuts import get_object_or_404
from rest_framework import status
from utils.technical_assistance.agents.appointment_chat_agent import (
    run_appointment_chat_agent,
)
from .serializers import TechnicalVisitBookingSerializer, TechnicalVisitStatusUpdateSerializer


class VisitBookingAPIView(APIView):
    permission_classes = [AllowAny]
    serializer_class = ChatRequestSerializer

    @swagger_auto_schema(
        tags=["Technical Assistance"],
        request_body=ChatRequestSerializer,
        responses={
            200: "Success",
            400: "Bad Request",
        },
    )
    def post(self, request, *args, **kwargs):
        serializer = ChatRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        user_input = serializer.validated_data["message"]
        customer_email = serializer.validated_data.get("customer_email")
        dealer_id = serializer.validated_data.get("dealer_id")

        # Handle blank or missing email
        if not customer_email or customer_email.strip() == "":
            customer_email = None

        # Validate dealer_id
        try:
            Dealer.objects.get(id=dealer_id)
        except ObjectDoesNotExist:
            return Response(
                {"error": f"Dealer with ID {dealer_id} not found."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        print(
            f"VisitBookingAPIView: user_input={user_input}, email={customer_email}, dealer_id={dealer_id}"
        )

        # Call the appointment chat agent
        try:
            response = run_appointment_chat_agent(
                user_input=user_input,
                email=customer_email,
                dealer_id=dealer_id,
                # calendar_id="primary",
            )
            return Response({"response": response}, status=status.HTTP_200_OK)
        except Exception as e:
            print(f"Error in run_appointment_chat_agent: {str(e)}")
            return Response(
                {"error": "An unexpected error occurred."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    # def post(self, request, *args, **kwargs):
    #     # Instantiate and validate serializer
    #     serializer = self.serializer_class(data=request.data)
    #     if not serializer.is_valid():
    #         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    #     user_input = serializer.validated_data
    #     print(user_input)
    #     # customer = get_object_or_404(Customer, email=user_input.get("customer_email"))
    #     # dealer = get_object_or_404(Dealer, id=user_input.get("dealer_id"))

    #     # TechnicalVisitBooking.objects.create(
    #     #     visit_reason=validated_data["message"],
    #     #     customer=customer,
    #     #     dealer=dealer
    #     # )

    #     # Call human agent function with error handling
    #     # try:
    #     #     response = run_talk_to_human_agent(
    #     #         message, email=customer_email, dealer_id=dealer_id
    #     #     )
    #     #     return Response({"response": response}, status=status.HTTP_200_OK)
    #     # except Exception as e:
    #     #     print(f"Error in run_talk_to_human_agent: {str(e)}")
    #     #     return Response(
    #     #         {"error": "An unexpected error occurred."},
    #     #         status=status.HTTP_500_INTERNAL_SERVER_ERROR
    #     #     )

    #     return Response({"message": "Visit booking created successfully"}, status=status.HTTP_201_CREATED)


class DealerTechnicalVisitsView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsDealer]

    @swagger_auto_schema(
        tags=["Dealer Dashboard Support"],
        operation_summary="Get all technical visit bookings for dealer",
        operation_description="Retrieves all technical visit bookings associated with the authenticated dealer's dealership.",
        responses={
            200: TechnicalVisitBookingSerializer(many=True),
            403: openapi.Response(
                description="Forbidden",
                examples={
                    "application/json": {
                        "status": "error",
                        "message": "Authenticated user is not an active dealer"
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
    def get(self, request):
        try:
            # Ensure the user is an active dealer
            if not (request.user.is_authenticated and request.user.user_type == 'dealer' and request.user.is_active):
                return Response({
                    'status': 'error',
                    'message': 'Authenticated user is not an active dealer'
                }, status=status.HTTP_403_FORBIDDEN)

            # Fetch all technical visit bookings for the dealer's dealership
            bookings = TechnicalVisitBooking.objects.filter(
                dealer__user=request.user
            ).select_related('dealer', 'dealer__user', 'customer')

            serializer = TechnicalVisitBookingSerializer(bookings, many=True)
            return Response({
                'status': 'success',
                'data': serializer.data,
                'count': len(serializer.data)
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                'status': 'error',
                'message': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)



class TechnicalVisitStatusUpdateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        tags=["Dealer Dashboard Support"],
        operation_summary="Update technical visit booking status",
        operation_description="Updates the 'is_visited' status of a technical visit booking by its ID, accessible only to the dealer who owns the booking.",
        manual_parameters=[
            openapi.Parameter(
                'id',
                openapi.IN_PATH,
                description="ID of the technical visit booking",
                type=openapi.TYPE_INTEGER,
                required=True,
            ),
        ],
        request_body=TechnicalVisitStatusUpdateSerializer,
        responses={
            200: openapi.Response(
                description="Status updated successfully",
                examples={
                    "application/json": {
                        "status": "success",
                        "message": "Technical visit status updated successfully"
                    }
                }
            ),
            400: openapi.Response(
                description="Invalid input",
                examples={
                    "application/json": {
                        "status": "error",
                        "message": {"is_visited": ["A valid boolean is required."]}
                    }
                }
            ),
            403: openapi.Response(
                description="Forbidden",
                examples={
                    "application/json": {
                        "status": "error",
                        "message": "Authenticated user is not an active dealer or does not own this booking"
                    }
                }
            ),
            404: openapi.Response(
                description="Not Found",
                examples={
                    "application/json": {
                        "status": "error",
                        "message": "Technical visit booking not found"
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
    def patch(self, request, id):
        try:
            # Ensure the user is an active dealer
            if not (request.user.is_authenticated and request.user.user_type == 'dealer' and request.user.is_active):
                return Response({
                    'status': 'error',
                    'message': 'Authenticated user is not an active dealer'
                }, status=status.HTTP_403_FORBIDDEN)

            # Fetch the booking by ID, ensuring it belongs to the dealer's dealership
            booking = TechnicalVisitBooking.objects.filter(
                id=id,
                dealer__user=request.user
            ).first()

            if not booking:
                return Response({
                    'status': 'error',
                    'message': 'Technical visit booking not found'
                }, status=status.HTTP_404_NOT_FOUND)

            # Validate and update the is_visited status
            serializer = TechnicalVisitStatusUpdateSerializer(booking, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response({
                    'status': 'success',
                    'message': 'Technical visit status updated successfully'
                }, status=status.HTTP_200_OK)
            
            return Response({
                'status': 'error',
                'message': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            return Response({
                'status': 'error',
                'message': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)