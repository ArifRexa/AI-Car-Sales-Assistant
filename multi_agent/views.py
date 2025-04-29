from django.shortcuts import render
from rest_framework.response import Response
from rest_framework import status
from rest_framework.views import APIView
from inventory.serializers import UserInputSerializer, NewUserInputSerializer
from . import models
from drf_yasg.utils import swagger_auto_schema
from rest_framework.permissions import IsAuthenticated
from chat_history.models import ChatHistory
from utils.multi_agents.agent3 import run_supervisor


class MultiAgentChatAPIView(APIView):
    """Main chat api, that calls the main multi-agent functions"""

    # permission_classes = (IsAuthenticated,)

    @swagger_auto_schema(
        tags=["Chat"],
        request_body=NewUserInputSerializer,
    )
    def post(self, request, *args, **kwargs):
        data = request.data
        email = data.get("email")
        dealer_id = data.get("dealer_id")
        # message = data.get("message")

        user_input = data.get("message")

        if not user_input:
            return Response(
                {"error": "No user input provided"}, status=status.HTTP_400_BAD_REQUEST
            )
        if not email:
            return Response(
                {"error": "No email provided"}, status=status.HTTP_400_BAD_REQUEST
            )
        if not dealer_id:
            return Response(
                {"error": "No dealer ID provided"}, status=status.HTTP_400_BAD_REQUEST
            )

        # if not user.is_authenticated:
        #     response = run_supervisor(user_query=user_input)

        response = run_supervisor(user_input, email, dealer_id)
        # Save Chat history
        # try:
        #     ChatHistory.objects.create(
        #         user=request.user, message=user_input, response=response
        #     )
        #     print("Chahistory created successfully")
        # except Exception as e:
        #     print(f"Error saving chat history: {str(e)}")
        #     # return Response(
        #     #     {"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR
        #     # )

        return Response({"response": response})
