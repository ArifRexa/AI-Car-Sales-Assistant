import json
import base64
import asyncio
import websockets
from django.conf import settings
from channels.generic.websocket import AsyncWebsocketConsumer
from utils.voice_assistant.voice_assistant import AICallService
from utils.voice_assistant.tools import (
    forward_call_to_human,
    collect_and_save_user_information,
    test_drive_book,
    schedule_appointment,
    trade_in,
    user_feedback,
)


class MediaStreamConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        print("New WebSocket Connecting...")

        self.call_sid = self.scope["url_route"]["kwargs"].get("call_sid")
        print(f"New WebSocket Connecting... Call SID: {self.call_sid}")

        self.service = self.get_service()
        await self.service.initialize_inventory()
        self.openai_api_key = settings.OPENAI_API_KEY
        self.stream_sid = None
        self.last_assistant_item = None
        self.openai_ws = None
        self.session_initialized = False

        # Flags for better noise handling
        self.response_in_progress = False
        self.noise_detected = False
        self.consecutive_noise_frames = 0
        self.speech_confidence_threshold = (
            0.85  # High confidence threshold for real speech
        )

        # Response buffer
        self.audio_buffer = []
        self.current_message_id = None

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
            self.twilio_task = asyncio.create_task(self.receive_from_twilio())
            self.openai_task = asyncio.create_task(self.send_to_twilio())

        except Exception as e:
            print(f"Error during WebSocket setup: {e}")
            await self.close()

    def get_service(self):
        return AICallService()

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
            # Process incoming audio
            audio_data = data["media"]["payload"]

            # Check if we're in the middle of an AI response
            if self.response_in_progress:
                # Apply more sophisticated noise detection
                is_speech = await self.is_likely_speech(audio_data)

                if is_speech:
                    # Real speech detected during AI response, increment counter
                    self.consecutive_noise_frames += 1

                    # Only consider it an interruption if we get multiple consecutive speech frames
                    if (
                        self.consecutive_noise_frames >= 3
                    ):  # At least 3 frames of speech to count as interruption
                        # This is likely real speech, handle as interruption
                        audio_append = {
                            "type": "input_audio_buffer.append",
                            "audio": audio_data,
                        }
                        await self.openai_ws.send(json.dumps(audio_append))
                        self.noise_detected = True
                else:
                    # Reset counter for non-speech frames
                    self.consecutive_noise_frames = 0
            else:
                # Not during AI response, forward all audio normally
                audio_append = {
                    "type": "input_audio_buffer.append",
                    "audio": audio_data,
                }
                await self.openai_ws.send(json.dumps(audio_append))

        elif data["event"] == "start":
            self.stream_sid = data["start"]["streamSid"]
            print(f"Incoming stream started: {self.stream_sid}")

        elif data["event"] == "closed":
            print("Incoming stream closed.")
            await self.close()

    async def is_likely_speech(self, audio_data):
        """
        More sophisticated check to determine if audio is likely speech vs background noise
        This is a placeholder implementation - in production you might want to:
        1. Use audio energy levels analysis
        2. Use a local VAD (Voice Activity Detection) model
        3. Track audio patterns over time
        """
        # Simple implementation based on audio energy or predefined noise patterns could go here
        # For demonstration, we'll return a simulated result
        # In a real implementation, you would analyze the audio_data

        # Simulated speech detection logic
        # You would replace this with actual audio analysis
        return False  # Default to assuming it's not speech during AI responses

    async def receive_from_twilio(self):
        pass  # Handled by receive method

    async def send_to_twilio(self):
        try:
            async for openai_message in self.openai_ws:
                response = json.loads(openai_message)

                # Handle function calls consistently
                if response.get("type") == "response.function_call_arguments.done":
                    tool_name = response.get("name")
                    arguments = (
                        json.loads(response["arguments"])
                        if "arguments" in response
                        else {}
                    )

                    # Critical operation - don't allow interruptions
                    self.response_in_progress = True
                    self.consecutive_noise_frames = 0

                    # User information collection
                    if tool_name == "collect_and_save_user_information":
                        result = await collect_and_save_user_information(
                            call_id=self.call_sid,
                            name=arguments.get("name"),
                            phone_number=arguments.get("phone_number"),
                            email=arguments.get("email"),
                        )
                        print("User information collection result:", result)
                        await self.send_text_as_audio(result=result)

                    # Test drive booking
                    elif tool_name == "test_drive_book":
                        result = await test_drive_book(
                            call_id=self.call_sid,
                            brand=arguments.get("brand"),
                            model=arguments.get("model"),
                            date=arguments.get("date"),
                            time=arguments.get("time"),
                        )
                        print("Test drive booking result:", result)
                        await self.send_text_as_audio(result=result)

                    # Schedule appointment
                    elif tool_name == "schedule_appointment":
                        result = await schedule_appointment(
                            call_id=self.call_sid,
                            appointment_type=arguments.get("appointment_type"),
                            date=arguments.get("date"),
                            time=arguments.get("time"),
                        )
                        print("Appointment scheduling result:", result)
                        await self.send_text_as_audio(result=result)

                    # Trade-in
                    elif tool_name == "trade_in":
                        result = await trade_in(
                            call_id=self.call_sid,
                            brand=arguments.get("brand"),
                            model=arguments.get("model"),
                            year=arguments.get("year"),
                            condition=arguments.get("condition"),
                        )
                        print("Trade-in result:", result)
                        await self.send_text_as_audio(result=result)

                    # Forward to human
                    elif tool_name == "forward_to_human":
                        print("Human forwarding requested!")

                        result = await forward_call_to_human(call_sid=self.call_sid)

                        # Simpler check for success
                        if result and result.get("success"):
                            print("Call forwarded successfully")
                            await self.send_text_message(
                                "You will be connected to the Human Representative shortly, Please wait for a moment."
                            )
                            await asyncio.sleep(2)  # Give time for message delivery
                            await self.close()
                        else:
                            error_message = {
                                "status": "error",
                                "message": "Sorry, we couldn't connect you to a human. Please try again.",
                            }
                            await self.send_text_as_audio(result=error_message)

                    elif tool_name == "user_feedback_for_this_call":
                        print("Feedback Taking")
                        feedback = arguments.get("feedback")
                        print("Feedback", feedback)
                        result = await user_feedback(
                            call_id=self.call_sid,
                            feedback=arguments.get("feedback"),
                        )
                        await self.send_text_as_audio(result=result)

                        if result.get("status") == "success":
                            await asyncio.sleep(2)  # Wait for confirmation to be heard
                            await self.graceful_close()

                    # Reset flag after function call response sent
                    self.response_in_progress = False

                # Start buffering audio responses
                if (
                    response.get("type") == "response.audio.delta"
                    and "delta" in response
                ):
                    message_id = response.get("item_id", "default")

                    # Set flag that assistant is speaking
                    self.response_in_progress = True

                    # Handle new message - clear buffer if this is a new message
                    if message_id != self.current_message_id:
                        # Send any buffered audio from previous message
                        if self.audio_buffer:
                            await self.send_buffered_audio()

                        # Reset for new message
                        self.audio_buffer = []
                        self.current_message_id = message_id

                    # Buffer audio chunk
                    audio_payload = base64.b64encode(
                        base64.b64decode(response["delta"])
                    ).decode("utf-8")
                    self.audio_buffer.append(audio_payload)

                    # If we've accumulated enough chunks or it's end of segment, send the buffer
                    if len(self.audio_buffer) >= 5 or response.get(
                        "end_of_segment", False
                    ):
                        await self.send_buffered_audio()

                    if response.get("item_id"):
                        self.last_assistant_item = response["item_id"]

                # Handling audio response completion
                if response.get("type") == "response.complete":
                    # Send any remaining buffered audio
                    if self.audio_buffer:
                        await self.send_buffered_audio()

                    # Reset flags when done speaking
                    self.response_in_progress = False
                    self.consecutive_noise_frames = 0
                    self.current_message_id = None

                # Handle interruptions - only if it's real speech, not noise
                if response.get("type") == "input_audio_buffer.speech_started":
                    # Only handle as interruption if not in critical response
                    if self.last_assistant_item and not self.response_in_progress:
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
                        # Clear buffer on interruption
                        self.audio_buffer = []
                    elif self.response_in_progress:
                        # If we're in the middle of an important response, confirm it's real speech
                        print(
                            "Potential interruption detected during response - checking if valid"
                        )
                        # Only if we've accumulated enough frames to confirm it's speech
                        if self.consecutive_noise_frames >= 3:
                            print("Valid interruption confirmed")
                            # It's confirmed speech, allow interruption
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
                                # Clear buffer on interruption
                                self.audio_buffer = []
                        else:
                            print("Ignoring false interruption (likely noise)")

                # Log errors
                if response.get("type") == "error":
                    print(f"Error from OpenAI: {response}")

        except Exception as e:
            print(f"Error in send_to_twilio: {e}")

    async def send_buffered_audio(self):
        """Send accumulated audio buffer to client"""
        if not self.audio_buffer or not self.stream_sid:
            return

        try:
            for audio_chunk in self.audio_buffer:
                audio_delta = {
                    "event": "media",
                    "streamSid": self.stream_sid,
                    "media": {"payload": audio_chunk},
                }
                await self.send(text_data=json.dumps(audio_delta))
                # Small delay between chunks for smoother audio
                await asyncio.sleep(0.01)

            # Clear buffer after sending
            self.audio_buffer = []
        except Exception as e:
            print(f"Error sending buffered audio: {e}")

    async def send_text_as_audio(self, result):
        print(result.get("message"))

        # Set flag that a response is in progress (don't allow interruptions)
        self.response_in_progress = True

        output = {
            "type": "conversation.item.create",
            "item": {
                "type": "message",
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": f"Say clearly and at a measured pace: {result['message']}",
                    }
                ],
            },
        }
        await self.openai_ws.send(json.dumps(output))
        await self.openai_ws.send(json.dumps({"type": "response.create"}))

        # Allow time for response to begin, but we'll reset the flag when response.complete is received
        await asyncio.sleep(0.5)

    async def initialize_session(self):
        if self.session_initialized:  # Prevent re-initialization
            return

        system_message = self.service.get_system_message()
        session_update = {
            "type": "session.update",
            "session": {
                # CRITICAL CHANGE: Use semantic VAD instead of server VAD
                # This provides more robust speech detection in noisy environments
                "turn_detection": {
                    "type": "semantic_vad",
                    "eagerness": "low",  # Use "low" to avoid false triggers from noise
                    "create_response": True,
                    "interrupt_response": True,
                },
                "input_audio_format": "g711_ulaw",
                "output_audio_format": "g711_ulaw",
                "voice": self.service.voice,
                "instructions": system_message,
                "modalities": ["text", "audio"],
                "temperature": 0.7,
                "tools": [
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
                        "description": "Book test drive for selected car model.",
                        "parameters": {
                            "type": "object",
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
                                    "description": "Appoitnment type like, Technical Call or Technical Assistances",
                                },
                            },
                            "required": ["date", "time", "appointment_type"],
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
                            },
                            "required": ["brand", "model"],
                        },
                    },
                    {
                        "type": "function",
                        "name": "forward_to_human",
                        "description": "Forward call to human after confirming from the user, and only when user asked to talk with a human.",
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
                        "text": "Greet the user with 'Hello there! I am an AI voice assistant for car sales services and trade-in.' Then clearly ask for their name, phone number and email to begin the conversation",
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
        if self.openai_ws and not self.openai_ws.closed:
            await self.openai_ws.close()

        # Close the consumer WebSocket connection
        await self.close()
