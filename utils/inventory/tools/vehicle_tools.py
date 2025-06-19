# from typing import Type, Optional
# from pydantic import BaseModel, Field
# from langchain.tools import BaseTool
# import pandas as pd
# import json
# import os
# from inventory.models import VehicleDetails
# from utils.authentication.tools.contact_tools import load_contact_details

# # from bookings.models import VehicleBooking
# from authentication.models import User
# from django.utils import timezone


# # def vehicle_inventory(dealer_id):
# #     vehicle_inventory_objects = VehicleDetails.objects.values(
# #         "brand", "model", "year"
# #     ).filter(dealer__id=dealer_id)
# #     df_inventory = pd.DataFrame(vehicle_inventory_objects)
# #     return df_inventory
# def vehicle_inventory(dealer_id):
#     vehicle_inventory_objects = VehicleDetails.objects.values(
#         "brand", "model", "year", "vin", "series", "trim", "odometer", 
#         "odometer_unit", "exterior_color", "interior_color", "options"
#     ).filter(dealer__id=dealer_id)
#     df_inventory = pd.DataFrame(vehicle_inventory_objects)
#     return df_inventory


# # 🚗 **Model Selection Tool**
# # class ModelSelectionInput(BaseModel):
# #     brand: str = Field(description="Brand of the vehicle")
# class ModelSelectionInput(BaseModel):
#     brand: str = Field(description="Brand of the vehicle")


# # class GetModelsTool(BaseTool):
# #     name: str = "get_vehicle_models"
# #     description: str = "Fetches available vehicle models for a given brand."
# #     args_schema: Type[BaseModel] = ModelSelectionInput
# #     dealer_id: Optional[str] = None

# #     def __init__(self, dealer_id, **kwargs):
# #         super().__init__(**kwargs)
# #         self.dealer_id = dealer_id

# #     def _run(self, brand: str):
# #         df_inventory = vehicle_inventory(self.dealer_id)
# #         models = df_inventory[df_inventory["brand"].str.lower() == brand.lower()][
# #             "model"
# #         ].unique()
# #         return (
# #             models.tolist()
# #             if models.size > 0
# #             else ["No models available for this brand."]
# #         )
# class GetModelsTool(BaseTool):
#     name: str = "get_vehicle_models"
#     description: str = "Fetches available vehicle models for a given brand."
#     args_schema: Type[BaseModel] = ModelSelectionInput
#     dealer_id: Optional[str] = None

#     def __init__(self, dealer_id, **kwargs):
#         super().__init__(**kwargs)
#         self.dealer_id = dealer_id

#     def _run(self, brand: str):
#         df_inventory = vehicle_inventory(self.dealer_id)
#         models = df_inventory[df_inventory["brand"].str.lower() == brand.lower()][
#             "model"
#         ].unique()
#         return (
#             models.tolist()
#             if models.size > 0
#             else ["No models available for this brand."]
#         )


# # 📅 **Year Selection Tool**
# # class YearSelectionInput(BaseModel):
# #     brand: str = Field(description="Brand of the vehicle")
# #     model: str = Field(description="Model of the vehicle")
# class YearSelectionInput(BaseModel):
#     brand: str = Field(description="Brand of the vehicle")
#     model: str = Field(description="Model of the vehicle")


# # class GetYearsTool(BaseTool):
# #     name: str = "get_vehicle_years"
# #     description: str = "Fetches available years for a given brand and model."
# #     args_schema: Type[BaseModel] = YearSelectionInput
# #     dealer_id: Optional[str] = None

# #     def __init__(self, dealer_id, **kwargs):
# #         super().__init__(**kwargs)
# #         self.dealer_id = dealer_id

# #     def _run(self, brand: str, model: str):
# #         df_inventory = vehicle_inventory(self.dealer_id)
# #         years = df_inventory[
# #             (df_inventory["brand"].str.lower() == brand.lower())
# #             & (df_inventory["model"].str.lower() == model.lower())
# #         ]["year"].unique()
# #         return (
# #             years.tolist() if years.size > 0 else ["No years available for this model."]
# #         )
# class GetYearsTool(BaseTool):
#     name: str = "get_vehicle_years"
#     description: str = "Fetches available years for a given brand and model."
#     args_schema: Type[BaseModel] = YearSelectionInput
#     dealer_id: Optional[str] = None

