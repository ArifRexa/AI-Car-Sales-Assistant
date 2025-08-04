# # talk_to_human/views.py
from django.core.exceptions import ObjectDoesNotExist
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import status
from rest_framework.pagination import LimitOffsetPagination
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db.models import Prefetch
from authentication.models import Dealer
from authentication.permissions import IsDealer
from utils.talk_to_human.agents.talk_to_human_agent import run_talk_to_human_agent

from .models import Department, DepartmentEmployee, TalkToHumanBookings
from .serializers import (
    ChatRequestSerializer,
    DepartmentEmployeeSerializer,
    DepartmentSerializer,
    TalkToHumanBookingsSerializer,
    TalkToHumanBookingsUpdateSerializer,
)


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
                        "response": openapi.Schema(
                            type=openapi.TYPE_STRING,
                            description="Agent's response message",
                        )
                    },
                ),
            ),
            400: openapi.Response(
                description="Bad request due to invalid input or dealer not found",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "error": openapi.Schema(
                            type=openapi.TYPE_STRING, description="Error message"
                        )
                    },
                ),
            ),
        },
        tags=["Talk to Human"],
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
                if (
                    dealer_id != 0
                ):  # Allow dealer_id=0 to proceed and be handled by agent
                    Dealer.objects.get(id=dealer_id)
            except ObjectDoesNotExist:
                return Response(
                    {"error": f"Dealer with ID {dealer_id} not found."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            print(
                f"ChatAPIView: message={message}, email={customer_email}, dealer_id={dealer_id}"
            )
            response = run_talk_to_human_agent(
                message, email=customer_email, dealer_id=dealer_id
            )
            return Response({"response": response}, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class TalkToHumanBookingsListAPIView(APIView):
    permission_classes = [IsDealer]

    @swagger_auto_schema(
        tags=["Talk to Human"],
        responses={200: TalkToHumanBookingsSerializer(many=True)},
        operation_description="Retrieve call logs for a specific dealer by dealer_id, with optional sorting by preferred_date_time or created_at.",
        manual_parameters=[
            openapi.Parameter(
                "dealer_id",
                openapi.IN_QUERY,
                description="Dealer ID",
                type=openapi.TYPE_STRING,
            ),
            openapi.Parameter(
                "sort_by",
                openapi.IN_QUERY,
                description="Sort by field (preferred_date_time or created_at)",
                type=openapi.TYPE_STRING,
                enum=["preferred_date_time", "created_at"],
            ),
            openapi.Parameter(
                "order",
                openapi.IN_QUERY,
                description="Sort order (asc or desc)",
                type=openapi.TYPE_STRING,
                enum=["asc", "desc"],
            ),
            openapi.Parameter(
                "preferred_date_time",
                openapi.IN_QUERY,
                description="Filter by preferred_date_time datetime format should be iso (YYYY-MM-DDTHH:MM:SS)",
                type=openapi.FORMAT_DATETIME,
            ),
            openapi.Parameter(
                "limit",
                openapi.IN_QUERY,
                description="Maximum number of call logs to retrieve per page",
                type=openapi.TYPE_INTEGER,
                required=False,
            ),
            openapi.Parameter(
                "offset",
                openapi.IN_QUERY,
                description="Number of call logs to skip before starting the page",
                type=openapi.TYPE_INTEGER,
                required=False,
            ),
        ],
    )
    def get(self, request):
        dealer_id = Dealer.objects.get(user=request.user).id
        sort_by = request.query_params.get(
            "sort_by", "created_at"
        )  # Default to created_at
        order = request.query_params.get("order", "desc")  # Default to descending
        preferred_date_time = request.query_params.get("preferred_date_time", None)
        # Validate sort_by parameter
        valid_sort_fields = ["preferred_date_time", "created_at"]
        if sort_by not in valid_sort_fields:
            return Response(
                {
                    "error": f"Invalid sort_by field. Must be one of {valid_sort_fields}."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Validate order parameter
        if order not in ["asc", "desc"]:
            return Response(
                {"error": "Invalid order. Must be 'asc' or 'desc'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            # Filter by dealer_id (assuming dealer_id is the UUID of the User)
            call_logs = TalkToHumanBookings.objects.filter(dealer_id=dealer_id)
            if preferred_date_time:
                call_logs = call_logs.filter(
                    preferred_date_time__gte=preferred_date_time
                )
            # Apply sorting
            sort_field = sort_by
            if order == "desc":
                sort_field = f"-{sort_by}"  # Add minus sign for descending order
            call_logs = call_logs.order_by(sort_field)

        except ValueError:
            return Response(
                {"error": "Invalid dealer_id format."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        paginator = LimitOffsetPagination()
        pagination_data = paginator.paginate_queryset(call_logs, request)
        serializer = TalkToHumanBookingsSerializer(pagination_data, many=True)
        return paginator.get_paginated_response(serializer.data)


class TalkToHumanBookingsUpdateView(APIView):
    permission_classes = [IsDealer]

    @swagger_auto_schema(
        tags=["Talk to Human"],
        operation_summary="Update is_talked status for a TalkToHuman booking",
        operation_description="Updates the is_talked status of a specific TalkToHumanBookings instance for the authenticated dealer.",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                "is_talked": openapi.Schema(
                    type=openapi.TYPE_BOOLEAN,
                    description="Whether the customer has been talked to",
                ),
            },
            required=["is_talked"],
        ),
        responses={
            200: openapi.Response(
                description="Successfully updated the booking",
                schema=TalkToHumanBookingsUpdateSerializer(),
            ),
            400: openapi.Response(
                description="Invalid input data",
                examples={
                    "application/json": {
                        "status": "error",
                        "message": "Invalid input data",
                    }
                },
            ),
            403: openapi.Response(
                description="Permission denied",
                examples={
                    "application/json": {
                        "status": "error",
                        "message": "You do not have permission to update this booking",
                    }
                },
            ),
            404: openapi.Response(
                description="Booking not found",
                examples={
                    "application/json": {
                        "status": "error",
                        "message": "Booking not found",
                    }
                },
            ),
            500: openapi.Response(
                description="Internal server error",
                examples={
                    "application/json": {
                        "status": "error",
                        "message": "An unexpected error occurred",
                    }
                },
            ),
        },
        security=[{"Bearer": []}],
    )
    def patch(self, request, pk):
        try:
            # Fetch the booking
            booking = TalkToHumanBookings.objects.get(pk=pk)

            # Serialize and validate the input data
            serializer = TalkToHumanBookingsUpdateSerializer(
                booking, data=request.data, partial=True
            )
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data, status=status.HTTP_200_OK)
            return Response(
                {"status": "error", "message": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        except TalkToHumanBookings.DoesNotExist:
            return Response(
                {"status": "error", "message": "Booking not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        except Exception as e:
            return Response(
                {
                    "status": "error",
                    "message": f"An unexpected error occurred: {str(e)}",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class DepartmentListCreateView(APIView):
    permission_classes = [IsDealer]

    @swagger_auto_schema(
        tags=["Talk to Human"],
        operation_summary="List Departments",
        operation_description="List all departments for the authenticated dealer, including their employees.",
        responses={
            200: DepartmentSerializer(many=True),
            403: openapi.Response(
                "Forbidden",
                examples={
                    "application/json": {"status": "error", "message": "Not a dealer"}
                },
            ),
            401: openapi.Response(
                "Unauthorized",
                examples={"application/json": {"detail": "Authentication required"}},
            ),
        },
        security=[{"Bearer": []}],
    )
    def get(self, request):
        try:
            departments = Department.objects.filter(
                dealer__user=request.user
            ).prefetch_related("employees")
            serializer = DepartmentSerializer(
                departments, many=True, context={"request": request}
            )
            return Response(
                {
                    "status": "success",
                    "data": serializer.data,
                    "count": len(serializer.data),
                },
                status=status.HTTP_200_OK,
            )
        except Exception as e:
            return Response(
                {"status": "error", "message": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @swagger_auto_schema(
        tags=["Talk to Human"],
        operation_summary="Create Department",
        operation_description="Create a new department for the dealer's dealership, optionally including employees.",
        request_body=DepartmentSerializer,
        responses={
            201: DepartmentSerializer,
            400: openapi.Response(
                "Invalid input",
                examples={
                    "application/json": {"status": "error", "message": "Invalid data"}
                },
            ),
            403: openapi.Response(
                "Forbidden",
                examples={
                    "application/json": {"status": "error", "message": "Not a dealer"}
                },
            ),
            401: openapi.Response(
                "Unauthorized",
                examples={"application/json": {"detail": "Authentication required"}},
            ),
        },
        security=[{"Bearer": []}],
    )
    def post(self, request):
        try:
            dealer = Dealer.objects.filter(user=request.user).first()
            if not dealer:
                return Response(
                    {"status": "error", "message": "Dealer profile not found"},
                    status=status.HTTP_403_FORBIDDEN,
                )

            # Add dealer to request data
            data = request.data.copy()  # Create a mutable copy of request.data
            data["dealer"] = dealer.id  # Add dealer ID to the data

            serializer = DepartmentSerializer(data=data, context={"request": request})
            if serializer.is_valid():
                serializer.save(dealer=dealer)
                return Response(
                    {"status": "success", "data": serializer.data},
                    status=status.HTTP_201_CREATED,
                )
            return Response(
                {"status": "error", "message": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as e:
            return Response(
                {"status": "error", "message": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class DepartmentDetailView(APIView):
    permission_classes = [IsDealer]

    @swagger_auto_schema(
        tags=["Talk to Human"],
        operation_summary="Retrieve Department",
        operation_description="Retrieve a department by ID, including its employees.",
        manual_parameters=[
            openapi.Parameter(
                "id",
                openapi.IN_PATH,
                description="Department ID",
                type=openapi.TYPE_INTEGER,
                required=True,
            ),
        ],
        responses={
            200: DepartmentSerializer,
            403: openapi.Response(
                "Forbidden",
                examples={
                    "application/json": {"status": "error", "message": "Not a dealer"}
                },
            ),
            404: openapi.Response(
                "Not found",
                examples={
                    "application/json": {
                        "status": "error",
                        "message": "Department not found",
                    }
                },
            ),
            401: openapi.Response(
                "Unauthorized",
                examples={"application/json": {"detail": "Authentication required"}},
            ),
        },
        security=[{"Bearer": []}],
    )
    def get(self, request, id):
        try:
            department = (
                Department.objects.filter(id=id, dealer__user=request.user)
                .prefetch_related(
                    Prefetch(
                        "employees",
                        queryset=DepartmentEmployee.objects.order_by("name")  # Assuming 'name' is the field to sort by
                    )
                )
                .first()
            )
            if not department:
                return Response(
                    {"status": "error", "message": "Department not found"},
                    status=status.HTTP_404_NOT_FOUND,
                )
            serializer = DepartmentSerializer(department)
            return Response(
                {"status": "success", "data": serializer.data},
                status=status.HTTP_200_OK,
            )
        except Exception as e:
            return Response(
                {"status": "error", "message": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @swagger_auto_schema(
        tags=["Talk to Human"],
        operation_summary="Update Department",
        operation_description="Update a department by ID, optionally including employees.",
        manual_parameters=[
            openapi.Parameter(
                "id",
                openapi.IN_PATH,
                description="Department ID",
                type=openapi.TYPE_INTEGER,
                required=True,
            ),
        ],
        request_body=DepartmentSerializer,
        responses={
            200: DepartmentSerializer,
            400: openapi.Response(
                "Invalid input",
                examples={
                    "application/json": {"status": "error", "message": "Invalid data"}
                },
            ),
            403: openapi.Response(
                "Forbidden",
                examples={
                    "application/json": {"status": "error", "message": "Not a dealer"}
                },
            ),
            404: openapi.Response(
                "Not found",
                examples={
                    "application/json": {
                        "status": "error",
                        "message": "Department not found",
                    }
                },
            ),
            401: openapi.Response(
                "Unauthorized",
                examples={"application/json": {"detail": "Authentication required"}},
            ),
        },
        security=[{"Bearer": []}],
    )
    def patch(self, request, id):
        try:
            department = Department.objects.filter(
                id=id, dealer__user=request.user
            ).first()
            if not department:
                return Response(
                    {"status": "error", "message": "Department not found"},
                    status=status.HTTP_404_NOT_FOUND,
                )
            serializer = DepartmentSerializer(
                department, data=request.data, partial=True
            )
            if serializer.is_valid():
                serializer.save()
                return Response(
                    {"status": "success", "data": serializer.data},
                    status=status.HTTP_200_OK,
                )
            return Response(
                {"status": "error", "message": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as e:
            return Response(
                {"status": "error", "message": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @swagger_auto_schema(
        tags=["Talk to Human"],
        operation_summary="Delete Department",
        operation_description="Delete a department by ID, including its employees.",
        manual_parameters=[
            openapi.Parameter(
                "id",
                openapi.IN_PATH,
                description="Department ID",
                type=openapi.TYPE_INTEGER,
                required=True,
            ),
        ],
        responses={
            204: openapi.Response("Deleted successfully"),
            403: openapi.Response(
                "Forbidden",
                examples={
                    "application/json": {"status": "error", "message": "Not a dealer"}
                },
            ),
            404: openapi.Response(
                "Not found",
                examples={
                    "application/json": {
                        "status": "error",
                        "message": "Department not found",
                    }
                },
            ),
            401: openapi.Response(
                "Unauthorized",
                examples={"application/json": {"detail": "Authentication required"}},
            ),
        },
        security=[{"Bearer": []}],
    )
    def delete(self, request, id):
        try:
            department = Department.objects.filter(
                id=id, dealer__user=request.user
            ).first()
            if not department:
                return Response(
                    {"status": "error", "message": "Department not found"},
                    status=status.HTTP_404_NOT_FOUND,
                )
            department.delete()  # This will also delete related employees due to on_delete=CASCADE
            return Response(
                {"status": "success", "message": "Department deleted successfully"},
                status=status.HTTP_204_NO_CONTENT,
            )
        except Exception as e:
            return Response(
                {"status": "error", "message": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


# class DepartmentEmployeeCreateView(APIView):
#     permission_classes = [IsDealer]

#     @swagger_auto_schema(
#         tags=["Talk to Human"],
#         operation_summary="Add Employee to Department",
#         operation_description="Add a new employee to a department specified by ID. Requires name, routing_type, and phone_number in the request body.",
#         manual_parameters=[
#             openapi.Parameter(
#                 "department_id",
#                 openapi.IN_PATH,
#                 description="Department ID",
#                 type=openapi.TYPE_INTEGER,
#                 required=True,
#             ),
#         ],
#         request_body=DepartmentEmployeeSerializer,
#         responses={
#             201: DepartmentEmployeeSerializer,
#             400: openapi.Response(
#                 "Invalid input",
#                 examples={
#                     "application/json": {
#                         "status": "error",
#                         "message": {
#                             "name": ["This field is required."],
#                             "phone_number": [
#                                 "Invalid phone number format. Must be 10-15 digits, optionally starting with '+'."
#                             ],
#                         },
#                     }
#                 },
#             ),
#             403: openapi.Response(
#                 "Forbidden",
#                 examples={
#                     "application/json": {"status": "error", "message": "Not a dealer"}
#                 },
#             ),
#             404: openapi.Response(
#                 "Not found",
#                 examples={
#                     "application/json": {
#                         "status": "error",
#                         "message": "Department not found",
#                     }
#                 },
#             ),
#             401: openapi.Response(
#                 "Unauthorized",
#                 examples={"application/json": {"detail": "Authentication required"}},
#             ),
#         },
#         security=[{"Bearer": []}],
#     )
#     def post(self, request, department_id):
#         try:
#             department = Department.objects.filter(
#                 id=department_id, dealer__user=request.user
#             ).first()
#             if not department:
#                 return Response(
#                     {"status": "error", "message": "Department not found"},
#                     status=status.HTTP_404_NOT_FOUND,
#                 )

#             serializer = DepartmentEmployeeSerializer(
#                 data=request.data, context={"department": department}
#             )
#             if serializer.is_valid():
#                 serializer.save(department=department)
#                 return Response(
#                     {"status": "success", "data": serializer.data},
#                     status=status.HTTP_201_CREATED,
#                 )
#             return Response(
#                 {"status": "error", "message": serializer.errors},
#                 status=status.HTTP_400_BAD_REQUEST,
#             )
#         except Exception as e:
#             return Response(
#                 {"status": "error", "message": str(e)},
#                 status=status.HTTP_500_INTERNAL_SERVER_ERROR,
#             )

class DepartmentEmployeeCreateView(APIView):
    permission_classes = [IsDealer]

    @swagger_auto_schema(
        tags=["Talk to Human"],
        operation_summary="Add Employee to Department",
        operation_description="Add a new employee to a department specified by ID. Requires name, routing_type, and phone_number in the request body. Non-enterprise dealers are limited to 5 employees across all departments.",
        manual_parameters=[
            openapi.Parameter(
                "department_id",
                openapi.IN_PATH,
                description="Department ID",
                type=openapi.TYPE_INTEGER,
                required=True,
            ),
        ],
        request_body=DepartmentEmployeeSerializer,
        responses={
            201: DepartmentEmployeeSerializer,
            400: openapi.Response(
                "Invalid input or employee limit reached",
                examples={
                    "application/json": {
                        "status": "error",
                        "message": {
                            "employees": "Non-enterprise dealers cannot have more than 5 employees."
                        },
                    }
                },
            ),
            403: openapi.Response(
                "Forbidden",
                examples={
                    "application/json": {"status": "error", "message": "Not a dealer"}
                },
            ),
            404: openapi.Response(
                "Not found",
                examples={
                    "application/json": {
                        "status": "error",
                        "message": "Department not found",
                    }
                },
            ),
            401: openapi.Response(
                "Unauthorized",
                examples={"application/json": {"detail": "Authentication required"}},
            ),
        },
        security=[{"Bearer": []}],
    )
    def post(self, request, department_id):
        try:
            dealer = Dealer.objects.filter(user=request.user).first()
            if not dealer:
                return Response(
                    {"status": "error", "message": "Dealer profile not found"},
                    status=status.HTTP_403_FORBIDDEN,
                )

            department = Department.objects.filter(
                id=department_id, dealer=dealer
            ).first()
            if not department:
                return Response(
                    {"status": "error", "message": "Department not found"},
                    status=status.HTTP_404_NOT_FOUND,
                )

            # Check subscription and employee limit
            subscription = dealer.active_subscription
            if not subscription:
                return Response(
                    {"status": "error", "message": "No active subscription found"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if dealer.subscription_type != "enterprise":
                existing_employees_count = DepartmentEmployee.objects.filter(
                    department__dealer=dealer
                ).count()
                if existing_employees_count >= 5:
                    return Response(
                        {
                            "status": "error",
                            "message": {
                                "employees": f"Non-enterprise dealers cannot have more than 5 employees. Current total: {existing_employees_count}."
                            },
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

            serializer = DepartmentEmployeeSerializer(
                data=request.data, context={"department": department}
            )
            if serializer.is_valid():
                serializer.save(department=department)
                return Response(
                    {"status": "success", "data": serializer.data},
                    status=status.HTTP_201_CREATED,
                )
            return Response(
                {"status": "error", "message": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as e:
            return Response(
                {"status": "error", "message": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )




class DepartmentEmployeeDetailView(APIView):
    permission_classes = [IsDealer]

    @swagger_auto_schema(
        tags=["Talk to Human"],
        operation_summary="Update Employee",
        operation_description="Update an employee by ID within a department.",
        manual_parameters=[
            openapi.Parameter(
                "department_id",
                openapi.IN_PATH,
                description="Department ID",
                type=openapi.TYPE_INTEGER,
                required=True,
            ),
            openapi.Parameter(
                "employee_id",
                openapi.IN_PATH,
                description="Employee ID",
                type=openapi.TYPE_INTEGER,
                required=True,
            ),
        ],
        request_body=DepartmentEmployeeSerializer,
        responses={
            200: DepartmentEmployeeSerializer,
            400: openapi.Response(
                "Invalid input",
                examples={
                    "application/json": {"status": "error", "message": "Invalid data"}
                },
            ),
            403: openapi.Response(
                "Forbidden",
                examples={
                    "application/json": {"status": "error", "message": "Not a dealer"}
                },
            ),
            404: openapi.Response(
                "Not found",
                examples={
                    "application/json": {
                        "status": "error",
                        "message": "Department or employee not found",
                    }
                },
            ),
            401: openapi.Response(
                "Unauthorized",
                examples={"application/json": {"detail": "Authentication required"}},
            ),
        },
        security=[{"Bearer": []}],
    )
    def patch(self, request, department_id, employee_id):
        try:
            department = Department.objects.filter(
                id=department_id, dealer__user=request.user
            ).first()
            if not department:
                return Response(
                    {"status": "error", "message": "Department not found"},
                    status=status.HTTP_404_NOT_FOUND,
                )

            employee = DepartmentEmployee.objects.filter(
                id=employee_id, department=department
            ).first()
            if not employee:
                return Response(
                    {"status": "error", "message": "Employee not found"},
                    status=status.HTTP_404_NOT_FOUND,
                )

            serializer = DepartmentEmployeeSerializer(
                employee,
                data=request.data,
                partial=True,
                context={"department": department},
            )
            if serializer.is_valid():
                serializer.save()
                return Response(
                    {"status": "success", "data": serializer.data},
                    status=status.HTTP_200_OK,
                )
            return Response(
                {"status": "error", "message": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as e:
            return Response(
                {"status": "error", "message": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @swagger_auto_schema(
        tags=["Talk to Human"],
        operation_summary="Delete Employee",
        operation_description="Delete an employee by ID within a department.",
        manual_parameters=[
            openapi.Parameter(
                "department_id",
                openapi.IN_PATH,
                description="Department ID",
                type=openapi.TYPE_INTEGER,
                required=True,
            ),
            openapi.Parameter(
                "employee_id",
                openapi.IN_PATH,
                description="Employee ID",
                type=openapi.TYPE_INTEGER,
                required=True,
            ),
        ],
        responses={
            204: openapi.Response("Deleted successfully"),
            403: openapi.Response(
                "Forbidden",
                examples={
                    "application/json": {"status": "error", "message": "Not a dealer"}
                },
            ),
            404: openapi.Response(
                "Not found",
                examples={
                    "application/json": {
                        "status": "error",
                        "message": "Department or employee not found",
                    }
                },
            ),
            401: openapi.Response(
                "Unauthorized",
                examples={"application/json": {"detail": "Authentication required"}},
            ),
        },
        security=[{"Bearer": []}],
    )
    def delete(self, request, department_id, employee_id):
        try:
            department = Department.objects.filter(
                id=department_id, dealer__user=request.user
            ).first()
            if not department:
                return Response(
                    {"status": "error", "message": "Department not found"},
                    status=status.HTTP_404_NOT_FOUND,
                )

            employee = DepartmentEmployee.objects.filter(
                id=employee_id, department=department
            ).first()
            if not employee:
                return Response(
                    {"status": "error", "message": "Employee not found"},
                    status=status.HTTP_404_NOT_FOUND,
                )

            employee.delete()
            return Response(
                {"status": "success", "message": "Employee deleted successfully"},
                status=status.HTTP_204_NO_CONTENT,
            )
        except Exception as e:
            return Response(
                {"status": "error", "message": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
