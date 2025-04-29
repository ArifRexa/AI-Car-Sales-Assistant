# # talk_to_human/views.py
from django.core.exceptions import ObjectDoesNotExist
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from rest_framework.permissions import AllowAny
from authentication.models import Dealer
from .models import TalkToHumanBookings
from .serializers import ChatRequestSerializer, ChatResponseSerializer, TalkToHumanBookingsSerializer
from utils.talk_to_human.agents.talk_to_human_agent import run_talk_to_human_agent
from authentication.permissions import IsDealer


class ChatAPIView(APIView):
    permission_classes = [AllowAny]
    @swagger_auto_schema(
        operation_description="Initiate a chat with the talk-to-human agent.",
        request_body=ChatRequestSerializer,
        responses={
            200: openapi.Response(
                description="Successful response with the agent's output",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'response': openapi.Schema(type=openapi.TYPE_STRING, description="Agent's response message")
                    }
                )
            ),
            400: openapi.Response(
                description="Bad request due to invalid input or dealer not found",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'error': openapi.Schema(type=openapi.TYPE_STRING, description="Error message")
                    }
                )
            )
        },
        tags=["Talk to Human"]
    )
    def post(self, request):
        serializer = ChatRequestSerializer(data=request.data)
        if serializer.is_valid():
            message = serializer.validated_data["message"]
            customer_email = serializer.validated_data.get("customer_email")
            dealer_id = serializer.validated_data.get("dealer_id")

            # Handle blank or missing email
            if not customer_email or customer_email.strip() == "":
                customer_email = None

            # Validate dealer_id
            try:
                if dealer_id != 0:  # Allow dealer_id=0 to proceed and be handled by agent
                    Dealer.objects.get(id=dealer_id)
            except ObjectDoesNotExist:
                return Response(
                    {"error": f"Dealer with ID {dealer_id} not found."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            print(f"ChatAPIView: message={message}, email={customer_email}, dealer_id={dealer_id}")
            response = run_talk_to_human_agent(message, email=customer_email, dealer_id=dealer_id)
            return Response({"response": response}, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
class TalkToHumanBookingsListAPIView(APIView):
    permission_classes = [IsDealer]
    @swagger_auto_schema(
        tags=["Talk to Human"],
        responses={200: TalkToHumanBookingsSerializer(many=True)},
        operation_description="Retrieve call logs for a specific dealer by dealer_id.",
        manual_parameters=[
            openapi.Parameter(
                'dealer_id', 
                openapi.IN_QUERY, 
                description="Dealer ID", 
                type=openapi.TYPE_STRING
            )
        ]
    )
    def get(self, request):
        dealer_id = request.query_params.get('dealer_id')

        if dealer_id:
            try:
                # Filter by dealer_id (assuming dealer_id is the UUID of the User)
                call_logs = TalkToHumanBookings.objects.filter(dealer_id=dealer_id)
            except ValueError:
                return Response(
                    {"error": "Invalid dealer_id format."}, 
                    status=status.HTTP_400_BAD_REQUEST
                )
        else:
            # Fallback to authenticated dealer
            call_logs = TalkToHumanBookings.objects.filter(dealer=request.user)

        serializer = TalkToHumanBookingsSerializer(call_logs, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)