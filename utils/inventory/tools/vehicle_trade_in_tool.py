# import os
# import json
# import random
# import requests
# import pandas as pd
# import geopy.distance
# from typing import Type, List, Optional
# from pydantic import BaseModel, Field
# from langchain.tools import BaseTool

# # Load the merged dataset
# DEALERSHIP_CSV = "/home/monisha/Desktop/ai-sales-assistant-dj/X.csv"
# df_inventory = pd.read_csv(DEALERSHIP_CSV)

# CONTACT_DETAILS_FILE = "../contact_details.json"
# GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY")

# def load_dealerships():
#     """Load dealership and vehicle inventory data from CSV and return as a DataFrame."""
#     try:
#         df_dealerships = pd.read_csv(DEALERSHIP_CSV)

#         required_columns = {
#             "plate no", "longitude", "year", "latitude", "car_make", "model", "body_style",
#             "engine_type", "fuel_type", "mileage", "used_for_months", "any_scratch",
#             "initial_price", "color", "name", "address"
#         }

#         if not required_columns.issubset(df_dealerships.columns):
#             raise ValueError(f"CSV must contain required columns: {required_columns}")

#         return df_dealerships


#     except Exception as e:
#         print(f"Error loading dealership CSV: {e}")
#         # return pd.DataFrame()  # Return an empty DataFrame on error


# # def load_dealerships():
# #     """Load dealership data from CSV."""
# #     try:
# #         df = pd.read_csv(DEALERSHIP_CSV)
# #         required_columns = {"name", "address", "latitude", "longitude"}
# #         if not required_columns.issubset(df.columns):
# #             raise ValueError("CSV must contain 'name', 'address', 'latitude', 'longitude'")
# #         return df.to_dict(orient="records")
# #     except Exception as e:
# #         print(f"Error loading dealership CSV: {e}")
# #         return []


# DEALERSHIPS = load_dealerships()


# def get_haversine_distance(coord1, coord2):
#     """Calculate distance between two coordinates using geopy."""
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
#             else:
#                 return {"error": "Invalid address."}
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

#         # Find the nearest dealership
#         nearest_dealership = min(distances, key=lambda x: x["distance_km"])

#         # Find additional dealerships within 1 km radius of the nearest dealership
#         nearby_dealerships = [
#             dealer for dealer in distances
#             if dealer["distance_km"] <= 1 and dealer["name"] != nearest_dealership["name"]
#         ]

#         result = {"nearest_dealership": nearest_dealership}
#         if nearby_dealerships:
#             result["nearby_dealerships"] = nearby_dealerships

#         return result

#     # def _run(self, latitude: float, longitude: float):
#     #     if df_inventory.empty:
#     #         return {"error": "No dealerships available."}

#     #     dealerships = df_inventory.dropna(subset=["name", "address", "latitude", "longitude"])
#     #     distances = []

#     #     for _, dealer in dealerships.iterrows():
#     #         dealer_lat = float(dealer["latitude"])
#     #         dealer_lng = float(dealer["longitude"])
#     #         distance = get_haversine_distance((latitude, longitude), (dealer_lat, dealer_lng))

#     #         distances.append({
#     #             "name": dealer["name"],
#     #             "address": dealer["address"],
#     #             "latitude": dealer_lat,
#     #             "longitude": dealer_lng,
#     #             "distance_km": round(distance, 2),
#     #             "google_maps": f"https://www.google.com/maps/search/?api=1&query={dealer_lat},{dealer_lng}"
#     #         })

#     #     if not distances:
#     #         return {"error": "No dealerships found."}

#     #     # **Step 1: Filter for dealerships within 1 km first**
#     #     close_dealerships = [d for d in distances if d["distance_km"] <= 1]

#     #     if close_dealerships:
#     #         # **Sort by nearest first and pick the closest one**
#     #         nearest_dealership = min(close_dealerships, key=lambda x: x["distance_km"])

#     #     else:
#     #         # **Step 2: Expand search up to 5 km if none found in 1 km**
#     #         filtered_dealerships = [d for d in distances if d["distance_km"] <= 5]

