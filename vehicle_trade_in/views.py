from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from utils.vehicle_trade_in.agents.trade_in_agent import run_trade_in_agent
from vehicle_trade_in.models import ContactDetails
from vehicle_trade_in.serializers import TradeInChatRequestSerializer, TradeInChatResponseSerializer, TradeInRequestSerializer, TradeInRequest

# class ChatAPIView(APIView):
#     @swagger_auto_schema(
#         tags=["Vehicle Trade-in"],
#         request_body=TradeInChatRequestSerializer,
#         responses={
#             200: TradeInChatResponseSerializer,
#             400: openapi.Response("Invalid input", examples={"application/json": {"message": ["This field is required."]}}),
#         },
#         operation_description="Handles user chat requests for vehicle trade-ins. Users only need to provide a 'message'. Session ID is managed internally and not returned."
#     )
#     def post(self, request):
#         serializer = TradeInChatRequestSerializer(data=request.data)
#         if serializer.is_valid():
#             if not request.session.session_key:
#                 request.session.create()
#             session_id = request.session.session_key

#             message = serializer.validated_data["message"]
#             response = run_trade_in_agent(message, session_id)
#             return Response(
#                 {"response": response},  # Only return response, no session_id
#                 status=status.HTTP_200_OK
#             )
#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# class ContactDetailsListAPIView(APIView):
#     @swagger_auto_schema(
#         tags=["Vehicle Trade-in"],
#         responses={200: ContactDetailsSerializer(many=True)},
#         operation_description="Retrieve all contact details."
#     )
#     def get(self, request):
#         details = ContactDetails.objects.all()
#         serializer = ContactDetailsSerializer(details, many=True)
#         return Response(serializer.data, status=status.HTTP_200_OK)


class ChatAPIView(APIView):
    @swagger_auto_schema(
        tags=["Vehicle Trade-in"],
        request_body=TradeInChatRequestSerializer,
        responses={
            200: TradeInChatResponseSerializer,
            400: openapi.Response("Invalid input", examples={"application/json": {"message": ["This field is required."]}}),
        },
        operation_description="Handles user chat requests for vehicle trade-ins. Users only need to provide a 'message'. Session ID is managed internally and not returned."
    )
    def post(self, request):
        serializer = TradeInChatRequestSerializer(data=request.data)
        if serializer.is_valid():
            if not request.session.session_key:
                request.session.create()
            session_id = request.session.session_key
            message = serializer.validated_data["message"]
            response = run_trade_in_agent(message, session_id)
            return Response({"response": response}, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class ContactDetailsListAPIView(APIView):
    @swagger_auto_schema(
        tags=["Vehicle Trade-in"],
        responses={200: TradeInRequestSerializer(many=True)},
        operation_description="Retrieve all trade-in requests with contact, dealership, and vehicle details."
    )
    def get(self, request):
        details = TradeInRequest.objects.all()
        serializer = TradeInRequestSerializer(details, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)