#     def __init__(self, dealer_id, **kwargs):
#         super().__init__(**kwargs)
#         self.dealer_id = dealer_id

#     def _run(self, brand: str, model: str):
#         df_inventory = vehicle_inventory(self.dealer_id)
#         years = df_inventory[
#             (df_inventory["brand"].str.lower() == brand.lower())
#             & (df_inventory["model"].str.lower() == model.lower())
#         ]["year"].unique()
#         return (
#             years.tolist() if years.size > 0 else ["No years available for this model."]
#         )


# # 📏 **Odometer Selection Tool**
# class OdometerSelectionInput(BaseModel):
#     brand: str = Field(description="Brand of the vehicle")
#     model: str = Field(description="Model of the vehicle")
#     year: int = Field(description="Year of the vehicle")


# class GetOdometerTool(BaseTool):
#     name: str = "get_vehicle_odometer"
#     description: str = "Fetches odometer reading and unit for a specific vehicle."
#     args_schema: Type[BaseModel] = OdometerSelectionInput
#     dealer_id: Optional[str] = None

#     def __init__(self, dealer_id, **kwargs):
#         super().__init__(**kwargs)
#         self.dealer_id = dealer_id

#     def _run(self, brand: str, model: str, year: int):
#         df_inventory = vehicle_inventory(self.dealer_id)
#         result = df_inventory[
#             (df_inventory["brand"].str.lower() == brand.lower())
#             & (df_inventory["model"].str.lower() == model.lower())
#             & (df_inventory["year"] == year)
#         ][["odometer", "odometer_unit"]]
#         if result.size > 0:
#             odometer = result["odometer"].values[0]
#             unit = result["odometer_unit"].values[0]
#             return f"{odometer} {unit}" if odometer else "Odometer data not available."
#         return "Odometer data not available."


# # 🔢 **Series Selection Tool**
# class SeriesSelectionInput(BaseModel):
#     brand: str = Field(description="Brand of the vehicle")
#     model: str = Field(description="Model of the vehicle")
#     year: int = Field(description="Year of the vehicle")


# class GetSeriesTool(BaseTool):
#     name: str = "get_vehicle_series"
#     description: str = "Fetches available series for a specific vehicle."
#     args_schema: Type[BaseModel] = SeriesSelectionInput
#     dealer_id: Optional[str] = None

#     def __init__(self, dealer_id, **kwargs):
#         super().__init__(**kwargs)
#         self.dealer_id = dealer_id

#     def _run(self, brand: str, model: str, year: int):
#         df_inventory = vehicle_inventory(self.dealer_id)
#         series = df_inventory[
#             (df_inventory["brand"].str.lower() == brand.lower())
#             & (df_inventory["model"].str.lower() == model.lower())
#             & (df_inventory["year"] == year)
#         ]["series"].unique()
#         return (
#             series.tolist()
#             if series.size > 0
#             else ["No series available for this vehicle."]
#         )





# # 🚙 **Body Style Selection Tool**
# class BodyStyleSelectionInput(BaseModel):
#     brand: str = Field(description="Brand of the vehicle")
#     model: str = Field(description="Model of the vehicle")
#     year: int = Field(description="Year of the vehicle")


# class GetBodyStylesTool(BaseTool):
#     name: str = "get_vehicle_body_styles"
#     description: str = "Fetches available body styles for a specific vehicle."
#     args_schema: Type[BaseModel] = BodyStyleSelectionInput
#     dealer_id: Optional[str] = None

#     def __init__(self, dealer_id, **kwargs):
#         super().__init__(**kwargs)
#         self.dealer_id = dealer_id

#     def _run(self, brand: str, model: str, year: int):
#         df_inventory = vehicle_inventory(self.dealer_id)
#         body_styles = df_inventory[
#             (df_inventory["brand"].str.lower() == brand.lower())
#             & (df_inventory["model"].str.lower() == model.lower())
#             & (df_inventory["year"] == year)
#         ]["body_style"].unique()
#         return (
#             body_styles.tolist()
#             if body_styles.size > 0
#             else ["No body styles available for this vehicle."]
#         )


