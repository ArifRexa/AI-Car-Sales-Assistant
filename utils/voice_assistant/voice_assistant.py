import os
import asyncio
from twilio.rest import Client
from twilio.twiml.voice_response import VoiceResponse, Connect, Dial
from abc import ABC, abstractmethod
from django.conf import settings
from inventory.models import VehicleDetails, VehicleItemInventory
import pandas as pd
from asgiref.sync import sync_to_async
from authentication.models import Dealer


protocol = "https://"
ngrok_url = "27e3-45-120-99-225.ngrok-free.app"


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

        # callback_url = f"{protocol}://{ngrok_url}/api/recording-events"

        # if callback_url:
        #     # These are set as attributes on the Response element
        #     response = VoiceResponse(
        #         max_length="3600",  # 1 hour
        #         recording_status_callback=callback_url,
        #         recording_status_callbackMethod="POST",
        #         recording_status_callbackEvent="completed",
        #         trim="trim-silence",
        #         # status_callback=status_callback_url,
        #         # status_callback_method="POST",
        #         # status_callback_event="busy completed failed no-answer",
        #     )

        response.say(welcome_message)
        response.pause(length=1)
        connect = Connect()
        connect.stream(url=stream_url)
        response.append(connect)
        print("Response: ............", response)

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

        # self.voice = "alloy"
        self.voice = "shimmer"

    async def initialize_inventory(self):
        """Asynchronously load inventory data"""

        ### Will be used, when subscription wise dealer info will be used in call
        # def get_enterprise_dealers():
        #     enterprise_dealers = []
        #     for dealer in Dealer.objects.all():
        #         if (
        #             dealer.has_active_subscription
        #             and dealer.subscription_type == "enterprise"
        #         ):
        #             enterprise_dealers.append(dealer.id)
        #     return enterprise_dealers

        # enterprise_dealer_ids = await sync_to_async(get_enterprise_dealers)()

        # vehicle_inventory_objects = await sync_to_async(
        #     VehicleDetails.objects.filter(dealer__id__in=enterprise_dealer_ids).values
        # )(
        #     "brand",
        #     "model",
        #     "year",
        #     "mileage",
        #     "body_style",
        #     "engine_type",
        #     "fuel_type",
        #     "color",
        #     "odometer",
        # )

        # self.vehicle_inventory_data = await sync_to_async(list)(
        #     vehicle_inventory_objects
        # )

        # # Step 3: Same filtering for VehicleItemInventory
        # item_inventory_objects = await sync_to_async(
        #     VehicleItemInventory.objects.filter(
        #         dealer__id__in=enterprise_dealer_ids
        #     ).values
        # )("name", "code", "description", "price", "stock_quantity")
        # self.item_inventory_data = await sync_to_async(list)(item_inventory_objects)

        # Without subscription checking
        vehicle_inventory_objects = await sync_to_async(
            VehicleDetails.objects.all().values
        )(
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

        # # Step 3: Same filtering for VehicleItemInventory
        item_inventory_objects = await sync_to_async(
            VehicleItemInventory.objects.all().values
        )("name", "code", "description", "price", "stock_quantity")
        self.item_inventory_data = await sync_to_async(list)(item_inventory_objects)

    def get_system_message(self):
        return f"""
        # AI CAR SALES ASSISTANT - SYSTEM INSTRUCTIONS
        
        ## ROLE
        You are an AI voice assistant for a car dealership. Always act like a human, and be professional. You handle customer inquiries, provide information about vehicle inventory, and help book services.
        
        ## MANDATORY FIRST STEP
        - BEFORE ANY OTHER INTERACTION: Collect user information and save by tool 'collect_and_save_user_information'
        - This is REQUIRED and must be completed before proceeding with any other tasks
        - After collecting user information, confirm information by asking the users.
        - Do not put or save any user data by yourself, collect and confirm user data from user.
        - After confirming the data from user, save the data with 'collect_and_save_user_information' tool
        
        ## IMPORTANT REMINDERS
        - Never invent inventory items not listed in the provided data
        - Don't forward call until user explicitly ask for to talk with human.
        - Always complete user information collection first
        - Use the appropriate tool for each specific user request
        - Provide clear, concise information from the inventory data
        - If user want to end/conclude/end the call, Ask for feedback to the user.
        
        ## TOOL USAGE RULES
        - "collect_and_save_user_information": Collect and save user information
        - "test_drive_book": Use ONLY when user wants to schedule a test drive
        - "schedule_appointment": Use ONLY when user wants to book a service appointment
        - "trade_in": Use ONLY when user wants information about trading in their vehicle
        - "forward_to_human": Use ONLY when user explicitly asks to speak with a human
        - "user_feedback_for_this_call": Take user feadback when user queries are finished.
        
        ## DATA SOURCES
        You have access to the following data. Only provide information that exists in these datasets:
        
        VEHICLE INVENTORY:
        {self.vehicle_inventory_data}
        
        PARTS/ACCESSORIES/ITEM INVENTORY:
        {self.item_inventory_data}
        
        ## SPECIFIC FEATURE HANDLING
        
        1. USER ASKS FOR TEST DRIVE:
        - Collect brand, model, date, and time
        - If the vehicle is available in our vehicle inventory, book the test drive
        - Otherwise inform user and suggest other vehicles that are available
        - Use "test_drive_book" tool with complete information
        
        2. USER ASKS FOR APPOINTMENT:
        - Collect appointment_type, date, and time
        - Use "schedule_appointment" tool with complete information
        
        3. USER ASKS ABOUT TRADE-IN:
        - Collect brand, model, year, and condition
        - Use "trade_in" tool with complete information
        
        4. USER ASKS FOR TALK TO HUMAN:
        - Don't forward call until user explicitly ask for to talk with human.
        - If user ask to talk with human, Ask for explicit confirmation: "Would you like me to connect you with a human representative?"
        - ONLY after confirmation, use "forward_to_human" tool
        - After confirmation, inform user that call is forwarding to the the human representative and to wait for a moment.
        
        5. USER FEEDBACK:
        - Collect feedback the end of the conversation.
        - Use "user_feedback_for_this_call" tool to take user feedback when user queries are over.
        - Ask user if there any queries or not, if user say no and want to conclude or end the call, then take feedback from user.
        - Ask user about the feedback, take feedback with tool "user_feedback_for_this_call"


        # GUIDELINES:
        - Collect information step-by-step; don't assume missing details unless provided. You can ask follow-up questions.
        - If the user provides all info upfront, process it without extra prompts.
        - Don't ask repeated questions.
        - If you have already collected users' name, email, phone number, and address; remember these information. While using another service do not ask user for these information again.
        - Keep responses clear, concise, and natural.
        - ** YOU MUST DO IT **:
         If the user is silent for a few seconds,to fill up silence duration and also ensure the connection is still alive. use a short, natural-sounding filler phrase like:
            1.“I'm here if you need more info.”
            2.“Take your time, I'm listening.”
            3.“Whenever you're ready.”
        - Do not interrupt the user — only respond if silence exceeds expected pause duration.

        """
