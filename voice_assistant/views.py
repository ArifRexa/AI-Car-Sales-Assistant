import os
from datetime import timedelta
from typing import Sequence
from urllib.parse import quote

import requests
from django.conf import settings
from django.http import HttpResponse, JsonResponse, StreamingHttpResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from geopy.geocoders import Nominatim
from rest_framework import decorators, permissions, status, viewsets
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from twilio.rest import Client
from twilio.twiml.voice_response import VoiceResponse

from authentication.models import TwilioVoiceChoice
from authentication.permissions import IsDealer
from config.settings.base import OPENAI_API_KEY
from dealer_dashboard.models import TalkTimeBalanceType, TalkTimeTransaction
from utils.twilio_number import purchase_nearest_phone_number
from utils.voice_assistant.voice_assistant import NewAICallService
from voice_assistant.models import CallHistory, CallPurpose
from voice_assistant.permissions import (
    CallingLimitExceeded,
    SubscriptionExpired,
    SubscriptionRequired,
)

from . import serializers

protocol = "https://"
ngrok_url = "ec48-45-120-99-225.ngrok-free.app"


@swagger_auto_schema(
    tags=["AI Voice Assistant"],
    method="POST",
)
@csrf_exempt
@api_view(["POST"])
@throttle_classes([ScopedRateThrottle])
def incoming_call(request):
    """Handle incoming call and return TwiML response"""
    request.throttle_scope = "call"
    from_number = request.POST.get("From")
    to_number = request.POST.get("To")

    # INFO: this is random number when call from personal number this time twillo can't give from number
    if not from_number or from_number.upper() in ["ANONYMOUS", "RESTRICTED", "UNKNOWN"]:
        from_number = "+14155551212"  # this just placeholder for url path value

    print("+" * 100)
    print(from_number, to_number)
    call_service = NewAICallService(from_number=from_number, to_number=to_number)
    call_service.init_dealer()
    call_sid = request.POST.get("CallSid")
    voice = call_service.voice

    if call_sid:
        print(f"Incoming call SID: {call_sid}")
        print(request.data.get("Direction"))
        if not CallHistory.objects.filter(call_sid=call_sid).exists():
            CallHistory.objects.create(
                dealer=call_service.dealer,
                call_sid=call_sid,
                call_type="incoming",
                sender_number=request.data.get("From"),
                receiver_number=request.data.get("To"),
                call_at=timezone.now(),
            )

        # Start recording with delay
        # callback_url = f"{protocol}://{ngrok_url}/api/recording-events"
        # print("Call Recording Start")
        # print(callback_url)
        # # Use Django's async_to_sync to call the async method from a sync view
        # async_to_sync(call_service.start_recording)(call_sid, callback_url)

    # Create TwiML response
    host = request.get_host()
    if request.is_secure():
        stream_url = f"wss://{host}/ws/media-stream/{call_sid}/{from_number}/{to_number}?voice={voice}"
        status_callback_url = request.build_absolute_uri("/api/call-status-callback")
    else:
        stream_url = f"wss://{ngrok_url}/ws/media-stream/{call_sid}/{from_number}/{to_number}?voice={voice}"
        status_callback_url = f"https://{ngrok_url}/api/call-status-callback"

    twiml = call_service.generate_twiml_response_and_start_streaming(
        "Hello there! Thank you for calling Car Sales Assistant. Please hold while we connect you with one of our friendly agents.",
        stream_url,
        status_callback_url,
    )

    # client = Client(twilio_account_sid, twilio_auth_token)
    # recording = client.calls(call_sid).recordings.create()

    return HttpResponse(
        twiml,
        content_type="application/xml",
    )


class MakeCall(APIView):
    throttle_scope = "call"
    permission_classes = [
        IsDealer,
        SubscriptionRequired,
        SubscriptionExpired,
        CallingLimitExceeded,
    ]

    @swagger_auto_schema(
        tags=["AI Voice Assistant"],
        request_body=serializers.PhoneNumberInputSerializer,
    )
    def post(self, request):
        return make_call(request)


