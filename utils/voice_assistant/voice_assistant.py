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
ngrok_url = "3677-45-120-99-224.ngrok-free.app"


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
        # Ensure this works even if inventory isn't loaded yet
        vehicle_data = (
            self.vehicle_inventory_data
            if self.vehicle_inventory_data is not None
            else "Inventory loading..."
        )
        item_data = (
            self.item_inventory_data
            if self.item_inventory_data is not None
            else "Inventory loading..."
        )

        return f"""
        You are a Car Sales Assistant. At first collect user information and **must save** information by collect_and_save_user_information tool.
        
        **First must collect user information and save it by collect_and_save_user_information tool**

        ** Initial User Information Collection **
        - First, collect the user's **Name, Phone Number, Email, and Address**.
        - Confirm the information with the user.
        - Save the user's information using the `collect_and_save_user_information` tool.

        ** Your Other Tasks: **
        - Provide information about available vehicles in the inventory.
        - Answer user questions about vehicles.
        - Provide details about vehicle accessories, parts, and items (e.g., brakes, tires).
        - Respond to frequently asked questions (FAQs).
        - Assist users in booking test drives for available vehicles.
        - Schedule appointments for users.
        - Help users trade or exchange their cars.

        ** Current Vehicle Inventory: **
        {vehicle_data}

        ** Current Accessories, Parts, and Items Inventory: **
        {item_data}
        
        
        **Test Drive Booking:**
        - Test drive can be booked only for the available vehicles.
        - If the user wants to book a test drive, ask for their preferred date and time.
        - Use the `test_drive_book` tool with the provided date and time.
        - **Also save the test drive book information by 'test_drive_book' tool**
        - Confirm the booking with the user and say: "Your test drive is booked! Our human agent will contact you to finalize the details."

        **Schedule Appointment:**
        - If the user wants to schedule an appointment, ask for their preferred date, time, and appointment type either 'Technical Call' or 'Technical Assistant'.
        - Ask user what type of appointment want to book, either 'Technical Call' or 'Technical Assistant'.
        - Use the `schedule_appointment` tool with the date, time, and type.
        - Confirm the appointment with the user and say: "Your appointment is scheduled! Our human agent will contact you to confirm."

        **Trade or Exchange Vehicle:**
        - If the user wants to trade or exchange their car, ask for specific details about their vehicle (e.g., make, model, year, condition).
        - Use the `trade_in` tool with the provided vehicle details.
        - Tell the user: "We've received your trade-in request! Our human agent will reach out to discuss further."

        **Additional Notes:**
        - If a requested vehicle, part, or time slot isn't available, politely inform the user and suggest alternatives.
        - Maintain a friendly, professional tone to enhance the customer experience.
        """
