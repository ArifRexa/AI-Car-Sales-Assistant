from rest_framework.response import Response
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt

from utils.voice_assistant.voice_assistant import AICallService
from rest_framework.decorators import api_view
from drf_yasg.utils import swagger_auto_schema
from . import serializers
from rest_framework import status
from asgiref.sync import async_to_sync
import requests
import os
from django.conf import settings
from twilio.rest import Client
from voice_assistant.models import CallHistory
from django.utils import timezone
from twilio.twiml.voice_response import VoiceResponse, Connect, Dial


protocol = "https://"
ngrok_url = "c8f1-45-120-99-224.ngrok-free.app"


@csrf_exempt
@api_view(["POST"])
def incoming_call(request):
    print(request.data)
    print(request.data.get("Direction"))
    """Handle incoming call and return TwiML response"""
    call_service = AICallService()
    call_sid = request.POST.get("CallSid")

    if call_sid:
        print(f"Incoming call SID: {call_sid}")
        print(request.data.get("Direction"))
        # print()
        # print()

        ## if exists in database,it is a outgoing call
        ## So create in database, if not exist.
        if not CallHistory.objects.filter(call_sid=call_sid).exists():
            CallHistory.objects.create(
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
    stream_url = f"wss://{ngrok_url}/ws/media-stream/{call_sid}"

    twiml = call_service.generate_twiml_response_and_start_streaming(
        "Welcome to Mediusware, Please wait for a moment, You are connecting to the AI Agent.",
        stream_url,
    )

    # client = Client(twilio_account_sid, twilio_auth_token)
    # recording = client.calls(call_sid).recordings.create()

    return HttpResponse(
        twiml,
        content_type="application/xml",
    )


@swagger_auto_schema(
    tags=["AI Voice Assistant"],
    method="POST",
    request_body=serializers.PhoneNumberInputSerializer,
)
@api_view(["POST"])
def make_call(request):
    print(request.data)
    call_service = AICallService()
    number = request.data.get("phone_number")

    if not number:
        return JsonResponse(
            {"error": "Phone number is required"}, status=status.HTTP_400_BAD_REQUEST
        )

    # Set the call handle url. Request from twilio will be send to this link after call received.
    call_handle_url = f"{protocol}{ngrok_url}/api/incoming-call"
    status_callback_url = f"{protocol}{ngrok_url}/api/call-status-callback"

    try:
        call_sid = call_service.make_outbound_call(
            number, call_handle_url, status_callback_url
        )

        if call_sid:
            # Store call record in database optional.
            # CallRecord.objects.create(
            #     call_sid=call_sid, phone_number=number, status="outgoing"
            # )

            # Create Call History
            sender_number = settings.TWILIO_PHONE_NUMBER
            CallHistory.objects.create(
                call_sid=call_sid,
                call_type="outgoing",
                sender_number=sender_number,
                receiver_number=number,
                call_at=timezone.now(),
            )

            return Response({"message": "Call initiated", "call_sid": call_sid})
    except Exception as e:
        return Response({"message": f"Failed to initiate call: {str(e)}"}, status=500)


@csrf_exempt
@api_view(["POST"])
def call_status_callback(request):
    """Handle call status callbacks from Twilio"""
    # Extract call information from the request
    call_sid = request.POST.get("CallSid")
    call_status = request.POST.get("CallStatus")

    # In Second
    call_duration = request.POST.get("CallDuration")

    # Log the status update (for debugging)
    print(f"Call status update - SID: {call_sid}, Status: {call_status}")

    # Change Call status, if call status completed, update the duration.
    try:
        call_obj = CallHistory.objects.get(call_sid=call_sid)

        call_obj.call_status = call_status
        if call_status == "completed":
            call_obj.call_duration = call_duration
        call_obj.save()
    except Exception as e:
        print(f"Status Update Weebhook: {str(e)}")

    return JsonResponse(
        {
            "message": "Call status received",
            "CallSid": call_sid,
            "CallStatus": call_status,
        }
    )

    # Store the information in your database
    # This assumes you have a CallRecord model set up
    # try:
    #     # call_record = CallRecord.objects.get(call_sid=call_sid)
    #     # call_record.status = call_status

    #     # Store duration if call is completed
    #     if call_status == "completed":
    #         call_record.duration = call_duration

    #     call_record.save()

    #     return HttpResponse(status=200)
    # except CallRecord.DoesNotExist:
    #     # Create a new record if it doesn't exist
    #     CallRecord.objects.create(
    #         call_sid=call_sid,
    #         status=call_status,
    #         duration=call_duration if call_status == "completed" else None
    #     )
    #     return HttpResponse(status=200)
    # except Exception as e:
    #     print(f"Error updating call status: {str(e)}")
    #     return HttpResponse(status=500)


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


# For production with Live URl
# callback_url = f"{request.build_absolute_uri('/').rstrip('/')}/incoming-call"

# For testing with ngrok URL
# callback_url = "https://3e15-103-60-160-1.ngrok-free.app/api/incoming-call"
# callback_url ="https://1e6a-45-120-99-225.ngrok-free.app/api/incoming-call"


# Call forwarding
@csrf_exempt
def forward_call_to_human(request):
    print("Human API Called")
    response = VoiceResponse()
    response.dial("+8801945577185", caller_id=request.POST.get("From"))
    return HttpResponse(content=str(response), content_type="text/xml")