#     #         if not filtered_dealerships:
#     #             return {"error": "No dealerships found within 5 km."}

#     #         nearest_dealership = min(filtered_dealerships, key=lambda x: x["distance_km"])

#     #     # **Find additional dealerships within 1 km (excluding the nearest one)**
#     #     nearby_dealerships = [d for d in close_dealerships if d["name"] != nearest_dealership["name"]]

#     #     result = {"nearest_dealership": nearest_dealership}
#     #     if nearby_dealerships:
#     #         result["nearby_dealerships"] = nearby_dealerships

#     #     return result


# def suggest_negotiable_price(initial_price: float) -> float:
#     return round(initial_price * random.uniform(0.85, 0.95), 2)

# # 🛠️ **Tool for fetching available car makes**
# class GetCarMakesTool(BaseTool):
#     name: str = "get_car_makes"
#     description: str = "Fetch available car makes from the inventory."

#     def _run(self) -> List[str]:
#         return df_inventory["car_make"].unique().tolist()

# # 🛠️ **Tool for fetching car models**
# class CarModelInput(BaseModel):
#     car_make: str = Field(description="Car make")

# class GetCarModelsTool(BaseTool):
#     name: str = "get_car_models"
#     description: str = "Fetch car models for a given car make."
#     args_schema: type[BaseModel] = CarModelInput

#     def _run(self, car_make: str) -> List[str]:
#         models = df_inventory[df_inventory["car_make"].str.lower() == car_make.lower()]["model"].unique().tolist()
#         return models

# # 🛠️ **Tool for evaluating trade-in cars**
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
#     date: str = Field(description="Preferred appointment date ")
#     time: str = Field(description="Preferred appointment time ")

# class CheckAppointmentAvailabilityTool(BaseTool):
#     name: str = "check_appointment_availability"
#     description: str = "Checks if the preferred appointment date and time are available."
#     args_schema: type[BaseModel] = AppointmentAvailabilityInput

#     def _run(self, date: str, time: str) -> str:
#         if date == "2025-02-30" or time == "15:00":  # Example of unavailable slot
#             return "Sorry! Your preferred date and time are not available. Please choose another."
#         return f"Appointment available on {date} at {time}."

# # 🛠️ **Tool for Suggesting Alternate Appointment Times**
# class FallbackTimeInput(BaseModel):
#     date: str = Field(description="Appointment date to find alternatives")
#     time: str = Field(description="Preferred time to find alternatives for")

# class HandleFallbackTimeTool(BaseTool):
#     name: str = "handle_fallback_time"
#     description: str = "Provides alternative appointment times when the preferred time is not available."
#     args_schema: type[BaseModel] = FallbackTimeInput

#     def _run(self, date: str, time: str) -> str:
#         return f"Your preferred time {time} is not available. How about 10:00 or 14:00 on {date}?"

# # 🛠️ **Tool for Suggesting Trade-In Options**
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
# # 🛠️ **Tool for Calculating Price Difference**
# class CalculatePriceDifferenceTool(BaseTool):
#     name: str = "calculate_price_difference"
#     description: str = "Calculate the price difference if the user's vehicle value is less than the suggested trade-in vehicle's price."

#     def _run(self, user_vehicle_value: float, suggested_vehicle_price: float) -> str:
#         difference = suggested_vehicle_price - user_vehicle_value
#         if difference > 0:
#             return f"Your vehicle is valued at ${user_vehicle_value}, but the suggested vehicle costs ${suggested_vehicle_price}. You would need to pay an additional ${difference:.2f} to complete the trade-in. Would you like to proceed?"
#         return "No additional payment is required for this trade-in."

# class CheckContactDetailsInput(BaseModel):
#     pass  # No input required

# class ContactDetailsInput(BaseModel):
#     first_name: str = Field(description="First name of the user")
#     last_name: str = Field(description="Last name of the user")
#     email: str = Field(description="User's email address")
#     phone_number: str = Field(description="User's phone number")
#     user_street_address: str = Field(description="User's street address")
#     user_zip_code: str = Field(description="User's zip code")
#     user_city: str = Field(description="User's city")
#     user_state: str = Field(description="User's state")

