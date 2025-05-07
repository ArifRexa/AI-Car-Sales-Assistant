# ====================================================WORKING=========================================================
# # utils/vehicle_trade_in/tools/trade_in_tools.py
# import os
# import random
# import requests
# import pandas as pd
# import geopy.distance
# import logging
# from typing import Type, List, Optional
# from pydantic import BaseModel, Field
# from langchain.tools import BaseTool
# from django.conf import settings
# from vehicle_trade_in.models import TradeInRequest
# from authentication.models import User
#
# logging.basicConfig(level=logging.INFO)
# logger = logging.getLogger(__name__)
#
# DATA_FILE = r"data/Final_Updated_Dealership_Data.csv"
# df_inventory = pd.read_csv(DATA_FILE)
# DEALERSHIPS = df_inventory.to_dict(orient="records")
# GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY")
#
# def get_haversine_distance(coord1, coord2):
#     return geopy.distance.geodesic(coord1, coord2).km
#
# class LocationExtractionInput(BaseModel):
#     address: str = Field(description="Address to extract latitude and longitude")
#
# class LocationExtractionTool(BaseTool):
#     name: str = "get_coordinates"
#     description: str = "Gets latitude and longitude for a given address."
#     args_schema: Type[BaseModel] = LocationExtractionInput
#
#     def _run(self, address: str):
#         if not address:
#             return {"error": "No address provided."}
#         url = f"https://maps.googleapis.com/maps/api/geocode/json?address={address}&key={GOOGLE_MAPS_API_KEY}"
#         response = requests.get(url)
#         if response.status_code == 200:
#             data = response.json()
#             if data["status"] == "OK":
#                 location = data["results"][0]["geometry"]["location"]
#                 return {"latitude": location["lat"], "longitude": location["lng"]}
#             return {"error": "Invalid address."}
#         return {"error": "Failed to fetch coordinates."}
#
# class FindNearestLocationInput(BaseModel):
#     latitude: float = Field(description="Latitude coordinate")
#     longitude: float = Field(description="Longitude coordinate")
#
# class FindNearestLocationTool(BaseTool):
#     name: str = "find_nearest_dealership"
#     description: str = "Finds the nearest dealership and additional dealerships within a 1km radius."
#     args_schema: Type[BaseModel] = FindNearestLocationInput
#
#     def _run(self, latitude: float, longitude: float):
#         if not DEALERSHIPS:
#             return {"error": "No dealerships available."}
#         distances = []
#         for dealer in DEALERSHIPS:
#             try:
#                 dealer_lat = float(dealer["latitude"])
#                 dealer_lng = float(dealer["longitude"])
#             except ValueError:
#                 continue
#             distance = get_haversine_distance((latitude, longitude), (dealer_lat, dealer_lng))
#             distances.append({
#                 "name": dealer["name"],
#                 "address": dealer["address"],
#                 "latitude": dealer_lat,
#                 "longitude": dealer_lng,
#                 "distance_km": round(distance, 2),
#                 "google_maps": f"https://www.google.com/maps/search/?api=1&query={dealer_lat},{dealer_lng}"
#             })
#         if not distances:
#             return {"error": "No dealerships found."}
#         nearest_dealership = min(distances, key=lambda x: x["distance_km"])
#         nearby_dealerships = [d for d in distances if d["distance_km"] <= 1 and d["name"] != nearest_dealership["name"]]
#         result = {"nearest_dealership": nearest_dealership}
#         if nearby_dealerships:
#             result["nearby_dealerships"] = nearby_dealerships
#         return result
#
# class EvaluationInput(BaseModel):
#     car_make: str = Field(description="The make of the car (e.g., BMW)")
#     model: str = Field(description="The model of the car (e.g., i8)")
#     year: int = Field(description="The manufacturing year of the car")
#     initial_price: float = Field(description="The original purchase price of the car")
#     damage_description: Optional[str] = Field(description="Description of any damage", default=None)
#     brief_description: Optional[str] = Field(description="Brief description of the vehicle (optional)", default=None)
#
# class EvaluateTradeInTool(BaseTool):
#     name: str = "evaluate_trade_in"
#     description: str = "Evaluate the trade-in car and suggest a realistic negotiable price based on age and condition."
#     args_schema: Type[BaseModel] = EvaluationInput
#
#     def _run(self, car_make: str, model: str, year: int, initial_price: float, damage_description: Optional[str] = None, brief_description: Optional[str] = None) -> dict:
#         current_year = 2025
#         age = current_year - year
#         depreciation_rate = 0.15
#         condition_factor = 0.9 if damage_description else 1.0
#         if "scratch" in (damage_description or "").lower():
#             condition_factor *= 0.95
#         if "dent" in (damage_description or "").lower():
#             condition_factor *= 0.92
#
#         depreciated_value = initial_price * ((1 - depreciation_rate) ** age) * condition_factor
#         negotiable_price = max(round(depreciated_value, 2), initial_price * 0.2)
#
#         response = (
#             f"Evaluating: {year} {car_make} {model}. Damage: {damage_description or 'None'}. "
#             f"Brief Description: {brief_description or 'None'}. Initial Price: ${initial_price:.2f}. "
#             f"Suggested Negotiable Price: ${negotiable_price:.2f}."
#         )
#         logger.info(f"Evaluated trade-in: {response}")
#         return {"response": response, "suggested_price": negotiable_price}
#
# class ConfirmTradeInTool(BaseTool):
#     name: str = "confirm_trade_in"
#     description: str = "Confirm the trade-in process and provide final instructions."
#
#     def _run(self) -> str:
#         return "Trade-in confirmed! Please bring the necessary documents and visit the nearest dealership."
#
# class AppointmentAvailabilityInput(BaseModel):
#     date: str = Field(description="Preferred appointment date")
#     time: str = Field(description="Preferred appointment time")
#
# class CheckAppointmentAvailabilityTool(BaseTool):
#     name: str = "check_appointment_availability"
#     description: str = "Checks if the preferred appointment date and time are available."
#     args_schema: Type[BaseModel] = AppointmentAvailabilityInput
#
#     def _run(self, date: str, time: str) -> str:
#         if date == "2025-02-30" or time == "15:00":
#             return "Sorry! Your preferred date and time are not available. Please choose another."
#         return f"Appointment available on {date} at {time}."
#
# class FallbackTimeInput(BaseModel):
#     date: str = Field(description="Appointment date to find alternatives")
#     time: str = Field(description="Preferred time to find alternatives for")
#
# class HandleFallbackTimeTool(BaseTool):
#     name: str = "handle_fallback_time"
#     description: str = "Provides alternative appointment times when the preferred time is not available."
#     args_schema: Type[BaseModel] = FallbackTimeInput
#
#     def _run(self, date: str, time: str) -> str:
#         return f"Your preferred time {time} is not available. How about 10:00 or 14:00 on {date}?"
#
# class SuggestTradeInOptionsTool(BaseTool):
#     name: str = "suggest_trade_in_options"
#     description: str = "Suggest up to 3 vehicles from inventory with values nearest to the user's trade-in value."
#
#     def _run(self, trade_in_value: float) -> str:
#         df_inventory['initial_price'] = pd.to_numeric(df_inventory['initial_price'], errors='coerce')
#         df_cleaned = df_inventory.dropna(subset=['initial_price'])
#         df_cleaned['price_difference'] = abs(df_cleaned['initial_price'] - trade_in_value)
#         top_suggestions = df_cleaned.nsmallest(3, 'price_difference')
#         suggestions = [
#             f"{row['car_make']} {row['model']} ({row['year']}) - Price: ${row['initial_price']:.2f}"
#             for _, row in top_suggestions.iterrows()
#         ]
#         return "No suitable trade-in options found in the inventory." if not suggestions else "\n".join(suggestions)
#
# class CalculatePriceDifferenceTool(BaseTool):
#     name: str = "calculate_price_difference"
#     description: str = "Calculate the price difference if the user's vehicle value is less than the suggested trade-in vehicle's price."
#
#     def _run(self, user_vehicle_value: float, suggested_vehicle_price: float) -> str:
#         difference = suggested_vehicle_price - user_vehicle_value
#         if difference > 0:
#             return f"Your vehicle is valued at ${user_vehicle_value}, but the suggested vehicle costs ${suggested_vehicle_price}. You would need to pay an additional ${difference:.2f} to complete the trade-in. Would you like to proceed?"
#         return "No additional payment is required for this trade-in."
#
# class CheckTradeInRequestTool(BaseTool):
#     name: str = "check_trade_in_request"
#     description: str = "Checks the user's trade-in request details and returns them if available."
#
#     def _run(self, user_id: str):
#         try:
#             user = User.objects.get(id=user_id)
#             try:
#                 trade_in = TradeInRequest.objects.filter(user=user).latest('created_at')
#                 response = "✅ **Trade-In Request Found:**\n"
#                 response += f"👤 **Name:** {user.name}\n"
#                 response += f"📧 **Email:** {user.email}\n"
#                 response += f"📞 **Phone:** {user.phone_number or 'Not provided'}\n"
#                 response += f"🏠 **Address:** {user.street_address or 'Not provided'}, {user.zip_code or 'Not provided'}, {user.city or 'Not provided'}, {user.state or 'Not provided'}, {user.country or 'Not provided'}\n"
#                 response += f"📍 **Coordinates:** Lat: {user.lat or 'Not provided'}, Lng: {user.lng or 'Not provided'}\n"
#                 response += f"🌍 **County:** {user.county or 'Not provided'}\n"
#                 if trade_in.dealership_name:
#                     response += f"🚗 **Dealership:** {trade_in.dealership_name} at {trade_in.dealership_address}\n"
#                 if trade_in.model_name:
#                     response += f"🚙 **Vehicle:** {trade_in.model_name}\n"
#                     response += f"📅 **Manufactured:** {trade_in.manufacturing_date or 'Not provided'}\n"
#                     response += f"🛒 **Bought:** {trade_in.buying_date or 'Not provided'}\n"
#                     response += f"⚠️ **Defects:** {trade_in.defects or 'None'}\n"
#                     response += f"💰 **Purchase Price:** ${trade_in.purchase_price or 'Not provided'}\n"
#                     response += f"💵 **Suggested Trade-In Price:** ${trade_in.suggested_trade_in_price or 'Not calculated yet'}\n"
#                 response += "Would you like to update any information? If so, specify the field(s) to update."
#                 return response
#             except TradeInRequest.DoesNotExist:
#                 response = "✅ **User Details Found:**\n"
#                 response += f"👤 **Name:** {user.name}\n"
#                 response += f"📧 **Email:** {user.email}\n"
#                 response += f"📞 **Phone:** {user.phone_number or 'Not provided'}\n"
#                 response += f"🏠 **Address:** {user.street_address or 'Not provided'}, {user.zip_code or 'Not provided'}, {user.city or 'Not provided'}, {user.state or 'Not provided'}, {user.country or 'Not provided'}\n"
#                 response += f"📍 **Coordinates:** Lat: {user.lat or 'Not provided'}, Lng: {user.lng or 'Not provided'}\n"
#                 response += f"🌍 **County:** {user.county or 'Not provided'}\n"
#                 response += "❌ No trade-in request found yet. I will collect the details as we proceed."
#                 return response
#         except User.DoesNotExist:
#             return "❌ User not found. Please ensure you’re authenticated."
#
# class TradeInRequestInput(BaseModel):
#     user_id: str = Field(description="ID of the authenticated user")
#     phone_number: Optional[str] = Field(description="User's phone number", default=None)
#     street_address: Optional[str] = Field(description="User's street address", default=None)
#     zip_code: Optional[str] = Field(description="User's zip code", default=None)
#     city: Optional[str] = Field(description="User's city", default=None)
#     state: Optional[str] = Field(description="User's state", default=None)
#     country: Optional[str] = Field(description="User's country", default=None)
#     lat: Optional[str] = Field(description="User's latitude", default=None)
#     lng: Optional[str] = Field(description="User's longitude", default=None)
#     county: Optional[str] = Field(description="User's county", default=None)
#     dealership_name: Optional[str] = Field(description="Name of the chosen dealership", default=None)
#     dealership_address: Optional[str] = Field(description="Address of the chosen dealership", default=None)
#     model_name: Optional[str] = Field(description="Model name of the vehicle", default=None)
#     manufacturing_date: Optional[str] = Field(description="Manufacturing year of the vehicle", default=None)
#     buying_date: Optional[str] = Field(description="Date the user bought the vehicle", default=None)
#     defects: Optional[str] = Field(description="Description of any scratches or defects", default=None)
#     purchase_price: Optional[float] = Field(description="Price the user paid for the vehicle", default=None)
#     suggested_trade_in_price: Optional[float] = Field(description="Bot-suggested trade-in price", default=None)
#
# class SaveTradeInRequestTool(BaseTool):
#     name: str = "save_trade_in_request"
#     description: str = "Saves or updates user details to User model and trade-in details to TradeInRequest model."
#     args_schema: Type[BaseModel] = TradeInRequestInput
#
#     def _run(self, user_id: str, phone_number: Optional[str] = None, street_address: Optional[str] = None,
#              zip_code: Optional[str] = None, city: Optional[str] = None, state: Optional[str] = None,
#              country: Optional[str] = None, lat: Optional[str] = None, lng: Optional[str] = None,
#              county: Optional[str] = None, dealership_name: Optional[str] = None, dealership_address: Optional[str] = None,
#              model_name: Optional[str] = None, manufacturing_date: Optional[str] = None,
#              buying_date: Optional[str] = None, defects: Optional[str] = None,
#              purchase_price: Optional[float] = None, suggested_trade_in_price: Optional[float] = None):
#         try:
#             user = User.objects.get(id=user_id)
#
#             # Update User model with user-specific data
#             user_data = {}
#             if phone_number is not None:
#                 user_data["phone_number"] = phone_number
#             if street_address is not None:
#                 user_data["street_address"] = street_address
#             if zip_code is not None:
#                 user_data["zip_code"] = zip_code
#             if city is not None:
#                 user_data["city"] = city
#             if state is not None:
#                 user_data["state"] = state
#             if country is not None:
#                 user_data["country"] = country
#             if lat is not None:
#                 user_data["lat"] = lat
#             if lng is not None:
#                 user_data["lng"] = lng
#             if county is not None:
#                 user_data["county"] = county
#             if user_data:
#                 User.objects.filter(id=user_id).update(**user_data)
#
#             # Update or create TradeInRequest with trade-in-specific data
#             trade_in_data = {}
#             if dealership_name is not None:
#                 trade_in_data["dealership_name"] = dealership_name
#             if dealership_address is not None:
#                 trade_in_data["dealership_address"] = dealership_address
#             if model_name is not None:
#                 trade_in_data["model_name"] = model_name
#             if manufacturing_date is not None:
#                 trade_in_data["manufacturing_date"] = manufacturing_date
#             if buying_date is not None:
#                 trade_in_data["buying_date"] = buying_date
#             if defects is not None:
#                 trade_in_data["defects"] = defects
#             if purchase_price is not None:
#                 trade_in_data["purchase_price"] = purchase_price
#             if suggested_trade_in_price is not None:
#                 trade_in_data["suggested_trade_in_price"] = suggested_trade_in_price
#
#             if trade_in_data:
#                 TradeInRequest.objects.update_or_create(
#                     user=user,
#                     defaults=trade_in_data
#                 )
#
#             logger.info(f"Saved data for user {user_id}: User data: {user_data}, Trade-in data: {trade_in_data}")
#             return "Trade-in request details saved successfully!"
#         except User.DoesNotExist:
#             return "User not found. Please ensure you’re authenticated."
#         except Exception as e:
#             logger.error(f"Error saving trade-in request: {str(e)}")
#             return f"Error saving details: {str(e)}"


