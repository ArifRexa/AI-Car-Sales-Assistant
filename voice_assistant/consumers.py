import os
import json
import asyncio
import base64
from channels.generic.websocket import AsyncWebsocketConsumer
from django.conf import settings
import websockets
from voice_assistant.models import CallHistory
# Assuming these are the correct imports for your project

from utils.voice_assistant.voice_assistant import AICallService

from channels.db import database_sync_to_async


async def collect_and_save_user_information(
    call_id, name, phone_number, email, address
):
    """Collect user information, and save user information"""
    try:
        print("Collecting user information", name, phone_number, email, address)

        @database_sync_to_async
        def save_user_info():
            call_obj = CallHistory.objects.get(call_sid=call_id)
            call_obj.user_name = name
            call_obj.user_email = email
            call_obj.user_phone_number = phone_number
            call_obj.user_address = address
            call_obj.save()
            return True

        await save_user_info()

        return {"status": "success", "message": "Information saved successfully"}
    except CallHistory.DoesNotExist:
        return {
            "status": "error",
            "message": f"No call history found for call_id {call_id}",
        }
    except Exception as e:
        print(e)
        return {
            "status": "error",
            "message": f"Error saving user information: {str(e)}",
        }


async def test_drive_book(call_id, brand, model, date, time):
    """Function to book a test drive and store it in the database asynchronously."""
    try:
        print("Collecting test drive information", brand, model, date, time)

        @database_sync_to_async
        def save_test_drive_information():
            call_obj = CallHistory.objects.get(call_sid=call_id)
            call_obj.purpose = "test_drive"

            purpose_details = {
                "brand": brand,
                "model": model,
                "date": date,
                "time": time,
            }
            call_obj.purpose_details = purpose_details
            call_obj.save()
            return True

        await save_test_drive_information()
        return {
            "status": "success",
            "message": "Test Drive booked successfully, our human agent will contact with you soon.",
        }

    except CallHistory.DoesNotExist:
        return {
            "status": "error",
            "message": f"No call history found for call_id {call_id}",
        }
    except Exception as e:
        print(e)
        return {
            "status": "error",
            "message": f"Error saving test drive information: {str(e)}",
        }


async def schedule_appointment(call_id, date, time, appointment_type):
    """Function to schedule an appointment and store it in the database asynchronously."""
    try:
        print("Collecting test drive information", appointment_type, date, time)

        @database_sync_to_async
        def save_test_drive_information():
            call_obj = CallHistory.objects.get(call_sid=call_id)
            call_obj.purpose = "technical_assistance"

            purpose_details = {
                "appointment_type": appointment_type,
                "date": date,
                "time": time,
            }
            call_obj.purpose_details = purpose_details
            call_obj.save()
            return True

        await save_test_drive_information()
        return {
            "status": "success",
            "message": "Appoitnment booked successfully, our human agent will contact with you soon.",
        }

    except CallHistory.DoesNotExist:
        return {
            "status": "error",
            "message": f"No call history found for call_id {call_id}",
        }
    except Exception as e:
        print(e)
        return {
            "status": "error",
            "message": f"Error saving appoitnment booking information: {str(e)}",
        }


async def trade_in(call_id, brand, model, year=None, condition=None):
    """Function to collect trade-in details and store it in the database asynchronously."""
    try:
        print("Collecting trade_in information", brand, model, year, condition)

        @database_sync_to_async
        def save_test_drive_information():
            call_obj = CallHistory.objects.get(call_sid=call_id)
            call_obj.purpose = "trade_in"

            purpose_details = {
                "brand": brand,
                "model": model,
                "year": year,
                "condition": condition,
            }
            call_obj.purpose_details = purpose_details
            call_obj.save()
            return True

        await save_test_drive_information()
        return {
            "status": "success",
            "message": "You car information saved successfully, our agent will contact you for a good deal.",
        }

    except CallHistory.DoesNotExist:
        return {
            "status": "error",
            "message": f"No call history found for call_id {call_id}",
        }
    except Exception as e:
        print(e)
        return {
            "status": "error",
            "message": f"Error saving trade-in information: {str(e)}",
        }