# # 🛠️ **Tool for Checking Contact Details**
# class CheckContactDetailsTool(BaseTool):
#     name: str = "check_contact_details"
#     description: str = "Checks if user contact details exist and returns them if available."

#     def _run(self):
#         if os.path.exists(CONTACT_DETAILS_FILE):
#             with open(CONTACT_DETAILS_FILE, "r") as f:
#                 contact_details = json.load(f)
#                 if contact_details:
#                     return f"✅ Existing Contact Details Found: {contact_details}"
#         return "❌ No contact details found."

# class ContactDetailsInput(BaseModel):
#     first_name: str = Field(description="First name of the user")
#     last_name: str = Field(description="Last name of the user")
#     email: str = Field(description="User's email address")
#     phone_number: str = Field(description="User's phone number")
#     user_street_address: str = Field(description="User's street address")
#     user_zip_code: str = Field(description="User's zip code")
#     user_city: str = Field(description="User's city")
#     user_state: str = Field(description="User's state")

# class CheckContactDetailsTool(BaseTool):
#     name: str = "check_contact_details"
#     description: str = "Checks if user contact details exist and returns them if available."
#     args_schema: Type[BaseModel] = CheckContactDetailsInput

#     def _run(self):
#         if os.path.exists(CONTACT_DETAILS_FILE):
#             with open(CONTACT_DETAILS_FILE, "r") as f:
#                 contact_details = json.load(f)
#                 if contact_details:
#                     return (
#                         f"✅ **Existing Contact Details Found:**\n"
#                         f"👤 **Name:** {contact_details['first_name']} {contact_details['last_name']}\n"
#                         f"📧 **Email:** {contact_details['email']}\n"
#                         f"📞 **Phone:** {contact_details['phone_number']}\n"
#                         f"🏠 **Street address:** {contact_details['user_street_address']}\n"
#                         f"📪 **Zip code:** {contact_details['user_zip_code']}\n"
#                         f"🌆 **City:** {contact_details['user_city']}\n"
#                         f"🌐 **State:** {contact_details['user_state']}\n"
#                         f"{contact_details['user_city']}, {contact_details['user_state']} - {contact_details['user_zip_code']}\n"
#                         "Would you like to update any information? If so, specify the field(s) to update."
#                     )
#         return "❌ No contact details found. I will collect them when necessary."
# class CollectContactDetailsTool(BaseTool):
#     name: str = "collect_contact_details"  # ✅ FIXED: Added explicit type annotation
#     description: str = "Collects and saves user contact details for vehicle inquiries."
#     args_schema: Type[BaseModel] = ContactDetailsInput

#     def _run(self, first_name: str, last_name: str, email: str, phone_number: str, user_street_address: str,
#              user_zip_code: str, user_city: str, user_state: str) -> str:
#         contact_details = {
#             "first_name": first_name,
#             "last_name": last_name,
#             "email": email,
#             "phone_number": phone_number,
#             "user_street_address": user_street_address,
#             "user_zip_code": user_zip_code,
#             "user_city": user_city,
#         }
#         with open(CONTACT_DETAILS_FILE, "w") as f:
#             json.dump(contact_details, f, indent=4)
#         return "Contact details saved successfully!"

# # 🛠️ **Tool for Collecting Contact Details**
# class CollectContactDetailsTool(BaseTool):
#     name: str = "collect_contact_details"
#     description: str = "Collects and saves user contact details."
#     args_schema: Type[BaseModel] = ContactDetailsInput

#     def _run(self, **kwargs) -> str:
#         with open(CONTACT_DETAILS_FILE, "w") as f:
#             json.dump(kwargs, f, indent=4)
#         return "Contact details saved successfully!"


###----------------------------------###
# import os
# import json
# import random
# import requests
# import pandas as pd
# import geopy.distance
# from typing import Type, List, Optional
# from pydantic import BaseModel, Field
# from langchain.tools import BaseTool


# # Load the merged dataset
# DEALERSHIP_CSV = "/home/monisha/Desktop/ai-sales-assistant/data/X.csv"
# df_inventory = pd.read_csv(DEALERSHIP_CSV)