import logging

# utils/vehicle_trade_in/tools/trade_in_tools.py
import os
from typing import Optional, Type

import geopy.distance
import requests
from django.db.models import DecimalField, F, Func
from langchain.tools import BaseTool
from pydantic import BaseModel, Field

from authentication.models import Customer, Dealer
from inventory.models import VehicleDetails  # Adjust import based on your app structure
from vehicle_trade_in.models import TradeInRequest

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY")


def get_haversine_distance(coord1, coord2):
    return geopy.distance.geodesic(coord1, coord2).km


class LocationExtractionInput(BaseModel):
    address: str = Field(description="Address to extract latitude and longitude")


class LocationExtractionTool(BaseTool):
    name: str = "get_coordinates"
    description: str = "Gets latitude and longitude for a given address."
    args_schema: Type[BaseModel] = LocationExtractionInput

    def _run(self, address: str):
        if not address:
            return {"error": "No address provided."}
        url = f"https://maps.googleapis.com/maps/api/geocode/json?address={address}&key={GOOGLE_MAPS_API_KEY}"
        response = requests.get(url)
        if response.status_code == 200:
            data = response.json()
            if data["status"] == "OK":
                location = data["results"][0]["geometry"]["location"]
                return {"latitude": location["lat"], "longitude": location["lng"]}
            return {"error": "Invalid address."}
        return {"error": "Failed to fetch coordinates."}


