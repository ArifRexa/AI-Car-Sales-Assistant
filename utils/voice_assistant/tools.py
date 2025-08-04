import logging
import urllib.parse
from datetime import datetime, timedelta

from channels.db import database_sync_to_async
from django.conf import settings
from django.db import models
from django.utils import timezone
from twilio.rest import Client

from authentication.models import Customer
from bookings.models import TestDrive
from dealer_dashboard.constant import MediumChoices
from inventory.models import VehicleDetails
from technical_assistance.models import TechnicalVisitBooking
from voice_assistant.models import CallHistory, CallPurpose

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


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


async def collect_and_save_user_information(call_sid, name, phone_number, email):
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
            call_obj = CallHistory.objects.get(call_sid=call_sid)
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
            "message": f"No call history found for call_id {call_sid}",
        }
    except Exception as e:
        print(e)
        return {
            "status": "error",
            "message": f"Error saving user information: {str(e)}",
        }


async def test_drive_book(call_sid, brand, model, date, time):
    """Function to book a test drive and store it in the database asynchronously."""
    try:
        print("Collecting test drive information", brand, model, date, time)

        @database_sync_to_async
        def save_test_drive_information(date, time):
            call_obj = CallHistory.objects.get(call_sid=call_sid)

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
            time = datetime.strptime(time, "%I:%M %p").time()

            vehicle = VehicleDetails.objects.filter(
                brand=brand, model=model, dealer=call_obj.dealer
            ).first()
            if not vehicle:
                return False, "vehicle not found in this dealer inventory"
            combined_datetime = datetime.combine(date, time)
            TestDrive.objects.update_or_create(
                # TODO: change the calendar event name or formate
                dealer=call_obj.dealer,
                customer=customer,
                start_at=combined_datetime,
                defaults={
                    "calendar_event_name": f"Test Drive for {brand} {model}",
                    "medium": MediumChoices.CALL,
                    "vehicle": vehicle,
                    "end_at": combined_datetime + timedelta(hours=1),
                },
                create_defaults={
                    "calendar_event_name": f"Test Drive for {brand} {model}",
                    "medium": MediumChoices.CALL,
                    "vehicle": vehicle,
                    "end_at": combined_datetime + timedelta(hours=1),
                },
            )
            return True, ""

        is_ok, message = await save_test_drive_information(date, time)
        if not is_ok:
            return{
                "status": "failed",
                "message": message  ,
            }
        return {
            "status": "success",
            "message": "Test Drive booked successfully, our human agent will contact with you soon.",
        }

    except CallHistory.DoesNotExist:
        return {
            "status": "error",
            "message": f"No call history found for call_id {call_sid}",
        }
    except Exception as e:
        print(e)
        return {
            "status": "error",
            "message": f"Error saving test drive information: {str(e)}",
        }


async def update_test_drive_book(
    call_sid, schedule_date, brand=None, model=None, date=None, time=None
):
    """Function to update a test drive and store it in the database asynchronously."""
    try:
        print("Collecting test drive information for update", brand, model, date, time)

        @database_sync_to_async
        def update_test_drive_information(date, time):
            call_obj = CallHistory.objects.get(call_sid=call_sid)
            customer = Customer.objects.filter(email=call_obj.user_email)
            vehicle = None
            if not customer.exists():
                return {
                    "status": "error",
                    "message": "you don't have a test drive booking",
                }
            if date:
                date_obj = datetime.strptime(date, "%Y-%m-%d").date()
            if time:
                time_obj = datetime.strptime(time, "%I:%M %p").time()

            if model and brand:
                vehicle = VehicleDetails.objects.filter(
                    brand=brand, model=model, dealer=call_obj.dealer
                ).first()
            if not vehicle:
                return {
                    "status": "error",
                    "message": "your selected vehicle is not available",
                }
            test_drives = TestDrive.objects.filter(
                dealer=call_obj.dealer,
                customer=customer.first(),
                start_at=schedule_date,
            )
            if not test_drives.exists():
                return {
                    "status": "error",
                    "message": "you don't have a test drive booked",
                }
            test_drive = test_drives.first()
            if date and time:
                combined_datetime = datetime.combine(date_obj, time_obj)
            elif not date or time:
                combined_datetime = datetime.combine(test_drive.start_at.date(), time)
            test_drive.start_at = combined_datetime
            test_drive.end_at = combined_datetime + timedelta(hours=1)
            test_drive.save()

            return True

        info = await update_test_drive_information(date, time)
        if isinstance(info, dict):
            return info
        else:
            return {
                "status": "success",
                "message": "Test Drive update successfully, our human agent will contact with you soon.",
            }

    except CallHistory.DoesNotExist:
        return {
            "status": "error",
            "message": f"No call history found for call_id {call_sid}",
        }
    except Exception as e:
        print(e)
        return {
            "status": "error",
            "message": f"Error updating test drive information: {str(e)}",
        }


