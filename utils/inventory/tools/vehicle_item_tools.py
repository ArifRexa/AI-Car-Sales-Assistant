from typing import Type, Optional
from pydantic import BaseModel, Field
from langchain.tools import BaseTool
import pandas as pd
import json
import os
import uuid
import numpy as np
from inventory.models import VehicleItemInventory
from utils.authentication.tools.contact_tools import load_contact_details
from django.conf import settings
from authentication.models import User
from orders.models import VehicleItemOrder, VehicleItemOrderDetail
from inventory.models import VehicleItemInventory
from django.db import transaction
import stripe


INVOICE_FOLDER = os.path.join(settings.BASE_DIR, "invoices")


def item_inventory(dealer_id):
    item_inventory_objects = VehicleItemInventory.objects.values(
        "name", "code", "price", "stock_quantity"
    ).filter(dealer__id=dealer_id)
    df_item_inventory = pd.DataFrame(item_inventory_objects)
    return df_item_inventory


CARD_DETAILS_FILE = "card_details.json"


# stripe.api_key = settings.STRIPE_SECRET_KEY


def save_inventory():
    """Saves the updated inventory back to the CSV file."""
    # df_item_inventory.to_csv(INVENTORY_FILE, index=False)
    pass


class ShowInventoryDetails(BaseTool):
    """Tool to show the inventory details."""

    name: str = "show_inventory_details"
    description: str = "Displays the current inventory details."

    def _run(self, **kwargs) -> list[dict]:
        """Fetches and returns all inventory details."""
        df_item_inventory = item_inventory()
        return df_item_inventory.to_dict(orient="records")


# 🔎 **Item Selection Tool**
class ItemSelectionInput(BaseModel):
    item_name: str = Field(description="Name of the vehicle item")


class GetItemAvailabilityTool(BaseTool):
    name: str = "get_item_availability"
    description: str = "Fetches availability details for a specific vehicle item."
    args_schema: Type[BaseModel] = ItemSelectionInput

    def _run(self, item_name: str):
        df_item_inventory = item_inventory()
        item_data = df_item_inventory[
            df_item_inventory["name"].str.lower() == item_name.lower()
        ]
        print("Item Data", item_data)
        if item_data.empty:
            return f"❌ No item found for '{item_name}'."
        return f"✅ {item_data.iloc[0]['name']} is available. Price: ${item_data.iloc[0]['price']}. Stock: {item_data.iloc[0]['stock_quantity']}."


# 💰 **Price Inquiry Tool**
class PriceInquiryInput(BaseModel):
    item_name: str = Field(description="Name of the vehicle item")


class GetItemPriceTool(BaseTool):
    name: str = "get_item_price"
    description: str = "Fetches the price of a specific vehicle item."
    args_schema: Type[BaseModel] = PriceInquiryInput

    def _run(self, item_name: str):
        item_name = item_name.lower()
        df_item_inventory = item_inventory()
        item_data = df_item_inventory[
            df_item_inventory["name"].str.lower() == item_name
        ]
        if item_data.empty:
            return f"❌ No item found for '{item_name}'."
        return f"💰 The price of {item_data.iloc[0]['name']} is ${item_data.iloc[0]['price']}."


# 📦 **Stock Availability Tool**
class StockAvailabilityInput(BaseModel):
    item_name: str = Field(description="Name of the vehicle item")


class GetStockAvailabilityTool(BaseTool):
    name: str = "get_stock_availability"  # ✅ Explicit type annotation
    description: str = "Checks the stock availability of a specific vehicle item."
    args_schema: Type[BaseModel] = StockAvailabilityInput

    def _run(self, item_name: str):
        item_name = item_name.lower()
        df_item_inventory = item_inventory()
        item_data = df_item_inventory[
            df_item_inventory["name"].str.lower() == item_name
        ]
        if item_data.empty:
            return f"❌ No item found for '{item_name}'."
        return f"📦 Stock for {item_data.iloc[0]['name']}: {item_data.iloc[0]['stock_quantity']} units."


# 🛒 **Order Confirmation Tool**
class OrderItemInput(BaseModel):
    item_name: str = Field(description="Name of the vehicle item")
    quantity: int = Field(description="Quantity of the item to order")


class OrderItemTool(BaseTool):
    name: str = "order_vehicle_item"
    description: str = "Processes an order for a vehicle item."
    args_schema: Type[BaseModel] = OrderItemInput

    def _run(self, item_name: str, quantity: int):
        df_item_inventory = item_inventory()
        item_data = df_item_inventory[
            df_item_inventory["name"].str.lower() == item_name.lower()
        ]
        if item_data.empty or item_data.iloc[0]["stock_quantity"] < quantity:
            return f"❌ Order cannot be placed. Not enough stock for '{item_name}'."

        total_price = item_data.iloc[0]["price"] * quantity
        return f"✅ Order placed for {quantity} {item_name}(s). Total cost: ${total_price}. Proceed to payment."


class ProcessPaymentInput(BaseModel):
    items: list = Field(description="List of purchased items with name and quantity.")


