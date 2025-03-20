from pydantic import BaseModel, Field
from typing import Optional, Type
import json
import pandas as pd
from django.db.models import Q
from inventory.models import VehicleDetails  # Adjust import based on your app structure
from langchain.tools import BaseTool
from django.conf import settings
import base64
import asyncio
import json
import websockets
from channels.generic.websocket import AsyncWebsocketConsumer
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


# Base Inventory Query Input
class InventoryQueryInput(BaseModel):
    brand: Optional[str] = Field(default=None, description="Brand of the vehicle")
    model: Optional[str] = Field(default=None, description="Model of the vehicle")
    year: Optional[int] = Field(default=None, description="Year of the vehicle")
    body_style: Optional[str] = Field(
        default=None, description="Body style of the vehicle"
    )
    engine_type: Optional[str] = Field(
        default=None, description="Engine type of the vehicle"
    )
    fuel_type: Optional[str] = Field(
        default=None, description="Fuel type of the vehicle"
    )
    mileage: Optional[int] = Field(
        default=None, description="Maximum mileage of the vehicle"
    )


class GetVehicleInventoryTool(BaseTool):
    name: str = "get_vehicle_inventory"
    description: str = "Fetches available vehicles from the inventory database based on optional filters."
    args_schema: Type[BaseModel] = InventoryQueryInput

    async def _arun(
        self,
        brand: Optional[str] = None,
        model: Optional[str] = None,
        year: Optional[int] = None,
        body_style: Optional[str] = None,
        engine_type: Optional[str] = None,
        fuel_type: Optional[str] = None,
        mileage: Optional[int] = None,
    ):
        vehicles = VehicleDetails.objects.all()
        if brand:
            vehicles = vehicles.filter(brand__icontains=brand)
        if model:
            vehicles = vehicles.filter(model__icontains=model)
        if year:
            vehicles = vehicles.filter(year=year)
        if body_style:
            vehicles = vehicles.filter(body_style__icontains=body_style)
        if engine_type:
            vehicles = vehicles.filter(engine_type__icontains=engine_type)
        if fuel_type:
            vehicles = vehicles.filter(fuel_type__icontains=fuel_type)
        if mileage:
            vehicles = vehicles.filter(mileage__lte=mileage)

        if not vehicles.exists():
            return "No vehicles found matching your criteria."

        inventory_list = list(
            vehicles.values(
                "brand",
                "model",
                "year",
                "body_style",
                "engine_type",
                "fuel_type",
                "mileage",
            )
        )
        return json.dumps(inventory_list, indent=2)


# Helper function for inventory data
async def vehicle_inventory():
    vehicle_inventory_objects = VehicleDetails.objects.values(
        "brand", "model", "year", "mileage", "body_style", "engine_type", "fuel_type"
    )
    return pd.DataFrame(vehicle_inventory_objects)


# 🚗 **Model Selection Tool**
class ModelSelectionInput(BaseModel):
    brand: str = Field(description="Brand of the vehicle")


class GetModelsTool(BaseTool):
    name: str = "get_vehicle_models"
    description: str = "Fetches available vehicle models for a given brand."
    args_schema: Type[BaseModel] = ModelSelectionInput

    def _run(self, brand: str):
        df_inventory = vehicle_inventory()
        models = df_inventory[df_inventory["brand"].str.lower() == brand.lower()][
            "model"
        ].unique()
        return (
            models.tolist()
            if models.size > 0
            else ["No models available for this brand."]
        )


# 📅 **Year Selection Tool**
class YearSelectionInput(BaseModel):
    brand: str = Field(description="Brand of the vehicle")
    model: str = Field(description="Model of the vehicle")


class GetYearsTool(BaseTool):
    name: str = "get_vehicle_years"
    description: str = "Fetches available years for a given brand and model."
    args_schema: Type[BaseModel] = YearSelectionInput

    def _run(self, brand: str, model: str):
        df_inventory = vehicle_inventory()
        years = df_inventory[
            (df_inventory["brand"].str.lower() == brand.lower())
            & (df_inventory["model"].str.lower() == model.lower())
        ]["year"].unique()
        return (
            years.tolist() if years.size > 0 else ["No years available for this model."]
        )


# 🚙 **Body Style Selection Tool**
class BodyStyleSelectionInput(BaseModel):
    brand: str = Field(description="Brand of the vehicle")
    model: str = Field(description="Model of the vehicle")
    year: int = Field(description="Year of the vehicle")