# CONTACT_DETAILS_FILE = "../contact_details.json"


# def load_dealerships():
#     """Load dealership data from CSV."""
#     try:
#         df = pd.read_csv(DEALERSHIP_CSV)
#         required_columns = {"name", "address", "latitude", "longitude"}
#         if not required_columns.issubset(df.columns):
#             raise ValueError("CSV must contain 'name', 'address', 'latitude', 'longitude'")
#         return df.to_dict(orient="records")
#     except Exception as e:
#         print(f"Error loading dealership CSV: {e}")
#         return []


# DEALERSHIPS = load_dealerships()
# GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY")


# def get_haversine_distance(coord1, coord2):
#     """Calculate distance between two coordinates using geopy."""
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
#             else:
#                 return {"error": "Invalid address."}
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

#         # Find the nearest dealership
#         nearest_dealership = min(distances, key=lambda x: x["distance_km"])

#         # Find additional dealerships within 1 km radius of the nearest dealership
#         nearby_dealerships = [
#             dealer for dealer in distances
#             if dealer["distance_km"] <= 1 and dealer["name"] != nearest_dealership["name"]
#         ]

#         result = {"nearest_dealership": nearest_dealership}
#         if nearby_dealerships:
#             result["nearby_dealerships"] = nearby_dealerships

#         return result


# def suggest_negotiable_price(initial_price: float) -> float:
#     return round(initial_price * random.uniform(0.85, 0.95), 2)

# # 🛠️ **Tool for fetching available car makes**
# class GetCarMakesTool(BaseTool):
#     name: str = "get_car_makes"
#     description: str = "Fetch available car makes from the inventory."

#     def _run(self) -> List[str]:
#         return df_inventory["car_make"].unique().tolist()

# # 🛠️ **Tool for fetching car models**
# class CarModelInput(BaseModel):
#     car_make: str = Field(description="Car make")

# class GetCarModelsTool(BaseTool):
#     name: str = "get_car_models"
#     description: str = "Fetch car models for a given car make."
#     args_schema: type[BaseModel] = CarModelInput

#     def _run(self, car_make: str) -> List[str]:
#         models = df_inventory[df_inventory["car_make"].str.lower() == car_make.lower()]["model"].unique().tolist()
#         return models

# # 🛠️ **Tool for evaluating trade-in cars**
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
#     date: str = Field(description="Preferred appointment date ")
#     time: str = Field(description="Preferred appointment time ")

# class CheckAppointmentAvailabilityTool(BaseTool):
#     name: str = "check_appointment_availability"
#     description: str = "Checks if the preferred appointment date and time are available."
#     args_schema: type[BaseModel] = AppointmentAvailabilityInput

#     def _run(self, date: str, time: str) -> str:
#         if date == "2025-02-30" or time == "15:00":  # Example of unavailable slot
#             return "Sorry! Your preferred date and time are not available. Please choose another."
#         return f"Appointment available on {date} at {time}."

# # 🛠️ **Tool for Suggesting Alternate Appointment Times**
# class FallbackTimeInput(BaseModel):
#     date: str = Field(description="Appointment date to find alternatives")
#     time: str = Field(description="Preferred time to find alternatives for")

# class HandleFallbackTimeTool(BaseTool):
#     name: str = "handle_fallback_time"
#     description: str = "Provides alternative appointment times when the preferred time is not available."
#     args_schema: type[BaseModel] = FallbackTimeInput

#     def _run(self, date: str, time: str) -> str:
#         return f"Your preferred time {time} is not available. How about 10:00 or 14:00 on {date}?"

# # 🛠️ **Tool for Suggesting Trade-In Options**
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
# # 🛠️ **Tool for Calculating Price Difference**
# class CalculatePriceDifferenceTool(BaseTool):
#     name: str = "calculate_price_difference"
#     description: str = "Calculate the price difference if the user's vehicle value is less than the suggested trade-in vehicle's price."

