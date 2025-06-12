from rest_framework.response import Response
from rest_framework import status
from rest_framework.views import APIView
from admin_dashboard.utils.pagination import SupportTicketPagination
from utils.inventory.car_sales_assistant import CarSalesAssistant
from . import serializers
from . import models
from drf_yasg.utils import swagger_auto_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from chat_history.models import ChatHistory
from utils.inventory.agent.vehicle_agent import run_vehicle_inventory_agent_executor
from rest_framework import status, parsers, renderers, viewsets
from rest_framework.generics import GenericAPIView
from utils.inventory.dealer_file_upload import (
    extract_text_from_docx,
    extract_text_from_pdf,
    extract_text_from_txt,
    extract_text_from_excel,
    extract_text_from_csv,
    extract_text_from_numbers,
)
from utils.inventory.agent.dealer_inventory_file_data_extract import (
    VehicleRecord,
    process_text_to_json,
    process_text_to_dict,
)
from .models import DealerVehicleInventoryFile, VehicleDetails
from .serializers import (
    DealerVehicleInventoryFileSerializer,
    VehicleDetailsDashboardSerializer,
)
from authentication.models import Dealer
from django.http import Http404
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from django.core.exceptions import ValidationError
from django.db import transaction
from authentication.permissions import IsDealer
from utils.inventory.helper_functions import check_dealer_inventory_vehicle_count
from rest_framework.exceptions import PermissionDenied, NotAcceptable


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



##################### WORKING #####################
# class DealerInventoryFileUpload(APIView):
#     throttle_classes = []
#     permission_classes = [IsDealer]
#     parser_classes = (
#         parsers.FormParser,
#         parsers.MultiPartParser,
#         parsers.FileUploadParser,
#     )
#     renderer_classes = (renderers.JSONRenderer,)
#     serializer_class = serializers.DealerVehicleInventoryFileUpload

#     def post(self, request):
#         if not request.user.is_authenticated:
#             return Response(
#                 {"error": "User must be authenticated to upload inventory file."},
#                 status=status.HTTP_401_UNAUTHORIZED,
#             )

#         if not hasattr(request.user, "dealer_details"):
#             return Response(
#                 {"error": "Only dealers can upload inventory details"},
#                 status=status.HTTP_403_FORBIDDEN,
#             )
#         dealer = request.user.dealer_details

#         serializer = self.serializer_class(data=request.data)
#         if not serializer.is_valid():
#             return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

#         data = serializer.validated_data
#         file = data["inventory_file"]

#         # Validate file extension
#         if not file.name.endswith((".xlsx", ".xls", ".docx", ".pdf", ".txt", ".csv")):
#             return Response(
#                 {
#                     "error": "Invalid file extension. Only .docx, .pdf, .txt, .xlsx, .xls, .csv files are allowed."
#                 },
#                 status=status.HTTP_400_BAD_REQUEST,
#             )

#         try:
#             # Extract inventory details from different files
#             if file.name.endswith((".xlsx", ".xls")):
#                 extracted_text = extract_text_from_excel(file)
#             elif file.name.endswith(".docx"):
#                 extracted_text = extract_text_from_docx(file)
#             elif file.name.endswith(".pdf"):
#                 extracted_text = extract_text_from_pdf(file)
#             elif file.name.endswith(".txt"):
#                 extracted_text = extract_text_from_txt(file)
#             elif file.name.endswith(".csv"):
#                 extracted_text = extract_text_from_csv(file)
#             elif file.name.endswith(".numbers"):
#                 extracted_text = extract_text_from_numbers(file)

#             # Log extracted text for debugging
#             print("*"*100)
#             print("Extracted Text:", extracted_text)

#             # Structured data for saving in the database
#             dict_output = process_text_to_dict(extracted_text)
#             print("*"*10)
#             print("Dict Output:", dict_output)

#             # Allowed fields for VehicleDetails model
#             ALLOWED_VEHICLE_FIELDS = {
#                 'brand', 'model', 'year', 'mileage', 'vin', 'series', 'trim',
#                 'odometer', 'odometer_unit', 'exterior_color', 'interior_color', 'options'
#             }

#             # Preprocess data to handle empty strings and invalid formats
#             vehicles = []
#             errors = []
#             existing_vins = set(models.VehicleDetails.objects.filter(dealer=dealer).values_list("vin", flat=True))

