import logging
import os
from typing import Optional

from channels.db import database_sync_to_async
from django.utils import timezone

from authentication.models import Customer, Dealer
from dealer_dashboard.constant import MediumChoices
from inventory.models import VehicleDetails
from vehicle_trade_in.models import TradeInRequest
from voice_assistant.models import CallHistory, CallPurpose

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY")


async def evaluate_price(
    year: int, initial_price: float, condition: Optional[str] = None
) -> float:
    damage_description = condition
    current_year = timezone.now().year
    age = current_year - year
    depreciation_rate = 0.15
    condition_factor = 0.9 if damage_description else 1.0
    if "scratch" in (damage_description or "").lower():
        condition_factor *= 0.95
    if "dent" in (damage_description or "").lower():
        condition_factor *= 0.92

    depreciated_value = (
        float(initial_price) * ((1 - depreciation_rate) ** age) * condition_factor
    )
    negotiable_price = max(round(depreciated_value, 2), float(initial_price) * 0.2)
    return negotiable_price


async def trade_in_price_difference(
    call_sid: str, user_expected_price: float, evaluate_price: float
) -> str:
    difference = float(evaluate_price) - float(user_expected_price)
    if difference > 0:
        return {
            "status": "success",
            "message": f"Your vehicle is valued at ${user_expected_price:.2f}, but the suggested vehicle costs ${evaluate_price:.2f}. You would need to pay an additional ${difference:.2f} to complete the trade-in. Would you like to proceed?",
        }
    return {
        "status": "success",
        "message": "No additional payment is required for this trade-in.",
    }


async def evaluate_car_price(
    call_sid: str,
    year: int,
    initial_price: float,
    condition: Optional[str] = None,
) -> dict:
    negotiable_price = await evaluate_price(int(year), float(initial_price), condition)

    return {
        "status": "success",
        "message": f"after evaluating your car condition your negotiable price is {negotiable_price}",
    }


async def save_trade_in_request(
    call_sid: str,
    model,
    brand,
    year,
    condition,
    purchase_price,
    expected_price,
    selected_vehicle_vin,
    evaluate_car_price,
    buying_date: Optional[str] = None,
): 
    try:
        logger.info("save_trade_in_request started")
        @database_sync_to_async
        def save_trade_in_information():
            call_obj = CallHistory.objects.get(call_sid=call_sid)

            # create the purpose for this call
            call_purpose_obj, created = CallPurpose.objects.get_or_create(
                call=call_obj, purpose="trade_in"
            )
            purpose_details = {
                "brand": brand,
                "model": model,
                "year": year,
                "condition": condition,
            }

            call_purpose_obj.purpose_details = purpose_details
            call_purpose_obj.save()
            customer, _ = Customer.objects.get_or_create(email=call_obj.user_email)
            trade_in_data = {}
            if model is not None:
                trade_in_data["model_name"] = model
            if year is not None:
                trade_in_data["manufacturing_date"] = year
            if buying_date is not None:
                trade_in_data["buying_date"] = buying_date

            if condition is not None:
                trade_in_data["defects"] = condition

            if purchase_price is not None:
                trade_in_data["purchase_price"] = purchase_price

            trade_in_data["ai_suggested_trade_in_price"] = evaluate_car_price

            if expected_price is not None:
                trade_in_data["customer_expected_trade_in_price"] = expected_price

            if selected_vehicle_vin is not None:
                trade_in_data["selected_vehicle"] = VehicleDetails.objects.get(
                    vin=selected_vehicle_vin, dealer=call_obj.dealer
                )

            if trade_in_data:
                TradeInRequest.objects.create(
                    dealer=call_obj.dealer, customer=customer, **trade_in_data, medium=MediumChoices.CALL
                )
            return True

        
        await save_trade_in_information()
        return {
            "status": "success",
            "message": "Trade-in request details saved successfully!",
        }
    except Customer.DoesNotExist:
        return {
            "status": "error",
            "message": "Customer not found. Please Provide Your email, name and phone number.",
        }
    except Dealer.DoesNotExist:
        return {
            "status": "error",
            "message": "Dealer not found. Please ensure you’re authenticated.",
        }
    except Exception as e:
        logger.error(f"Error saving trade-in request: {str(e)}")
        return {
            "status": "error",
            "message": f"Error saving trade-in request: {str(e)}",
        }