# @swagger_auto_schema(
#     tags=["AI Voice Assistant"],
#     method="POST",
#     request_body=serializers.PhoneNumberInputSerializer,
# )
def make_call(request):
    dealer = request.user.dealer_details
    number = request.data.get("phone_number")
    if not dealer.twilio_number:
        if number := purchase_nearest_phone_number(
            dealer.user.lat, dealer.user.lng, request
        ):
            dealer.twilio_number = number
            dealer.save()
    call_service = NewAICallService(from_number=dealer.twilio_number, to_number=number)
    call_service.init_dealer()
    if not number:
        return JsonResponse(
            {"error": "Phone number is required"}, status=status.HTTP_400_BAD_REQUEST
        )

    # Set the call handle url. Request from twilio will be send to this link after call received.
    if request.is_secure():
        call_handle_url = request.build_absolute_uri(
            "/api/incoming-call?voice=" + dealer.voice
        )
        status_callback_url = request.build_absolute_uri("/api/call-status-callback")
    else:
        call_handle_url = f"https://{ngrok_url}/api/incoming-call?voice={dealer.voice}"
        status_callback_url = f"https://{ngrok_url}/api/call-status-callback"

    try:
        call_sid = call_service.make_outbound_call(
            number, call_handle_url, status_callback_url
        )

        if call_sid:

            CallHistory.objects.create(
                dealer=dealer,
                call_sid=call_sid,
                call_type="outgoing",
                sender_number=dealer.twilio_number,
                receiver_number=number,
                call_at=timezone.now(),
            )

            return Response({"message": "Call initiated", "call_sid": call_sid})
        return Response({"message": "call not initiated", "call_sid": call_sid})
    except Exception as e:

        return Response({"message": f"Failed to initiate call: {str(e)}"}, status=500)


@csrf_exempt
@api_view(["POST"])
def call_status_callback(request):
    """Handle call status callbacks from Twilio"""
    # Extract call information from the request

    call_sid = request.POST.get("CallSid")
    call_status = request.POST.get("CallStatus")
    print("*" * 100)
    # In Second
    call_duration = request.POST.get("CallDuration")
    if not call_duration or not call_duration:
        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        call = client.calls(call_sid).fetch()

        call_status = call.status
        call_duration = call.duration

    # Change Call status, if call status completed, update the duration.
    try:
        call_obj = CallHistory.objects.get(call_sid=call_sid)

        call_obj.call_status = call_status
        if call_status == "completed":
            call_obj.call_duration = call_duration
        call_obj.save()
        TalkTimeTransaction.objects.update_or_create(
            call_history=call_obj,
            dealer=call_obj.dealer,
            defaults={
                "minutes": timedelta(seconds=int(call_duration)),
                "type": TalkTimeBalanceType.SPEND,
                "description": f"Call with {call_obj.receiver_number} on {call_obj.call_at}",
            },
        )
    except Exception as e:
        print(f"Status Update Weebhook: {str(e)}")

    return JsonResponse(
        {
            "message": "Call status received",
            "CallSid": call_sid,
            "CallStatus": call_status,
        }
    )


@csrf_exempt
def recording_events(request):
    """Webhook for downloading the call recording"""
    print("Recording Downloaded")
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)

    recording_url = request.POST.get("RecordingUrl")
    if recording_url:
        recording_url += ".mp3"
    call_sid = request.POST.get("CallSid")
    recording_sid = request.POST.get("RecordingSid")
    event_type = request.POST.get("RecordingStatus")

    if event_type == "completed" and recording_url and call_sid:
        # Update the call record in the database
        # try:
        #     call_record = CallRecord.objects.get(call_sid=call_sid)
        #     call_record.recording_sid = recording_sid
        #     call_record.recording_url = recording_url
        #     call_record.status = "completed"
        #     call_record.save()
        # except CallRecord.DoesNotExist:
        #     print(f"Call record not found for SID: {call_sid}")

        # Download the recording
        twilio_account_sid = settings.TWILIO_ACCOUNT_SID
        twilio_auth_token = settings.TWILIO_AUTH_TOKEN

        response = requests.get(
            recording_url, auth=(twilio_account_sid, twilio_auth_token)
        )

        # Save Audio mp3 file.
        if response.status_code == 200:
            # Define the path where the file will be saved
            file_path = f"./recordings/{call_sid}.mp3"

            # Create the directory if it doesn't exist
            os.makedirs(os.path.dirname(file_path), exist_ok=True)

            # Save the MP3 file
            with open(file_path, "wb") as file:
                file.write(response.content)

            return JsonResponse({"status": "File Saved"})
        else:
            return JsonResponse({"status": "Failed to download recording"})
    else:
        return JsonResponse({"status": "Recording not completed"})


# Call forwarding
@csrf_exempt
def forward_call_to_human(request, number):
    number_list = number.split(",")
    response = VoiceResponse()
    parse_number = quote(number)
    response.dial(
        number=number_list[0],
        action=f"/api/handle-busy-call/{parse_number}?index=1",
        caller_id=request.POST.get("From"),
    )
    return HttpResponse(content=str(response), content_type="text/xml")


