from rest_framework.response import Response
from rest_framework import status
from rest_framework.views import APIView
from utils.inventory.car_sales_assistant import CarSalesAssistant
from . import serializers
from . import models
from drf_yasg.utils import swagger_auto_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from chat_history.models import ChatHistory
from utils.inventory.agent.vehicle_item_agent import (
    run_vehicle_item_inventory_agent_executor,
)
from utils.inventory.agent.vehicle_agent import run_vehicle_inventory_agent_executor
from rest_framework import status, parsers, renderers, viewsets
from rest_framework.generics import GenericAPIView
from utils.inventory.dealer_file_upload import (
    extract_text_from_docx,
    extract_text_from_pdf,
    extract_text_from_txt,
    extract_text_from_excel,
)
from utils.inventory.agent.dealer_inventory_file_data_extract import (
    process_text_to_json,
    process_text_to_dict,
)
from django.core.exceptions import ValidationError
from django.db import transaction
from authentication.permissions import IsDealer
from utils.inventory.helper_functions import check_dealer_inventory_vehicle_count


# class CarSalesAssistantAPIView(APIView):
#     """Car Sales Assistant API view"""

#     @swagger_auto_schema(
#         tags=["Car AI Assistant"], request_body=serializers.UserInputSerializer
#     )
#     def post(self, request, *args, **kwargs):
#         """
#         Sample Input Data:
#         {
#             "message": "Content",
#         }
#         """

#         data = request.data
#         user_input = data.get("message")
#         if not user_input:
#             return Response(
#                 {"error": "No message provided"}, status=status.HTTP_400_BAD_REQUEST
#             )

#         try:
#             car_details = models.VehicleDetails.objects.values(
#                 "brand",
#                 "model",
#                 "year",
#                 "body_style",
#                 "engine_type",
#                 "fuel_type",
#                 "mileage",
#             )
#             # Create a instance of car sale assistance class with car data, that has all the functionality for end to end ai chat
#             car_sales_bot = CarSalesAssistant(car_objects=car_details)

#             # Run the conversation using the user input and get the response from the car sale assistant
#             response = car_sales_bot.run_conversation(user_input)

#             # If user is authenticated, save the message and response to the chat history model
#             if request.user.is_authenticated:
#                 # Save Chat histry
#                 chat_history = ChatHistory(
#                     user=request.user, message=user_input, response=response
#                 )
#                 chat_history.save()

#             return Response({"response": response})
#         except Exception as e:
#             return Response(
#                 {"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR
#             )


class VehicleItemChatAPI(APIView):
    """Vehicle Inventory Item Chat API, for inventory details, item purchase and others chat."""

    # permission_classes = (IsAuthenticated,)

    @swagger_auto_schema(
        tags=["Inventory Item AI Assistant"],
        request_body=serializers.UserInputSerializer,
    )
    def post(self, request, *args, **kwargs):
        data = request.data
        user = request.user

        user_input = data.get("message")

        # session_id = data.get("session_id", "default")

        # tts - text to speech
        enable_tts = data.get("enable_tts", False)

        if not user_input:
            return Response(
                {"error": "No message provided"}, status=status.HTTP_400_BAD_REQUEST
            )

        if not user.is_authenticated:
            response = run_vehicle_item_inventory_agent_executor(user_input)

        response = run_vehicle_item_inventory_agent_executor(user_input, user.id)

        # if enable_tts:
        # return text_to_speech_response(response)

        return Response({"response": response})


class CarSalesAssistantAPIView(APIView):
    """Vehicle Inventory Chat API, for inventory details, book car test drives."""

    # permission_classes = (IsAuthenticated,)

    @swagger_auto_schema(
        tags=["Inventory Item AI Assistant"],
        request_body=serializers.NewUserInputSerializer,
    )
    def post(self, request, *args, **kwargs):
        data = request.data
        user_input = data.get("message")
        email = data.get("email")
        dealer_id = data.get("dealer_id")

        # user = request.user
        # enable_tts = data.get("enable_tts", False)

        if not user_input:
            return Response(
                {"error": "No message provided"}, status=status.HTTP_400_BAD_REQUEST
            )
        if not dealer_id:
            return Response(
                {"error": "No Dealer ID provided"}, status=status.HTTP_400_BAD_REQUEST
            )
        if not email:
            return Response(
                {"error": "No email provided"}, status=status.HTTP_400_BAD_REQUEST
            )

        # if not user.is_authenticated:
        #     response = run_vehicle_inventory_agent_executor(
        #         user_input, dealer_id=dealer_id
        #     )

        response = run_vehicle_inventory_agent_executor(user_input, email, dealer_id)

        # if enable_tts:
        # return text_to_speech_response(response)

        return Response({"response": response})


