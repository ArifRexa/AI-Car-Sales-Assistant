from http.client import responses
from django.shortcuts import get_list_or_404
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from authentication.models import Customer, Dealer
from utils.vehicle_trade_in.agents.trade_in_agent import run_trade_in_agent

from vehicle_trade_in.serializers import (
    TradeInChatRequestSerializer,
    TradeInChatResponseSerializer,
    TradeInRequestSerializer,
    TradeInRequest,
)


from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from rest_framework.permissions import IsAuthenticated

from utils.vehicle_trade_in.agents.trade_in_agent import run_trade_in_agent
from vehicle_trade_in.models import TradeInRequest
from vehicle_trade_in.serializers import (
    TradeInChatRequestSerializer,
    TradeInChatResponseSerializer,
    TradeInRequestSerializer,
)


# class ChatAPIView(APIView):
#     permission_classes = [IsAuthenticated]

#     @swagger_auto_schema(
#         tags=["Vehicle Trade-in"],
#         request_body=TradeInChatRequestSerializer,
#         responses={
#             200: TradeInChatResponseSerializer,
#             400: openapi.Response("Invalid input",
#                                   examples={"application/json": {"message": ["This field is required."]}}),
#             401: openapi.Response("Authentication required", examples={
#                 "application/json": {"response": "Please sign in to start the trade-in process."}}),
#         },
#         operation_description="Handles user chat requests for vehicle trade-ins. Requires authentication to proceed."
#     )
#     def post(self, request):
#         print(f"*" * 100)
#         print(f"Authenticated user: {request.user}, Is authenticated: {request.user.is_authenticated}")
#         serializer = TradeInChatRequestSerializer(data=request.data)
#         user = request.user

#         if not user.is_authenticated:
#             return Response(
#                 {"response": "Please sign in to start the trade-in process."},
#                 status=status.HTTP_401_UNAUTHORIZED
#             )

#         if serializer.is_valid():
#             message = serializer.validated_data["message"]
#             response = run_trade_in_agent(message, user.id)  # Pass user.id for authenticated users
#             return Response({"response": response}, status=status.HTTP_200_OK)
#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ChatAPIView(APIView):
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        tags=["Vehicle Trade-in"],
        request_body=TradeInChatRequestSerializer,
        responses={
            200: TradeInChatResponseSerializer,
            400: openapi.Response(
                "Invalid input",
                examples={"application/json": {"message": ["This field is required."]}},
            ),
            401: openapi.Response(
                "Authentication required",
                examples={
                    "application/json": {
                        "response": "Please sign in to start the trade-in process."
                    }
                },
            ),
        },
        operation_description="Handles user chat requests for vehicle trade-ins. Requires authentication to proceed.",
    )
    def post(self, request):
        print(
            f"Authenticated user: {request.user}, Is authenticated: {request.user.is_authenticated}"
        )
        serializer = TradeInChatRequestSerializer(data=request.data)
        # user = request.user

        # if not user.is_authenticated:
        #     return Response(
        #         {"response": "Please sign in to start the trade-in process."},
        #         status=status.HTTP_401_UNAUTHORIZED
        #     )
        serializer.is_valid(raise_exception=True)
        chat_data = serializer.validated_data
        try:
            dealer = Dealer.objects.get(id=chat_data.get("dealer_id"))
        except Dealer.DoesNotExist:
            return Response({"error": "No dealer found with this id"})
        customer, _ = Customer.objects.get_or_create(email=chat_data.get("email"))

        response = run_trade_in_agent(chat_data.get("message"), customer.email, dealer_id=dealer.id)
        return Response({"response": response}, status=status.HTTP_200_OK)


class TradeInRequestListAPIView(APIView):
    @swagger_auto_schema(
        tags=["Vehicle Trade-in"],
        responses={200: TradeInRequestSerializer(many=True)},
        operation_description="Retrieve all trade-in requests with user and vehicle details.",
    )
    def get(self, request):
        details = TradeInRequest.objects.all()
        serializer = TradeInRequestSerializer(details, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
