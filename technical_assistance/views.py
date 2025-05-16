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
from rest_framework.pagination import LimitOffsetPagination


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


# class DealerTechnicalVisitsView(APIView):
#     permission_classes = [permissions.IsAuthenticated, IsDealer]

#     @swagger_auto_schema(
#         tags=["Dealer Dashboard Support"],
#         operation_summary="Get all technical visit bookings for dealer",
#         operation_description="Retrieves all technical visit bookings associated with the authenticated dealer's dealership.",
#         responses={
#             200: TechnicalVisitBookingSerializer(many=True),
#             403: openapi.Response(
#                 description="Forbidden",
#                 examples={
#                     "application/json": {
#                         "status": "error",
#                         "message": "Authenticated user is not an active dealer"
#                     }
#                 }
#             ),
#             401: openapi.Response(
#                 description="Unauthorized",
#                 examples={
#                     "application/json": {"detail": "Authentication credentials were not provided"}
#                 }
#             )
#         },
#         security=[{"Bearer": []}]
#     )
#     def get(self, request):
#         try:
#             # Ensure the user is an active dealer
#             if not (request.user.is_authenticated and request.user.user_type == 'dealer' and request.user.is_active):
#                 return Response({
#                     'status': 'error',
#                     'message': 'Authenticated user is not an active dealer'
#                 }, status=status.HTTP_403_FORBIDDEN)

#             # Fetch all technical visit bookings for the dealer's dealership
#             bookings = TechnicalVisitBooking.objects.filter(
#                 dealer__user=request.user
#             ).select_related('dealer', 'dealer__user', 'customer')

#             serializer = TechnicalVisitBookingSerializer(bookings, many=True)
#             return Response({
#                 'status': 'success',
#                 'data': serializer.data,
#                 'count': len(serializer.data)
#             }, status=status.HTTP_200_OK)

#         except Exception as e:
#             return Response({
#                 'status': 'error',
#                 'message': str(e)
#             }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)




class DealerTechnicalVisitsView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsDealer]

    @swagger_auto_schema(
        tags=["Dealer Dashboard Support"],
        operation_summary="Get all technical visit bookings for dealer",
        operation_description="Retrieves all technical visit bookings associated with the authenticated dealer's dealership, with optional sorting by preferred_date_time or created_at.",
        manual_parameters=[
            openapi.Parameter(
                'sort_by',
                openapi.IN_QUERY,
                description="Sort by field (prefered_time or created_at)",
                type=openapi.TYPE_STRING,
                enum=['prefered_time', 'created_at']
            ),
            openapi.Parameter(
                'order',
                openapi.IN_QUERY,
                description="Sort order (asc or desc)",
                type=openapi.TYPE_STRING,
                enum=['asc', 'desc']
            ),
            openapi.Parameter(
                'preferred_date_time',
                openapi.IN_QUERY,
                description="Filter by preferred_date_time datetime format should be iso (YYYY-MM-DDTHH:MM:SS)",
                type=openapi.FORMAT_DATETIME
            ),
            openapi.Parameter(
                "limit",
                openapi.IN_QUERY,
                description="Maximum number of technical visit bookings to retrieve per page",
                type=openapi.TYPE_INTEGER,
                required=False,
            ),
            openapi.Parameter(
                "offset",
                openapi.IN_QUERY,
                description="Number of technical visit bookings to skip before starting the page",
                type=openapi.TYPE_INTEGER,
                required=False,
            ),
        ],
        responses={
            200: openapi.Response(
                description="Successful response",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'status': openapi.Schema(type=openapi.TYPE_STRING, example='success'),
                        'data': openapi.Schema(
                            type=openapi.TYPE_ARRAY,
                            items=openapi.Schema(
                                type=openapi.TYPE_OBJECT,
                                ref='#/components/schemas/TechnicalVisitBookingSerializer'
                            )
                        ),
                        'count': openapi.Schema(type=openapi.TYPE_INTEGER, example=10)
                    }
                )
            ),
            400: openapi.Response(
                description="Bad Request",
                examples={
                    "application/json": {
                        "status": "error",
                        "message": "Invalid sort_by field. Must be one of ['preferred_date_time', 'created_at']."
                    }
                }
            ),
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
            ),
            404: openapi.Response(
                description="Not Found",
                examples={
                    "application/json": {
                        "status": "error",
                        "message": "No technical visit bookings found for this dealer"
                    }
                }
            ),
            500: openapi.Response(
                description="Internal Server Error",
                examples={
                    "application/json": {
                        "status": "error",
                        "message": "An unexpected error occurred"
                    }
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

            # Get sorting parameters
            sort_by = request.query_params.get('sort_by', 'created_at')  # Default to created_at
            order = request.query_params.get('order', 'desc')  # Default to descending
            preferred_date_time = request.query_params.get('preferred_date_time')

            # Validate sort_by parameter
            valid_sort_fields = ['prefered_time', 'created_at']
            if sort_by not in valid_sort_fields:
                return Response({
                    'status': 'error',
                    'message': f"Invalid sort_by field. Must be one of {valid_sort_fields}."
                }, status=status.HTTP_400_BAD_REQUEST)

            # Validate order parameter
            if order not in ['asc', 'desc']:
                return Response({
                    'status': 'error',
                    'message': "Invalid order. Must be 'asc' or 'desc'."
                }, status=status.HTTP_400_BAD_REQUEST)

            # Fetch all technical visit bookings for the dealer's dealership
            bookings = TechnicalVisitBooking.objects.filter(
                dealer__user=request.user
            ).select_related('dealer', 'dealer__user', 'customer')
            if preferred_date_time:
                bookings = bookings.filter(prefered_time__gte=preferred_date_time)
            # Apply sorting
            sort_field = sort_by
            if order == 'desc':
                sort_field = f'-{sort_by}'  # Add minus sign for descending order
            bookings = bookings.order_by(sort_field)
            paginator = LimitOffsetPagination()
            pagination_data = paginator.paginate_queryset(bookings, request)
            serializer = TechnicalVisitBookingSerializer(pagination_data, many=True)
            return paginator.get_paginated_response(serializer.data)
        except TechnicalVisitBooking.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'No technical visit bookings found for this dealer'
            }, status=status.HTTP_404_NOT_FOUND)
        except ValueError as ve:
            return Response({
                'status': 'error',
                'message': f"Invalid data: {str(ve)}"
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': f"An unexpected error occurred: {str(e)}"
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