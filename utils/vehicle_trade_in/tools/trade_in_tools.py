# import os
# import json
# import random
# import requests
# import pandas as pd
# import geopy.distance
# from typing import Type, List, Optional
# from pydantic import BaseModel, Field
# from langchain.tools import BaseTool
# from django.conf import settings
# from vehicle_trade_in.models import ContactDetails

# # Load dealership data
# DATA_FILE = r"data/Final_Updated_Dealership_Data.csv"
# df_inventory = pd.read_csv(DATA_FILE)
# DEALERSHIPS = df_inventory.to_dict(orient="records")
# GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY")

# def get_haversine_distance(coord1, coord2):
#     return geopy.distance.geodesic(coord1, coord2).km

# class LocationExtractionInput(BaseModel):
#     address: str = Field(description="Address to extract latitude and longitude")

# class LocationExtractionTool(BaseTool):
#     name: str = "get_coordinates"
#     description: str = "Gets latitude and longitude for a given address."
#     args_schema: Type[BaseModel] = LocationExtractionInput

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

# class FindNearestLocationInput(BaseModel):
#     latitude: float = Field(description="Latitude coordinate")
#     longitude: float = Field(description="Longitude coordinate")

# class FindNearestLocationTool(BaseTool):
#     name: str = "find_nearest_dealership"
#     description: str = "Finds the nearest dealership and additional dealerships within a 1km radius."
#     args_schema: Type[BaseModel] = FindNearestLocationInput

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

# class GetCarMakesTool(BaseTool):
#     name: str = "get_car_makes"
#     description: str = "Fetch available car makes from the inventory."

#     def _run(self) -> List[str]:
#         return df_inventory["car_make"].unique().tolist()

# class CarModelInput(BaseModel):
#     car_make: str = Field(description="Car make")

# class GetCarModelsTool(BaseTool):
#     name: str = "get_car_models"
#     description: str = "Fetch car models for a given car make."
#     args_schema: Type[BaseModel] = CarModelInput

#     def _run(self, car_make: str) -> List[str]:
#         return df_inventory[df_inventory["car_make"].str.lower() == car_make.lower()]["model"].unique().tolist()

# class EvaluationInput(BaseModel):
#     car_make: str
#     model: str
#     year: int
#     initial_price: float
#     damage_description: Optional[str]
#     brief_description: Optional[str]

# class EvaluateTradeInTool(BaseTool):
#     name: str = "evaluate_trade_in"
#     description: str = "Evaluate the trade-in car and suggest a negotiable price."
#     args_schema: Type[BaseModel] = EvaluationInput

#     def _run(self, car_make: str, model: str, year: int, initial_price: float, damage_description: Optional[str] = None, brief_description: Optional[str] = None) -> str:
#         negotiable_price = round(initial_price * random.uniform(0.85, 0.95), 2)
#         return (f"Evaluating: {year} {car_make} {model}. Damage: {damage_description or 'None'}. "
#                 f"Brief Description: {brief_description or 'None'}. Initial Price: ${initial_price:.2f}. "
#                 f"Suggested Negotiable Price: ${negotiable_price:.2f}.")

# class ConfirmTradeInTool(BaseTool):
#     name: str = "confirm_trade_in"
#     description: str = "Confirm the trade-in process and provide final instructions."

#     def _run(self) -> str:
#         return "Trade-in confirmed! Please bring the necessary documents and visit the nearest dealership."

# class AppointmentAvailabilityInput(BaseModel):
#     date: str = Field(description="Preferred appointment date")
#     time: str = Field(description="Preferred appointment time")

# class CheckAppointmentAvailabilityTool(BaseTool):
#     name: str = "check_appointment_availability"
#     description: str = "Checks if the preferred appointment date and time are available."
#     args_schema: Type[BaseModel] = AppointmentAvailabilityInput

#     def _run(self, date: str, time: str) -> str:
#         if date == "2025-02-30" or time == "15:00":
#             return "Sorry! Your preferred date and time are not available. Please choose another."
#         return f"Appointment available on {date} at {time}."

# class FallbackTimeInput(BaseModel):
#     date: str = Field(description="Appointment date to find alternatives")
#     time: str = Field(description="Preferred time to find alternatives for")

# class HandleFallbackTimeTool(BaseTool):
#     name: str = "handle_fallback_time"
#     description: str = "Provides alternative appointment times when the preferred time is not available."
#     args_schema: Type[BaseModel] = FallbackTimeInput

#     def _run(self, date: str, time: str) -> str:
#         return f"Your preferred time {time} is not available. How about 10:00 or 14:00 on {date}?"

# class SuggestTradeInOptionsTool(BaseTool):
#     name: str = "suggest_trade_in_options"
#     description: str = "Suggest up to 3 vehicles from inventory with values nearest to the user's trade-in value."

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