class FindNearestLocationInput(BaseModel):
    latitude: float = Field(description="Latitude coordinate")
    longitude: float = Field(description="Longitude coordinate")


class FindNearestLocationTool(BaseTool):
    name: str = "find_nearest_dealership"
    description: str = (
        "Finds the nearest dealership and additional dealerships within a 1km radius."
    )
    args_schema: Type[BaseModel] = FindNearestLocationInput

    def _run(self, latitude: float, longitude: float):
        # Placeholder: Implement if you have dealership coordinates linked to dealer_id
        return {"error": "Dealership lookup not implemented yet."}


class EvaluationInput(BaseModel):
    car_make: str = Field(description="The make of the car (e.g., BMW)")
    model: str = Field(description="The model of the car (e.g., i8)")
    year: int = Field(description="The manufacturing year of the car")
    initial_price: float = Field(description="The original purchase price of the car")
    damage_description: Optional[str] = Field(
        description="Description of any damage", default=None
    )
    brief_description: Optional[str] = Field(
        description="Brief description of the vehicle (optional)", default=None
    )


class EvaluateTradeInTool(BaseTool):
    name: str = "evaluate_trade_in"
    description: str = "Evaluate the trade-in car and suggest a realistic negotiable price based on age and condition."
    args_schema: Type[BaseModel] = EvaluationInput

    def _run(
        self,
        car_make: str,
        model: str,
        year: int,
        initial_price: float,
        damage_description: Optional[str] = None,
        brief_description: Optional[str] = None,
    ) -> dict:
        current_year = 2025
        age = current_year - year
        depreciation_rate = 0.15
        condition_factor = 0.9 if damage_description else 1.0
        if "scratch" in (damage_description or "").lower():
            condition_factor *= 0.95
        if "dent" in (damage_description or "").lower():
            condition_factor *= 0.92

        depreciated_value = (
            initial_price * ((1 - depreciation_rate) ** age) * condition_factor
        )
        negotiable_price = max(round(depreciated_value, 2), initial_price * 0.2)

        response = (
            f"Evaluating: {year} {car_make} {model}. Damage: {damage_description or 'None'}. "
            f"Brief Description: {brief_description or 'None'}. Initial Price: ${initial_price:.2f}. "
            f"Suggested Negotiable Price: ${negotiable_price:.2f}."
        )
        logger.info(f"Evaluated trade-in: {response}")
        return {"response": response, "suggested_price": negotiable_price}


