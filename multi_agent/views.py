from . import models
from faq.models import FAQFile
from rest_framework import status
from django.shortcuts import render
from authentication.models import Dealer
from rest_framework.views import APIView
from chat_history.models import ChatHistory
from rest_framework.response import Response
from drf_yasg.utils import swagger_auto_schema
from utils.multi_agents.agent import run_supervisor
from rest_framework.permissions import IsAuthenticated
from inventory.serializers import NewUserInputSerializer


class MultiAgentChatAPIView(APIView):
    """Main chat api, that calls the main multi-agent functions"""
    throttle_scope="chat"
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
        # print("*"*100)
        # print(f"FAQ files for dealer {dealer_id}: {faq_files}")
        # for faq in faq_files:
        #     print(f"FAQ File: {faq.name}, \n {faq.get_faq_content()} \n Path: {faq.faq_file.path if faq.faq_file else 'No file'}")
        faq_content = [faq.get_faq_content() for faq in faq_files if faq.get_faq_content()]
        dealer_street = dealer.user.street_address if dealer.user.street_address else ""
        dealer_zip = dealer.user.zip_code if dealer.user.zip_code else ""
        dealer_city = dealer.user.city if dealer.user.city else ""
        dealer_state = dealer.user.state if dealer.user.state else ""
        address_parts = [part for part in [dealer_street, dealer_city, dealer_state, dealer_zip] if part]
        formatted_address = ", ".join(address_parts) if address_parts else "No address provided"

        try:
            # Pass dealer info and FAQ content to the supervisor
            dealer_info = {
                "id": dealer.id,
                "name": dealer.user.name,  # Adjust based on your Dealer model fields
                "email": dealer.user.email,  # Assuming the Dealer model has a related User model
                "address": formatted_address,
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
