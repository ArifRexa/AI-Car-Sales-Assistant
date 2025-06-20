import datetime
import urllib.parse
from cycler import V
from twilio.rest import Client
from django.conf import settings
from channels.db import database_sync_to_async
from authentication.models import Customer
from bookings.models import TestDrive
from dealer_dashboard.constant import MediumChoices
from inventory.models import VehicleDetails
from technical_assistance.models import TechnicalVisitBooking
from voice_assistant.models import CallHistory, CallPurpose
from utils.voice_assistant.voice_assistant import AICallService

async def forward_call_to_human(call_sid, number, base_url):
    """Forward user calls to human"""
    number = urllib.parse.quote(number)
    client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
    try:
        url = f"{base_url}/api/forward-call-to-human/{number}"
        status_callback_url = f"{base_url}/api/call-status-callback"
        call = client.calls(call_sid).update(
            method="POST",
            url=url,
            status_callback=status_callback_url,
            status_callback_method="POST",
        )
        print(f"Call {call_sid} forwarded to human")
        return {"success": True}
    except Exception as e:
        print(f"Error forwarding call: {e}")


async def collect_and_save_user_information(call_id, name, phone_number, email):
    if not name:
        return {
            "status": "error",
            "message": "Please provide your name",
        }
    if not email:
        return {
            "status": "error",
            "message": " Please provide your email",
        }
    if not phone_number:
        return {
            "status": "error",
            "message": "Please provide your phone number",
        }

    """Collect user information, and save user information"""
    try:
        print("Collecting user information", name, phone_number, email)

        @database_sync_to_async
        def save_user_info():
            call_obj = CallHistory.objects.get(call_sid=call_id)
            call_obj.user_name = name
            call_obj.user_email = email
            call_obj.user_phone_number = phone_number
            call_obj.save()
            return True

        await save_user_info()

        return {
            "status": "success",
            "message": "Information saved successfully! Do you require further assistance?",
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
            "message": f"Error saving user information: {str(e)}",
        }


async def test_drive_book(call_id, brand, model, date, time):
    """Function to book a test drive and store it in the database asynchronously."""
    try:
        print("Collecting test drive information", brand, model, date, time)

        @database_sync_to_async
        def save_test_drive_information(date, time):
            call_obj = CallHistory.objects.get(call_sid=call_id)

            # create the purpose for this call
            call_purpose_obj, created = CallPurpose.objects.get_or_create(
                call=call_obj, purpose="test_drive"
            )
            purpose_details = {
                "brand": brand,
                "model": model,
                "date": date,
                "time": time,
            }
            call_purpose_obj.purpose_details = purpose_details
            call_purpose_obj.save()
            customer, _ = Customer.objects.get_or_create(
                email=call_obj.user_email,
                defaults={
                    "name": call_obj.user_name,
                    "phone_number": call_obj.user_phone_number,
                },
            )
            date = datetime.strptime(date, "%Y-%m-%d").date()
            time = datetime.strptime(time, "%H:%M").time()

            # Combine to a datetime object
            vehicle = VehicleDetails.objects.filter(
                brand=brand, model=model, dealer=call_obj.dealer).first()
            combined_datetime = datetime.combine(date, time)
            TestDrive.objects.create(
                #TODO: change the calendar event name or formate
                calendar_event_name=f"Test Drive for {brand} {model}",
                dealer=call_obj.dealer,
                customer=customer,
                start_at=combined_datetime,
                brand=brand,
                model=model,
                medium=MediumChoices.CALL,
                vehicle=vehicle,
                end_at=combined_datetime + datetime.timedelta(hours=1),
            )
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
        def save_technical_assistance_information(date, time, appointment_type):
            call_obj = CallHistory.objects.get(call_sid=call_id)

            # create the purpose for this call
            call_purpose_obj, created = CallPurpose.objects.get_or_create(
                call=call_obj, purpose="technical_assistance"
            )

            purpose_details = {
                "appointment_type": appointment_type,
                "date": date,
                "time": time,
            }
            call_purpose_obj.purpose_details = purpose_details
            call_purpose_obj.save()
            customer, _ = Customer.objects.get_or_create(
                email=call_obj.user_email,
                defaults={
                    "name": call_obj.user_name,
                    "phone_number": call_obj.user_phone_number,
                },
            )
            date = datetime.strptime(date, "%Y-%m-%d").date()
            time = datetime.strptime(time, "%H:%M").time()

            # Combine to a datetime object
            combined_datetime = datetime.combine(date, time)
            TechnicalVisitBooking.objects.create(
                dealer=call_obj.dealer,
                customer=customer,
                prefered_time=combined_datetime,
                visit_reason=f"{appointment_type} for {date} at {time} from call",
                medium=MediumChoices.CALL
            )
            return True

        await save_technical_assistance_information()
        return {
            "status": "success",
            "message": "Appointment booked successfully, our human agent will contact with you soon.",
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
        def save_trade_in_information():
            call_obj = CallHistory.objects.get(call_sid=call_id)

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
            return True

        await save_trade_in_information()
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


async def user_feedback(call_id, feedback: bool):
    """Function to collect trade-in details and store it in the database asynchronously."""
    try:

        @database_sync_to_async
        def save_feedback():
            call_obj = CallHistory.objects.get(call_sid=call_id)
            call_obj.is_user_happy = feedback
            call_obj.save()
            return True

        await save_feedback()
        return {
            "status": "success",
            "message": "Thank You for your feedback, we will work on that.",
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
