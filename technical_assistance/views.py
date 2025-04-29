# technical_assistance/views.py
from rest_framework.views import APIView
from rest_framework import generics, status
from rest_framework.response import Response
from talk_to_human.serializers import ChatRequestSerializer, ChatResponseSerializer
from rest_framework.permissions import AllowAny
from drf_yasg.utils import swagger_auto_schema
from authentication.models import Dealer, Customer
from django.core.exceptions import ObjectDoesNotExist
from .models import TechnicalVisitBooking
from django.shortcuts import get_object_or_404
from rest_framework import status
from utils.technical_assistance.agents.appointment_chat_agent import run_appointment_chat_agent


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
            if dealer_id != 0:  # Allow dealer_id=0 to proceed and be handled by agent
                Dealer.objects.get(id=dealer_id)
        except ObjectDoesNotExist:
            return Response(
                {"error": f"Dealer with ID {dealer_id} not found."},
                status=status.HTTP_400_BAD_REQUEST
            )

        print(f"VisitBookingAPIView: user_input={user_input}, email={customer_email}, dealer_id={dealer_id}")

        # Call the appointment chat agent
        try:
            response = run_appointment_chat_agent(
                user_input=user_input,
                email=customer_email,
                dealer_id=dealer_id,
                calendar_id="primary"
            )
            return Response({"response": response}, status=status.HTTP_200_OK)
        except Exception as e:
            print(f"Error in run_appointment_chat_agent: {str(e)}")
            return Response(
                {"error": "An unexpected error occurred."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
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
    