# # ⚙️ **Engine Type Selection Tool**
# class EngineTypeSelectionInput(BaseModel):
#     brand: str = Field(description="Brand of the vehicle")
#     model: str = Field(description="Model of the vehicle")
#     year: int = Field(description="Year of the vehicle")


# class GetEngineTypesTool(BaseTool):
#     name: str = "get_vehicle_engine_types"
#     description: str = "Fetches available engine types for a specific vehicle."
#     args_schema: Type[BaseModel] = EngineTypeSelectionInput
#     dealer_id: Optional[str] = None

#     def __init__(self, dealer_id, **kwargs):
#         super().__init__(**kwargs)
#         self.dealer_id = dealer_id

#     def _run(self, brand: str, model: str, year: int):
#         df_inventory = vehicle_inventory(self.dealer_id)
#         engine_types = df_inventory[
#             (df_inventory["brand"].str.lower() == brand.lower())
#             & (df_inventory["model"].str.lower() == model.lower())
#             & (df_inventory["year"] == year)
#         ]["engine_type"].unique()
#         return (
#             engine_types.tolist()
#             if engine_types.size > 0
#             else ["No engine types available for this vehicle."]
#         )


# # ⛽ **Fuel Type Selection Tool**
# class FuelTypeSelectionInput(BaseModel):
#     brand: str = Field(description="Brand of the vehicle")
#     model: str = Field(description="Model of the vehicle")
#     year: int = Field(description="Year of the vehicle")


# class GetFuelTypesTool(BaseTool):
#     name: str = "get_vehicle_fuel_types"
#     description: str = "Fetches available fuel types for a specific vehicle."
#     args_schema: Type[BaseModel] = FuelTypeSelectionInput
#     dealer_id: Optional[str] = None

#     def __init__(self, dealer_id, **kwargs):
#         super().__init__(**kwargs)
#         self.dealer_id = dealer_id

#     def _run(self, brand: str, model: str, year: int):
#         df_inventory = vehicle_inventory(self.dealer_id)
#         fuel_types = df_inventory[
#             (df_inventory["brand"].str.lower() == brand.lower())
#             & (df_inventory["model"].str.lower() == model.lower())
#             & (df_inventory["year"] == year)
#         ]["fuel_type"].unique()
#         return (
#             fuel_types.tolist()
#             if fuel_types.size > 0
#             else ["No fuel types available for this vehicle."]
#         )


# # 📏 **Mileage Selection Tool**
# class MileageSelectionInput(BaseModel):
#     brand: str = Field(description="Brand of the vehicle")
#     model: str = Field(description="Model of the vehicle")
#     year: int = Field(description="Year of the vehicle")


# class GetMileageTool(BaseTool):
#     name: str = "get_vehicle_mileage"
#     description: str = "Fetches mileage for a specific vehicle."
#     args_schema: Type[BaseModel] = MileageSelectionInput
#     dealer_id: Optional[str] = None

#     def __init__(self, dealer_id, **kwargs):
#         super().__init__(**kwargs)
#         self.dealer_id = dealer_id

#     def _run(self, brand: str, model: str, year: int):
#         df_inventory = vehicle_inventory(self.dealer_id)
#         mileage = df_inventory[
#             (df_inventory["brand"].str.lower() == brand.lower())
#             & (df_inventory["model"].str.lower() == model.lower())
#             & (df_inventory["year"] == year)
#         ]["mileage"].values
#         return mileage[0] if mileage.size > 0 else "Mileage data not available."


# # 🏁 **Enhanced Book Vehicle Tool**
# class BookVehicleInput(BaseModel):
#     brand: str = Field(description="Brand of the vehicle")
#     model: str = Field(description="Model of the vehicle")
#     year: int = Field(description="Year of the vehicle")
#     # engine_type: Optional[str] = Field(
#     #     default=None, description="Engine type of the vehicle"
#     # )
#     # fuel_type: Optional[str] = Field(
#     #     default=None, description="Fuel type of the vehicle"
#     # )
#     # body_style: Optional[str] = Field(
#     #     default=None, description="Body style of the vehicle"
#     # )
#     # mileage: Optional[int] = Field(
#     #     default=None, description="Mileage of the vehicle (in miles)"
#     # )