# class CalculatePriceDifferenceTool(BaseTool):
#     name: str = "calculate_price_difference"
#     description: str = "Calculate the price difference if the user's vehicle value is less than the suggested trade-in vehicle's price."

#     def _run(self, user_vehicle_value: float, suggested_vehicle_price: float) -> str:
#         difference = suggested_vehicle_price - user_vehicle_value
#         if difference > 0:
#             return f"Your vehicle is valued at ${user_vehicle_value}, but the suggested vehicle costs ${suggested_vehicle_price}. You would need to pay an additional ${difference:.2f} to complete the trade-in. Would you like to proceed?"
#         return "No additional payment is required for this trade-in."

# class CheckContactDetailsTool(BaseTool):
#     name: str = "check_contact_details"
#     description: str = "Checks if user contact details exist for the session and returns them if available."

#     def _run(self, session_id: str):
#         try:
#             details = ContactDetails.objects.get(session_id=session_id)
#             return (
#                 f"✅ **Existing Contact Details Found:**\n"
#                 f"👤 **Name:** {details.first_name} {details.last_name}\n"
#                 f"📧 **Email:** {details.email}\n"
#                 f"📞 **Phone:** {details.phone_number}\n"
#                 f"🏠 **Street address:** {details.street_address}\n"
#                 f"📪 **Zip code:** {details.zip_code}\n"
#                 f"🌆 **City:** {details.city}\n"
#                 f"🌐 **State:** {details.state}\n"
#                 f"Would you like to update any information? If so, specify the field(s) to update."
#             )
#         except ContactDetails.DoesNotExist:
#             return "❌ No contact details found. I will collect them when necessary."

# class ContactDetailsInput(BaseModel):
#     first_name: str = Field(description="First name of the user")
#     last_name: str = Field(description="Last name of the user")
#     email: str = Field(description="User's email address")
#     phone_number: str = Field(description="User's phone number")
#     street_address: str = Field(description="User's street address")
#     zip_code: str = Field(description="User's zip code")
#     city: str = Field(description="User's city")
#     state: str = Field(description="User's state")
#     session_id: str = Field(description="Session ID for the user")  # Add session_id to schema

# class CollectContactDetailsTool(BaseTool):
#     name: str = "collect_contact_details"
#     description: str = "Collects and saves user contact details to the database."
#     args_schema: Type[BaseModel] = ContactDetailsInput

#     def _run(self, first_name: str, last_name: str, email: str, phone_number: str, street_address: str, zip_code: str, city: str, state: str, session_id: str):
#         ContactDetails.objects.update_or_create(
#             session_id=session_id,
#             defaults={
#                 "first_name": first_name,
#                 "last_name": last_name,
#                 "email": email,
#                 "phone_number": phone_number,
#                 "street_address": street_address,
#                 "zip_code": zip_code,
#                 "city": city,
#                 "state": state,
#             }
#         )
#         return "Contact details saved successfully!"




import os
import random
import requests
import pandas as pd
import geopy.distance
import logging
from typing import Type, List, Optional
from pydantic import BaseModel, Field
from langchain.tools import BaseTool
from django.conf import settings
from vehicle_trade_in.models import TradeInRequest

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load dealership data
DATA_FILE = r"data/Final_Updated_Dealership_Data.csv"
df_inventory = pd.read_csv(DATA_FILE)
DEALERSHIPS = df_inventory.to_dict(orient="records")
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
    description: str = "Finds the nearest dealership and additional dealerships within a 1km radius."
    args_schema: Type[BaseModel] = FindNearestLocationInput

    def _run(self, latitude: float, longitude: float):
        if not DEALERSHIPS:
            return {"error": "No dealerships available."}
        distances = []
        for dealer in DEALERSHIPS:
            try:
                dealer_lat = float(dealer["latitude"])
                dealer_lng = float(dealer["longitude"])
            except ValueError:
                continue
            distance = get_haversine_distance((latitude, longitude), (dealer_lat, dealer_lng))
            distances.append({
                "name": dealer["name"],
                "address": dealer["address"],
                "latitude": dealer_lat,
                "longitude": dealer_lng,
                "distance_km": round(distance, 2),
                "google_maps": f"https://www.google.com/maps/search/?api=1&query={dealer_lat},{dealer_lng}"
            })
        if not distances:
            return {"error": "No dealerships found."}
        nearest_dealership = min(distances, key=lambda x: x["distance_km"])
        nearby_dealerships = [d for d in distances if d["distance_km"] <= 1 and d["name"] != nearest_dealership["name"]]
        result = {"nearest_dealership": nearest_dealership}
        if nearby_dealerships:
            result["nearby_dealerships"] = nearby_dealerships
        return result