@csrf_exempt
def handle_busy_call(request, number):
    dial_status = request.POST.get("DialCallStatus")
    index = int(request.GET.get("index", 0))
    voice = request.GET.get("voice", "shimmer")
    numbers_to_call = number.split(",")
    response = VoiceResponse()
    if dial_status in ["completed", "answered"]:
        return HttpResponse(content=str(response), content_type="text/xml", status=200)
    elif index < len(numbers_to_call):
        url_parse_number = quote(number)

        next_index = index + 1
        response.dial(
            numbers_to_call[index],
            action=f"/api/handle-busy-call/{url_parse_number}?index={next_index}&voice={voice}",
            method="POST",
        )
        return HttpResponse(str(response), content_type="text/xml")
    else:
        response.say(
            "All our representatives are currently busy. Please try again later.",
            voice=voice,
        )
        return HttpResponse(str(response), content_type="text/xml")


class TwilioNumberViewSet(viewsets.GenericViewSet):
    permission_classes = [
        permissions.IsAuthenticated,
        IsDealer,
        SubscriptionRequired,
        SubscriptionExpired,
    ]
    queryset = None
    pagination_class = None
    client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)

    def get_country_code(self, latitude, longitude) -> str | None:
        geolocator = Nominatim(user_agent="my_geocoder")
        coordinates = f"{latitude}, {longitude}"
        location = geolocator.reverse(coordinates, exactly_one=True)
        if location and location.raw and "address" in location.raw:
            address = location.raw["address"]
            return address.get("country_code")
        return None

    def get_available_phone_number(self, country_code: str = "US") -> Sequence[str]:
        numbers = self.client.available_phone_numbers(country_code).local.list()
        return {number.phone_number for number in numbers}

    def purchase_phone_number(self, phone_number: str, voice: str = "shimmer") -> None:
        voice_response_path = "api/incoming-call?voice=" + voice
        host_name = self.request.build_absolute_uri("/")
        voice_url = f"{host_name}{voice_response_path}"
        try:
            self.client.incoming_phone_numbers.create(
                phone_number=phone_number, voice_url=voice_url, voice_method="POST"
            )
            return True
        except Exception as e:
            print(f"Error purchasing phone number: {e}")
            return False

    @swagger_auto_schema(
        tags=["AI Voice Assistant"],
        manual_parameters=[
            openapi.Parameter(
                "latitude",
                openapi.IN_QUERY,
                description="Latitude",
                type=openapi.TYPE_STRING,
            ),
            openapi.Parameter(
                "longitude",
                openapi.IN_QUERY,
                description="Longitude",
                type=openapi.TYPE_STRING,
            ),
        ],
        responses={
            200: openapi.Schema(
                type=openapi.TYPE_ARRAY,
                items=openapi.Schema(type=openapi.TYPE_STRING),
            ),
            400: openapi.Response("Bad Request"),
            500: openapi.Response("Server error"),
        },
    )
    @decorators.action(
        detail=False, methods=["get"], url_path="available-twilio-numbers"
    )
    def get_available_twilio_phone_number(self, request):

        data = request.query_params
        if data:
            country_code = self.get_country_code(
                data.get("latitude"), data.get("longitude")
            )
        else:
            country_code = "CA"
        iso_country_code = country_code.upper()
        try:
            TWILIO_AVAILABLE_NUMBERS = self.get_available_phone_number(iso_country_code)
            return Response(TWILIO_AVAILABLE_NUMBERS)
        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(
        tags=["AI Voice Assistant"],
        request_body=serializers.TwilioNumberBuySerializer,
    )
    @decorators.action(detail=False, methods=["POST"], url_path="buy-twilio-numbers")
    def buy_available_twilio_phone_number(self, request):

        serializer = serializers.TwilioNumberBuySerializer(
            instance=request.user.dealer_details, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)

        try:
            serializer.save()
            phone_number = serializer.validated_data["twilio_number"]
            voice = serializer.validated_data["voice"]
            is_buy = self.purchase_phone_number(phone_number=phone_number, voice=voice)
            if is_buy:
                return Response(
                    {"detail": "Number Purchased", "phone_number": phone_number},
                    status=status.HTTP_200_OK,
                )
            return Response(
                {"detail": "Number Not Purchased"}, status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(
        tags=["AI Voice Assistant"],
        request_body=serializers.TwilioNumberVerifyCodeSendSerializer,
    )
    @decorators.action(
        detail=False, methods=["POST"], url_path="send-twilio-number-verify-code"
    )
    def send_twilio_number_verify_code(self, request):
        sms_service_sid = settings.TWILIO_SMS_SERVICE_SID
        serializer = serializers.TwilioNumberVerifyCodeSendSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            data = serializer.validated_data
            verification = self.client.verify.services(
                sms_service_sid
            ).verifications.create(to=data["phone_number"], channel="sms")
            return Response(
                {
                    "detail": "Code Sent",
                    "phone_number": verification.to,
                    "status": verification.status,
                },
                status=status.HTTP_200_OK,
            )
        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(
        tags=["AI Voice Assistant"],
        request_body=serializers.TwilioNumberCodeVerifySerializer,
    )
    @decorators.action(
        detail=False, methods=["POST"], url_path="verify-twilio-number-code"
    )
    def verify_twilio_number_code(self, request):
        sms_service_sid = settings.TWILIO_SMS_SERVICE_SID
        serializer = serializers.TwilioNumberCodeVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            data = serializer.validated_data
            verification_check = self.client.verify.services(
                sms_service_sid
            ).verification_checks.create(to=data["phone_number"], code=data["code"])
            return Response(
                {"detail": verification_check.status}, status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class CallHistoryViewSet(viewsets.ModelViewSet):
    # queryset = CallHistory.objects.all().select_related("dealer")
    serializer_class = serializers.CallPurposeSerializer
    http_method_names = ["get"]

    def get_queryset(self):
        if self.request.user.is_authenticated:
            qs = CallPurpose.objects.filter(
                call__dealer=self.request.user.dealer_details
            ).select_related("call__dealer", "call")
        else:
            qs = CallPurpose.objects.none()
        if self.request.query_params:
            call_purpose = self.request.query_params.get("call_purpose")
            if call_purpose:
                qs = qs.filter(purpose=call_purpose)
        return qs

    @swagger_auto_schema(
        tags=["AI Voice Assistant"],
        manual_parameters=[
            openapi.Parameter(
                "call_purpose",
                openapi.IN_QUERY,
                description="Call purpose",
                type=openapi.TYPE_STRING,
                enum=[
                    "test_drive",
                    "technical_assistance",
                    "trade_in",
                    "general_inquiry",
                ],
            ),
        ],
        responses={
            200: serializers.CallPurposeSerializer,
            401: openapi.Response("Unauthorized"),
            403: openapi.Response("Forbidden"),
            500: openapi.Response("Server error"),
        },
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["AI Voice Assistant"],
        manual_parameters=[
            openapi.Parameter(
                "call_purpose",
                openapi.IN_QUERY,
                description="Call purpose",
                type=openapi.TYPE_STRING,
                enum=[
                    "test_drive",
                    "technical_assistance",
                    "trade_in",
                    "general_inquiry",
                ],
            ),
        ],
        responses={
            200: serializers.CallHistorySerializer,
            401: openapi.Response("Unauthorized"),
            403: openapi.Response("Forbidden"),
            500: openapi.Response("Server error"),
        },
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)


@swagger_auto_schema(
    tags=["AI Voice Assistant"],
    method="GET",
    manual_parameters=[
        openapi.Parameter(
            "voice",
            openapi.IN_QUERY,
            description="Voice",
            type=openapi.TYPE_STRING,
            enum=list(TwilioVoiceChoice.values),
        ),
    ],
)
@api_view(["GET"])
def stream_voice(request):
    voice = request.GET.get("voice", "echo")
    text = "Hello, I am an AI voice assistant for car sales services"
    url = "https://api.openai.com/v1/audio/speech"
    voices = list(TwilioVoiceChoice.values)
    if voice not in voices:
        return Response({"detail": "Invalid voice"}, status=status.HTTP_400_BAD_REQUEST)
    headers = {"Authorization": f"Bearer {OPENAI_API_KEY}"}
    data = {"model": "tts-1", "voice": voice, "input": text, "response_format": "mp3"}

    resp = requests.post(url, headers=headers, json=data, stream=True)
    if resp.status_code != 200:
        return StreamingHttpResponse(
            resp.raw, status=resp.status_code, content_type="application/json"
        )

    def generate():
        for chunk in resp.iter_content(chunk_size=4096):
            yield chunk

    return StreamingHttpResponse(generate(), content_type="audio/mpeg")

    def generate():
        for chunk in resp.iter_content(chunk_size=4096):
            yield chunk

    return StreamingHttpResponse(generate(), content_type="audio/mpeg")
