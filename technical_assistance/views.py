# technical_assistance/views.py
from rest_framework import generics, status
from rest_framework.response import Response

from utils.technical_assistance.agents.appointment_chat_agent import run_appointment_chat_agent
from .models import CallBooking
from .serializers import CallBookingSerializer

class CallBookingCreateView(generics.CreateAPIView):
    queryset = CallBooking.objects.all()
    serializer_class = CallBookingSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# technical_assistance/views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from drf_yasg.utils import swagger_auto_schema
from .serializers import ChatInputSerializer


class AppointmentChatAPIView(APIView):
    """API for chatting about test drive bookings and dealership locations"""

    # Uncomment if authentication is required
    # permission_classes = (IsAuthenticated,)

    @swagger_auto_schema(
        tags=["Technical Assistance"],
        request_body=ChatInputSerializer,
        responses={
            200: "Success",
            400: "Bad Request",
        },
    )
    def post(self, request, *args, **kwargs):
        data = request.data
        user = request.user

        user_input = data.get("message")
        if not user_input:
            return Response(
                {"error": "No message provided"}, status=status.HTTP_400_BAD_REQUEST
            )

        # Authentication check similar to your original code
        if not user.is_authenticated:
            # For unauthenticated users, use a generic session ID
            response = run_appointment_chat_agent(
                user_input=user_input,
                session_id="anonymous-session",
                user_email="support@teezai.com",
                calendar_id="primary"
            )
        else:
            # For authenticated users, use user ID as session ID
            response = run_appointment_chat_agent(
                user_input=user_input,
                session_id=str(user.id),
                user_email=user.email,
                calendar_id="primary"
            )

        return Response({"response": response})