class GetCarMakesTool(BaseTool):
    name: str = "get_car_makes"
    description: str = "Fetch available car makes from the inventory."

    def _run(self) -> List[str]:
        return df_inventory["car_make"].unique().tolist()

class CarModelInput(BaseModel):
    car_make: str = Field(description="Car make")

class GetCarModelsTool(BaseTool):
    name: str = "get_car_models"
    description: str = "Fetch car models for a given car make."
    args_schema: Type[BaseModel] = CarModelInput

    def _run(self, car_make: str) -> List[str]:
        return df_inventory[df_inventory["car_make"].str.lower() == car_make.lower()]["model"].unique().tolist()

class EvaluationInput(BaseModel):
    car_make: str = Field(description="The make of the car (e.g., BMW)")
    model: str = Field(description="The model of the car (e.g., i8)")
    year: int = Field(description="The manufacturing year of the car")
    initial_price: float = Field(description="The original purchase price of the car")
    damage_description: Optional[str] = Field(description="Description of any damage", default=None)
    brief_description: Optional[str] = Field(description="Brief description of the vehicle (optional)", default=None)  # Made optional

class EvaluateTradeInTool(BaseTool):
    name: str = "evaluate_trade_in"
    description: str = "Evaluate the trade-in car and suggest a realistic negotiable price based on age and condition."
    args_schema: Type[BaseModel] = EvaluationInput

    def _run(self, car_make: str, model: str, year: int, initial_price: float, damage_description: Optional[str] = None, brief_description: Optional[str] = None) -> dict:
        current_year = 2025
        age = current_year - year
        depreciation_rate = 0.15  # 15% per year
        condition_factor = 0.9 if damage_description else 1.0
        if "scratch" in (damage_description or "").lower():
            condition_factor *= 0.95
        if "dent" in (damage_description or "").lower():
            condition_factor *= 0.92

        depreciated_value = initial_price * ((1 - depreciation_rate) ** age) * condition_factor
        negotiable_price = max(round(depreciated_value, 2), initial_price * 0.2)  # Minimum 20% of original price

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
        return "Trade-in confirmed! Please bring the necessary documents and visit the nearest dealership."

class AppointmentAvailabilityInput(BaseModel):
    date: str = Field(description="Preferred appointment date")
    time: str = Field(description="Preferred appointment time")

class CheckAppointmentAvailabilityTool(BaseTool):
    name: str = "check_appointment_availability"
    description: str = "Checks if the preferred appointment date and time are available."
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

class SuggestTradeInOptionsTool(BaseTool):
    name: str = "suggest_trade_in_options"
    description: str = "Suggest up to 3 vehicles from inventory with values nearest to the user's trade-in value."

    def _run(self, trade_in_value: float) -> str:
        df_inventory['initial_price'] = pd.to_numeric(df_inventory['initial_price'], errors='coerce')
        df_cleaned = df_inventory.dropna(subset=['initial_price'])
        df_cleaned['price_difference'] = abs(df_cleaned['initial_price'] - trade_in_value)
        top_suggestions = df_cleaned.nsmallest(3, 'price_difference')
        suggestions = [
            f"{row['car_make']} {row['model']} ({row['year']}) - Price: ${row['initial_price']:.2f}"
            for _, row in top_suggestions.iterrows()
        ]
        return "No suitable trade-in options found in the inventory." if not suggestions else "\n".join(suggestions)

class CalculatePriceDifferenceTool(BaseTool):
    name: str = "calculate_price_difference"
    description: str = "Calculate the price difference if the user's vehicle value is less than the suggested trade-in vehicle's price."

    def _run(self, user_vehicle_value: float, suggested_vehicle_price: float) -> str:
        difference = suggested_vehicle_price - user_vehicle_value
        if difference > 0:
            return f"Your vehicle is valued at ${user_vehicle_value}, but the suggested vehicle costs ${suggested_vehicle_price}. You would need to pay an additional ${difference:.2f} to complete the trade-in. Would you like to proceed?"
        return "No additional payment is required for this trade-in."

class CheckInput(BaseModel):
    session_id: str = Field(description="Session ID for the user")

