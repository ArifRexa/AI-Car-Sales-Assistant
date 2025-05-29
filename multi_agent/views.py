from django.shortcuts import render
from rest_framework.response import Response
from rest_framework import status
from rest_framework.views import APIView
from authentication.models import Dealer
from faq.models import FAQFile
from inventory.serializers import NewUserInputSerializer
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
                {"detail": "No user input provided"}, status=status.HTTP_400_BAD_REQUEST
            )
        if not email:
            return Response(
                {"detail": "No email provided"}, status=status.HTTP_400_BAD_REQUEST
            )
        if not dealer_id:
            return Response(
                {"detail": "No dealer ID provided"}, status=status.HTTP_400_BAD_REQUEST
            )
        
        # Fetch Dealer information
        try:
            dealer = Dealer.objects.get(id=dealer_id)
        except Dealer.DoesNotExist:
            return Response(
                {"detail": "Invalid dealer ID"}, status=status.HTTP_400_BAD_REQUEST
            )

        # Fetch FAQ files for the dealer
        faq_files = FAQFile.objects.filter(dealer=dealer)
        faq_content = [faq.get_faq_content() for faq in faq_files if faq.get_faq_content()]

        try:
            # Pass dealer info and FAQ content to the supervisor
            dealer_info = {
                "id": dealer.id,
                "name": dealer.user.name,  # Adjust based on your Dealer model fields
                "email": dealer.user.email,  # Assuming the Dealer model has a related User model
                "phone_number": dealer.user.phone_number if dealer.user else None,
                "business_name": dealer.business_name if hasattr(dealer, 'business_name') else None,
                "business_email": dealer.business_email if hasattr(dealer, 'business_email') else None,
                "business_summary": dealer.business_summary if hasattr(dealer, 'business_summary') else None,
                
                # Add other relevant fields (e.g., address, contact info)
            }
            response = run_supervisor(
                user_input=user_input,
                email=email,
                dealer_id=dealer_id,
                dealer_info=dealer_info,
                faq_content=faq_content
            )
            # response = run_supervisor(user_input, email, dealer_id)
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
        except Exception as e:
            print(str(e))