# class BookVehicleTool(BaseTool):
#     name: str = "book_vehicle"
#     description: str = (
#         "Books a vehicle for the user after collecting and updating contact details."
#     )
#     args_schema: Type[BaseModel] = BookVehicleInput
#     dealer_id: Optional[str] = None

#     def __init__(self, user_id: int, **kwargs):
#         super().__init__(**kwargs)
#         self.user_id = user_id

#     def _run(
#         self,
#         brand: str,
#         model: str,
#         year: int,
#         # engine_type: Optional[str] = None,
#         # fuel_type: Optional[str] = None,
#         # body_style: Optional[str] = None,
#         # mileage: Optional[int] = None,
#     ):
#         try:
#             print(
#                 "Selected Car Details",
#                 brand,
#                 model,
#                 year,
#                 # engine_type,
#                 # fuel_type,
#                 # body_style,
#                 # mileage,
#             )

#             # 🔄 **Load or Initialize Contact Details**
#             contact_details = load_contact_details(self.user_id)

#             # TODO 🔄 **Save Booking Information**
#             # Save booking information to the database
#             user = User.objects.get(id=self.user_id)
#             query_filters = {
#                 "brand": brand,
#                 "model": model,
#                 "year": year,
#             }
#             # if engine_type:
#             #     query_filters["engine_type"] = engine_type
#             # if fuel_type:
#             #     query_filters["fuel_type"] = fuel_type
#             # if body_style:
#             #     query_filters["body_style"] = body_style
#             # if mileage:
#             #     query_filters["mileage"] = mileage

#             vehicle = VehicleDetails.objects.filter(**query_filters).first()

#             if vehicle:
#                 # VehicleBooking.objects.create(
#                 #     user=user, vehicle=vehicle, booked_time=timezone.now()
#                 # )

#                 # 📦 **Store the Booking Details**
#                 booking_info = {
#                     "brand": brand,
#                     "model": model,
#                     "year": year,
#                     # "engine_type": engine_type or "Not specified",
#                     # "fuel_type": fuel_type or "Not specified",
#                     # "body_style": body_style or "Not specified",
#                     # "mileage": mileage if mileage is not None else "Not specified",
#                     "contact": contact_details,
#                 }

#                 return (
#                     f""
#                     f"Your {year} {brand} {model} has been booked successfully! 🚗\n"
#                     # f"🔧 Engine Type: {booking_info['engine_type']}\n"
#                     # f"⛽ Fuel Type: {booking_info['fuel_type']}\n"
#                     # f"🚙 Body Style: {booking_info['body_style']}\n"
#                     # f"📏 Mileage: {booking_info['mileage']} miles\n"
#                     f"👤 **Name:** {contact_details['name']} {contact_details['']}\n"
#                     f"📧 **Email:** {contact_details['email']}\n"
#                     f"📞 **Phone:** {contact_details['phone_number']}\n"
#                     f"🏠 **Address:** {contact_details['street_address']}, "
#                     f"{contact_details['city']}, {contact_details['state']} - {contact_details['zip_code']}\n"
#                 )
#             else:
#                 return "No vehicles found matching the given criteria."

#         except Exception as e:
#             return f"An error occurred while booking the vehicle: {str(e)}"


# class InventoryQueryInput(BaseModel):
#     brand: Optional[str] = Field(default=None, description="Brand of the vehicle")
#     model: Optional[str] = Field(default=None, description="Model of the vehicle")
#     year: Optional[int] = Field(default=None, description="Year of the vehicle")
#     # body_style: Optional[str] = Field(
#     #     default=None, description="Body style of the vehicle"
#     # )
#     # engine_type: Optional[str] = Field(
#     #     default=None, description="Engine type of the vehicle"
#     # )
#     # fuel_type: Optional[str] = Field(
#     #     default=None, description="Fuel type of the vehicle"
#     # )
#     # mileage: Optional[int] = Field(
#     #     default=None, description="Maximum mileage of the vehicle"
#     # )