#     def _run(self, user_vehicle_value: float, suggested_vehicle_price: float) -> str:
#         difference = suggested_vehicle_price - user_vehicle_value
#         if difference > 0:
#             return f"Your vehicle is valued at ${user_vehicle_value}, but the suggested vehicle costs ${suggested_vehicle_price}. You would need to pay an additional ${difference:.2f} to complete the trade-in. Would you like to proceed?"
#         return "No additional payment is required for this trade-in."

# class CheckContactDetailsInput(BaseModel):
#     pass  # No input required

# class ContactDetailsInput(BaseModel):
#     first_name: str = Field(description="First name of the user")
#     last_name: str = Field(description="Last name of the user")
#     email: str = Field(description="User's email address")
#     phone_number: str = Field(description="User's phone number")
#     user_street_address: str = Field(description="User's street address")
#     user_zip_code: str = Field(description="User's zip code")
#     user_city: str = Field(description="User's city")
#     user_state: str = Field(description="User's state")

# # 🛠️ **Tool for Checking Contact Details**
# class CheckContactDetailsTool(BaseTool):
#     name: str = "check_contact_details"
#     description: str = "Checks if user contact details exist and returns them if available."

#     def _run(self):
#         if os.path.exists(CONTACT_DETAILS_FILE):
#             with open(CONTACT_DETAILS_FILE, "r") as f:
#                 contact_details = json.load(f)
#                 if contact_details:
#                     return f"✅ Existing Contact Details Found: {contact_details}"
#         return "❌ No contact details found."

# class ContactDetailsInput(BaseModel):
#     first_name: str = Field(description="First name of the user")
#     last_name: str = Field(description="Last name of the user")
#     email: str = Field(description="User's email address")
#     phone_number: str = Field(description="User's phone number")
#     user_street_address: str = Field(description="User's street address")
#     user_zip_code: str = Field(description="User's zip code")
#     user_city: str = Field(description="User's city")
#     user_state: str = Field(description="User's state")

# class CheckContactDetailsTool(BaseTool):
#     name: str = "check_contact_details"
#     description: str = "Checks if user contact details exist and returns them if available."
#     args_schema: Type[BaseModel] = CheckContactDetailsInput

#     def _run(self):
#         if os.path.exists(CONTACT_DETAILS_FILE):
#             with open(CONTACT_DETAILS_FILE, "r") as f:
#                 contact_details = json.load(f)
#                 if contact_details:
#                     return (
#                         f"✅ **Existing Contact Details Found:**\n"
#                         f"👤 **Name:** {contact_details['first_name']} {contact_details['last_name']}\n"
#                         f"📧 **Email:** {contact_details['email']}\n"
#                         f"📞 **Phone:** {contact_details['phone_number']}\n"
#                         f"🏠 **Street address:** {contact_details['user_street_address']}\n"
#                         f"📪 **Zip code:** {contact_details['user_zip_code']}\n"
#                         f"🌆 **City:** {contact_details['user_city']}\n"
#                         f"🌐 **State:** {contact_details['user_state']}\n"
#                         f"{contact_details['user_city']}, {contact_details['user_state']} - {contact_details['user_zip_code']}\n"
#                         "Would you like to update any information? If so, specify the field(s) to update."
#                     )
#         return "❌ No contact details found. I will collect them when necessary."
# class CollectContactDetailsTool(BaseTool):
#     name: str = "collect_contact_details"  # ✅ FIXED: Added explicit type annotation
#     description: str = "Collects and saves user contact details for vehicle inquiries."
#     args_schema: Type[BaseModel] = ContactDetailsInput

#     def _run(self, first_name: str, last_name: str, email: str, phone_number: str, user_street_address: str,
#              user_zip_code: str, user_city: str, user_state: str) -> str:
#         contact_details = {
#             "first_name": first_name,
#             "last_name": last_name,
#             "email": email,
#             "phone_number": phone_number,
#             "user_street_address": user_street_address,
#             "user_zip_code": user_zip_code,
#             "user_city": user_city,
#         }
#         with open(CONTACT_DETAILS_FILE, "w") as f:
#             json.dump(contact_details, f, indent=4)
#         return "Contact details saved successfully!"