async def schedule_appointment(call_sid, date, time, appointment_type):
    """Function to schedule an appointment and store it in the database asynchronously."""
    try:
        print("Collecting test drive information", appointment_type, date, time)

        @database_sync_to_async
        def save_technical_assistance_information(date, time, appointment_type):
            call_obj = CallHistory.objects.get(call_sid=call_sid)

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
            time = datetime.strptime(time, "%I:%M %p").time()

            # Combine to a datetime object
            combined_datetime = datetime.combine(date, time)
            TechnicalVisitBooking.objects.update_or_create(
                dealer=call_obj.dealer,
                customer=customer,
                prefered_time=combined_datetime,
                defaults={
                    "visit_reason": appointment_type,
                    "medium": MediumChoices.CALL,
                },
            )
            return True

        await save_technical_assistance_information(date, time, appointment_type)
        return {
            "status": "success",
            "message": "Appointment booked successfully, our human agent will contact with you soon.",
        }

    except CallHistory.DoesNotExist:
        return {
            "status": "error",
            "message": f"No call history found for call_id {call_sid}",
        }
    except Exception as e:
        print(e)
        return {
            "status": "error",
            "message": f"Error saving appoitnment booking information: {str(e)}",
        }


async def trade_in(call_sid, brand, model, year=None, condition=None):
    """Function to collect trade-in details and store it in the database asynchronously."""
    try:
        print("Collecting trade_in information", brand, model, year, condition)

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
            return True

        await save_trade_in_information()
        return {
            "status": "success",
            "message": "You car information saved successfully, our agent will contact you for a good deal.",
        }

    except CallHistory.DoesNotExist:
        return {
            "status": "error",
            "message": f"No call history found for call_id {call_sid}",
        }
    except Exception as e:
        print(e)
        return {
            "status": "error",
            "message": f"Error saving trade-in information: {str(e)}",
        }


async def update_trade_in(call_sid, brand, model, year=None, condition=None):
    """Function to collect trade-in details and store it in the database asynchronously."""
    try:
        print("Collecting trade_in information", brand, model, year, condition)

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
            return True

        await save_trade_in_information()
        return {
            "status": "success",
            "message": "You car information saved successfully, our agent will contact you for a good deal.",
        }

    except CallHistory.DoesNotExist:
        return {
            "status": "error",
            "message": f"No call history found for call_id {call_sid}",
        }
    except Exception as e:
        print(e)
        return {
            "status": "error",
            "message": f"Error saving trade-in information: {str(e)}",
        }


async def user_feedback(call_sid, feedback: bool):
    """Function to collect trade-in details and store it in the database asynchronously."""
    try:

        @database_sync_to_async
        def save_feedback():
            call_obj = CallHistory.objects.get(call_sid=call_sid)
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
            "message": f"No call history found for call_id {call_sid}",
        }
    except Exception as e:
        print(e)
        return {
            "status": "error",
            "message": f"Error saving trade-in information: {str(e)}",
        }


async def check_test_drive_book_availability(call_sid, email):
    try:
        print("Collecting user information for", email)

        @database_sync_to_async
        def check_availability():
            call_obj = CallHistory.objects.get(call_sid=call_sid)
            customer = Customer.objects.filter(email=email)
            if not customer.exists():
                return None
            now = timezone.now()
            active_bookings = (
                TestDrive.objects.filter(
                    dealer=call_obj.dealer,
                    customer=customer.first(),
                    start_at__gt=now,
                    is_customer_cancelled=False,
                    booking_status="approved",
                )
                .annotate(
                    model=models.F("vehicle__model"), brand=models.F("vehicle__brand")
                )
                .values("id", "start_at", "model", "brand")
            )
            return list(active_bookings)

        active_bookings = await check_availability()
        if active_bookings is None:
            return {
                "status": "error",
                "message": "we can't find your test drive booking. please book a test drive first or correct email.",
            }
        active_bookings = "\n".join(
            [
                f"{index}. brand={booking.get('brand')}, model={booking.get('model')}, start_date={booking.get('start_at')}"
                for index, booking in enumerate(active_bookings, start=1)
            ]
        )
        return {
            "status": "success",
            "message": f"your test drive booking available slots are \\n {active_bookings}",
            "active_bookings": active_bookings,
        }
    except CallHistory.DoesNotExist:
        return {
            "status": "error",
            "message": f"No call history found for call_id {call_sid}",
        }