class GetBodyStylesTool(BaseTool):
    name: str = "get_vehicle_body_styles"
    description: str = "Fetches available body styles for a specific vehicle."
    args_schema: Type[BaseModel] = BodyStyleSelectionInput

    def _run(self, brand: str, model: str, year: int):
        df_inventory = vehicle_inventory()
        body_styles = df_inventory[
            (df_inventory["brand"].str.lower() == brand.lower())
            & (df_inventory["model"].str.lower() == model.lower())
            & (df_inventory["year"] == year)
        ]["body_style"].unique()
        return (
            body_styles.tolist()
            if body_styles.size > 0
            else ["No body styles available for this vehicle."]
        )


# ⚙️ **Engine Type Selection Tool**
class EngineTypeSelectionInput(BaseModel):
    brand: str = Field(description="Brand of the vehicle")
    model: str = Field(description="Model of the vehicle")
    year: int = Field(description="Year of the vehicle")


class GetEngineTypesTool(BaseTool):
    name: str = "get_vehicle_engine_types"
    description: str = "Fetches available engine types for a specific vehicle."
    args_schema: Type[BaseModel] = EngineTypeSelectionInput

    def _run(self, brand: str, model: str, year: int):
        df_inventory = vehicle_inventory()
        engine_types = df_inventory[
            (df_inventory["brand"].str.lower() == brand.lower())
            & (df_inventory["model"].str.lower() == model.lower())
            & (df_inventory["year"] == year)
        ]["engine_type"].unique()
        return (
            engine_types.tolist()
            if engine_types.size > 0
            else ["No engine types available for this vehicle."]
        )


# ⛽ **Fuel Type Selection Tool**
class FuelTypeSelectionInput(BaseModel):
    brand: str = Field(description="Brand of the vehicle")
    model: str = Field(description="Model of the vehicle")
    year: int = Field(description="Year of the vehicle")


class GetFuelTypesTool(BaseTool):
    name: str = "get_vehicle_fuel_types"
    description: str = "Fetches available fuel types for a specific vehicle."
    args_schema: Type[BaseModel] = FuelTypeSelectionInput

    def _run(self, brand: str, model: str, year: int):
        df_inventory = vehicle_inventory()
        fuel_types = df_inventory[
            (df_inventory["brand"].str.lower() == brand.lower())
            & (df_inventory["model"].str.lower() == model.lower())
            & (df_inventory["year"] == year)
        ]["fuel_type"].unique()
        return (
            fuel_types.tolist()
            if fuel_types.size > 0
            else ["No fuel types available for this vehicle."]
        )


# 📏 **Mileage Selection Tool**
class MileageSelectionInput(BaseModel):
    brand: str = Field(description="Brand of the vehicle")
    model: str = Field(description="Model of the vehicle")
    year: int = Field(description="Year of the vehicle")


class GetMileageTool(BaseTool):
    name: str = "get_vehicle_mileage"
    description: str = "Fetches mileage for a specific vehicle."
    args_schema: Type[BaseModel] = MileageSelectionInput

    def _run(self, brand: str, model: str, year: int):
        df_inventory = vehicle_inventory()
        mileage = df_inventory[
            (df_inventory["brand"].str.lower() == brand.lower())
            & (df_inventory["model"].str.lower() == model.lower())
            & (df_inventory["year"] == year)
        ]["mileage"].values
        return mileage[0] if mileage.size > 0 else "Mileage data not available."


class BookVehicleInput(BaseModel):
    brand: str = Field(description="Brand of the vehicle")
    model: str = Field(description="Model of the vehicle")
    year: int = Field(description="Year of the vehicle")
    engine_type: Optional[str] = Field(
        default=None, description="Engine type of the vehicle"
    )
    fuel_type: Optional[str] = Field(
        default=None, description="Fuel type of the vehicle"
    )
    body_style: Optional[str] = Field(
        default=None, description="Body style of the vehicle"
    )
    mileage: Optional[int] = Field(
        default=None, description="Mileage of the vehicle (in miles)"
    )