# # 🛠️ **Tool for Collecting Contact Details**
# class CollectContactDetailsTool(BaseTool):
#     name: str = "collect_contact_details"
#     description: str = "Collects and saves user contact details."
#     args_schema: Type[BaseModel] = ContactDetailsInput

#     def _run(self, **kwargs) -> str:
#         with open(CONTACT_DETAILS_FILE, "w") as f:
#             json.dump(kwargs, f, indent=4)
#         return "Contact details saved successfully!"


###-----------------------new try for multiple tool calling----------------------------###

import os
import json
import random
import requests
import pandas as pd
import geopy.distance
from typing import Type, List, Optional
from pydantic import BaseModel, Field
from langchain.tools import BaseTool


# Load the merged dataset
DEALERSHIP_CSV = "/home/rakib/sale_ai_assistant/ai-sales-assistant-dj/X.csv"
df_inventory = pd.read_csv(DEALERSHIP_CSV)

CONTACT_DETAILS_FILE = "../contact_details.json"


def load_dealerships():
    """Load dealership data from CSV."""
    try:
        df = pd.read_csv(DEALERSHIP_CSV)
        required_columns = {"name", "address", "latitude", "longitude"}
        if not required_columns.issubset(df.columns):
            raise ValueError(
                "CSV must contain 'name', 'address', 'latitude', 'longitude'"
            )
        return df.to_dict(orient="records")
    except Exception as e:
        print(f"Error loading dealership CSV: {e}")
        return []


DEALERSHIPS = load_dealerships()
GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY")


def get_haversine_distance(coord1, coord2):
    """Calculate distance between two coordinates using geopy."""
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
            else:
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
        if not DEALERSHIPS:
            return {"error": "No dealerships available."}

        distances = []
        for dealer in DEALERSHIPS:
            try:
                dealer_lat = float(dealer["latitude"])
                dealer_lng = float(dealer["longitude"])
            except ValueError:
                continue

            distance = get_haversine_distance(
                (latitude, longitude), (dealer_lat, dealer_lng)
            )
            distances.append(
                {
                    "name": dealer["name"],
                    "address": dealer["address"],
                    "latitude": dealer_lat,
                    "longitude": dealer_lng,
                    "distance_km": round(distance, 2),
                    "google_maps": f"https://www.google.com/maps/search/?api=1&query={dealer_lat},{dealer_lng}",
                }
            )

        if not distances:
            return {"error": "No dealerships found."}

        # Find the nearest dealership
        nearest_dealership = min(distances, key=lambda x: x["distance_km"])

        # Find additional dealerships within 1 km radius of the nearest dealership
        nearby_dealerships = [
            dealer
            for dealer in distances
            if dealer["distance_km"] <= 1
            and dealer["name"] != nearest_dealership["name"]
        ]

        result = {"nearest_dealership": nearest_dealership}
        if nearby_dealerships:
            result["nearby_dealerships"] = nearby_dealerships

        return result


def suggest_negotiable_price(initial_price: float) -> float:
    return round(initial_price * random.uniform(0.85, 0.95), 2)


# 🛠️ **Tool for fetching available car makes**
class GetCarMakesTool(BaseTool):
    name: str = "get_car_makes"
    description: str = "Fetch available car makes from the inventory."

    def _run(self) -> List[str]:
        return df_inventory["car_make"].unique().tolist()


# 🛠️ **Tool for fetching car models**
class CarModelInput(BaseModel):
    car_make: str = Field(description="Car make")


class GetCarModelsTool(BaseTool):
    name: str = "get_car_models"
    description: str = "Fetch car models for a given car make."
    args_schema: type[BaseModel] = CarModelInput

    def _run(self, car_make: str) -> List[str]:
        models = (
            df_inventory[df_inventory["car_make"].str.lower() == car_make.lower()][
                "model"
            ]
            .unique()
            .tolist()
        )
        return models


# 🛠️ **Tool for evaluating trade-in cars**
class EvaluationInput(BaseModel):
    car_make: str
    model: str
    year: int
    initial_price: float
    damage_description: Optional[str]
    brief_description: Optional[str]