async def check_appointment_book_availability(call_sid, email):
    try:
        print("check availability for appointment", email)

        @database_sync_to_async
        def check_availability():
            call_obj = CallHistory.objects.get(call_sid=call_sid)
            customer = Customer.objects.filter(email=email)
            if not customer.exists():
                return {
                    "status": "error",
                    "message": "your email is not registered with us",
                }
            now = timezone.now()
            active_bookings = TechnicalVisitBooking.objects.filter(
                customer=customer.first(),
                prefered_time__gt=now,
                dealer=call_obj.dealer,
                is_customer_cancelled=False,
                is_visited=False,
            ).values("id", "prefered_time", "visit_reason")
            if not active_bookings:
                return False
            return list(active_bookings)

        active_bookings = await check_availability()
        if not active_bookings:
            return {
                "status": "error",
                "message": "you don't have a appointment booking yet",
            }
        elif isinstance(active_bookings, dict):
            return active_bookings
        active_bookings = "\n".join(
            [
                f"{index}. visit_reason={booking['visit_reason']}, preferred_time={booking['prefered_time']}"
                for index, booking in enumerate(active_bookings, start=1)
            ]
        )
        return {
            "status": "success",
            "message": f"your appointment available slots are \\n {active_bookings}",
            "active_bookings": active_bookings,
        }
    except CallHistory.DoesNotExist:
        return {
            "status": "error",
            "message": f"No call history found for call_id {call_sid}",
        }


async def update_schedule_appointment(
    call_sid, schedule_date, date, time, appointment_type
):
    """Function to schedule an appointment and store it in the database asynchronously."""
    try:
        print("Collecting test drive information", appointment_type, date, time)

        @database_sync_to_async
        def update_technical_assistance_information(
            schedule_date, date, time, appointment_type
        ):
            call_obj = CallHistory.objects.get(call_sid=call_sid)
            old_appointment = TechnicalVisitBooking.objects.filter(
                customer__email=call_obj.user_email,
                dealer=call_obj.dealer,
                prefered_time=schedule_date,
            )
            if not old_appointment.exists():
                return {
                    "status": "error",
                    "message": "you don't have a appointment booking this date first book an appointment",
                }

            customer, _ = Customer.objects.get_or_create(
                email=call_obj.user_email,
                defaults={
                    "name": call_obj.user_name,
                    "phone_number": call_obj.user_phone_number,
                },
            )
            if date:
                date = datetime.strptime(date, "%Y-%m-%d").date()
            if time:
                time = datetime.strptime(time, "%I:%M %p").time()

            # Combine to a datetime object
            if date and time:
                combined_datetime = datetime.combine(date, time)
            elif not date and time and old_appointment.exists():
                prefered_time = old_appointment.first().prefered_time.date()
                combined_datetime = datetime.combine(prefered_time, time)
            if old_appointment.exists():
                old_appointment.update(
                    prefered_time=combined_datetime,
                    visit_reason=appointment_type,
                    medium=MediumChoices.CALL,
                )

            else:
                TechnicalVisitBooking.objects.create(
                    dealer=call_obj.dealer,
                    customer=customer,
                    prefered_time=combined_datetime,
                    visit_reason=appointment_type,
                    medium=MediumChoices.CALL,
                )
            return True

        obj = await update_technical_assistance_information(
            schedule_date, date, time, appointment_type
        )
        if isinstance(obj, dict):
            return obj
        return {
            "status": "success",
            "message": "Appointment updated successfully, our human agent will contact with you soon.",
        }

    except CallHistory.DoesNotExist:
        return {
            "status": "error",
            "message": f"No call history found for call_id {call_sid}",
        }
    except Exception as e:
        print(e)
        return {
            "status": "error",
            "message": f"Error updating appointment update information: {str(e)}",
        }