# WebSocket consumer for media stream handling
# WebSocket consumer for media stream handling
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
            # active_response = False
            last_message = None
            async for openai_message in self.openai_ws:
                response = json.loads(openai_message)

                # User information tool handle
                if response.get("type") == "response.function_call_arguments.done":
                    if response.get("name") == "collect_and_save_user_information":
                        arguments = json.loads(response["arguments"])

                        name = arguments.get("name")
                        phone_number = arguments.get("phone_number")
                        email = arguments.get("email")
                        address = arguments.get("address")

                        result = await collect_and_save_user_information(
                            call_id=self.call_sid,
                            name=name,
                            phone_number=phone_number,
                            email=email,
                            address=address,
                        )
                        print("Result", result)
                        await self.send_text_as_audio(result=result)

                        # tool_output = {
                        #     "type": "conversation.item.create",
                        #     "previous_item_id": self.last_assistant_item,
                        #     "item": {
                        #         "id": self.stream_sid,
                        #         "call_id": self.call_sid,
                        #         "type": "function_call_output",
                        #         "output": result.get("message"),
                        #     },
                        # }
                        # # await self.send_text_as_audio(result=result)
                        # await self.openai_ws.send(json.dumps(tool_output))
                        # await self.openai_ws.send(
                        #     json.dumps({"type": "response.create"})
                        # )

                    # test drive booking tool handle
                    if response.get("name") == "test_drive_book":
                        arguments = json.loads(response["arguments"])

                        brand = arguments.get("brand")
                        model = arguments.get("model")
                        date = arguments.get("date")
                        time = arguments.get("time")

                        result = await test_drive_book(
                            call_id=self.call_sid,
                            brand=brand,
                            model=model,
                            date=date,
                            time=time,
                        )
                        print("Result", result)
                        await self.send_text_as_audio(result=result)

                    # schedule_appointment tool handle
                    if response.get("name") == "schedule_appointment":
                        arguments = json.loads(response["arguments"])

                        appointment_type = arguments.get("appointment_type")
                        date = arguments.get("date")
                        time = arguments.get("time")

                        result = await schedule_appointment(
                            call_id=self.call_sid,
                            appointment_type=appointment_type,
                            date=date,
                            time=time,
                        )
                        print("Result", result)
                        await self.send_text_as_audio(result=result)

                    # trade-in tool handle
                    if response.get("name") == "trade_in":
                        arguments = json.loads(response["arguments"])

                        brand = arguments.get("brand")
                        model = arguments.get("model")
                        year = arguments.get("year")
                        condition = arguments.get("condition")

                        result = await trade_in(
                            call_id=self.call_sid,
                            brand=brand,
                            model=model,
                            year=year,
                            condition=condition,
                        )
                        print("Result", result)
                        await self.send_text_as_audio(result=result)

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

                # Handle interruptions (user starts speaking, stop sending responses)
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
                    # active_response = False

                # Log errors
                if response.get("type") == "error":
                    print(f"Error from OpenAI: {response}")
                    # active_response = False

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
                        "text": f"Say: {result['message']}",
                    }
                ],
            },
        }
        await self.openai_ws.send(json.dumps(output))
        await self.openai_ws.send(json.dumps({"type": "response.create"}))

        # message = result.get("message", None)
        # audio_response = {
        #     "type": "conversation.item.create",
        #     "item": {
        #         "type": "message",
        #         "role": "assistant",
        #         "content": [
        #             {
        #                 "type": "text",
        #                 "text": message,
        #             }
        #         ],
        #     },
        # }
        # await self.openai_ws.send(json.dumps(audio_response))

        # # Trigger audio generation explicitly
        # response_create = {
        #     "type": "response.create",
        #     "response": {
        #         "modalities": ["text", "audio"],
        #         "instructions": f"Please say the following: {message}",
        #         "voice": self.service.voice,
        #         "temperature": 0.7,
        #         "output_audio_format": "g711_ulaw",
        #     },
        # }
        # await self.openai_ws.send(json.dumps(response_create))
        # print("Sent response.create event")  # Debug log

    async def initialize_session(self):
        if self.session_initialized:  # Prevent re-initialization
            return

        system_message = self.service.get_system_message()
        session_update = {
            "type": "session.update",
            "session": {
                "turn_detection": {
                    "type": "server_vad",
                    "threshold": 0.5,
                    "prefix_padding_ms": 300,
                    "silence_duration_ms": 1000,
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
                        "description": "At the very beginning of the call collect user information",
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
                                "address": {
                                    "type": "string",
                                    "description": "User's Address",
                                },
                            },
                            "required": ["name", "phone_number", "email", "address"],
                        },
                    },
                    {
                        "type": "function",
                        "name": "test_drive_book",
                        "description": "If user wants to book the test drive xecute this tool.",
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
                                    "description": "Schedule Future Date",
                                },
                                "time": {
                                    "type": "string",
                                    "description": "Schedule Future time",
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
                        "description": "Trade or Exchange car",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "brand": {
                                    "type": "string",
                                    "description": "Schedule Future Date",
                                },
                                "model": {
                                    "type": "string",
                                    "description": "Schedule Future time",
                                },
                                "year": {
                                    "type": "string",
                                    "description": "Schedule Future time",
                                },
                                "condition": {
                                    "type": "string",
                                    "description": "Appoitnment type like, Technical Call or Technical Assistances",
                                },
                            },
                            "required": ["brand", "model"],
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
                        "text": "Greet the user with 'Hello there! I am an AI voice assistant. How can I help you?'",
                    }
                ],
            },
        }
        await self.openai_ws.send(json.dumps(initial_conversation_item))
        await self.openai_ws.send(json.dumps({"type": "response.create"}))