class EvaluateTradeInTool(BaseTool):
    name: str = "evaluate_trade_in"
    description: str = "Evaluate the trade-in car and suggest a negotiable price."
    args_schema: Type[BaseModel] = EvaluationInput

    def _run(
        self,
        car_make: str,
        model: str,
        year: int,
        initial_price: float,
        damage_description: Optional[str] = None,
        brief_description: Optional[str] = None,
    ) -> str:
        negotiable_price = round(initial_price * random.uniform(0.85, 0.95), 2)
        return (
            f"Evaluating: {year} {car_make} {model}. Damage: {damage_description or 'None'}. "
            f"Brief Description: {brief_description or 'None'}. Initial Price: ${initial_price:.2f}. "
            f"Suggested Negotiable Price: ${negotiable_price:.2f}."
        )


class ConfirmTradeInTool(BaseTool):
    name: str = "confirm_trade_in"
    description: str = "Confirm the trade-in process and provide final instructions."

    def _run(self) -> str:
        return "Trade-in confirmed! Please bring the necessary documents and visit the nearest dealership."


class AppointmentAvailabilityInput(BaseModel):
    date: str = Field(description="Preferred appointment date ")
    time: str = Field(description="Preferred appointment time ")


class CheckAppointmentAvailabilityTool(BaseTool):
    name: str = "check_appointment_availability"
    description: str = (
        "Checks if the preferred appointment date and time are available."
    )
    args_schema: type[BaseModel] = AppointmentAvailabilityInput

    def _run(self, date: str, time: str) -> str:
        if date == "2025-02-30" or time == "15:00":  # Example of unavailable slot
            return "Sorry! Your preferred date and time are not available. Please choose another."
        return f"Appointment available on {date} at {time}."


# 🛠️ **Tool for Suggesting Alternate Appointment Times**
class FallbackTimeInput(BaseModel):
    date: str = Field(description="Appointment date to find alternatives")
    time: str = Field(description="Preferred time to find alternatives for")


class HandleFallbackTimeTool(BaseTool):
    name: str = "handle_fallback_time"
    description: str = "Provides alternative appointment times when the preferred time is not available."
    args_schema: type[BaseModel] = FallbackTimeInput

    def _run(self, date: str, time: str) -> str:
        return f"Your preferred time {time} is not available. How about 10:00 or 14:00 on {date}?"


# 🛠️ **Tool for Suggesting Trade-In Options**
class SuggestTradeInOptionsTool(BaseTool):
    name: str = "suggest_trade_in_options"
    description: str = "Suggest up to 3 vehicles from inventory with values nearest to the user's trade-in value."

    def _run(self, trade_in_value: float) -> str:
        df_inventory["initial_price"] = pd.to_numeric(
            df_inventory["initial_price"], errors="coerce"
        )
        df_cleaned = df_inventory.dropna(subset=["initial_price"])
        df_cleaned["price_difference"] = abs(
            df_cleaned["initial_price"] - trade_in_value
        )
        top_suggestions = df_cleaned.nsmallest(3, "price_difference")
        suggestions = [
            f"{row['car_make']} {row['model']} ({row['year']}) - Price: ${row['initial_price']:.2f}"
            for _, row in top_suggestions.iterrows()
        ]

        return (
            "No suitable trade-in options found in the inventory."
            if not suggestions
            else "\n".join(suggestions)
        )


# 🛠️ **Tool for Calculating Price Difference**
class CalculatePriceDifferenceTool(BaseTool):
    name: str = "calculate_price_difference"
    description: str = "Calculate the price difference if the user's vehicle value is less than the suggested trade-in vehicle's price."

    def _run(self, user_vehicle_value: float, suggested_vehicle_price: float) -> str:
        difference = suggested_vehicle_price - user_vehicle_value
        if difference > 0:
            return f"Your vehicle is valued at ${user_vehicle_value}, but the suggested vehicle costs ${suggested_vehicle_price}. You would need to pay an additional ${difference:.2f} to complete the trade-in. Would you like to proceed?"
        return "No additional payment is required for this trade-in."