async def get_available_vehicle(call_sid, brand, model, year=None):
    try:
        logger.info("getting available vehicles")

        @database_sync_to_async
        def get_vehicles(brand, model, year):
            call_obj = CallHistory.objects.get(call_sid=call_sid)
            dealer = call_obj.dealer
            filter_obj = (
                models.Q(dealer=dealer) & models.Q(brand=brand) & models.Q(model=model)
            )
            if year:
                filter_obj &= models.Q(year=year)
            vehicles = VehicleDetails.objects.filter(filter_obj).values(
                "vin", "model", "year", "brand"
            )

            return {
                "status": "success",
                "message": f"there are {len(vehicles)} vehicles available. all are following \n {list(vehicles)} \n give me vin number from those available vehicles",
            }

        return await get_vehicles(brand, model, year)
    except Exception as e:
        print("Error getting available vehicles: {str(e)}")
        return {
            "status": "error",
            "message": f"Error getting available vehicles: {str(e)}",
        }


async def test_drive_cancel(call_sid, customer_email, start_date, reason=None):
    """Function to book a test drive and store it in the database asynchronously."""
    try:
        print("canceling test drive", customer_email)

        @database_sync_to_async
        def cancel_test_drive():
            call_obj = CallHistory.objects.get(call_sid=call_sid)

            customer = Customer.objects.get(email=call_obj.user_email)
            # date = datetime.strptime(date, "%Y-%m-%d").date()
            # time = datetime.strptime(time, "%I:%M %p").time()

            # combined_datetime = datetime.combine(date, time)
            test_drives = TestDrive.objects.filter(
                dealer=call_obj.dealer,
                customer=customer,
                start_at=start_date,
            )
            if not test_drives.exists():
                return {
                    "status": "error",
                    "message": "you don't have a test drive booking",
                }
            test_drive = test_drives.first()
            test_drive.is_customer_cancelled = True
            test_drive.cancel_reason = reason
            test_drive.save()
            return True

        is_success = await cancel_test_drive()
        if isinstance(is_success, dict):
            return is_success
        return {
            "status": "success",
            "message": "Test Drive cancelled successfully",
        }

    except CallHistory.DoesNotExist:
        return {
            "status": "error",
            "message": f"No call history found for call_id {call_sid}",
        }
    except Exception as e:
        print(e)
        return {
            "status": "error",
            "message": f"Error saving test drive information: {str(e)}",
        }


async def cancel_schedule_appointment(
    call_sid, customer_email, prefered_time, reason=None
):
    """Function to schedule an appointment and store it in the database asynchronously."""
    try:
        print("canceled test drive information", prefered_time)

        @database_sync_to_async
        def cancel_technical_assistance_information(
            customer_email, prefered_time, reason
        ):
            call_obj = CallHistory.objects.get(call_sid=call_sid)

            # create the purpose for this call
            call_purpose_obj, created = CallPurpose.objects.get_or_create(
                call=call_obj, purpose="technical_assistance"
            )

            purpose_details = {
                "appointment_type": reason,
                "date": timezone.now().strftime("%Y-%m-%d"),
                "time": timezone.now().strftime("%I:%M %p"),
            }
            call_purpose_obj.purpose_details = purpose_details
            call_purpose_obj.save()
            customer, _ = Customer.objects.get(
                email=customer_email,
            )

            appointments = TechnicalVisitBooking.objects.filter(
                dealer=call_obj.dealer, customer=customer, prefered_time=prefered_time
            )
            if not appointments.exists():
                return {
                    "status": "error",
                    "message": "you don't have a appointment booking",
                }
            appointment = appointments.first()
            appointment.is_customer_cancelled = True
            appointment.cancel_reason = reason
            appointment.save()
            return True

        is_success = await cancel_technical_assistance_information(
            customer_email, prefered_time, reason
        )
        if isinstance(is_success, dict):
            return is_success
        return {
            "status": "success",
            "message": "Appointment cancelled successfully",
        }

    except CallHistory.DoesNotExist:
        return {
            "status": "error",
            "message": f"No call history found for call_id {call_sid}",
        }
    except Exception as e:
        print(e)
        return {
            "status": "error",
            "message": f"Error saving appoitnment booking information: {str(e)}",
        }
