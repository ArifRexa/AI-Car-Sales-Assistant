# # talk_to_human/views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from .models import TalkToHumanBookings
from .serializers import ChatRequestSerializer, ChatResponseSerializer, TalkToHumanBookingsSerializer
# from utils.talk_to_human.agents.talk_to_human_agent import run_talk_to_human_agent

class ChatAPIView(APIView):
    @swagger_auto_schema(
        tags=["Talk to Human"],
        request_body=ChatRequestSerializer,
        responses={
            200: ChatResponseSerializer,
            400: openapi.Response("Invalid input", examples={"application/json": {"message": ["This field is required."]}}),
        },
        operation_description="Handles user chat requests to the Office Contact Assistant. Users only need to provide a 'message'. Session ID and user email are managed internally."
    )
    def post(self, request):
        serializer = ChatRequestSerializer(data=request.data)
        user = request.user
        if serializer.is_valid():
            message = serializer.validated_data["message"]
            if not user.is_authenticated:
                return Response(
                    {"response": "Please sign in to contact with human."},
                    status=status.HTTP_401_UNAUTHORIZED
                )
            # Run the agent
            # response = run_talk_to_human_agent(message, str(user.id), user.email)
            # return Response(
            #     {"response": response},
            #     status=status.HTTP_200_OK
            # )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class TalkToHumanBookingsListAPIView(APIView):
    @swagger_auto_schema(
        tags=["Talk to Human"],
        responses={200: TalkToHumanBookingsSerializer(many=True)},
        operation_description="Retrieve all call logs."
    )
    def get(self, request):
        call_logs = TalkToHumanBookings.objects.all()
        serializer = TalkToHumanBookingsSerializer(call_logs, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)