class ConfirmTradeInTool(BaseTool):
    name: str = "confirm_trade_in"
    description: str = "Confirm the trade-in process and provide final instructions."

    def _run(self) -> str:
        return "Trade-in confirmed! Please bring the necessary documents and visit the nearest dealership to finalize your selected car trade-in."


class AppointmentAvailabilityInput(BaseModel):
    date: str = Field(description="Preferred appointment date")
    time: str = Field(description="Preferred appointment time")


class CheckAppointmentAvailabilityTool(BaseTool):
    name: str = "check_appointment_availability"
    description: str = (
        "Checks if the preferred appointment date and time are available."
    )
    args_schema: Type[BaseModel] = AppointmentAvailabilityInput

    def _run(self, date: str, time: str) -> str:
        if date == "2025-02-30" or time == "15:00":
            return "Sorry! Your preferred date and time are not available. Please choose another."
        return f"Appointment available on {date} at {time}."


class FallbackTimeInput(BaseModel):
    date: str = Field(description="Appointment date to find alternatives")
    time: str = Field(description="Preferred time to find alternatives for")


class HandleFallbackTimeTool(BaseTool):
    name: str = "handle_fallback_time"
    description: str = "Provides alternative appointment times when the preferred time is not available."
    args_schema: Type[BaseModel] = FallbackTimeInput

    def _run(self, date: str, time: str) -> str:
        return f"Your preferred time {time} is not available. How about 10:00 or 14:00 on {date}?"