class ProcessPaymentTool(BaseTool):
    name: str = "process_payment"
    description: str = "Processes payment for ordered vehicle items."
    args_schema: Type[BaseModel] = ProcessPaymentInput
    user_id: int = None

    def __init__(self, user_id):
        super().__init__()
        self.user_id = user_id

    def _run(self, items: list):
        """Handles multiple item purchases, deducts stock, and generates an invoice."""

        total_price = 0
        purchased_items = []

        # Validate `items`
        if not isinstance(items, list) or not all(
            isinstance(item, dict) and "name" in item and "quantity" in item
            for item in items
        ):
            return {
                "error": "Invalid items format. Each item must have 'name' and 'quantity'."
            }

        # 🔍 Load & Debug Contact Details
        contact_details = load_contact_details(self.user_id)
        if not contact_details or not isinstance(contact_details, dict):
            return {
                "error": "No valid contact details found. Invoice cannot be generated."
            }

        # ✅ Ensure contact_details contains all required fields
        required_fields = {
            "name",
            "email",
            "phone_number",
            "street_address",
            "zip_code",
            "city",
            "state",
        }

        if not all(field in contact_details for field in required_fields):
            return {
                "error": "Missing contact details fields. Please update your profile."
            }

        # ✅ Convert all values in contact_details to strings
        contact_details = {str(k): str(v) for k, v in contact_details.items()}

        for item in items:
            item_name = item["name"].strip().lower()
            quantity = int(item["quantity"])
            df_item_inventory = item_inventory()

            item_data = df_item_inventory[
                df_item_inventory["name"].str.lower() == item_name
            ]

            if item_data.empty:
                return {"error": f"No item found for '{item_name}'. Payment failed."}

            # Calculate item price
            item_price = (
                float(item_data.iloc[0]["price"]) * quantity
            )  # ✅ Convert to `float`
            total_price += item_price

            # Add item to purchased items list
            purchased_items.append(
                {
                    "name": item_name,
                    "quantity": quantity,
                    "price": float(item_data.iloc[0]["price"]),  # ✅ Convert to `float`
                }
            )

        # Create Vehicle Item Order and Order Details
        try:
            user = User.objects.get(id=self.user_id)

            # �� Atomic Transaction for Database Operations
            with transaction.atomic():
                order = VehicleItemOrder.objects.create(user=user)
                for item in items:
                    item_obj = VehicleItemInventory.objects.filter(
                        name__iexact=item["name"]
                    ).first()
                    if item:
                        order_details = VehicleItemOrderDetail.objects.create(
                            order=order, item=item_obj, quantity=item["quantity"]
                        )
                        # Reduce the stock quantity from inventory
                        item_obj.reduce_stock(item["quantity"])

                metadata = {
                    "order_id": str(order.id),
                }

        except User.DoesNotExist:
            return {"error": "User not found. Invoice cannot be generated."}
        except Exception as e:
            return {"error": str(e.message)}

        # Stripe Payment Gateway Integration
        line_items = [
            {
                "price_data": {
                    "currency": "usd",
                    "unit_amount": int(float(item["price"]) * 100),
                    "product_data": {
                        "name": item["name"].strip(),
                    },
                },
                "quantity": int(item["quantity"]),
            }
            for item in purchased_items
        ]

        checkout_session = stripe.checkout.Session.create(
            payment_method_types=["card"],
            line_items=line_items,
            payment_intent_data={"metadata": metadata},
            mode="payment",
            success_url="http://localhost:8000/docs/",
            cancel_url="http://localhost:8000/docs/",
        )

        redirect_url = checkout_session.url

        return {
            "status": "success",
            "message": f"Payment processed for {len(items)} items.",
            "total_price": total_price,
            # "invoice_id": invoice_id,
            # "invoice_result": invoice_result,
            "stripe_payment_url": redirect_url,
        }


# New Inventory item tool, for merge the item inventory to the vehicle agent.
class ItemInput(BaseModel):
    name: str = Field(description="Name of the vehicle item")


class GetAllItemInput(BaseModel):
    pass


class GetVehicleItemTool(BaseTool):
    name: str = "get_item_details"
    description: str = "Fetches item details for a specific vehicle item."
    args_schema: Type[BaseModel] = ItemInput
    dealer_id: Optional[str] = None

    def __init__(self, dealer_id):
        super().__init__()
        self.dealer_id = dealer_id

    def _run(self, name: str = None):
        df_item_inventory = item_inventory(self.dealer_id)
        print("x", df_item_inventory)

        if not df_item_inventory.empty:
            item_data = df_item_inventory[
                df_item_inventory["name"].str.lower() == name.lower()
            ]
            print("Item Data", item_data)
            if item_data.empty:
                return f"❌ No item found for '{name}'."
            return f"✅ {item_data.iloc[0]['name']} is available. Price: ${item_data.iloc[0]['price']}. Stock: {item_data.iloc[0]['stock_quantity']}."

        return "No available items"


class GetAllItemTool(BaseTool):
    name: str = "all_available_item_details"
    description: str = "Fetches all item details."
    args_schema: Type[BaseModel] = GetAllItemInput
    dealer_id: Optional[str] = None

    def __init__(self, dealer_id):
        super().__init__()
        self.dealer_id = dealer_id

    def _run(self, item_name: str = None):
        df_item_inventory = item_inventory(self.dealer_id)

        return df_item_inventory
