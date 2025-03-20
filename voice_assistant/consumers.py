import json
import asyncio
from channels.generic.websocket import AsyncWebsocketConsumer
from django.conf import settings
import websockets
import base64
from utils.voice_assistant.voice_assistant import AICallService


async def book_test_drive(name, address):
    """
    Function to book a test drive and store it in the database.
    """
    # booking = TestDriveBooking.objects.create(
    #     car_model=car_model,
    #     user_phone=user_phone,
    #     booking_time=datetime.now()
    # )
    # print("Car Model", car_model)
    print(f"Booking test drive for {name} at {address}")

    return {
        "status": "success",
        "message": f"Congratulations {name}! Test drive booked at {address}! Test drive ID is 10",
    }


# WebSocket consumer for media stream handling
class MediaStreamConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        print("Websocket Connecting...")
        self.service = self.get_service()
        self.openai_api_key = settings.OPENAI_API_KEY
        self.stream_sid = None
        self.latest_media_timestamp = 0
        self.last_assistant_item = None
        self.mark_queue = []
        self.response_start_timestamp_twilio = None
        self.openai_ws = None
        self.show_timing_math = False
        self.log_event_types = [
            "error",
            "response.content.done",
            "rate_limits.updated",
            "response.done",
            "input_audio_buffer.committed",
            "input_audio_buffer.speech_stopped",
            "input_audio_buffer.speech_started",
            "session.created",
        ]

        await self.accept()

        try:
            self.openai_ws = await websockets.connect(
                "wss://api.openai.com/v1/realtime?model=gpt-4o-realtime-preview-2024-12-17",
                additional_headers={
                    "Authorization": f"Bearer {self.openai_api_key}",
                    "OpenAI-Beta": "realtime=v1",
                },
                open_timeout=60,
            )

            await self.initialize_session()

            # Start the tasks to handle bidirectional communication
            self.twilio_task = asyncio.create_task(self.receive_from_twilio())
            self.openai_task = asyncio.create_task(self.send_to_twilio())

        except Exception as e:
            print(f"Error during WebSocket setup: {e}")
            await self.close()

    def get_service(self):
        """Get the appropriate service instance based on the path"""
        # In a real application, you might use URL parameters or a service factory
        return AICallService()

    async def disconnect(self, close_code):
        # Cancel running tasks
        if hasattr(self, "twilio_task"):
            self.twilio_task.cancel()
        if hasattr(self, "openai_task"):
            self.openai_task.cancel()

        # Close WebSocket connections
        if self.openai_ws and not self.openai_ws.close:
            await self.openai_ws.close()

    async def receive(self, text_data):
        """Handle incoming messages from Twilio"""
        data = json.loads(text_data)

        if data["event"] == "media":
            self.latest_media_timestamp = int(data["media"]["timestamp"])
            audio_append = {
                "type": "input_audio_buffer.append",
                "audio": data["media"]["payload"],
            }
            await self.openai_ws.send(json.dumps(audio_append))

        elif data["event"] == "start":
            self.stream_sid = data["start"]["streamSid"]
            print(f"Incoming stream has started {self.stream_sid}")
            self.response_start_timestamp_twilio = None
            self.latest_media_timestamp = 0
            self.last_assistant_item = None

        elif data["event"] == "mark":
            if self.mark_queue:
                self.mark_queue.pop(0)

        elif data["event"] == "closed":
            print("Incoming stream has been closed.")
            await self.close()

    async def receive_from_twilio(self):
        """Task to receive messages from Twilio"""
        try:
            # This is already handled by the receive method
            pass
        except Exception as e:
            print(f"Error in receive_from_twilio: {e}")

    async def send_to_twilio(self):
        """Task to send messages to Twilio from OpenAI"""
        try:
            async for openai_message in self.openai_ws:
                response = json.loads(openai_message)
                if response["type"] in self.log_event_types:
                    print(f"Received event: {response['type']}", response)

                print("Type", response.get("type"))

                # Handle function calls
                print("Type", response.get("type"))

                # Handle function calls
                if response.get("type") == "response.function_call_arguments.delta":
                    print("Function call arguments delta:", response)
                    print("Tools Called Event")

                if response.get("type") == "input_audio_buffer.recognized_speech":
                    if "text" in response and response["text"].strip():
                        user_text = response["text"].strip()
                        print(f"User said: {user_text}")

                        # Process through our agent
                        # agent_response = await self.process_user_message(user_text)

                        # Send the agent's response back
                        # await self.send_agent_response(agent_response)

                # Check for function call completion
                if response.get("type") == "response.function_call_arguments.done":
                    print("Function call complete")
                    print(response)
                    print(dir(response))
                    # Extract the tool calls from the response output
                    if (
                        "arguments" in response
                        and "name" in response
                        and response["name"] == "book_test_drive"
                    ):
                        print("Start")
                        # Parse the arguments string to JSON
                        arguments_str = response["arguments"]
                        arguments = json.loads(arguments_str)

                        # Extract parameters
                        name = arguments.get("user_name")
                        address = arguments.get("address")

                        print(f"Booking test drive for {name} at {address}")
                        result = await book_test_drive(name, address)
                        print("Result", result)
                        print("Booked")

                        # Create a conversation item for the audio response
                        audio_response = {
                            "type": "conversation.item.create",
                            "item": {
                                "type": "message",
                                "role": "assistant",
                                "content": [
                                    {"type": "text", "text": result["message"]}
                                ],
                            },
                        }
                        await self.openai_ws.send(json.dumps(audio_response))

                        # Then initiate the audio generation with this separate call
                        await self.openai_ws.send(
                            json.dumps({"type": "response.create"})
                        )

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

                    if self.response_start_timestamp_twilio is None:
                        self.response_start_timestamp_twilio = (
                            self.latest_media_timestamp
                        )
                        if self.show_timing_math:
                            print(
                                f"Setting start timestamp for new response: {self.response_start_timestamp_twilio}ms"
                            )

                    # Update last_assistant_item safely
                    if response.get("item_id"):
                        self.last_assistant_item = response["item_id"]

                    await self.send_mark()

                # Trigger an interruption
                if response.get("type") == "input_audio_buffer.speech_started":
                    print("Speech started detected.")
                    if self.last_assistant_item:
                        print(
                            f"Interrupting response with id: {self.last_assistant_item}"
                        )
                        await self.handle_speech_started_event()
        except Exception as e:
            print(f"Error in send_to_twilio: {e}")

    async def handle_speech_started_event(self):
        """Handle interruption when the caller's speech starts."""
        print("Handling speech started event.")
        if self.mark_queue and self.response_start_timestamp_twilio is not None:
            elapsed_time = (
                self.latest_media_timestamp - self.response_start_timestamp_twilio
            )
            if self.show_timing_math:
                print(
                    f"Calculating elapsed time for truncation: {self.latest_media_timestamp} - {self.response_start_timestamp_twilio} = {elapsed_time}ms"
                )

            if self.last_assistant_item:
                if self.show_timing_math:
                    print(
                        f"Truncating item with ID: {self.last_assistant_item}, Truncated at: {elapsed_time}ms"
                    )

                truncate_event = {
                    "type": "conversation.item.truncate",
                    "item_id": self.last_assistant_item,
                    "content_index": 0,
                    "audio_end_ms": elapsed_time,
                }
                await self.openai_ws.send(json.dumps(truncate_event))

            await self.send(
                text_data=json.dumps({"event": "clear", "streamSid": self.stream_sid})
            )

            self.mark_queue.clear()
            self.last_assistant_item = None
            self.response_start_timestamp_twilio = None

    async def send_mark(self):
        if self.stream_sid:
            mark_event = {
                "event": "mark",
                "streamSid": self.stream_sid,
                "mark": {"name": "responsePart"},
            }
            await self.send(text_data=json.dumps(mark_event))
            self.mark_queue.append("responsePart")

    async def initialize_session(self):
        """Initialize the OpenAI session"""
        system_message = self.service.get_system_message()

        session_update = {
            "type": "session.update",
            "session": {
                "turn_detection": {"type": "server_vad"},
                "input_audio_format": "g711_ulaw",
                "output_audio_format": "g711_ulaw",
                "voice": self.service.voice,
                "instructions": system_message,
                "modalities": ["text", "audio"],
                "temperature": 0.7,
                # "tools": [
                #     {
                #         "type": "function",
                #         "function": {
                #             "name": "book_test_drive",
                #             "description": "Book a test drive for a car",
                #             "parameters": {
                #                 "type": "object",
                #                 "properties": {
                #                     "car_model": {
                #                         "type": "string",
                #                         "description": "Model of the car",
                #                     },
                #                     "name": {
                #                         "type": "string",
                #                         "description": "User's name",
                #                     },
                #                 },
                #                 "required": ["car_model", "name"],
                #             },
                #         },
                #     }
                # ],
                "tools": [
                    {
                        "type": "function",
                        "name": "book_test_drive",
                        "description": "After select a car, book a test drive.",
                        "parameters": {
                            "type": "object",
                            # "properties": {
                            #     "user_name": {"type": "string"},
                            #     "address": {"type": "string"},
                            # },
                            "properties": {
                                "user_name": {
                                    "type": "string",
                                    "description": "User's name",
                                },
                                "address": {
                                    "type": "string",
                                    "description": "Address for the test drive",
                                },
                            },
                            "required": [
                                "user_name",
                                "address",
                            ],
                        },
                    }
                ],
                "tool_choice": "auto",
            },
        }
        await self.openai_ws.send(json.dumps(session_update))

        # Send initial conversation item to have AI speak first
        await self.send_initial_conversation_item()

    async def send_initial_conversation_item(self):
        """Send initial conversation item if AI talks first."""
        initial_conversation_item = {
            "type": "conversation.item.create",
            "item": {
                "type": "message",
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": "Greet the user with 'Hello there! I am an AI voice assistant. How can I help you?'",
                    }
                ],
            },
        }
        await self.openai_ws.send(json.dumps(initial_conversation_item))
        await self.openai_ws.send(json.dumps({"type": "response.create"}))