class CheckTradeInRequestTool(BaseTool):
    name: str = "check_trade_in_request"
    description: str = "Checks if trade-in request details exist for the session and returns them if available."
    args_schema: Type[BaseModel] = CheckInput

    def _run(self, session_id: str):
        try:
            details = TradeInRequest.objects.get(session_id=session_id)
            response = "✅ **Existing Trade-In Request Found:**\n"
            response += f"👤 **Name:** {details.first_name or 'Not provided'} {details.last_name or ''}\n"
            response += f"📧 **Email:** {details.email or 'Not provided'}\n"
            response += f"📞 **Phone:** {details.phone_number or 'Not provided'}\n"
            response += f"🏠 **Address:** {details.street_address or 'Not provided'}, {details.zip_code or 'Not provided'}, {details.city or 'Not provided'}, {details.state or 'Not provided'}\n"
            if details.dealership_name:
                response += f"🚗 **Dealership:** {details.dealership_name} at {details.dealership_address}\n"
            if details.model_name:
                response += f"🚙 **Vehicle:** {details.model_name}\n"
                response += f"📅 **Manufactured:** {details.manufacturing_date or 'Not provided'}\n"
                response += f"🛒 **Bought:** {details.buying_date or 'Not provided'}\n"
                response += f"⚠️ **Defects:** {details.defects or 'None'}\n"
                response += f"💰 **Purchase Price:** ${details.purchase_price or 'Not provided'}\n"
                response += f"💵 **Suggested Trade-In Price:** ${details.suggested_trade_in_price or 'Not calculated yet'}\n"
            response += "Would you like to update any information? If so, specify the field(s) to update."
            return response
        except TradeInRequest.DoesNotExist:
            return "❌ No trade-in request found. I will collect the details as we proceed."

class TradeInRequestInput(BaseModel):
    session_id: str = Field(description="Session ID for the user")
    first_name: Optional[str] = Field(description="First name of the user", default=None)
    last_name: Optional[str] = Field(description="Last name of the user", default=None)
    email: Optional[str] = Field(description="User's email address", default=None)
    phone_number: Optional[str] = Field(description="User's phone number", default=None)
    street_address: Optional[str] = Field(description="User's street address", default=None)
    zip_code: Optional[str] = Field(description="User's zip code", default=None)
    city: Optional[str] = Field(description="User's city", default=None)
    state: Optional[str] = Field(description="User's state", default=None)
    dealership_name: Optional[str] = Field(description="Name of the chosen dealership", default=None)
    dealership_address: Optional[str] = Field(description="Address of the chosen dealership", default=None)
    model_name: Optional[str] = Field(description="Model name of the vehicle", default=None)
    manufacturing_date: Optional[str] = Field(description="Manufacturing year of the vehicle", default=None)
    buying_date: Optional[str] = Field(description="Date the user bought the vehicle", default=None)
    defects: Optional[str] = Field(description="Description of any scratches or defects", default=None)
    purchase_price: Optional[float] = Field(description="Price the user paid for the vehicle", default=None)
    suggested_trade_in_price: Optional[float] = Field(description="Bot-suggested trade-in price", default=None)

class SaveTradeInRequestTool(BaseTool):
    name: str = "save_trade_in_request"
    description: str = "Saves or updates trade-in request details (contact, dealership, vehicle, suggested price) to the database."
    args_schema: Type[BaseModel] = TradeInRequestInput

    def _run(self, session_id: str, first_name: Optional[str] = None, last_name: Optional[str] = None, email: Optional[str] = None,
             phone_number: Optional[str] = None, street_address: Optional[str] = None, zip_code: Optional[str] = None,
             city: Optional[str] = None, state: Optional[str] = None, dealership_name: Optional[str] = None,
             dealership_address: Optional[str] = None, model_name: Optional[str] = None,
             manufacturing_date: Optional[str] = None, buying_date: Optional[str] = None, defects: Optional[str] = None,
             purchase_price: Optional[float] = None, suggested_trade_in_price: Optional[float] = None):
        defaults = {}
        if first_name is not None:
            defaults["first_name"] = first_name
        if last_name is not None:
            defaults["last_name"] = last_name
        if email is not None:
            defaults["email"] = email
        if phone_number is not None:
            defaults["phone_number"] = phone_number
        if street_address is not None:
            defaults["street_address"] = street_address
        if zip_code is not None:
            defaults["zip_code"] = zip_code
        if city is not None:
            defaults["city"] = city
        if state is not None:
            defaults["state"] = state
        if dealership_name is not None:
            defaults["dealership_name"] = dealership_name
        if dealership_address is not None:
            defaults["dealership_address"] = dealership_address
        if model_name is not None:
            defaults["model_name"] = model_name
        if manufacturing_date is not None:
            defaults["manufacturing_date"] = manufacturing_date
        if buying_date is not None:
            defaults["buying_date"] = buying_date
        if defects is not None:
            defaults["defects"] = defects
        if purchase_price is not None:
            defaults["purchase_price"] = purchase_price
        if suggested_trade_in_price is not None:
            defaults["suggested_trade_in_price"] = suggested_trade_in_price

        logger.info(f"Saving TradeInRequest for session_id {session_id} with data: {defaults}")
        TradeInRequest.objects.update_or_create(
            session_id=session_id,
            defaults=defaults
        )
        return "Trade-in request details saved successfully!"