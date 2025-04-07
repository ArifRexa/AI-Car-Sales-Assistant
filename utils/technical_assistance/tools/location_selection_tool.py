# import os
# import requests
# import pandas as pd
# import geopy.distance
# from typing import Type, List
# from pydantic import BaseModel, Field
# from langchain.tools import BaseTool
#
# # Load dealership data
# # DEALERSHIP_CSV = "../data/dealerships.csv"
# DEALERSHIP_CSV = "/home/arif/Projects/ai-sales-assistant/data/dealerships.csv"
#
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
#
# DEALERSHIPS = load_dealerships()
# GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY")
#
# def get_haversine_distance(coord1, coord2):
#     """Calculate distance between two coordinates using geopy."""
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
#
#         url = f"https://maps.googleapis.com/maps/api/geocode/json?address={address}&key={GOOGLE_MAPS_API_KEY}"
#         response = requests.get(url)
#
#         if response.status_code == 200:
#             data = response.json()
#             if data["status"] == "OK":
#                 location = data["results"][0]["geometry"]["location"]
#                 return {"latitude": location["lat"], "longitude": location["lng"]}
#             else:
#                 return {"error": "Invalid address."}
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
#
#         distances = []
#         for dealer in DEALERSHIPS:
#             try:
#                 dealer_lat = float(dealer["latitude"])
#                 dealer_lng = float(dealer["longitude"])
#             except ValueError:
#                 continue
#
#             distance = get_haversine_distance((latitude, longitude), (dealer_lat, dealer_lng))
#             distances.append({
#                 "name": dealer["name"],
#                 "address": dealer["address"],
#                 "latitude": dealer_lat,
#                 "longitude": dealer_lng,
#                 "distance_km": round(distance, 2),
#                 "google_maps": f"https://www.google.com/maps/search/?api=1&query={dealer_lat},{dealer_lng}"
#             })
#
#         if not distances:
#             return {"error": "No dealerships found."}
#
#         # Find the nearest dealership
#         nearest_dealership = min(distances, key=lambda x: x["distance_km"])
#
#         # Find additional dealerships within 1 km radius of the nearest dealership
#         nearby_dealerships = [
#             dealer for dealer in distances
#             if dealer["distance_km"] <= 1 and dealer["name"] != nearest_dealership["name"]
#         ]
#
#         result = {"nearest_dealership": nearest_dealership}
#         if nearby_dealerships:
#             result["nearby_dealerships"] = nearby_dealerships
#
#         return result


# utils/technical_assistance/tools/location_selection_tool.py
import os
import requests
from typing import Type
from pydantic import BaseModel, Field
from langchain.tools import BaseTool
import geopy.distance
from technical_assistance.models import DealerLocation  # Import the model
from dotenv import load_dotenv

load_dotenv()

# Environment variable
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
        print("*" * 100)
        print(url)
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
        # Fetch all dealerships from the database
        dealerships = DealerLocation.objects.all()
        print("*" * 100)
        print(dealerships)

        if not dealerships.exists():
            return {"error": "No dealerships available in the database."}

        distances = []
        for dealer in dealerships:
            try:
                dealer_lat = float(dealer.latitude)
                dealer_lng = float(dealer.longitude)
            except ValueError:
                continue  # Skip if latitude/longitude are invalid

            distance = get_haversine_distance(
                (latitude, longitude), (dealer_lat, dealer_lng)
            )
            distances.append(
                {
                    "name": dealer.name,
                    "address": dealer.address,
                    "latitude": dealer_lat,
                    "longitude": dealer_lng,
                    "distance_km": round(distance, 2),
                    "google_maps": f"https://www.google.com/maps/search/?api=1&query={dealer_lat},{dealer_lng}",
                }
            )

        if not distances:
            return {"error": "No valid dealerships found."}

        # Find the nearest dealership
        nearest_dealership = min(distances, key=lambda x: x["distance_km"])

        # Find additional dealerships within 1 km radius of the user's location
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