# class GetVehicleInventoryTool(BaseTool):
#     name: str = "get_vehicle_inventory"
#     description: str = "Fetches available vehicles from the inventory database based on optional filters."
#     args_schema: Type[BaseModel] = InventoryQueryInput
#     dealer_id: Optional[str] = None

#     def __init__(self, dealer_id, **kwargs):
#         print(dealer_id)
#         super().__init__(**kwargs)
#         self.dealer_id = dealer_id

#     def _run(
#         self,
#         brand: Optional[str] = None,
#         model: Optional[str] = None,
#         year: Optional[int] = None,
#         # body_style: Optional[str] = None,
#         # engine_type: Optional[str] = None,
#         # fuel_type: Optional[str] = None,
#         # mileage: Optional[int] = None,
#     ):
#         print("Tool Start")
#         # Start with all vehicles
#         vehicles = VehicleDetails.objects.filter(dealer__id=self.dealer_id)

#         # Apply filters dynamically
#         if brand:
#             vehicles = vehicles.filter(
#                 brand__icontains=brand
#             )  # Case-insensitive exact match
#         if model:
#             vehicles = vehicles.filter(model__icontains=model)
#         if year:
#             vehicles = vehicles.filter(year=year)
#         # if body_style:
#         #     vehicles = vehicles.filter(body_style__icontains=body_style)
#         # if engine_type:
#         #     vehicles = vehicles.filter(engine_type__icontains=engine_type)
#         # if fuel_type:
#         #     vehicles = vehicles.filter(fuel_type__icontains=fuel_type)
#         # if mileage:
#         #     vehicles = vehicles.filter(
#         #         mileage__lte=mileage
#         #     )  # Less than or equal to the provided mileage

#         # If no vehicles match the filters
#         if not vehicles.exists():
#             return "No vehicles found matching your criteria."

#         # Convert queryset to a list of dictionaries
#         inventory_list = list(
#             vehicles.values(
#                 "id",
#                 "brand",
#                 "model",
#                 "year",
#                 # "body_style",
#                 # "engine_type",
#                 # "fuel_type",
#                 # "mileage",
#             )
#         )
#         return inventory_list
    










    
from typing import Type, Optional
from pydantic import BaseModel, Field
from langchain.tools import BaseTool
import pandas as pd
from inventory.models import VehicleDetails
from utils.authentication.tools.contact_tools import load_contact_details
from django.utils import timezone

def vehicle_inventory(dealer_id):
    vehicle_inventory_objects = VehicleDetails.objects.values(
        "brand", "model", "year", "vin", "series", "trim", "odometer", 
        "odometer_unit", "exterior_color", "interior_color", "options"
    ).filter(dealer__id=dealer_id)
    df_inventory = pd.DataFrame(vehicle_inventory_objects)
    return df_inventory

# 🚗 **Model Selection Tool**
class ModelSelectionInput(BaseModel):
    brand: str = Field(description="Brand of the vehicle")

class GetModelsTool(BaseTool):
    name: str = "get_vehicle_models"
    description: str = "Fetches available vehicle models for a given brand."
    args_schema: Type[BaseModel] = ModelSelectionInput
    dealer_id: Optional[str] = None

    def __init__(self, dealer_id, **kwargs):
        super().__init__(**kwargs)
        self.dealer_id = dealer_id

    def _run(self, brand: str):
        df_inventory = vehicle_inventory(self.dealer_id)
        models = df_inventory[df_inventory["brand"].str.lower() == brand.lower()]["model"].unique()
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
    dealer_id: Optional[str] = None

    def __init__(self, dealer_id, **kwargs):
        super().__init__(**kwargs)
        self.dealer_id = dealer_id

    def _run(self, brand: str, model: str):
        df_inventory = vehicle_inventory(self.dealer_id)
        years = df_inventory[
            (df_inventory["brand"].str.lower() == brand.lower())
            & (df_inventory["model"].str.lower() == model.lower())
        ]["year"].unique()
        return (
            years.tolist() if years.size > 0 else ["No years available for this model."]
        )