#             for item in dict_output:
#                 # Use the item directly, filtering only allowed fields
#                 filtered_item = {k: v for k, v in item.items() if k in ALLOWED_VEHICLE_FIELDS}

#                 # Ensure required fields are present
#                 if not filtered_item.get('brand') or not filtered_item.get('model') or not filtered_item.get('vin'):
#                     errors.append({"error": f"Missing required fields for VIN {filtered_item.get('vin', 'unknown')}"})
#                     continue

#                 # Convert year to integer if valid
#                 try:
#                     filtered_item['year'] = int(filtered_item.get('year', 0)) if filtered_item.get('year') else None
#                 except (ValueError, TypeError):
#                     errors.append({"error": f"Invalid year '{filtered_item.get('year')}' for VIN {filtered_item.get('vin')}"})
#                     continue

#                 # Convert mileage to float if valid
#                 try:
#                     filtered_item['mileage'] = float(filtered_item.get('odometer', 0)) if filtered_item.get('odometer') and filtered_item.get('odometer').replace('.', '', 1).isdigit() else None
#                 except (ValueError, TypeError):
#                     errors.append({"error": f"Invalid mileage '{filtered_item.get('odometer')}' for VIN {filtered_item.get('vin')}"})
#                     continue

#                 # Convert empty strings to None for optional fields
#                 for key in ['series', 'trim', 'odometer', 'exterior_color', 'interior_color', 'options']:
#                     if filtered_item.get(key) == '':
#                         filtered_item[key] = None

#                 # # Set default odometer_unit if not provided
#                 # if not filtered_item.get('odometer_unit'):
#                 #     filtered_item['odometer_unit'] = 'km'
#                 # Normalize odometer_unit to 'km' (lowercase) to match model choices
#                 odometer_unit = filtered_item.get('odometer_unit', 'km')
#                 filtered_item['odometer_unit'] = odometer_unit.lower() if odometer_unit else 'km'

#                 # Check for duplicate VINs
#                 if filtered_item.get('vin') in existing_vins:
#                     errors.append({"error": f"Duplicate VIN {filtered_item.get('vin')} for this dealer"})
#                     continue

#                 print("#"*100)
#                 print(filtered_item)

#                 try:
#                     vehicle = models.VehicleDetails(**filtered_item, dealer=dealer)
#                     vehicle.full_clean()  # Validate the model
#                     vehicles.append(vehicle)
#                 except ValidationError as e:
#                     errors.append({"error": f"Validation error for VIN {filtered_item.get('vin')}: {str(e)}"})
#                     continue

#             # Save valid vehicles and create file upload history
#             if vehicles:
#                 with transaction.atomic():
#                     models.DealerVehicleInventoryFile.objects.create(
#                         dealer=dealer,
#                         file=file,
#                         is_extracted_to_db=True,
#                     )
#                     models.VehicleDetails.objects.bulk_create(vehicles)

#             return Response(
#                 {
#                     "success": f"{len(vehicles)}",
#                     "failed": f"{len(errors)}",
#                     "total": len(vehicles) + len(errors),
#                     "message": f"Upload completed: {len(vehicles)} added, {len(errors)} failed.",
#                     "errors": errors,
#                 },
#                 status=status.HTTP_200_OK,
#             )

#         except Exception as e:
#             return Response(
#                 {"error": f"Failed to process file: {str(e)}"},
#                 status=status.HTTP_500_INTERNAL_SERVER_ERROR,
#             )