class DealerInventoryFileUpload(GenericAPIView):
    throttle_classes = ()
    permission_classes = [IsDealer]
    parser_classes = (
        parsers.FormParser,
        parsers.MultiPartParser,
        parsers.FileUploadParser,
    )
    renderer_classes = (renderers.JSONRenderer,)
    serializer_class = serializers.DealerVehicleInventoryFileUpload

    def post(self, request):
        if not request.user.is_authenticated:
            return Response(
                {"error": "User must be authenticated to upload inventory file."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not hasattr(request.user, "dealer_details"):
            return Response(
                {"error": "Only dealers can uploads inventory details"},
                status=status.HTTP_403_FORBIDDEN,
            )
        dealer = request.user.dealer_details
        if not dealer.active_subscription:
            return Response(
                {
                    "error": "You don't have an active subscription. Please subscribe to a plan to access this feature."
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid(raise_exception=True):
            data = serializer.validated_data
            file = data["inventory_file"]
            print(file.name)

            try:
                # extract inventory details from from diffrent files
                if file.name.endswith("xlsx") or file.name.endswith("xls"):
                    extracted_text = extract_text_from_excel(file)
                    # print("From Excel", extracted_text)
                elif file.name.endswith("docx"):
                    extracted_text = extract_text_from_docx(file)
                    # print("From DOCX", extracted_text)
                elif file.name.endswith("pdf"):
                    extracted_text = extract_text_from_pdf(file)
                    # print("From PDF", extracted_text)
                elif file.name.endswith("txt"):
                    extracted_text = extract_text_from_txt(file)
                    # print("From TXT", extracted_text)
                else:
                    return Response(
                        {
                            "error": "Invalid file extension. Only.docx,.pdf,.txt,.xlsx,.xls files are allowed."
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                ## Structured data by openai, for saving in the database
                dict_output = process_text_to_dict(extracted_text)
                print(dict_output)

                ## Save the vehicle inventory details to the database, if all data are valid.
                vehicles = []
                errors_found = 0
                for i in dict_output:
                    vehicle = models.VehicleDetails(**i, dealer=dealer)
                    try:
                        ## validate the data
                        vehicle.full_clean()
                        vehicles.append(vehicle)

                    except ValidationError as e:
                        print(f"Error in {i['stock_id']}:", str(e))
                        errors_found += 1
                        continue

                # Check User subscriptions and validate the permissions.
                total_existing_vehicle_count = check_dealer_inventory_vehicle_count(
                    dealer.id
                )
                print(total_existing_vehicle_count)
                print(len(vehicles))
                if (
                    int(total_existing_vehicle_count) + int(len(vehicles))
                ) > 20 and dealer.subscription_type == "basic":
                    return Response(
                        {
                            "error": "Upgrade your subscription plan to unlock more slots and continue adding inventory."
                        },
                        status=status.HTTP_403_FORBIDDEN,
                    )

                if (
                    int(total_existing_vehicle_count) + int(len(vehicles))
                ) > 100 and dealer.subscription_type == "enterprise":
                    return Response(
                        {
                            "error": "Upgrade your subscription plan to unlock more slots and continue adding inventory."
                        },
                        status=status.HTTP_403_FORBIDDEN,
                    )

                # print(vehicles)
                if vehicles:
                    with transaction.atomic():
                        # Create File upload history, to track
                        models.DealerVehicleInventoryFile.objects.create(
                            dealer=request.user.dealer_details,
                            file=file,
                            is_extracted_to_db=True,
                        )
                        # Bulk create the vehicle inventory details
                        models.VehicleDetails.objects.bulk_create(vehicles)

                return Response(
                    {
                        "success": f"{len(vehicles)} vehicle created in the inventory.",
                        "failled": f"{errors_found} vehicle failed to create for invalid data.",
                    }
                )
            except Exception as e:
                print(e)
                return Response(
                    {"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# class DealerInventoryAPI(viewsets.ViewSet):
#     permission_classes = [IsDealer]

#     @action(detail=True, methods=["get"])
#     def vehicle_inventory_details(request, vehicle_id):
#         try:
#             dealer = request.user.dealer_details
#             vehicle = models.VehicleDetails.objects.get(id=vehicle_id, dealer=dealer)
#             return vehicle
#         except models.VehicleDetails.DoesNotExist:
#             return Response(
#                 {"detail": "Vehicle not found!"}, status=status.HTTP_400_BAD_REQUEST
#             )

#     @action(detail=False, methods=["get"])
#     def vehicle_inventory(request):
#         try:
#             dealer = request.user.dealer_details
#             vehicles = models.VehicleDetails.objects.filter(
#                 dealer = dealer
#             )
#             return


class DealerInventoryAPI(viewsets.ModelViewSet):
    serializer_class = serializers.VehicleDetailsSerializer
    permission_classes = [IsDealer]

    def get_queryset(self):
        dealer = self.request.user.dealer_details
        return models.VehicleDetails.objects.filter(dealer=dealer)

    def perform_create(self, serializer):
        dealer = self.request.user.dealer_details
        vin = serializer.validated_data.get("vin")
        if models.VehicleDetails.objects.filter(vin=vin, dealer=dealer).exists():
            raise ValidationError(
                "Vehicle with this VIN already exists for this dealer."
            )

        serializer.save(dealer=dealer)

    def perform_update(self, serializer):
        dealer = self.request.user.dealer_details
        vin = serializer.validated_data.get("vin")
        if (
            models.VehicleDetails.objects.filter(vin=vin, dealer=dealer)
            .exclude(id=self.get_object().id)
            .exists()
        ):
            raise ValidationError(
                "Vehicle with this VIN already exists for this dealer."
            )

        serializer.save(dealer=dealer)