# 🔢 **VIN Selection Tool**
class VINSelectionInput(BaseModel):
    brand: str = Field(description="Brand of the vehicle")
    model: str = Field(description="Model of the vehicle")
    year: int = Field(description="Year of the vehicle")

class GetVINTool(BaseTool):
    name: str = "get_vehicle_vin"
    description: str = "Fetches available VINs for a specific vehicle."
    args_schema: Type[BaseModel] = VINSelectionInput
    dealer_id: Optional[str] = None

    def __init__(self, dealer_id, **kwargs):
        super().__init__(**kwargs)
        self.dealer_id = dealer_id

    def _run(self, brand: str, model: str, year: int):
        df_inventory = vehicle_inventory(self.dealer_id)
        vins = df_inventory[
            (df_inventory["brand"].str.lower() == brand.lower())
            & (df_inventory["model"].str.lower() == model.lower())
            & (df_inventory["year"] == year)
        ]["vin"].unique()
        return (
            vins.tolist()
            if vins.size > 0
            else ["No VINs available for this vehicle."]
        )

# 📏 **Odometer Selection Tool**
class OdometerSelectionInput(BaseModel):
    brand: str = Field(description="Brand of the vehicle")
    model: str = Field(description="Model of the vehicle")
    year: int = Field(description="Year of the vehicle")

class GetOdometerTool(BaseTool):
    name: str = "get_vehicle_odometer"
    description: str = "Fetches odometer reading and unit for a specific vehicle."
    args_schema: Type[BaseModel] = OdometerSelectionInput
    dealer_id: Optional[str] = None

    def __init__(self, dealer_id, **kwargs):
        super().__init__(**kwargs)
        self.dealer_id = dealer_id

    def _run(self, brand: str, model: str, year: int):
        df_inventory = vehicle_inventory(self.dealer_id)
        odometer_data = df_inventory[
            (df_inventory["brand"].str.lower() == brand.lower())
            & (df_inventory["model"].str.lower() == model.lower())
            & (df_inventory["year"] == year)
        ][["odometer", "odometer_unit"]]
        if odometer_data.size > 0:
            result = odometer_data.iloc[0]
            return f"{result['odometer']} {result['odometer_unit']}"
        return "Odometer data not available."

# 🎨 **Color Selection Tool**
class ColorSelectionInput(BaseModel):
    brand: str = Field(description="Brand of the vehicle")
    model: str = Field(description="Model of the vehicle")
    year: int = Field(description="Year of the vehicle")

class GetColorsTool(BaseTool):
    name: str = "get_vehicle_colors"
    description: str = "Fetches available exterior and interior colors for a specific vehicle."
    args_schema: Type[BaseModel] = ColorSelectionInput
    dealer_id: Optional[str] = None

    def __init__(self, dealer_id, **kwargs):
        super().__init__(**kwargs)
        self.dealer_id = dealer_id

    def _run(self, brand: str, model: str, year: int):
        df_inventory = vehicle_inventory(self.dealer_id)
        color_data = df_inventory[
            (df_inventory["brand"].str.lower() == brand.lower())
            & (df_inventory["model"].str.lower() == model.lower())
            & (df_inventory["year"] == year)
        ][["exterior_color", "interior_color"]].drop_duplicates()
        if color_data.size > 0:
            results = []
            for _, row in color_data.iterrows():
                results.append(f"Exterior: {row['exterior_color']}, Interior: {row['interior_color']}")
            return results
        return ["No color options available for this vehicle."]

# 🏁 **Enhanced Book Vehicle Tool**
class BookVehicleInput(BaseModel):
    brand: str = Field(description="Brand of the vehicle")
    model: str = Field(description="Model of the vehicle")
    year: int = Field(description="Year of the vehicle")
    vin: Optional[str] = Field(default=None, description="VIN of the vehicle")