class SuggestTradeInOptionsToolInput(BaseModel):
    trade_in_value: float = Field(description="Trade in value in float")


class SuggestTradeInOptionsTool(BaseTool):
    name: str = "suggest_trade_in_options"
    description: str = "Suggest up to 3 vehicles from inventory_vehicle details with prices nearest to the user's trade-in value."
    args_schema: Type[BaseModel] = SuggestTradeInOptionsToolInput

    dealer_id: Optional[int] = None

    def __init__(self, dealer_id, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.dealer_id = dealer_id

    def _run(self, trade_in_value: float) -> dict:
        print("Type", type(trade_in_value))

        # Validate trade_in_value
        if trade_in_value is None:
            return {
                "response": "Error: Trade-in value cannot be None. Please provide a valid trade-in value."
            }

        try:
            trade_in_value = float(trade_in_value)
            print("Type", type(trade_in_value))

            vehicles = (
                VehicleDetails.objects.filter(dealer_id=self.dealer_id)
                .annotate(
                    price_difference=Func(
                        F("price") - trade_in_value,
                        function="ABS",
                        output_field=DecimalField(
                            max_digits=10, decimal_places=2
                        ),  # Specify output type
                    )
                )
                .order_by("price_difference")[:3]
            )

            suggestions = [
                {
                    "brand": vehicle.brand,
                    "model": vehicle.model,
                    "year": str(vehicle.year) if vehicle.year else "N/A",
                    "price": float(vehicle.price) if vehicle.price is not None else 0.0,
                    "vin": vehicle.vin,
                    "display": (
                        f"vin: {vehicle.vin}, Brand: {vehicle.brand}, Model: {vehicle.model} "
                        f"({str(vehicle.year) if vehicle.year else 'N/A'}) - "
                        f"Price: ${float(vehicle.price):.2f}"
                        if vehicle.price is not None
                        else "Price: N/A"
                    ),
                }
                for vehicle in vehicles
            ]

            if not suggestions:
                return {
                    "response": "No suitable trade-in options found in the inventory."
                }

            return {
                "response": "Here are some suggested cars:\n"
                + "\n".join([s["display"] for s in suggestions])
                + "\nWhich one would you like to choose? Please provide the Vehicle Identification Number (VIN).",
                "suggestions": suggestions,
            }
        except ValueError:
            return {
                "response": "Error: Invalid trade-in value. Please provide a valid number."
            }
        except Exception as e:
            print(str(e))
            return {"response": f"Error: An unexpected issue occurred: {str(e)}"}


class CalculatePriceDifferenceTool(BaseTool):
    name: str = "calculate_price_difference"
    description: str = "Calculate the price difference if the user's vehicle value is less than the suggested trade-in vehicle's price."

    def _run(self, user_vehicle_value: float, suggested_vehicle_price: float) -> str:
        difference = suggested_vehicle_price - user_vehicle_value
        if difference > 0:
            return f"Your vehicle is valued at ${user_vehicle_value:.2f}, but the suggested vehicle costs ${suggested_vehicle_price:.2f}. You would need to pay an additional ${difference:.2f} to complete the trade-in. Would you like to proceed?"
        return "No additional payment is required for this trade-in."


# class CheckTradeInRequestTool(BaseTool):
#     name: str = "check_trade_in_request"
#     description: str = "Checks the user's trade-in request details and returns them if available."

#     def _run(self, user_id: str):
#         try:
#             user = User.objects.get(id=user_id)
#             try:
#                 trade_in = TradeInRequest.objects.filter(user=user).latest('created_at')
#                 response = "✅ **Trade-In Request Found:**\n"
#                 response += f"👤 **Name:** {user.name}\n"
#                 response += f"📧 **Email:** {user.email}\n"
#                 response += f"📞 **Phone:** {user.phone_number or 'Not provided'}\n"
#                 response += f"🏠 **Address:** {user.street_address or 'Not provided'}, {user.zip_code or 'Not provided'}, {user.city or 'Not provided'}, {user.state or 'Not provided'}, {user.country or 'Not provided'}\n"
#                 response += f"📍 **Coordinates:** Lat: {user.lat or 'Not provided'}, Lng: {user.lng or 'Not provided'}\n"
#                 response += f"🌍 **County:** {user.county or 'Not provided'}\n"
#                 if trade_in.dealership_name:
#                     response += f"🚗 **Dealership:** {trade_in.dealership_name} at {trade_in.dealership_address}\n"
#                 if trade_in.model_name:
#                     response += f"🚙 **Vehicle:** {trade_in.model_name}\n"
#                     response += f"📅 **Manufactured:** {trade_in.manufacturing_date or 'Not provided'}\n"
#                     response += f"🛒 **Bought:** {trade_in.buying_date or 'Not provided'}\n"
#                     response += f"⚠️ **Defects:** {trade_in.defects or 'None'}\n"
#                     response += f"💰 **Purchase Price:** ${trade_in.purchase_price or 'Not provided'}\n"
#                     response += f"💵 **Suggested Trade-In Price:** ${trade_in.suggested_trade_in_price or 'Not calculated yet'}\n"
#                 if trade_in.selected_car_make:
#                     response += f"✅ **Selected Car:** {trade_in.selected_car_make} {trade_in.selected_car_model} ({trade_in.selected_car_year}) - Price: ${trade_in.selected_car_price or 'Not provided'}\n"
#                 response += "Would you like to update any information? If so, specify the field(s) to update."
#                 return response
#             except TradeInRequest.DoesNotExist:
#                 response = "✅ **User Details Found:**\n"
#                 response += f"👤 **Name:** {user.name}\n"
#                 response += f"📧 **Email:** {user.email}\n"
#                 response += f"📞 **Phone:** {user.phone_number or 'Not provided'}\n"
#                 response += f"🏠 **Address:** {user.street_address or 'Not provided'}, {user.zip_code or 'Not provided'}, {user.city or 'Not provided'}, {user.state or 'Not provided'}, {user.country or 'Not provided'}\n"
#                 response += f"📍 **Coordinates:** Lat: {user.lat or 'Not provided'}, Lng: {user.lng or 'Not provided'}\n"
#                 response += f"🌍 **County:** {user.county or 'Not provided'}\n"
#                 response += "❌ No trade-in request found yet. I will collect the details as we proceed."
#                 return response
#         except User.DoesNotExist:
#             return "❌ User not found. Please ensure you’re authenticated."


######################
# new check trade in request tool
#######################


class CheckTradeInRequestTool(BaseTool):
    name: str = "check_trade_in_request"
    description: str = (
        "Checks the customer's trade-in request details and returns them if available."
    )
    dealer_id: Optional[int] = None

    def __init__(self, dealer_id, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.dealer_id = dealer_id

    def _run(self, email: str):
        try:
            customer = Customer.objects.get(email=email)
            trade_in = (
                TradeInRequest.objects.filter(
                    customer=customer, dealer_id=self.dealer_id
                )
                .select_related("dealer", "dealer__user")
                .latest("created_at")
            )
            response = "✅ **Trade-In Request Found:**\n"
            response += f"👤 **Name:** {customer.name}\n"
            response += f"📧 **Email:** {customer.email}\n"
            response += f"📞 **Phone:** {customer.phone_number or 'Not provided'}\n"

            if trade_in.dealer:
                response += f"🚗 **Dealership:** {trade_in.dealer.business_name} at {trade_in.dealer.user.street_address or 'Not provided'}, {trade_in.dealer.user.zip_code or 'Not provided'}, {trade_in.dealer.user.city or 'Not provided'}, {trade_in.dealer.user.state or 'Not provided'}, {trade_in.dealer.user.country or 'Not provided'}\n"
            if trade_in.selected_vehicle:
                response += f"🚙 **Vehicle:** {trade_in.model_name}\n"
                response += f"📅 **Manufactured:** {trade_in.manufacturing_date or 'Not provided'}\n"
                response += f"🛒 **Bought:** {trade_in.buying_date or 'Not provided'}\n"
                response += f"⚠️ **Defects:** {trade_in.defects or 'no defects'}\n"
                response += f"💰 **Purchase Price:** ${trade_in.purchase_price or 'Not provided'}\n"
                response += f"💵 **Suggested Trade-In Price:** ${trade_in.ai_suggested_trade_in_price or 'Not calculated yet'}\n"
            # if trade_in.selected_vehicle:
            #     response += f"✅ **Selected Car:** {trade_in.selected_vehicle.brand} {trade_in.selected_vehicle.model} ({trade_in.selected_car_year}) - Price: ${trade_in.selected_car_price or 'Not provided'}\n"
            response += "Would you like to update any information? If so, specify the field(s) to update."
            return response
        except TradeInRequest.DoesNotExist:
            response = "✅ **customer Details Found:**\n"
            response += f"👤 **Name:** {customer.name}\n"
            response += f"📧 **Email:** {customer.email}\n"
            response += f"📞 **Phone:** {customer.phone_number or 'Not provided'}\n"
            response += "❌ No trade-in request found yet. I will collect the details as we proceed."
            return response
        except Customer.DoesNotExist:
            return "❌ Customer not found. Please Provide Your Email Address."


# utils/vehicle_trade_in/tools/trade_in_tools.py (showing only the affected parts)


class TradeInRequestInput(BaseModel):
    model_name: Optional[str] = Field(
        description="Model name of the vehicle", default=None
    )
    manufacturing_date: Optional[str] = Field(
        description="Manufacturing year of the vehicle", default=None
    )
    buying_date: Optional[str] = Field(
        description="Date the user bought the vehicle", default=None
    )
    defects: Optional[str] = Field(
        description="Description of any scratches or defects", default=None
    )
    purchase_price: Optional[float] = Field(
        description="Price the user paid for the vehicle", default=None
    )
    ai_suggested_trade_in_price: Optional[float] = Field(
        description="ai-suggested trade-in price", default=None
    )
    customer_expected_trade_in_price: Optional[float] = Field(
        description="customer expected price", default=None
    )
    customer_email: Optional[str] = Field(description="Customer's email", default=None)
    customer_name: Optional[str] = Field(description="Customer's name", default=None)
    customer_phone_number: Optional[str] = Field(
        description="Customer's Phone number", default=None
    )
    selected_vehicle_vin: Optional[str] = Field(
        description="customer selected Vehicle identification number(vin) ",
        default=None,
    )


class SaveTradeInRequestTool(BaseTool):
    name: str = "save_trade_in_request"
    description: str = "Saves or updates customer details to Customer model and trade-in details to TradeInRequest model."
    args_schema: Type[BaseModel] = TradeInRequestInput
    dealer_id: Optional[str] = None

    def __init__(self, dealer_id, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.dealer_id = dealer_id

    def _run(
        self,
        customer_email: Optional[str] = None,
        customer_name: Optional[str] = None,
        customer_phone_number: Optional[str] = None,
        model_name: Optional[str] = None,
        manufacturing_date: Optional[str] = None,
        buying_date: Optional[str] = None,
        defects: Optional[str] = None,
        purchase_price: Optional[float] = None,
        ai_suggested_trade_in_price: Optional[float] = None,
        customer_expected_trade_in_price: Optional[float] = None,
        selected_vehicle_vin: Optional[str] = None,
    ):
        try:
            dealer = Dealer.objects.get(id=self.dealer_id)
            customer, _ = Customer.objects.get_or_create(email=customer_email)
            # Update Customer model with customer-specific data
            # customer_data = {}
            if customer_phone_number is not None:
                customer.phone_number = customer_phone_number
            if customer_email is not None:
                customer.email = customer_email
            if customer_name is not None:
                customer.name = customer_name
            if customer_phone_number or customer_name or customer_email:
                customer.save()

            # Update or create TradeInRequest with trade-in-specific data
            trade_in_data = {}
            if model_name is not None:
                trade_in_data["model_name"] = model_name
            if manufacturing_date is not None:
                trade_in_data["manufacturing_date"] = manufacturing_date
            if buying_date is not None:
                trade_in_data["buying_date"] = buying_date

            if defects is not None:
                trade_in_data["defects"] = defects

            if purchase_price is not None:
                trade_in_data["purchase_price"] = purchase_price

            if ai_suggested_trade_in_price is not None:
                trade_in_data["ai_suggested_trade_in_price"] = (
                    ai_suggested_trade_in_price
                )

            if customer_expected_trade_in_price is not None:
                trade_in_data["customer_expected_trade_in_price"] = (
                    customer_expected_trade_in_price
                )

            if selected_vehicle_vin is not None:
                trade_in_data["selected_vehicle"] = VehicleDetails.objects.get(
                    vin=selected_vehicle_vin, dealer=dealer
                )

            if trade_in_data:
                TradeInRequest.objects.update_or_create(
                    dealer=dealer,
                    customer=customer,
                    defaults=trade_in_data,
                )

            logger.info(
                f"Saved data for user {customer_email}: Trade-in data: {trade_in_data}"
            )
            return "Trade-in request details saved successfully!"
        except Customer.DoesNotExist:
            return (
                "Customer not found. Please Provide Your email, name and phone number."
            )
        except Dealer.DoesNotExist:
            return "Dealer not found. Please ensure you’re authenticated."
        except Exception as e:
            logger.error(f"Error saving trade-in request: {str(e)}")
            return f"Error saving details: {str(e)}"
