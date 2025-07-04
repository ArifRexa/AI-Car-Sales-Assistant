from django.db.models import Q
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django.core.exceptions import ObjectDoesNotExist
from authentication.models import Customer, Dealer
from dealer_dashboard.constant import MediumChoices
from utils.vehicle_trade_in.agents.trade_in_agent import run_trade_in_agent
from vehicle_trade_in.models import TradeInRequest
from vehicle_trade_in.serializers import (
    TradeInChatRequestSerializer,
    TradeInChatResponseSerializer,
    TradeInRequest,  # noqa: F811
    TradeInRequestSerializer,
)
from rest_framework.pagination import LimitOffsetPagination


class ChatAPIView(APIView):
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        tags=["Vehicle Trade-in"],
        request_body=TradeInChatRequestSerializer,
        responses={
            200: TradeInChatResponseSerializer,
            400: openapi.Response(
                "Invalid input",
                examples={"application/json": {"message": ["This field is required."]}},
            ),
            401: openapi.Response(
                "Authentication required",
                examples={
                    "application/json": {
                        "response": "Please sign in to start the trade-in process."
                    }
                },
            ),
        },
        operation_description="Handles user chat requests for vehicle trade-ins. Requires authentication to proceed.",
    )
    def post(self, request):
        print(
            f"Authenticated user: {request.user}, Is authenticated: {request.user.is_authenticated}"
        )
        serializer = TradeInChatRequestSerializer(data=request.data)
        # user = request.user

        serializer.is_valid(raise_exception=True)
        chat_data = serializer.validated_data
        try:
            dealer = Dealer.objects.get(id=chat_data.get("dealer_id"))
        except Dealer.DoesNotExist:
            return Response({"error": "No dealer found with this id"})
        customer, _ = Customer.objects.get_or_create(email=chat_data.get("email"))

        response = run_trade_in_agent(
            chat_data.get("message"), customer.email, dealer_id=dealer.id
        )
        return Response({"response": response}, status=status.HTTP_200_OK)


class TradeInRequestListAPIView(APIView):
    @swagger_auto_schema(
        tags=["Vehicle Trade-in"],
        manual_parameters=[
            openapi.Parameter(
                "medium",
                openapi.IN_QUERY,
                description="booking medium",
                type=openapi.TYPE_STRING,
                required=False,
                enum=MediumChoices.values,
            ),
            openapi.Parameter(
                "limit",
                openapi.IN_QUERY,
                description="Maximum number of test drives to retrieve per page",
                type=openapi.TYPE_INTEGER,
                required=False,
            ),
            openapi.Parameter(
                "offset",
                openapi.IN_QUERY,
                description="Number of test drives to skip before starting the page",
                type=openapi.TYPE_INTEGER,
                required=False,
            ),
        ],
        responses={200: TradeInRequestSerializer(many=True)},
        operation_description="Retrieve all trade-in requests with user and vehicle details.",
    )
    def get(self, request):
        # medium = request.query_params.get("medium", None)
        # if not medium or medium == MediumChoices.TEXT:
        #     details = TradeInRequest.objects.filter(
        #         Q(dealer = request.user) &
        #         (Q(medium=MediumChoices.TEXT) | Q(medium="") | Q(medium__isnull=True))
        #     )
        # elif medium and medium == MediumChoices.CALL:
        #     details = TradeInRequest.objects.filter(dealer = request.user, medium=MediumChoices.CALL)
        # else:
        #     details = TradeInRequest.objects.filter(dealer = request.user)
        # paginator = LimitOffsetPagination()
        # pagination_data = paginator.paginate_queryset(details, request)
        # serializer = TradeInRequestSerializer(pagination_data, many=True)
        
        # return paginator.get_paginated_response(serializer.data)
        try:
            # Fetch the Dealer instance associated with the authenticated user
            dealer = Dealer.objects.get(user=request.user)
        except ObjectDoesNotExist:
            # Handle case where user is not associated with a Dealer
            return Response(
                {"error": "User is not associated with a dealer account"},
                status=400
            )

        medium = request.query_params.get("medium", None)
        if not medium or medium == MediumChoices.TEXT:
            details = TradeInRequest.objects.filter(
                Q(dealer=dealer) &
                (Q(medium=MediumChoices.TEXT) | Q(medium="") | Q(medium__isnull=True))
            )
        elif medium and medium == MediumChoices.CALL:
            details = TradeInRequest.objects.filter(dealer=dealer, medium=MediumChoices.CALL)
        else:
            details = TradeInRequest.objects.filter(dealer=dealer)

        paginator = LimitOffsetPagination()
        pagination_data = paginator.paginate_queryset(details, request)
        serializer = TradeInRequestSerializer(pagination_data, many=True)
        
        return paginator.get_paginated_response(serializer.data)


class TradeInRequestUpdateView(APIView):
    
    @swagger_auto_schema(
        tags=["Vehicle Trade-in"],
        request_body=TradeInRequestSerializer,
        responses={200: TradeInRequestSerializer()},
    )
    def patch(self, request, pk):
        try:
            # Fetch the Dealer instance associated with the authenticated user
            dealer = Dealer.objects.get(user=request.user)
        except ObjectDoesNotExist:
            # Handle case where user is not associated with a Dealer
            return Response(
                {"error": "User is not associated with a dealer account"},
                status=400
            )
        trade_in = TradeInRequest.objects.filter(dealer=dealer, id=pk)
        if not trade_in.exists():
            return Response(
                {"error": "Trade-in request not found or you do not have permission to update it."},
                status=status.HTTP_404_NOT_FOUND
            )
        instance = trade_in.first()
        serializer = TradeInRequestSerializer(instance, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)