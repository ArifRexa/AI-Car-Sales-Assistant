import os
import asyncio
from twilio.rest import Client
from twilio.twiml.voice_response import VoiceResponse, Connect, Dial
from abc import ABC, abstractmethod
from django.conf import settings


protocol = "https://"
ngrok_url = "30b8-45-120-99-226.ngrok-free.app"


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
        self.inventory_file = "./dummy_vehicle_inventory.csv"
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        self.voice = "alloy"

    def get_system_message(self):
        """Return the system message for the car sales AI assistant"""
        import pandas as pd

        try:
            df_inventory = pd.read_csv(self.inventory_file)
            inventory_str = df_inventory.to_string(index=False)
        except Exception as e:
            print(f"Error loading inventory: {e}")
            inventory_str = "No inventory available"

        return f"""
        You are an AI car sales assistant helping users find the perfect vehicle from the inventory.
        You have access to the current inventory and can help users find cars based on model, year, body style, engine type, fuel type, and mileage.
        When user asks for available brands and models, only provide available brands with their model and year. If no models are available for a brand, inform the user.
        
        If user want to book a test drive for available car, collect user full name, and date for the test drive.

        Here is the current inventory:
        {inventory_str}
        """
