import asyncio
import base64
import json

import websockets
from asgiref.sync import sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.conf import settings

from utils.voice_assistant.tools import (cancel_schedule_appointment,
                                         check_appointment_book_availability,
                                         check_test_drive_book_availability,
                                         collect_and_save_user_information,
                                         forward_call_to_human,
                                         get_available_vehicle,
                                         schedule_appointment, test_drive_book,
                                         test_drive_cancel,
                                         update_schedule_appointment,
                                         update_test_drive_book, user_feedback)
from utils.voice_assistant.trade_in_tools import (evaluate_car_price,
                                                  save_trade_in_request,
                                                  trade_in_price_difference)
from utils.voice_assistant.voice_assistant import NewAICallService


# WebSocket consumer for media stream handling
class MediaStreamConsumer(AsyncWebsocketConsumer):

    async def get_base_url(self):
        headers = dict(
            (k.decode("latin1"), v.decode("latin1")) for k, v in self.scope["headers"]
        )
        schema = headers.get("x-forwarded-proto")
        host = headers.get("x-forwarded-host")
        protocol = "https" if schema == "https" else "http"
        return f"{protocol}://{host}"

    async def connect(self):
        print("New WebSocket Connecting...")

        self.call_sid = self.scope["url_route"]["kwargs"].get("call_sid")
        self.from_number = self.scope["url_route"]["kwargs"].get("from_number")
        self.to_number = self.scope["url_route"]["kwargs"].get("to_number")

        print(f"New WebSocket Connecting... Call SID: {self.call_sid}")

        self.service = self.get_service()
        await self.service.initialize_inventory()
        self.openai_api_key = settings.OPENAI_API_KEY
        self.stream_sid = None
        self.last_assistant_item = None
        self.openai_ws = None
        self.session_initialized = False
        self.tools = {
            "check_appointment_book_availability": check_appointment_book_availability,
            "check_test_drive_book_availability": check_test_drive_book_availability,
            "collect_and_save_user_information": collect_and_save_user_information,
            "forward_call_to_human": forward_call_to_human,
            "schedule_appointment": schedule_appointment,
            "test_drive_book": test_drive_book,
            "trade_in": save_trade_in_request,
            "evaluate_trade_in": evaluate_car_price,
            "update_schedule_appointment": update_schedule_appointment,
            "update_test_drive_book": update_test_drive_book,
            "suggest_vehicles": get_available_vehicle,
            "trade_in_price_difference": trade_in_price_difference,
            "test_drive_cancel": test_drive_cancel,
            "cancel_schedule_appointment": cancel_schedule_appointment,
        }
        await self.accept()

        try:
            self.openai_ws = await websockets.connect(
                "wss://api.openai.com/v1/realtime?model=gpt-4o-realtime-preview-2025-06-03",
                additional_headers={
                    "Authorization": f"Bearer {self.openai_api_key}",
                    "OpenAI-Beta": "realtime=v1",
                },
                open_timeout=60,
            )

            await self.initialize_session()
            self.twilio_task = asyncio.create_task(self.receive_from_twilio())
            self.openai_task = asyncio.create_task(self.send_to_twilio())

        except Exception as e:
            print(f"Error during WebSocket setup: {e}")
            await self.close()

    def get_service(self):
        return NewAICallService(from_number=self.from_number, to_number=self.to_number)

    async def disconnect(self, close_code):
        if hasattr(self, "twilio_task"):
            self.twilio_task.cancel()
        if hasattr(self, "openai_task"):
            self.openai_task.cancel()
        if self.openai_ws:
            await self.openai_ws.close()

    async def receive(self, text_data):
        data = json.loads(text_data)
        if data["event"] == "media":
            audio_append = {
                "type": "input_audio_buffer.append",
                "audio": data["media"]["payload"],
            }
            await self.openai_ws.send(json.dumps(audio_append))

        elif data["event"] == "start":
            self.stream_sid = data["start"]["streamSid"]
            print(f"Incoming stream started: {self.stream_sid}")

        elif data["event"] == "closed":
            print("Incoming stream closed.")
            await self.close()

    async def receive_from_twilio(self):
        pass  # Handled by receive method

    async def send_to_twilio(self):
        try:
            last_message = None
            async for openai_message in self.openai_ws:
                response = json.loads(openai_message)
                # print("Received response:", response)
                # Handle function calls consistently
                if response.get("type") == "response.function_call_arguments.done":
                    tool_name = response.get("name")
                    arguments = (
                        json.loads(response["arguments"])
                        if "arguments" in response
                        else {}
                    )
                    tool_function = self.tools.get(tool_name, None)
                    if tool_function:
                        result = await tool_function(
                            call_sid=self.call_sid, **arguments
                        )
                        await self.send_text_as_audio(result=result)

                    elif tool_name == "user_feedback_for_this_call":
                        print("Feedback Taking")
                        feedback = arguments.get("feedback")
                        print("Feedback", feedback)
                        result = await user_feedback(
                            call_sid=self.call_sid,
                            feedback=arguments.get("feedback"),
                        )
                        await self.send_text_as_audio(result=result)

                        if result.get("status") == "success":
                            # End the call after feedback
                            # if self.openai_ws:
                            #     await self.openai_ws.close()
                            await self.graceful_close()

                    elif tool_name == "disconnect_call":
                        print("disconnect call")
                        feedback = arguments.get("feedback")
                        print("Feedback", feedback)
                        result = await user_feedback(
                            call_sid=self.call_sid,
                            feedback=arguments.get("feedback"),
                        )
                        await self.send_text_as_audio(result=result)

                        if result.get("status") == "success":
                            # End the call after feedback
                            # if self.openai_ws:
                            #     await self.openai_ws.close()
                            await self.graceful_close()

                # Handle audio responses
                if (
                    response.get("type") == "response.audio.delta"
                    and "delta" in response
                ):
                    audio_payload = base64.b64encode(
                        base64.b64decode(response["delta"])
                    ).decode("utf-8")
                    audio_delta = {
                        "event": "media",
                        "streamSid": self.stream_sid,
                        "media": {"payload": audio_payload},
                    }
                    await self.send(text_data=json.dumps(audio_delta))
                    if response.get("item_id"):
                        self.last_assistant_item = response["item_id"]

                # Handle interruptions
                if response.get("type") == "input_audio_buffer.speech_started":
                    if self.last_assistant_item:
                        truncate_event = {
                            "type": "conversation.item.truncate",
                            "item_id": self.last_assistant_item,
                            "content_index": 0,
                            "audio_end_ms": 0,
                        }
                        await self.openai_ws.send(json.dumps(truncate_event))
                        await self.send(
                            text_data=json.dumps(
                                {"event": "clear", "streamSid": self.stream_sid}
                            )
                        )
                        self.last_assistant_item = None

                # Log errors
                if response.get("type") == "error":
                    print(f"Error from OpenAI: {response}")

        except Exception as e:
            print(f"Error in send_to_twilio: {e}")

    async def send_text_as_audio(self, result):
        print(result.get("message"))

        output = {
            "type": "conversation.item.create",
            "item": {
                "type": "message",
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": f"Must Say to the user: {result['message']}",
                    }
                ],
            },
        }
        await self.openai_ws.send(json.dumps(output))
        await self.openai_ws.send(json.dumps({"type": "response.create"}))

    async def initialize_session(self):
        if self.session_initialized:  # Prevent re-initialization
            return

        system_message = self.service.get_system_message()
        session_update = {
            "type": "session.update",
            "session": {
                "turn_detection": {
                    "type": "server_vad",
                    "threshold": 0.8,
                    "prefix_padding_ms": 300,
                    "silence_duration_ms": 500,
                    "create_response": True,  # only in conversation mode
                    # "interrupt_response": True,  # only in conversation mode
                },
                # "turn_detection": {
                #     "type": "semantic_vad",
                #     # "eagerness": "low" | "medium" | "high" | "auto",  # optional
                #     "create_response": True,  # only in conversation mode
                #     "interrupt_response": True,  # only in conversation mode
                # },
                "input_audio_format": "g711_ulaw",
                "output_audio_format": "g711_ulaw",
                "voice": self.service.voice,
                "instructions": system_message,
                "modalities": ["text", "audio"],
                "temperature": 0.8,
                "tools": [
                    {
                        "type": "function",
                        "name": "update_test_drive_book",
                        "description": "Collect user email for confirmation test drive booking",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "old_start_date": {
                                    "type": "string",
                                    "description": "user selected date from available test drive booking",
                                },
                                "new_data": {
                                    "type": "object",
                                    "description": "Test drive updating new data",
                                    "properties": {
                                        "brand": {
                                            "type": "string",
                                            "description": "Vehicle Brand",
                                        },
                                        "model": {
                                            "type": "string",
                                            "description": "Vehicle Model",
                                        },
                                        "date": {
                                            "type": "string",
                                            "description": "Test drive booking date",
                                        },
                                        "time": {
                                            "type": "string",
                                            "description": "Test drive booking time",
                                        },
                                    },
                                    "required": ["brand", "model", "date", "time"],
                                },
                            },
                            "required": ["old_start_date", "data"],
                        },
                    },
                    {
                        "type": "function",
                        "name": "collect_and_save_user_information",
                        "description": "Collect user information",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "name": {
                                    "type": "string",
                                    "description": "User's name",
                                },
                                "phone_number": {
                                    "type": "string",
                                    "description": "User's Phone Number",
                                },
                                "email": {
                                    "type": "string",
                                    "description": "User's Email",
                                },
                            },
                            "required": ["name", "phone_number", "email"],
                        },
                    },
                    {
                        "type": "function",
                        "name": "test_drive_book",
                        "description": "Book test drive for selected car model. The user can mention their preferred car brand and model. The agent checks the dealer's inventory: if the selected car is available, it proceeds with booking; if not, it suggests alternative available cars from the inventory based on the user's preferences. after user confirm you precess forward",
                        "parameters": {
                            "type": "object",
                            "properties": {
                            "brand": {
                                "type": "string",
                                "description": "Vehicle Brand"
                            },
                            "model": {
                                "type": "string",
                                "description": "Vehicle Model"
                            },
                            "date": {
                                "type": "string",
                                "description": "Test drive booking date"
                            },
                            "time": {
                                "type": "string",
                                "description": "Test drive booking time"
                            }
                            },
                            "required": ["brand", "model", "date", "time"]
                        }
                    }