class BookVehicleTool(BaseTool):
    name: str = "book_vehicle"
    description: str = (
        "Books a vehicle for the user after collecting and updating contact details."
    )
    args_schema: Type[BaseModel] = BookVehicleInput

    async def _arun(
        self,
        brand: str,
        model: str,
        year: int,
        engine_type: Optional[str] = None,
        fuel_type: Optional[str] = None,
        body_style: Optional[str] = None,
        mileage: Optional[int] = None,
    ):
        # Simulate booking logic (replace with actual DB interaction)
        return f"Vehicle booked: {brand} {model} {year} with {engine_type}, {fuel_type}, {body_style}, mileage: {mileage}"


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

        # Initialize tools
        self.user_id = self.scope.get("user").id if "user" in self.scope else None
        self.inventory_tool = GetVehicleInventoryTool()
        self.models_tool = GetModelsTool()
        self.years_tool = GetYearsTool()
        self.body_styles_tool = GetBodyStylesTool()
        self.engine_types_tool = GetEngineTypesTool()
        self.fuel_types_tool = GetFuelTypesTool()
        self.mileage_tool = GetMileageTool()
        self.book_vehicle_tool = BookVehicleTool(user_id=self.user_id)

        # Tool registry
        self.tools = {
            "get_vehicle_inventory": self.inventory_tool._run,
            "get_vehicle_models": self.models_tool._run,
            "get_vehicle_years": self.years_tool._run,
            "get_vehicle_body_styles": self.body_styles_tool._run,
            "get_vehicle_engine_types": self.engine_types_tool._run,
            "get_vehicle_fuel_types": self.fuel_types_tool._run,
            "get_vehicle_mileage": self.mileage_tool._run,
            "book_vehicle": self.book_vehicle_tool._run,
        }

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

    async def send_to_twilio(self):
        """Task to send messages to Twilio from OpenAI"""
        try:
            async for openai_message in self.openai_ws:
                response = json.loads(openai_message)
                if response["type"] in self.log_event_types:
                    print(f"Received event: {response['type']}", response)

                print("Type", response.get("type"))

                # Handle function calls
                if response.get("type") == "response.function_call_arguments.delta":
                    print("Function call arguments delta:", response)
                    print("Tools Called Event")

                if response.get("type") == "input_audio_buffer.recognized_speech":
                    if "text" in response and response["text"].strip():
                        user_text = response["text"].strip()
                        print(f"User said: {user_text}")

                # Check for function call completion
                if response.get("type") == "response.function_call_arguments.done":
                    print("Function call complete")

                    # Extract the tool calls from the response output
                    tool_name = response.get("name")
                    if tool_name and tool_name in self.tools:
                        try:
                            # Parse the arguments string to JSON
                            arguments_str = response.get("arguments", "{}")
                            arguments = json.loads(arguments_str)

                            # Execute the corresponding tool
                            tool_result = await self.execute_tool(tool_name, arguments)

                            # Format the result for conversation
                            if isinstance(tool_result, str):
                                result_message = tool_result
                            else:
                                result_message = f"Tool executed successfully: {json.dumps(tool_result)}"

                            # Create a conversation item for the result
                            result_response = {
                                "type": "conversation.item.create",
                                "item": {
                                    "type": "message",
                                    "role": "assistant",
                                    "content": [
                                        {"type": "text", "text": result_message}
                                    ],
                                },
                            }
                            await self.openai_ws.send(json.dumps(result_response))

                            # Then initiate the audio generation
                            await self.openai_ws.send(
                                json.dumps({"type": "response.create"})
                            )
                        except Exception as e:
                            error_message = (
                                f"Error executing tool {tool_name}: {str(e)}"
                            )
                            print(error_message)

                            # Send error as conversation item
                            error_response = {
                                "type": "conversation.item.create",
                                "item": {
                                    "type": "message",
                                    "role": "assistant",
                                    "content": [
                                        {
                                            "type": "text",
                                            "text": f"I encountered an error: {error_message}",
                                        }
                                    ],
                                },
                            }
                            await self.openai_ws.send(json.dumps(error_response))
                            await self.openai_ws.send(
                                json.dumps({"type": "response.create"})
                            )

                    # Handle the specific book_test_drive function that's already implemented
                    elif tool_name == "book_test_drive":
                        arguments_str = response.get("arguments", "{}")
                        arguments = json.loads(arguments_str)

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

    async def execute_tool(self, tool_name, arguments):
        """Execute the specified tool with the given arguments."""
        if tool_name not in self.tools:
            return f"Tool {tool_name} not found"

        tool_function = self.tools[tool_name]

        # Convert the arguments to keyword arguments
        return await asyncio.to_thread(tool_function, **arguments)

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
                "tools": [
                    {
                        "type": "function",
                        "name": "get_vehicle_inventory",
                        "description": "Fetches available vehicles from the inventory database based on optional filters.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "brand": {
                                    "type": "string",
                                    "description": "Brand of the vehicle",
                                },
                                "model": {
                                    "type": "string",
                                    "description": "Model of the vehicle",
                                },
                                "year": {
                                    "type": "integer",
                                    "description": "Year of the vehicle",
                                },
                                "body_style": {
                                    "type": "string",
                                    "description": "Body style of the vehicle",
                                },
                                "engine_type": {
                                    "type": "string",
                                    "description": "Engine type of the vehicle",
                                },
                                "fuel_type": {
                                    "type": "string",
                                    "description": "Fuel type of the vehicle",
                                },
                                "mileage": {
                                    "type": "integer",
                                    "description": "Maximum mileage of the vehicle",
                                },
                            },
                            "required": [],
                        },
                    },
                    {
                        "type": "function",
                        "name": "get_vehicle_models",
                        "description": "Fetches available vehicle models for a given brand.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "brand": {
                                    "type": "string",
                                    "description": "Brand of the vehicle",
                                }
                            },
                            "required": ["brand"],
                        },
                    },
                    {
                        "type": "function",
                        "name": "get_vehicle_years",
                        "description": "Fetches available years for a given brand and model.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "brand": {
                                    "type": "string",
                                    "description": "Brand of the vehicle",
                                },
                                "model": {
                                    "type": "string",
                                    "description": "Model of the vehicle",
                                },
                            },
                            "required": ["brand", "model"],
                        },
                    },
                    {
                        "type": "function",
                        "name": "get_vehicle_body_styles",
                        "description": "Fetches available body styles for a specific vehicle.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "brand": {
                                    "type": "string",
                                    "description": "Brand of the vehicle",
                                },
                                "model": {
                                    "type": "string",
                                    "description": "Model of the vehicle",
                                },
                                "year": {
                                    "type": "integer",
                                    "description": "Year of the vehicle",
                                },
                            },
                            "required": ["brand", "model", "year"],
                        },
                    },
                    {
                        "type": "function",
                        "name": "get_vehicle_engine_types",
                        "description": "Fetches available engine types for a specific vehicle.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "brand": {
                                    "type": "string",
                                    "description": "Brand of the vehicle",
                                },
                                "model": {
                                    "type": "string",
                                    "description": "Model of the vehicle",
                                },
                                "year": {
                                    "type": "integer",
                                    "description": "Year of the vehicle",
                                },
                            },
                            "required": ["brand", "model", "year"],
                        },
                    },
                    {
                        "type": "function",
                        "name": "get_vehicle_fuel_types",
                        "description": "Fetches available fuel types for a specific vehicle.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "brand": {
                                    "type": "string",
                                    "description": "Brand of the vehicle",
                                },
                                "model": {
                                    "type": "string",
                                    "description": "Model of the vehicle",
                                },
                                "year": {
                                    "type": "integer",
                                    "description": "Year of the vehicle",
                                },
                            },
                            "required": ["brand", "model", "year"],
                        },
                    },
                    {
                        "type": "function",
                        "name": "get_vehicle_mileage",
                        "description": "Fetches mileage for a specific vehicle.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "brand": {
                                    "type": "string",
                                    "description": "Brand of the vehicle",
                                },
                                "model": {
                                    "type": "string",
                                    "description": "Model of the vehicle",
                                },
                                "year": {
                                    "type": "integer",
                                    "description": "Year of the vehicle",
                                },
                            },
                            "required": ["brand", "model", "year"],
                        },
                    },
                    {
                        "type": "function",
                        "name": "book_vehicle",
                        "description": "Books a vehicle for the user after collecting and updating contact details.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "brand": {
                                    "type": "string",
                                    "description": "Brand of the vehicle",
                                },
                                "model": {
                                    "type": "string",
                                    "description": "Model of the vehicle",
                                },
                                "year": {
                                    "type": "integer",
                                    "description": "Year of the vehicle",
                                },
                                "engine_type": {
                                    "type": "string",
                                    "description": "Engine type of the vehicle",
                                },
                                "fuel_type": {
                                    "type": "string",
                                    "description": "Fuel type of the vehicle",
                                },
                                "body_style": {
                                    "type": "string",
                                    "description": "Body style of the vehicle",
                                },
                                "mileage": {
                                    "type": "integer",
                                    "description": "Mileage of the vehicle (in miles)",
                                },
                            },
                            "required": ["brand", "model", "year"],
                        },
                    },
                    # Keep your existing book_test_drive tool
                    {
                        "type": "function",
                        "name": "book_test_drive",
                        "description": "After select a car, book a test drive.",
                        "parameters": {
                            "type": "object",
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
                    },
                ],
                "tool_choice": "auto",
            },
        }
        await self.openai_ws.send(json.dumps(session_update))

        # Send initial conversation item to have AI speak first
        await self.send_initial_conversation_item()