class BookVehicleTool(BaseTool):
    name: str = "book_vehicle"
    description: str = "Books a vehicle for the user after collecting and updating contact details."
    args_schema: Type[BaseModel] = BookVehicleInput
    dealer_id: Optional[str] = None

    def __init__(self, user_id: int, dealer_id: Optional[str] = None, **kwargs):
        super().__init__(**kwargs)
        self.user_id = user_id
        self.dealer_id = dealer_id

    def _run(self, brand: str, model: str, year: int, vin: Optional[str] = None):
        try:
            print("Selected Car Details", brand, model, year, vin)

            # 🔄 **Load or Initialize Contact Details**
            contact_details = load_contact_details(self.user_id)

            # TODO 🔄 **Save Booking Information**
            # Save booking information to the database
            from authentication.models import User
            user = User.objects.get(id=self.user_id)
            query_filters = {
                "brand": brand,
                "model": model,
                "year": year,
            }
            if vin:
                query_filters["vin"] = vin

            vehicle = VehicleDetails.objects.filter(dealer__id=self.dealer_id, **query_filters).first()

            if vehicle:
                # Note: VehicleBooking model is commented out, so this is a placeholder
                # from bookings.models import VehicleBooking
                # VehicleBooking.objects.create(
                #     user=user, vehicle=vehicle, booked_time=timezone.now()
                # )

                # 📦 **Store the Booking Details**
                booking_info = {
                    "brand": brand,
                    "model": model,
                    "year": year,
                    "vin": vin or "Not specified",
                    "contact": contact_details,
                }

                return (
                    f"Your {year} {brand} {model} has been booked successfully! 🚗\n"
                    f"VIN: {booking_info['vin']}\n"
                    f"👤 Name: {contact_details['name']}\n"
                    f"📧 Email: {contact_details['email']}\n"
                    f"📞 Phone: {contact_details['phone_number']}\n"
                    f"🏠 Address: {contact_details['street_address']}, "
                    f"{contact_details['city']}, {contact_details['state']} - {contact_details['zip_code']}\n"
                )
            else:
                return "No vehicles found matching the given criteria."

        except Exception as e:
            return f"An error occurred while booking the vehicle: {str(e)}"

# 📋 **Inventory Query Tool**
class InventoryQueryInput(BaseModel):
    brand: Optional[str] = Field(default=None, description="Brand of the vehicle")
    model: Optional[str] = Field(default=None, description="Model of the vehicle")
    year: Optional[int] = Field(default=None, description="Year of the vehicle")
    vin: Optional[str] = Field(default=None, description="VIN of the vehicle")
    series: Optional[str] = Field(default=None, description="Series of the vehicle")
    trim: Optional[str] = Field(default=None, description="Trim of the vehicle")

class GetVehicleInventoryTool(BaseTool):
    name: str = "get_vehicle_inventory"
    description: str = "Fetches available vehicles from the inventory database based on optional filters."
    args_schema: Type[BaseModel] = InventoryQueryInput
    dealer_id: Optional[str] = None

    def __init__(self, dealer_id, **kwargs):
        print(dealer_id)
        super().__init__(**kwargs)
        self.dealer_id = dealer_id

    def _run(
        self,
        brand: Optional[str] = None,
        model: Optional[str] = None,
        year: Optional[int] = None,
        vin: Optional[str] = None,
        series: Optional[str] = None,
        trim: Optional[str] = None,
    ):
        print("Tool Start")
        # Start with all vehicles
        vehicles = VehicleDetails.objects.filter(dealer__id=self.dealer_id)

        # Apply filters dynamically
        if brand:
            vehicles = vehicles.filter(brand__icontains=brand)
        if model:
            vehicles = vehicles.filter(model__icontains=model)
        if year:
            vehicles = vehicles.filter(year=year)
        if vin:
            vehicles = vehicles.filter(vin__icontains=vin)
        if series:
            vehicles = vehicles.filter(series__icontains=series)
        if trim:
            vehicles = vehicles.filter(trim__icontains=trim)

        # If no vehicles match the filters
        if not vehicles.exists():
            return "No vehicles found matching your criteria."

        # Convert queryset to a list of dictionaries
        inventory_list = list(
            vehicles.values(
                "id",
                "brand",
                "model",
                "year",
                "vin",
                "series",
                "trim",
                "odometer",
                "odometer_unit",
                "exterior_color",
                "interior_color",
                "options",
            )
        )
        return inventory_list
