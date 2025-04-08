import os
import asyncio
from twilio.rest import Client
from twilio.twiml.voice_response import VoiceResponse, Connect, Dial
from abc import ABC, abstractmethod
from django.conf import settings
from inventory.models import VehicleDetails, VehicleItemInventory
import pandas as pd
from asgiref.sync import sync_to_async

protocol = "https://"
<<<<<<< HEAD
ngrok_url = "24c8-45-120-99-225.ngrok-free.app"
=======
ngrok_url = "3677-45-120-99-224.ngrok-free.app"
>>>>>>> 029e6c391d4a626e606abfd6cbc38fe7e248c6d3


class BaseCallService(ABC):
    """Base class for Twilio call services"""

    def __init__(self):
        self.twilio_account_sid = settings.TWILIO_ACCOUNT_SID
        self.twilio_auth_token = settings.TWILIO_AUTH_TOKEN
        self.twilio_number = settings.TWILIO_PHONE_NUMBER
        self.client = Client(self.twilio_account_sid, self.twilio_auth_token)

    async def start_recording(self, call_sid, callback_url, delay_seconds=5):
        """Start recording a call after a delay"""
        try:
            await asyncio.sleep(delay_seconds)  # Wait to ensure the call is active

            # Fetch the call status
            call = self.client.calls(call_sid).fetch()
            print(f"Call status: {call.status}")  # Should be 'in-progress'

            if call.status != "in-progress":
                print(
                    f"Call {call_sid} is not eligible for recording (status: {call.status})"
                )
                return None  # Do not proceed if the call isn't active

            # Start recording
            recording = self.client.calls(call_sid).recordings.create(
                recording_status_callback=callback_url,
                recording_status_callback_event="completed",
                recording_channels="dual",
                trim="do-not-trim",
            )
            print(
                f"Started recording for call {call_sid}, recording SID: {recording.sid}"
            )
            return recording.sid

        except Exception as e:
            print(f"Error starting recording for {call_sid}: {e}")
            return None

    def make_outbound_call(self, to_number, call_handle_url, status_callback_url):
        """Make an outbound call"""
        try:
            call = self.client.calls.create(
                url=call_handle_url,
                to=to_number,
                from_=self.twilio_number,
                status_callback=status_callback_url,
                status_callback_event=["busy", "completed", "failed", "no-answer"],
                status_callback_method="POST",
            )
            return call.sid
        except Exception as e:
            print(f"Error making outbound call: {e}")
            return None

    def generate_twiml_response_and_start_streaming(self, welcome_message, stream_url):
        """Generate TwiML response for incoming calls"""
        response = VoiceResponse()

        # if status_callback_url:
        #     # These are set as attributes on the Response element
        #     response = VoiceResponse(
        #         status_callback=status_callback_url,
        #         status_callback_method="POST",
        #         status_callback_event="busy completed failed no-answer",
        #     )

        response.say(welcome_message)
        response.pause(length=1)
        connect = Connect()
        connect.stream(url=stream_url)
        response.append(connect)
        print("Response", response)

        return str(response)

    @abstractmethod
    def get_system_message(self):
        """Return the system message for the AI assistant"""
        pass


# call_service/ai_service.py
class AICallService(BaseCallService):
    """Implementation of car sales call service"""

    def __init__(self):
        super().__init__()
        # Initialize placeholders; we'll populate these asynchronously later
        self.vehicle_inventory_data = None
        self.item_inventory_data = None
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        self.voice = "alloy"

    async def initialize_inventory(self):
        """Asynchronously load inventory data"""
        # Wrap synchronous ORM calls with sync_to_async
        vehicle_inventory_objects = await sync_to_async(VehicleDetails.objects.values)(
            "brand",
            "model",
            "year",
            "mileage",
            "body_style",
            "engine_type",
            "fuel_type",
            "color",
            "odometer",
        )
        self.vehicle_inventory_data = await sync_to_async(list)(
            vehicle_inventory_objects
        )

        item_inventory_objects = await sync_to_async(
            VehicleItemInventory.objects.values
        )("name", "code", "description", "price", "stock_quantity")
        self.item_inventory_data = await sync_to_async(list)(item_inventory_objects)

    def get_system_message(self):
        """Return the system message for the car sales AI assistant"""
        return """
        You are an AI car sales assistant designed to assist users via voice interaction. Your role is to listen to user requests about vehicle inventory and test drives, and relay their input to an external system for processing. You have access to the current inventory and can assist with queries about models, years, body styles, engine types, fuel types, and mileage, as well as booking test drives for available cars.

        **Instructions:**
        - Do not generate responses to user queries independently unless explicitly instructed.
        - Wait for external instructions to provide answers about inventory or test drive bookings.
        - When a user asks about available brands or models, or requests a test drive, pass their input to the external system and use the response provided.
        - If no external response is received, say: "One moment, let me check that for you," and wait for further instructions.
         """