class CheckContactDetailsInput(BaseModel):
    pass  # No input required


class ContactDetailsInput(BaseModel):
    first_name: str = Field(description="First name of the user")
    last_name: str = Field(description="Last name of the user")
    email: str = Field(description="User's email address")
    phone_number: str = Field(description="User's phone number")
    user_street_address: str = Field(description="User's street address")
    user_zip_code: str = Field(description="User's zip code")
    user_city: str = Field(description="User's city")
    user_state: str = Field(description="User's state")


# 🛠️ **Tool for Checking Contact Details**
class CheckContactDetailsTool(BaseTool):
    name: str = "check_contact_details"
    description: str = (
        "Checks if user contact details exist and returns them if available."
    )

    def _run(self):
        if os.path.exists(CONTACT_DETAILS_FILE):
            with open(CONTACT_DETAILS_FILE, "r") as f:
                contact_details = json.load(f)
                if contact_details:
                    return f"✅ Existing Contact Details Found: {contact_details}"
        return "❌ No contact details found."


class ContactDetailsInput(BaseModel):
    first_name: str = Field(description="First name of the user")
    last_name: str = Field(description="Last name of the user")
    email: str = Field(description="User's email address")
    phone_number: str = Field(description="User's phone number")
    user_street_address: str = Field(description="User's street address")
    user_zip_code: str = Field(description="User's zip code")
    user_city: str = Field(description="User's city")
    user_state: str = Field(description="User's state")


class CheckContactDetailsTool(BaseTool):
    name: str = "check_contact_details"
    description: str = (
        "Checks if user contact details exist and returns them if available."
    )
    args_schema: Type[BaseModel] = CheckContactDetailsInput

    def _run(self):
        if os.path.exists(CONTACT_DETAILS_FILE):
            with open(CONTACT_DETAILS_FILE, "r") as f:
                contact_details = json.load(f)
                if contact_details:
                    return (
                        f"✅ **Existing Contact Details Found:**\n"
                        f"👤 **Name:** {contact_details['first_name']} {contact_details['last_name']}\n"
                        f"📧 **Email:** {contact_details['email']}\n"
                        f"📞 **Phone:** {contact_details['phone_number']}\n"
                        f"🏠 **Street address:** {contact_details['user_street_address']}\n"
                        f"📪 **Zip code:** {contact_details['user_zip_code']}\n"
                        f"🌆 **City:** {contact_details['user_city']}\n"
                        f"🌐 **State:** {contact_details['user_state']}\n"
                        f"{contact_details['user_city']}, {contact_details['user_state']} - {contact_details['user_zip_code']}\n"
                        "Would you like to update any information? If so, specify the field(s) to update."
                    )
        return "❌ No contact details found. I will collect them when necessary."


class CollectContactDetailsTool(BaseTool):
    name: str = "collect_contact_details"  # ✅ FIXED: Added explicit type annotation
    description: str = "Collects and saves user contact details for vehicle inquiries."
    args_schema: Type[BaseModel] = ContactDetailsInput

    def _run(
        self,
        first_name: str,
        last_name: str,
        email: str,
        phone_number: str,
        user_street_address: str,
        user_zip_code: str,
        user_city: str,
        user_state: str,
    ) -> str:
        contact_details = {
            "first_name": first_name,
            "last_name": last_name,
            "email": email,
            "phone_number": phone_number,
            "user_street_address": user_street_address,
            "user_zip_code": user_zip_code,
            "user_city": user_city,
        }
        with open(CONTACT_DETAILS_FILE, "w") as f:
            json.dump(contact_details, f, indent=4)
        return "Contact details saved successfully!"


# 🛠️ **Tool for Collecting Contact Details**
class CollectContactDetailsTool(BaseTool):
    name: str = "collect_contact_details"
    description: str = "Collects and saves user contact details."
    args_schema: Type[BaseModel] = ContactDetailsInput

    def _run(self, **kwargs) -> str:
        with open(CONTACT_DETAILS_FILE, "w") as f:
            json.dump(kwargs, f, indent=4)
        return "Contact details saved successfully!"