class DealerInventoryFileUpload(APIView):
    throttle_classes = []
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
                {"error": "Only dealers can upload inventory details"},
                status=status.HTTP_403_FORBIDDEN,
            )
        dealer = request.user.dealer_details

        serializer = self.serializer_class(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        file = data["inventory_file"]

        # Validate file extension
        if not file.name.endswith((".xlsx", ".xls", ".docx", ".pdf", ".txt", ".csv", ".numbers")):
            return Response(
                {
                    "error": "Invalid file extension. Only .docx, .pdf, .txt, .xlsx, .xls, .csv .numbers files are allowed."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            # Extract inventory details from different files
            if file.name.endswith((".xlsx", ".xls")):
                extracted_text = extract_text_from_excel(file)
            elif file.name.endswith(".docx"):
                extracted_text = extract_text_from_docx(file)
            elif file.name.endswith(".pdf"):
                extracted_text = extract_text_from_pdf(file)
            elif file.name.endswith(".txt"):
                extracted_text = extract_text_from_txt(file)
            elif file.name.endswith(".csv"):
                extracted_text = extract_text_from_csv(file)
            elif file.name.endswith(".numbers"):
                extracted_text = extract_text_from_numbers(file)

            # Structured data for saving in the database
            dict_output = process_text_to_dict(extracted_text)

            # Allowed fields for VehicleDetails model
            ALLOWED_VEHICLE_FIELDS = {
                'brand', 'model', 'year', 'mileage', 'vin', 'series', 'trim',
                'odometer', 'odometer_unit', 'exterior_color', 'interior_color', 'options'
            }

            # Preprocess data to handle empty strings and invalid formats
            vehicles = []
            errors = []
            existing_vins = set(models.VehicleDetails.objects.filter(dealer=dealer).values_list("vin", flat=True))
            processed_vins = set()  # Track processed VINs to avoid duplicates in this batch

            for item in dict_output:
                # Use the item directly, filtering only allowed fields
                filtered_item = {k: v for k, v in item.items() if k in ALLOWED_VEHICLE_FIELDS}

                # Ensure required fields are present
                if not filtered_item.get('brand') or not filtered_item.get('model') or not filtered_item.get('vin'):
                    errors.append({"error": f"Missing required fields for VIN {filtered_item.get('vin', 'unknown')}"})
                    continue

                # Skip if VIN already processed in this batch
                if filtered_item['vin'] in processed_vins:
                    errors.append({"error": f"Duplicate VIN {filtered_item['vin']} in this batch"})
                    continue
                processed_vins.add(filtered_item['vin'])

                # Convert year to integer if valid
                try:
                    filtered_item['year'] = int(filtered_item.get('year', 0)) if filtered_item.get('year') else None
                except (ValueError, TypeError):
                    errors.append({"error": f"Invalid year '{filtered_item.get('year')}' for VIN {filtered_item.get('vin')}"})
                    continue

                # Convert mileage to float if valid
                try:
                    filtered_item['mileage'] = float(filtered_item.get('odometer', 0)) if filtered_item.get('odometer') and filtered_item.get('odometer').replace('.', '', 1).isdigit() else None
                except (ValueError, TypeError):
                    errors.append({"error": f"Invalid mileage '{filtered_item.get('odometer')}' for VIN {filtered_item.get('vin')}"})
                    continue

                # Convert empty strings to None for optional fields, but preserve non-empty series
                for key in ['trim', 'odometer', 'exterior_color', 'interior_color', 'options']:
                    if filtered_item.get(key) == '':
                        filtered_item[key] = None
                # Preserve series value if non-empty
                if filtered_item.get('series') == '':
                    filtered_item['series'] = None

                # Normalize odometer_unit to 'km' (lowercase) to match model choices
                odometer_unit = filtered_item.get('odometer_unit', 'km')
                filtered_item['odometer_unit'] = odometer_unit.lower() if odometer_unit else 'km'

                # Check for duplicate VINs in database
                processed_vins = set()
                if filtered_item['vin'] in processed_vins:
                    errors.append({"error": f"Duplicate VIN {filtered_item['vin']} in this batch"})
                    continue
                processed_vins.add(filtered_item['vin'])

                try:
                    vehicle = models.VehicleDetails(**filtered_item, dealer=dealer)
                    vehicle.full_clean()  # Validate the model
                    vehicles.append(vehicle)
                except ValidationError as e:
                    errors.append({"error": f"Validation error for VIN {filtered_item.get('vin')}: {str(e)}"})
                    continue

            # Save valid vehicles and create file upload history
            if vehicles:
                with transaction.atomic():
                    models.DealerVehicleInventoryFile.objects.create(
                        dealer=dealer,
                        file=file,
                        is_extracted_to_db=True,
                    )
                    models.VehicleDetails.objects.bulk_create(vehicles)

            return Response(
                {
                    "success": f"{len(vehicles)}",
                    "failed": f"{len(errors)}",
                    "total": len(vehicles) + len(errors),
                    "message": f"Upload completed: {len(vehicles)} added, {len(errors)} failed.",
                    "errors": errors,
                },
                status=status.HTTP_200_OK,
            )

        except Exception as e:
            return Response(
                {"error": f"Failed to process file: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )



class DealerInventoryFileDeleteView(APIView):
    permission_classes = [IsDealer]
    def delete(self, request, file_id):
        try:
            file_instance = DealerVehicleInventoryFile.objects.get(id=file_id, dealer=request.user.dealer_details)
            file_instance.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        except DealerVehicleInventoryFile.DoesNotExist:
            return Response({"error": "File not found."}, status=status.HTTP_404_NOT_FOUND)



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


# class DealerInventoryAPI(viewsets.ModelViewSet):
#     serializer_class = serializers.VehicleDetailsSerializer
#     permission_classes = [IsDealer]

#     def get_queryset(self):
#         if hasattr(self.request.user, "dealer_details"):
#             dealer = self.request.user.dealer_details
#             return models.VehicleDetails.objects.filter(dealer=dealer)
#         return models.VehicleDetails.objects.none()

#     def perform_create(self, serializer):
#         dealer = self.request.user.dealer_details
#         vin = serializer.validated_data.get("vin")
#         if models.VehicleDetails.objects.filter(vin=vin, dealer=dealer).exists():
#             raise NotAcceptable("Vehicle with this VIN already exists for this dealer.")

#         serializer.save(dealer=dealer)

#     def perform_update(self, serializer):
#         dealer = self.request.user.dealer_details
#         vin = serializer.validated_data.get("vin")
#         if (
#             models.VehicleDetails.objects.filter(vin=vin, dealer=dealer)
#             .exclude(id=self.get_object().id)
#             .exists()
#         ):
#             raise NotAcceptable("Vehicle with this VIN already exists for this dealer.")

#         serializer.save(dealer=dealer)



class DealerInventoryAPI(viewsets.ModelViewSet):
    serializer_class = serializers.VehicleDetailsSerializer
    permission_classes = [IsAuthenticated]  # Assuming IsDealer is a custom permission
    pagination_class = SupportTicketPagination

    def get_queryset(self):
        if not hasattr(self.request.user, "dealer_details"):
            return models.VehicleDetails.objects.none()

        dealer = self.request.user.dealer_details
        queryset = models.VehicleDetails.objects.filter(dealer=dealer)

        # Apply sorting
        sort_by = self.request.query_params.get('sort_by', '-created_at')
        valid_sort_fields = [
            'id', '-id',
            # 'price', '-price',
            # 'mileage', '-mileage',
            'created_at', '-created_at',
            'updated_at', '-updated_at',
            'brand', '-brand',
            'model', '-model',
            'year', '-year',
            'vin', '-vin',
            # 'stock_id', '-stock_id',
            # 'plate_no', '-plate_no',
            # 'body_style', '-body_style',
            # 'engine_type', '-engine_type',
            # 'fuel_type', '-fuel_type',
            'odometer', '-odometer',
            # 'color', '-color',
            # 'consign', '-consign',
            # 'date_in', '-date_in',
            # 'date_out', '-date_out'
        ]
        if sort_by in valid_sort_fields:
            queryset = queryset.order_by(sort_by)
        else:
            queryset = queryset.order_by('-created_at')  # Default sorting

        return queryset

    def perform_create(self, serializer):
        dealer = self.request.user.dealer_details
        vin = serializer.validated_data.get("vin")
        if models.VehicleDetails.objects.filter(vin=vin, dealer=dealer).exists():
            raise NotAcceptable("Vehicle with this VIN already exists for this dealer.")

        serializer.save(dealer=dealer)

    def perform_update(self, serializer):
        dealer = self.request.user.dealer_details
        vin = serializer.validated_data.get("vin")
        if (
            models.VehicleDetails.objects.filter(vin=vin, dealer=dealer)
            .exclude(id=self.get_object().id)
            .exists()
        ):
            raise NotAcceptable("Vehicle with this VIN already exists for this dealer.")

        serializer.save(dealer=dealer)

    @swagger_auto_schema(
        operation_summary="List dealer vehicle inventory",
        operation_description="Retrieve a paginated list of vehicles for the authenticated dealer's inventory. Supports sorting by any field (ascending or descending, e.g., 'price', '-price'). Default sorting is by '-created_at'. Pagination is controlled by 'page' (page number) and 'page_size' (items per page, default: 10, max: 10).",
        manual_parameters=[
            openapi.Parameter(
                'sort_by', openapi.IN_QUERY, 
                description="Sort by field (e.g.,  brand, -created_at)", 
                type=openapi.TYPE_STRING, 
                enum=[
                    'id', '-id',
                    # 'price', '-price',
                    # 'mileage', '-mileage',
                    'created_at', '-created_at',
                    'updated_at', '-updated_at',
                    'brand', '-brand',
                    'model', '-model',
                    'year', '-year',
                    'vin', '-vin',
                    # 'stock_id', '-stock_id',
                    # 'plate_no', '-plate_no',
                    # 'body_style', '-body_style',
                    # 'engine_type', '-engine_type',
                    # 'fuel_type', '-fuel_type',
                    'odometer', '-odometer',
                    # 'color', '-color',
                    # 'consign', '-consign',
                    # 'date_in', '-date_in',
                    # 'date_out', '-date_out'
                ]
            ),
            openapi.Parameter(
                'page', openapi.IN_QUERY, 
                description="Page number (default: 1)", 
                type=openapi.TYPE_INTEGER,
                minimum=1
            ),
            openapi.Parameter(
                'page_size', openapi.IN_QUERY, 
                description="Number of items per page (default: 10, max: 10)", 
                type=openapi.TYPE_INTEGER,
                minimum=1,
                maximum=10
            ),
        ],
        responses={
            200: openapi.Response(
                description="Paginated list of vehicles",
                schema=serializers.VehicleDetailsSerializer(many=True)
            ),
            400: openapi.Response(
                description="Bad Request",
                examples={"application/json": {"detail": "Invalid page."}}
            ),
            401: openapi.Response(
                description="Unauthorized",
                examples={"application/json": {"detail": "Authentication credentials were not provided."}}
            ),
            403: openapi.Response(
                description="Forbidden",
                examples={"application/json": {"detail": "You do not have permission to perform this action."}}
            )
        },
        security=[{"Bearer": []}]
    )
    def list(self, request, *args, **kwargs):
        try:
            # Call the parent list method to handle pagination
            response = super().list(request, *args, **kwargs)
            return response
        except Exception as e:
            # Handle invalid page exception
            if str(e) == "Invalid page.":
                # Return an empty array with pagination metadata
                return Response(
                    {
                        "count": 0,
                        "next": None,
                        "previous": None,
                        "results": []
                    },
                    status=status.HTTP_200_OK
                )
            # Re-raise other exceptions
            raise






# class DealerVehicleInventoryView(APIView):
#     permission_classes = [IsDealer]
#     @swagger_auto_schema(
#         tags=["Inventory"],
#         responses={
#             200: VehicleDetailsDashboardSerializer(many=True),
#             404: openapi.Response(description="Dealer not found"),
#             500: openapi.Response(description="Internal server error")
#         },
#         operation_description="Retrieve vehicle inventory details for a specific dealer by dealer_id.",

#     )
#     def get(self, request):
#         try:
#             # Verify dealer exists
#             dealer = Dealer.objects.get(user = request.user)
#             # Fetch vehicles for the dealer
#             vehicles = VehicleDetails.objects.filter(dealer=dealer)
#             serializer = VehicleDetailsDashboardSerializer(vehicles, many=True)
#             return Response(serializer.data, status=status.HTTP_200_OK)
#         except Dealer.DoesNotExist:
#             raise Http404("Dealer not found")
#         except Exception as e:
#             return Response(
#                 {"error": str(e)},
#                 status=status.HTTP_500_INTERNAL_SERVER_ERROR
#             )

from django.db.models import Q
from django.utils.dateparse import parse_date


class DealerVehicleInventoryView(APIView):
    permission_classes = [IsDealer]
    pagination_class = SupportTicketPagination

    @swagger_auto_schema(
        tags=["Inventory"],
        responses={
            200: openapi.Response(
                description="Paginated list of vehicle details",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "count": openapi.Schema(
                            type=openapi.TYPE_INTEGER,
                            description="Total number of vehicles",
                        ),
                        "next": openapi.Schema(
                            type=openapi.TYPE_STRING,
                            description="URL for the next page",
                            nullable=True,
                        ),
                        "previous": openapi.Schema(
                            type=openapi.TYPE_STRING,
                            description="URL for the previous page",
                            nullable=True,
                        ),
                        "results": openapi.Schema(
                            type=openapi.TYPE_ARRAY,
                            items=openapi.Schema(
                                type=openapi.TYPE_OBJECT,
                                ref="#/components/schemas/VehicleDetailsDashboardSerializer",
                            ),
                            description="List of vehicle details",
                        ),
                    },
                ),
            ),
            400: openapi.Response(description="Invalid query parameters"),
            404: openapi.Response(description="Dealer not found"),
            500: openapi.Response(description="Internal server error"),
        },
        operation_description="Retrieve paginated vehicle inventory details for the authenticated dealer with optional filters, search, and sorting. Search is case-insensitive across stock_id, brand, vin, and model. Sorting is supported on stock_id, created_date, brand, vin, model, mileage, and year.",
        manual_parameters=[
            # openapi.Parameter(
            #     "stock_id",
            #     openapi.IN_QUERY,
            #     description="Filter by exact stock ID",
            #     type=openapi.TYPE_STRING,
            # ),
            openapi.Parameter(
                "brand",
                openapi.IN_QUERY,
                description="Filter by exact brand",
                type=openapi.TYPE_STRING,
            ),
            openapi.Parameter(
                "vin",
                openapi.IN_QUERY,
                description="Filter by exact VIN number",
                type=openapi.TYPE_STRING,
            ),
            openapi.Parameter(
                "model",
                openapi.IN_QUERY,
                description="Filter by exact model",
                type=openapi.TYPE_STRING,
            ),
            openapi.Parameter(
                "year",
                openapi.IN_QUERY,
                description="Filter by exact year",
                type=openapi.TYPE_INTEGER,
            ),
            # openapi.Parameter(
            #     "mileage_min",
            #     openapi.IN_QUERY,
            #     description="Filter by minimum mileage",
            #     type=openapi.TYPE_NUMBER,
            # ),
            # openapi.Parameter(
            #     "mileage_max",
            #     openapi.IN_QUERY,
            #     description="Filter by maximum mileage",
            #     type=openapi.TYPE_NUMBER,
            # ),
            # openapi.Parameter(
            #     "created_at_min",
            #     openapi.IN_QUERY,
            #     description="Filter by minimum created date (YYYY-MM-DD)",
            #     type=openapi.TYPE_STRING,
            # ),
            # openapi.Parameter(
            #     "created_at_max",
            #     openapi.IN_QUERY,
            #     description="Filter by maximum created date (YYYY-MM-DD)",
            #     type=openapi.TYPE_STRING,
            # ),
            openapi.Parameter(
                "search",
                openapi.IN_QUERY,
                description="Search across brand, vin, and model (case-insensitive)",
                type=openapi.TYPE_STRING,
            ),
            openapi.Parameter(
                "sort_by",
                openapi.IN_QUERY,
                description="Sort by field (e.g., created_date, -created_date, brand, -brand, vin, -vin, model, -model, year, -year)",
                type=openapi.TYPE_STRING,
            ),
            openapi.Parameter(
                "page",
                openapi.IN_QUERY,
                description="Page number",
                type=openapi.TYPE_INTEGER,
            ),
            openapi.Parameter(
                "page_size",
                openapi.IN_QUERY,
                description="Number of items per page (max 10)",
                type=openapi.TYPE_INTEGER,
            ),
        ],
    )
    def get(self, request):
        try:
            # Verify dealer exists and is linked to the authenticated user
            dealer = Dealer.objects.get(user=request.user)
            # Start with base queryset
            vehicles = VehicleDetails.objects.filter(dealer=dealer)

            # Apply filters
            # stock_id = request.query_params.get("stock_id")
            vin = request.query_params.get("vin")
            brand = request.query_params.get("brand")
            model = request.query_params.get("model")
            year = request.query_params.get("year")
            # mileage_min = request.query_params.get("mileage_min")
            # mileage_max = request.query_params.get("mileage_max")
            created_at_min = request.query_params.get("created_at_min")
            created_at_max = request.query_params.get("created_at_max")
            search = request.query_params.get("search")
            sort_by = request.query_params.get(
                "sort_by", "created_date"
            )  # Default sort by created_date

            # Exact match filters
            # if stock_id:
            #     vehicles = vehicles.filter(stock_id=stock_id)
            if vin:
                vehicles = vehicles.filter(vin=vin)
            if brand:
                vehicles = vehicles.filter(brand=brand)
            if model:
                vehicles = vehicles.filter(model=model)
            if year:
                try:
                    vehicles = vehicles.filter(year=int(year))
                except ValueError:
                    return Response(
                        {"error": "Invalid year format"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

            # # Range filters
            # if mileage_min:
            #     try:
            #         vehicles = vehicles.filter(mileage__gte=float(mileage_min))
            #     except ValueError:
            #         return Response(
            #             {"error": "Invalid mileage_min format"},
            #             status=status.HTTP_400_BAD_REQUEST,
            #         )
            # if mileage_max:
            #     try:
            #         vehicles = vehicles.filter(mileage__lte=float(mileage_max))
            #     except ValueError:
            #         return Response(
            #             {"error": "Invalid mileage_max format"},
            #             status=status.HTTP_400_BAD_REQUEST,
            #         )

            # Date filters
            if created_at_min:
                parsed_date = parse_date(created_at_min)
                if parsed_date:
                    vehicles = vehicles.filter(created_at__date__gte=parsed_date)
                else:
                    return Response(
                        {"error": "Invalid created_at_min format (use YYYY-MM-DD)"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
            if created_at_max:
                parsed_date = parse_date(created_at_max)
                if parsed_date:
                    vehicles = vehicles.filter(created_at__date__lte=parsed_date)
                else:
                    return Response(
                        {"error": "Invalid created_at_max format (use YYYY-MM-DD)"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

            # Search across specified fields (case-insensitive)
            if search:
                vehicles = vehicles.filter(
                    # Q(stock_id__icontains=search)
                    Q(brand__icontains=search)
                    | Q(vin__icontains=search)
                    | Q(model__icontains=search)
                )

            # Sorting
            allowed_sort_fields = [
                # "stock_id",
                "created_at",
                "brand",
                "vin",
                "model",
                # "mileage",
                "year",
            ]
            sort_prefix = ""
            if sort_by.startswith("-"):
                sort_prefix = "-"
                sort_field = sort_by[1:]
            else:
                sort_field = sort_by
            if sort_field == "created_date":
                sort_field = "created_at"  # Map created_date to created_at for sorting
            if sort_field in allowed_sort_fields:
                vehicles = vehicles.order_by(f"{sort_prefix}{sort_field}")
            else:
                return Response(
                    {
                        "error": f"Invalid sort_by field. Allowed: created_date, -created_date, brand, -brand, vin, -vin, model, -model, year, -year"
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Apply pagination
            paginator = self.pagination_class()
            paginated_vehicles = paginator.paginate_queryset(vehicles, request)
            serializer = VehicleDetailsDashboardSerializer(
                paginated_vehicles, many=True
            )

            # Optional: Add status_counter if needed (e.g., count by fuel_type)
            # status_counter = {
            #     'total_vehicles': vehicles.count(),
            #     'gasoline': vehicles.filter(fuel_type='Gasoline').count(),
            #     'electric': vehicles.filter(fuel_type='Electric').count()
            # }
            # paginator.set_status_counter(status_counter)

            # Return paginated response
            return paginator.get_paginated_response(serializer.data)

        except Dealer.DoesNotExist:
            raise Http404("Dealer not found")
        except Exception as e:
            return Response(
                {"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class DealerVehicleInventoryFileView(APIView):
    permission_classes = [IsDealer]
    pagination_class = SupportTicketPagination

    @swagger_auto_schema(
        tags=["Inventory"],
        responses={
            200: openapi.Response(
                description="Paginated list of uploaded files",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "count": openapi.Schema(
                            type=openapi.TYPE_INTEGER,
                            description="Total number of uploaded files",
                        ),
                        "next": openapi.Schema(
                            type=openapi.TYPE_STRING,
                            description="URL for the next page",
                            nullable=True,
                        ),
                        "previous": openapi.Schema(
                            type=openapi.TYPE_STRING,
                            description="URL for the previous page",
                            nullable=True,
                        ),
                        "results": openapi.Schema(
                            type=openapi.TYPE_ARRAY,
                            items=openapi.Schema(
                                type=openapi.TYPE_OBJECT,
                                properties={
                                    "id": openapi.Schema(
                                        type=openapi.TYPE_INTEGER, description="File ID"
                                    ),
                                    "file_name": openapi.Schema(
                                        type=openapi.TYPE_STRING,
                                        description="Name of the uploaded file",
                                    ),
                                    "created_date": openapi.Schema(
                                        type=openapi.TYPE_STRING,
                                        format="date-time",
                                        description="File upload date",
                                    ),
                                    "is_extracted_to_db": openapi.Schema(
                                        type=openapi.TYPE_BOOLEAN,
                                        description="Whether file data is extracted to database",
                                    ),
                                },
                            ),
                            description="List of uploaded files",
                        ),
                    },
                ),
            ),
            400: openapi.Response(description="Invalid query parameters"),
            404: openapi.Response(description="Dealer not found"),
            500: openapi.Response(description="Internal server error"),
        },
        operation_description="Retrieve paginated list of uploaded files for the authenticated dealer with optional filters, search, and sorting. Search is case-insensitive on file_name. Sorting is supported on file_name, created_date, and is_extracted_to_db.",
        manual_parameters=[
            openapi.Parameter(
                "search",
                openapi.IN_QUERY,
                description="Search files by file_name (case-insensitive)",
                type=openapi.TYPE_STRING,
            ),
            openapi.Parameter(
                "is_extracted_to_db",
                openapi.IN_QUERY,
                description="Filter files by extraction status (true/false)",
                type=openapi.TYPE_STRING,
            ),
            openapi.Parameter(
                "sort_by",
                openapi.IN_QUERY,
                description="Sort files by field (e.g., file_name, -file_name, created_date, -created_date, is_extracted_to_db, -is_extracted_to_db)",
                type=openapi.TYPE_STRING,
            ),
            openapi.Parameter(
                "page",
                openapi.IN_QUERY,
                description="Page number",
                type=openapi.TYPE_INTEGER,
            ),
            openapi.Parameter(
                "page_size",
                openapi.IN_QUERY,
                description="Number of items per page (max 10)",
                type=openapi.TYPE_INTEGER,
            ),
        ],
    )
    def get(self, request):
        try:
            # Verify dealer exists and is linked to the authenticated user
            dealer = Dealer.objects.get(user=request.user)

            # Start with base queryset
            files = DealerVehicleInventoryFile.objects.filter(dealer=dealer)

            # Apply filters
            search = request.query_params.get("search")
            is_extracted_to_db = request.query_params.get("is_extracted_to_db")
            created_at_min = request.query_params.get("created_at_min")
            created_at_max = request.query_params.get("created_at_max")
            sort_by = request.query_params.get(
                "sort_by", "created_date"
            )  # Default sort by created_date

            # Search filter (case-insensitive on file name)
            if search:
                files = files.filter(file__icontains=search)

            # Extraction status filter
            if is_extracted_to_db is not None:
                try:
                    is_extracted = is_extracted_to_db.lower() == "true"
                    files = files.filter(is_extracted_to_db=is_extracted)
                except ValueError:
                    return Response(
                        {"error": "Invalid is_extracted_to_db format (use true/false)"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

            # Sorting
            allowed_sort_fields = ["file", "created_at", "is_extracted_to_db"]
            sort_prefix = ""
            if sort_by.startswith("-"):
                sort_prefix = "-"
                sort_field = sort_by[1:]
            else:
                sort_field = sort_by
            if sort_field == "created_date":
                sort_field = "created_at"
            if sort_field == "file_name":
                sort_field = "file"
            if sort_field in allowed_sort_fields:
                files = files.order_by(f"{sort_prefix}{sort_field}")
            else:
                return Response(
                    {
                        "error": f"Invalid sort_by field. Allowed: file_name, -file_name, created_date, -created_date, is_extracted_to_db, -is_extracted_to_db"
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Apply pagination
            paginator = self.pagination_class()
            paginated_files = paginator.paginate_queryset(files, request)
            serializer = DealerVehicleInventoryFileSerializer(
                paginated_files, many=True, context={"request": request}
            )

            return paginator.get_paginated_response(serializer.data)

        except Dealer.DoesNotExist:
            raise Http404("Dealer not found")
        except Exception as e:
            return Response(
                {"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