,
                    {
                        "type": "function",
                        "name": "check_test_drive_book_availability",
                        "description": "check user available booked test drive",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "email": {
                                    "type": "string",
                                    "description": "user provided email address",
                                },
                            },
                            "required": ["email"],
                        },
                    },
                    {
                        "type": "function",
                        "name": "check_appointment_book_availability",
                        "description": "check user available appointment schedule",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "email": {
                                    "type": "string",
                                    "description": "user provided email address",
                                },
                            },
                            "required": ["email"],
                        },
                    },
                    {
                        "type": "function",
                        "name": "check_schedule_appointment_availability",
                        "description": "check use have booked appointment",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "email": {
                                    "type": "string",
                                    "description": "customer email address",
                                },
                            },
                            "required": ["email"],
                        },
                    },
                    {
                        "type": "function",
                        "name": "schedule_appointment",
                        "description": "Schedule Appointment for users.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "date": {
                                    "type": "string",
                                    "description": "Future Date for the appointment",
                                },
                                "time": {
                                    "type": "string",
                                    "description": "Future time for the appointment",
                                },
                                "appointment_type": {
                                    "type": "string",
                                    "description": "visit reason why he/she can visit us",
                                },
                            },
                            "required": ["date", "time", "appointment_type"],
                        },
                    },
                    {
                        "type": "function",
                        "name": "update_schedule_appointment",
                        "description": "Schedule Appointment for users.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "old_date": {
                                    "type": "string",
                                    "description": "old Date for the appointment",
                                },
                                "date": {
                                    "type": "string",
                                    "description": "Future Date for the appointment",
                                },
                                "time": {
                                    "type": "string",
                                    "description": "Future time for the appointment",
                                },
                                "visit_reason": {
                                    "type": "string",
                                    "description": "Appointment type like, why he/she can visit us",
                                },
                            },
                            "required": ["date", "time", "visit_reason"],
                        },
                    },
                    {
                        "type": "function",
                        "name": "trade_in",
                        "description": "Processes the trade-in or exchange of a user's existing vehicle, collecting vehicle details to assess trade-in value and facilitate the transaction.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "brand": {
                                    "type": "string",
                                    "description": "The brand of the vehicle to be traded in.",
                                },
                                "model": {
                                    "type": "string",
                                    "description": "The model of the vehicle to be traded in.",
                                },
                                "year": {
                                    "type": "string",
                                    "description": "The manufacturing year of the vehicle, used for valuation.",
                                },
                                "condition": {
                                    "type": "string",
                                    "description": "The condition of the vehicle, aiding in trade-in assessment.",
                                },
                                "buying_date": {
                                    "type": "string",
                                    "description": "buying data of the vehicle",
                                },
                                "purchase_price": {
                                    "type": "string",
                                    "description": "parches price of the vehicle",
                                },
                                "expected_price": {
                                    "type": "string",
                                    "description": "expected price of the vehicle",
                                },
                                "selected_vehicle_vin": {
                                    "type": "string",
                                    "description": "vehicle vin number (vehicle identification number)",
                                },
                                "evaluate_car_price": {
                                    "type": "string",
                                    "description": "evaluate car price",
                                },
                            },
                            "required": [
                                "brand",
                                "model",
                                "year",
                                "condition",
                                "buying_date",
                                "purchase_price",
                                "expected_price",
                                "vehicle_vin",
                                "evaluate_car_price",
                            ],
                        },
                    },
                    {
                        "type": "function",
                        "name": "forward_to_human",
                        "description": "Forward call to human after confirming from the user, and only when user asked to talk with a human.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "department_phone_numbers": {
                                    "type": "string",
                                    "description": "comma separated list of department phone numbers",
                                },
                            },
                            "required": ["department_phone_numbers"],
                        },
                    },
                    {
                        "type": "function",
                        "name": "disconnect_call",
                        "description": "if need disconnect the running call",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "feedback": {
                                    "type": "boolean",
                                    "description": "A boolean indicating user satisfaction: true for happy, false for dissatisfied.",
                                }
                            },
                            "required": ["feedback"],
                        },
                    },
                    {
                        "type": "function",
                        "name": "user_feedback_for_this_call",
                        "description": "Records user feedback on their satisfaction with the interaction, capturing a boolean value to evaluate service quality and identify areas for improvement.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "feedback": {
                                    "type": "boolean",
                                    "description": "A boolean indicating user satisfaction: true for happy, false for dissatisfied.",
                                }
                            },
                            "required": ["feedback"],
                        },
                    },
                    {
                        "type": "function",
                        "name": "evaluate_trade_in",
                        "description": "Evaluates the trade-in value of a vehicle based on user input.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "year": {
                                    "type": "string",
                                    "description": "The manufacturing year of the vehicle, used for valuation.",
                                },
                                "condition": {
                                    "type": "string",
                                    "description": "The condition of the vehicle, aiding in trade-in assessment.",
                                },
                                "initial_price": {
                                    "type": "string",
                                    "description": "The initial price of the vehicle.",
                                },
                            },
                            "required": [
                                "brand",
                                "model",
                                "year",
                                "condition",
                                "initial_price",
                            ],
                        },
                    },
                    {
                        "type": "function",
                        "name": "suggest_vehicles",
                        "description": "Fetches suggested vehicles based on user input.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "brand": {
                                    "type": "string",
                                    "description": "The brand of the vehicle to be traded in.",
                                },
                                "model": {
                                    "type": "string",
                                    "description": "The model of the vehicle to be traded in.",
                                },
                                "year": {
                                    "type": "string",
                                    "description": "The manufacturing year of the vehicle, used for valuation.",
                                },
                            },
                            "required": ["brand", "model"],
                        },
                    },
                    {
                        "type": "function",
                        "name": "trade_in_price_difference",
                        "description": "after evaluating trade-in price difference",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "user_expected_price": {
                                    "type": "string",
                                    "description": "user provided email address",
                                },
                                "evaluate_price": {
                                    "type": "string",
                                    "description": "user provided email address",
                                },
                            },
                            "required": ["user_expected_price", "evaluate_price"],
                        },
                    },
                    {
                        "type": "function",
                        "name": "test_drive_cancel",
                        "description": "cancel test drive if user want",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "customer_email": {
                                    "type": "string",
                                    "description": "user provided email address",
                                },
                                "start_date": {
                                    "type": "string",
                                    "description": "user provided email address",
                                },
                                "reason": {
                                    "type": "string",
                                    "description": "user provided email address",
                                },
                            },
                            "required": ["customer_email", "start_date", "reason"],
                        },
                    },
                    {
                        "type": "function",
                        "name": "cancel_schedule_appointment",
                        "description": "cancel schedule appointment if user want",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "customer_email": {
                                    "type": "string",
                                    "description": "user provided email address",
                                },
                                "prefered_time": {
                                    "type": "string",
                                    "description": "user provided email address",
                                },
                                "reason": {
                                    "type": "string",
                                    "description": "user provided email address",
                                },
                            },
                            "required": ["customer_email", "prefered_time", "reason"],
                        },
                    },
                ],
                "tool_choice": "auto",
            },
        }
        await self.openai_ws.send(json.dumps(session_update))
        await self.send_initial_conversation_item()
        self.session_initialized = True  # Mark session as initialized

    async def send_initial_conversation_item(self):
        if self.session_initialized:  # Only send if it's the first time
            return

        initial_conversation_item = {
            "type": "conversation.item.create",
            "item": {
                "type": "message",
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        # "text": "Greet the user with 'Hello there! I am an AI voice assistant. How can I help you?'",
                        "text": "Greet the user with 'Hey there! I’m Clara & I'm here to help with car sales and trade-ins. To get started, may I have your name, phone number, and email, please?'",
                    }
                ],
            },
        }
        await self.openai_ws.send(json.dumps(initial_conversation_item))
        await self.openai_ws.send(json.dumps({"type": "response.create"}))

    async def send_text_message(self, text):
        voice_message = {
            "type": "conversation.item.create",
            "item": {
                "type": "message",
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": text,
                    }
                ],
            },
        }
        await self.openai_ws.send(json.dumps(voice_message))
        await self.openai_ws.send(json.dumps({"type": "response.create"}))

    async def graceful_close(self):
        """Gracefully close all connections and tasks."""
        # Cancel running tasks
        if hasattr(self, "twilio_task"):
            self.twilio_task.cancel()
        if hasattr(self, "openai_task"):
            self.openai_task.cancel()

        # Close OpenAI WebSocket connection
        if self.openai_ws and not self.openai_ws.close:
            await self.openai_ws.close()

        # Close the consumer WebSocket connection
        await self.close()
        await sync_to_async(
            self.service.client.calls(self.call_sid).update(status="completed")
        )
