# # utils/technical_assistance/tools/book_call_calendar_tools.py
# import os
# import requests
# import pytz
# from datetime import datetime, timedelta
# from django.conf import settings
# from google.oauth2 import service_account
# from google.auth.transport.requests import Request
# from dateutil import parser
# from typing import Type, Optional
# from pydantic import BaseModel, Field
# from langchain.tools import BaseTool
# from technical_assistance.models import TechnicalVisitBooking
# from authentication.models import Customer, Dealer
# from .email import send_call_booking_confirmation
# from config.settings.base import TIME_ZONE
# from django.core.exceptions import ObjectDoesNotExist

# SERVICE_ACCOUNT_FILE = "credentials/google_calendar_api_credential.json"
# CALENDAR_ID = os.getenv("SECONDARY_CALENDAR_ID")
# OFFICE_HOURS_START = 9
# OFFICE_HOURS_END = 18  # 6 PM


# def get_access_token():
#     creds = service_account.Credentials.from_service_account_file(
#         SERVICE_ACCOUNT_FILE, scopes=["https://www.googleapis.com/auth/calendar"]
#     )
#     creds.refresh(Request())
#     if creds.token:
#         print(f"✅ Access Token Retrieved: {creds.token[:20]}...")
#         return creds.token
#     raise Exception("Failed to retrieve access token")


# def get_calendar_timezone(calendar_id):
#     return TIME_ZONE  # From settings (e.g., "UTC")


# def get_timezone_from_location(location: str) -> str:
#     try:
#         api_key = os.getenv("GOOGLE_MAPS_API_KEY")
#         if not api_key:
#             raise ValueError("GOOGLE_MAPS_API_KEY not set in .env")
#         url = f"https://maps.googleapis.com/maps/api/geocode/json?address={location}&key={api_key}"
#         response = requests.get(url)
#         print(
#             f"Geocoding API Response for '{location}': {response.status_code}, {response.text[:200]}"
#         )
#         if response.status_code == 200 and response.json()["status"] == "OK":
#             lat = response.json()["results"][0]["geometry"]["location"]["lat"]
#             lng = response.json()["results"][0]["geometry"]["location"]["lng"]
#             tz_url = f"https://maps.googleapis.com/maps/api/timezone/json?location={lat},{lng}&timestamp={int(datetime.utcnow().timestamp())}&key={api_key}"
#             tz_response = requests.get(tz_url)
#             print(
#                 f"Timezone API Response: {tz_response.status_code}, {tz_response.text[:200]}"
#             )
#             if tz_response.status_code == 200 and tz_response.json()["status"] == "OK":
#                 tz = tz_response.json()["timeZoneId"]
#                 print(f"Inferred Timezone: {tz} for {location}")
#                 return tz
#             print(f"Failed to infer timezone for {location}, falling back to UTC")
#             return "UTC"
#         print(f"Failed to infer timezone for {location}, falling back to UTC")
#         return "UTC"
#     except Exception as e:
#         print(f"Error in get_timezone_from_location: {str(e)}")
#         return "UTC"


# class GetOfficeHoursInput(BaseModel):
#     user_timezone: Optional[str] = Field(
#         description="User's timezone (e.g., 'Asia/Dhaka')", default=None
#     )
#     user_location: Optional[str] = Field(
#         description="User's location (e.g., 'Dhaka, Bangladesh')", default=None
#     )


# class GetOfficeHoursTool(BaseTool):
#     name: str = "get_office_hours_in_user_timezone"
#     description: str = f"Converts server office hours (9 AM - 6 PM {TIME_ZONE}) to the user's local timezone."
#     args_schema: Type[BaseModel] = GetOfficeHoursInput

#     def _run(
#         self, user_timezone: Optional[str] = None, user_location: Optional[str] = None
#     ):
#         calendar_tz = pytz.timezone(get_calendar_timezone(CALENDAR_ID))
#         print(f"Server Timezone: {calendar_tz}")

#         if user_timezone and user_timezone in pytz.all_timezones:
#             user_tz = pytz.timezone(user_timezone)
#             print(f"Using provided timezone: {user_tz}")
#         elif user_location:
#             user_tz = pytz.timezone(get_timezone_from_location(user_location))
#             print(f"Inferred timezone from location '{user_location}': {user_tz}")
#         else:
#             raise ValueError("Please provide your timezone or location.")

#         today = datetime.now(calendar_tz).date()
#         start_server = calendar_tz.localize(
#             datetime(today.year, today.month, today.day, OFFICE_HOURS_START)
#         )
#         end_server = calendar_tz.localize(
#             datetime(today.year, today.month, today.day, OFFICE_HOURS_END)
#         )
#         print(f"Server Office Hours: {start_server} - {end_server}")

#         start_user = start_server.astimezone(user_tz)
#         end_user = end_server.astimezone(user_tz)

#         end_user_str = end_user.strftime("%I:%M %p")
#         if end_user.day != start_user.day:
#             end_user_str += " (next day)"

#         print(f"User Office Hours: {start_user} - {end_user}")

#         return {
#             "office_hours": f"{start_user.strftime('%I:%M %p')} - {end_user_str} {user_tz.zone}",
#             "timezone": user_tz.zone,
#         }


# class SpecificTimeInput(BaseModel):
#     time_str: str = Field(
#         description="Time string to validate (e.g., '2025-04-01 10:00')"
#     )
#     user_timezone: Optional[str] = Field(
#         description="User's timezone (e.g., 'Asia/Dhaka')", default=None
#     )
#     user_location: Optional[str] = Field(
#         description="User's location (e.g., 'Dhaka, Bangladesh')", default=None
#     )


# class SpecificTimeTool(BaseTool):
#     name: str = "validate_specific_time"
#     description: str = "Validates if a specific time is within office hours in server timezone, showing user time."
#     args_schema: Type[BaseModel] = SpecificTimeInput

#     def _run(
#         self,
#         time_str: str,
#         user_timezone: Optional[str] = None,
#         user_location: Optional[str] = None,
#     ):
#         try:
#             calendar_tz = pytz.timezone(get_calendar_timezone(CALENDAR_ID))
#             if user_timezone and user_timezone in pytz.all_timezones:
#                 user_tz = pytz.timezone(user_timezone)
#             elif user_location:
#                 user_tz = pytz.timezone(get_timezone_from_location(user_location))
#             else:
#                 return {"error": "Please provide your timezone or location."}

#             dt_user = parser.parse(time_str)
#             if not dt_user.tzinfo:
#                 dt_user = user_tz.localize(dt_user)
#             dt_server = dt_user.astimezone(calendar_tz)

#             if not (OFFICE_HOURS_START <= dt_server.hour < OFFICE_HOURS_END):
#                 today = datetime.now(calendar_tz).date()
#                 start_server = calendar_tz.localize(
#                     datetime(today.year, today.month, today.day, OFFICE_HOURS_START)
#                 )
#                 end_server = calendar_tz.localize(
#                     datetime(today.year, today.month, today.day, OFFICE_HOURS_END)
#                 )
#                 start_user = start_server.astimezone(user_tz)
#                 end_user = end_server.astimezone(user_tz)
#                 end_user_str = end_user.strftime("%I:%M %p")
#                 if end_user.day != start_user.day:
#                     end_user_str += " (next day)"
#                 office_hours_user = (
#                     f"{start_user.strftime('%I:%M %p')} - {end_user_str} {user_tz.zone}"
#                 )
#                 return {
#                     "error": f"The time you requested ({dt_user.strftime('%I:%M %p')} {user_tz.zone}) is outside our office hours, which are {office_hours_user}. Please choose a time within these hours."
#                 }

#             return dt_user.strftime("%Y-%m-%d %I:%M %p %Z")
#         except Exception as e:
#             return {
#                 "error": f"Invalid time format: {str(e)}. Please provide a valid date and time (e.g., '2025-04-01 10:00 AM')."
#             }


# class TimezoneConversionInput(BaseModel):
#     user_timezone: str = Field(
#         description="The timezone of the user (e.g., 'Asia/Dhaka')"
#     )
#     booking_datetime_user: str = Field(
#         description="The date and time the user wants to book (e.g., '2025-04-01 10:00')"
#     )
#     user_email: str = Field(description="User's email address for booking confirmation")
#     visit_reason: str = Field(description="Reason for the technical visit")
#     dealer_id: int = Field(description="ID of the dealer for the visit")


# class ConvertOfficeHoursTool(BaseTool):
#     name: str = "convert_office_hours_timezone"
#     description: str = f"Converts server office hours (9 AM - 6 PM {TIME_ZONE}) to user's local time and validates booking time."
#     args_schema: Type[BaseModel] = TimezoneConversionInput

#     def _run(
#         self,
#         user_timezone: str,
#         booking_datetime_user: str,
#         user_email: str,
#         visit_reason: str,
#         dealer_id: int,
#     ) -> dict:
#         try:
#             server_timezone = pytz.timezone(TIME_ZONE)
#             if user_timezone not in pytz.all_timezones:
#                 return {
#                     "error": f"Invalid timezone: '{user_timezone}'. Please provide a valid timezone (e.g., 'Asia/Dhaka')."
#                 }
#             user_tz = pytz.timezone(user_timezone)

#             today = datetime.now(server_timezone).date()
#             server_office_start = server_timezone.localize(
#                 datetime.combine(today, datetime.min.time().replace(hour=9))
#             )
#             server_office_end = server_timezone.localize(
#                 datetime.combine(today, datetime.min.time().replace(hour=18))
#             )

#             user_office_start = server_office_start.astimezone(user_tz)
#             user_office_end = server_office_end.astimezone(user_tz)
#             end_user_str = user_office_end.strftime("%I:%M %p")
#             if user_office_end.day != user_office_start.day:
#                 end_user_str += " (next day)"
#             office_hours_user = f"{user_office_start.strftime('%I:%M %p')} - {end_user_str} {user_tz.zone}"

#             user_booking_naive = parser.parse(booking_datetime_user)
#             user_booking_local = user_tz.localize(user_booking_naive)
#             server_booking_time = user_booking_local.astimezone(server_timezone)

#             print(
#                 f"Debug: User TZ: {user_tz}, Start (user): {user_booking_local}, Start (server): {server_booking_time}"
#             )

#             if not (9 <= server_booking_time.hour < 18):
#                 return {
#                     "error": f"Booking time {user_booking_local.strftime('%I:%M %p %Z')} is outside office hours ({office_hours_user})."
#                 }

#             return {
#                 "status": "Time is valid",
#                 "server_booking_time": server_booking_time.isoformat(),
#                 "user_booking_time": user_booking_local.strftime(
#                     "%Y-%m-%d %I:%M %p %Z"
#                 ),
#                 "office_hours": office_hours_user,
#             }
#         except Exception as e:
#             return {
#                 "error": f"Error processing request: {str(e)}. Please provide a valid date and time (e.g., '2025-04-01 10:00 AM')."
#             }


# class CreateTechnicalVisitEventInput(BaseModel):
#     user_email: str = Field(description="User's email address")
#     event_name: str = Field(
#         description="Name of the technical visit event (e.g., 'Technical Visit')"
#     )
#     start_time: str = Field(
#         description="Start time in 'YYYY-MM-DD HH:MM' format in user timezone"
#     )
#     visit_reason: str = Field(description="Reason for the technical visit")
#     dealer_id: int = Field(description="ID of the dealer for the visit")
#     user_timezone: Optional[str] = Field(
#         description="User's timezone (e.g., 'Asia/Dhaka')", default=None
#     )
#     user_location: Optional[str] = Field(
#         description="User's location (e.g., 'Dhaka, Bangladesh')", default=None
#     )


# class CreateTechnicalVisitEventTool(BaseTool):
#     name: str = "create_technical_visit_event"
#     description: str = "Creates a technical visit event in Google Calendar and saves it to TechnicalVisitBooking."
#     args_schema: Type[BaseModel] = CreateTechnicalVisitEventInput

#     def _run(
#         self,
#         user_email: str,
#         event_name: str,
#         start_time: str,
#         visit_reason: str,
#         dealer_id: int,
#         user_timezone: Optional[str] = None,
#         user_location: Optional[str] = None,
#     ):
#         try:
#             access_token = get_access_token()
#             calendar_tz = pytz.timezone(get_calendar_timezone(CALENDAR_ID))

#             if user_timezone and user_timezone in pytz.all_timezones:
#                 user_tz = pytz.timezone(user_timezone)
#             elif user_location:
#                 user_tz = pytz.timezone(get_timezone_from_location(user_location))
#             else:
#                 user_tz = calendar_tz

#             start_at_user = user_tz.localize(parser.parse(start_time))
#             start_at_server = start_at_user.astimezone(calendar_tz)
#             end_at_server = start_at_server + timedelta(minutes=30)

#             print(
#                 f"Debug: User TZ: {user_tz}, Start (user): {start_at_user}, Start (server): {start_at_server}"
#             )

#             if not (OFFICE_HOURS_START <= start_at_server.hour < OFFICE_HOURS_END):
#                 today = datetime.now(calendar_tz).date()
#                 start_server = calendar_tz.localize(
#                     datetime(today.year, today.month, today.day, OFFICE_HOURS_START)
#                 )
#                 end_server = calendar_tz.localize(
#                     datetime(today.year, today.month, today.day, OFFICE_HOURS_END)
#                 )
#                 start_user = start_server.astimezone(user_tz)
#                 end_user = end_server.astimezone(user_tz)
#                 end_user_str = end_user.strftime("%I:%M %p")
#                 if end_user.day != start_user.day:
#                     end_user_str += " (next day)"
#                 office_hours_user = (
#                     f"{start_user.strftime('%I:%M %p')} - {end_user_str} {user_tz.zone}"
#                 )
#                 return {
#                     "error": f"The time you requested ({start_at_user.strftime('%I:%M %p %Z')}) is outside our office hours, which are {office_hours_user}. Please choose a time within these hours."
#                 }

#             try:
#                 customer = Customer.objects.get(email=user_email)
#             except Customer.DoesNotExist:
#                 try:
#                     customer = Customer.objects.create(
#                         email=user_email, name="Unknown", phone_number=None
#                     )
#                 except Exception as e:
#                     return {
#                         "error": f"Failed to create customer for email {user_email}: {str(e)}"
#                     }

#             try:
#                 dealer = Dealer.objects.get(id=dealer_id)
#             except Dealer.DoesNotExist:
#                 return {"error": f"Dealer with ID {dealer_id} not found."}

#             event_data = {
#                 "summary": visit_reason if visit_reason else event_name,
#                 "description": f"Visit Reason: {event_name}",
#                 "start": {
#                     "dateTime": start_at_server.isoformat(),
#                     "timeZone": calendar_tz.zone,
#                 },
#                 "end": {
#                     "dateTime": end_at_server.isoformat(),
#                     "timeZone": calendar_tz.zone,
#                 },
#             }

#             response = requests.post(
#                 f"https://www.googleapis.com/calendar/v3/calendars/{CALENDAR_ID}/events",
#                 headers={
#                     "Authorization": f"Bearer {access_token}",
#                     "Content-Type": "application/json",
#                 },
#                 json=event_data,
#             )

#             if response.status_code != 200:
#                 return {
#                     "error": f"Failed to create event in Google Calendar: {response.json().get('error', {}).get('message', 'Unknown error')}. Please try again or contact the dealership directly."
#                 }

#             event = response.json()
#             if "id" not in event:
#                 return {
#                     "error": "Failed to create event: No event ID returned. Please try again or contact the dealership directly."
#                 }

#             try:
#                 send_call_booking_confirmation(
#                     user_email=customer,
#                     event_name=event_name,
#                     start_time=start_at_user.strftime("%Y-%m-%d %I:%M %p %Z"),
#                     dealer=dealer,
#                     visit_reason=visit_reason,
#                 )
#                 print("*" * 100)
#                 print(
#                     f"Email sent to {user_email}, {event_name}, {start_at_user.strftime('%Y-%m-%d %I:%M %p %Z')}, {dealer}, {visit_reason}"
#                 )
#             except Exception as e:
#                 print(f"Error sending email: {str(e)}")

#             technical_visit = TechnicalVisitBooking(
#                 dealer=dealer,
#                 customer=customer,
#                 prefered_time=start_at_server,
#                 visit_reason=visit_reason,
#                 booking_calendar_id=event["id"],
#             )
#             technical_visit.save()

#             return {
#                 "event_id": event["id"],
#                 "start_time": start_at_user.strftime("%I:%M %p %Z"),
#                 "message": f"Technical visit booked successfully for {start_at_user.strftime('%Y-%m-%d %I:%M %p %Z')} in your timezone ({user_tz.zone}).",
#             }

#         except Exception as e:
#             return {
#                 "error": f"Failed to create event due to a technical issue: {str(e)}. Please try again or contact the dealership directly."
#             }


# class ShowAllTechnicalVisitBookingsToolInput(BaseModel):
#     pass


# class ShowAllTechnicalVisitBookingsTool(BaseTool):
#     name: str = "show_all_booking_details"
#     description: str = "Checks if customer have any previous bookings details"
#     args_schema: Type[BaseModel] = ShowAllTechnicalVisitBookingsToolInput
#     email: Optional[str] = None
#     dealer_id: Optional[str] = None

#     def __init__(self, email: str, dealer_id: str, **kwargs):
#         super().__init__(**kwargs)
#         self.email = email
#         self.dealer_id = dealer_id

#     def _run(self):
#         if not self.email:
#             return "No email found"
#         if not self.dealer_id:
#             return "No dealer id found"

#         bookings = TechnicalVisitBooking.objects.filter(
#             dealer__id=self.dealer_id, customer__email=self.email
#         ).values("id", "prefered_time", "visit_reason", "booking_calendar_id")
#         if bookings:
#             return bookings
#         else:
#             return "You have no previous bookings."




import pytz
from datetime import datetime, timedelta
from django.conf import settings
from dateutil import parser
from typing import Type, Optional
from pydantic import BaseModel, Field
from langchain.tools import BaseTool
from technical_assistance.models import TechnicalVisitBooking
from authentication.models import Customer, Dealer
from .email import send_call_booking_confirmation
from config.settings.base import TIME_ZONE
from django.core.exceptions import ObjectDoesNotExist

OFFICE_HOURS_START = 9
OFFICE_HOURS_END = 18  # 6 PM


def get_timezone_from_location(location: str) -> str:
    # Simplified for this context; assumes UTC if no API key or location-based TZ lookup fails
    return "UTC"


class GetOfficeHoursInput(BaseModel):
    user_timezone: Optional[str] = Field(
        description="User's timezone (e.g., 'Asia/Dhaka')", default=None
    )
    user_location: Optional[str] = Field(
        description="User's location (e.g., 'Dhaka, Bangladesh')", default=None
    )


class GetOfficeHoursTool(BaseTool):
    name: str = "get_office_hours_in_user_timezone"
    description: str = f"Converts server office hours (9 AM - 6 PM {TIME_ZONE}) to the user's local timezone."
    args_schema: Type[BaseModel] = GetOfficeHoursInput

    def _run(
        self, user_timezone: Optional[str] = None, user_location: Optional[str] = None
    ):
        calendar_tz = pytz.timezone(TIME_ZONE)
        if user_timezone and user_timezone in pytz.all_timezones:
            user_tz = pytz.timezone(user_timezone)
        elif user_location:
            user_tz = pytz.timezone(get_timezone_from_location(user_location))
        else:
            raise ValueError("Please provide your timezone or location.")

        today = datetime.now(calendar_tz).date()
        start_server = calendar_tz.localize(
            datetime(today.year, today.month, today.day, OFFICE_HOURS_START)
        )
        end_server = calendar_tz.localize(
            datetime(today.year, today.month, today.day, OFFICE_HOURS_END)
        )

        start_user = start_server.astimezone(user_tz)
        end_user = end_server.astimezone(user_tz)

        end_user_str = end_user.strftime("%I:%M %p")
        if end_user.day != start_user.day:
            end_user_str += " (next day)"

        return {
            "office_hours": f"{start_user.strftime('%I:%M %p')} - {end_user_str} {user_tz.zone}",
            "timezone": user_tz.zone,
        }


class SpecificTimeInput(BaseModel):
    time_str: str = Field(
        description="Time string to validate (e.g., '2025-04-01 10:00')"
    )
    user_timezone: Optional[str] = Field(
        description="User's timezone (e.g., 'Asia/Dhaka')", default=None
    )
    user_location: Optional[str] = Field(
        description="User's location (e.g., 'Dhaka, Bangladesh')", default=None
    )


class SpecificTimeTool(BaseTool):
    name: str = "validate_specific_time"
    description: str = "Validates if a specific time is within office hours in server timezone, showing user time."
    args_schema: Type[BaseModel] = SpecificTimeInput

    def _run(
        self,
        time_str: str,
        user_timezone: Optional[str] = None,
        user_location: Optional[str] = None,
    ):
        try:
            calendar_tz = pytz.timezone(TIME_ZONE)
            if user_timezone and user_timezone in pytz.all_timezones:
                user_tz = pytz.timezone(user_timezone)
            elif user_location:
                user_tz = pytz.timezone(get_timezone_from_location(user_location))
            else:
                return {"error": "Please provide your timezone or location."}

            dt_user = parser.parse(time_str)
            if not dt_user.tzinfo:
                dt_user = user_tz.localize(dt_user)
            dt_server = dt_user.astimezone(calendar_tz)

            if not (OFFICE_HOURS_START <= dt_server.hour < OFFICE_HOURS_END):
                today = datetime.now(calendar_tz).date()
                start_server = calendar_tz.localize(
                    datetime(today.year, today.month, today.day, OFFICE_HOURS_START)
                )
                end_server = calendar_tz.localize(
                    datetime(today.year, today.month, today.day, OFFICE_HOURS_END)
                )
                start_user = start_server.astimezone(user_tz)
                end_user = end_server.astimezone(user_tz)
                end_user_str = end_user.strftime("%I:%M %p")
                if end_user.day != start_user.day:
                    end_user_str += " (next day)"
                office_hours_user = (
                    f"{start_user.strftime('%I:%M %p')} - {end_user_str} {user_tz.zone}"
                )
                return {
                    "error": f"The time you requested ({dt_user.strftime('%I:%M %p')} {user_tz.zone}) is outside our office hours, which are {office_hours_user}. Please choose a time within these hours."
                }

            return dt_user.strftime("%Y-%m-%d %I:%M %p %Z")
        except Exception as e:
            return {
                "error": f"Invalid time format: {str(e)}. Please provide a valid date and time (e.g., '2025-04-01 10:00 AM')."
            }


class CreateTechnicalVisitEventInput(BaseModel):
    user_email: str = Field(description="User's email address")
    event_name: str = Field(
        description="Name of the technical visit event (e.g., 'Technical Visit')"
    )
    start_time: str = Field(
        description="Start time in 'YYYY-MM-DD HH:MM' format in user timezone"
    )
    visit_reason: str = Field(description="Reason for the technical visit")
    dealer_id: int = Field(description="ID of the dealer for the visit")
    user_timezone: Optional[str] = Field(
        description="User's timezone (e.g., 'Asia/Dhaka')", default=None
    )
    user_location: Optional[str] = Field(
        description="User's location (e.g., 'Dhaka, Bangladesh')", default=None
    )


class CreateTechnicalVisitEventTool(BaseTool):
    name: str = "create_technical_visit_event"
    description: str = "Creates a technical visit booking in the TechnicalVisitBooking model."
    args_schema: Type[BaseModel] = CreateTechnicalVisitEventInput

    def _run(
        self,
        user_email: str,
        event_name: str,
        start_time: str,
        visit_reason: str,
        dealer_id: int,
        user_timezone: Optional[str] = None,
        user_location: Optional[str] = None,
    ):
        try:
            calendar_tz = pytz.timezone(TIME_ZONE)
            if user_timezone and user_timezone in pytz.all_timezones:
                user_tz = pytz.timezone(user_timezone)
            elif user_location:
                user_tz = pytz.timezone(get_timezone_from_location(user_location))
            else:
                user_tz = calendar_tz

            start_at_user = user_tz.localize(parser.parse(start_time))
            start_at_server = start_at_user.astimezone(calendar_tz)

            if not (OFFICE_HOURS_START <= start_at_server.hour < OFFICE_HOURS_END):
                today = datetime.now(calendar_tz).date()
                start_server = calendar_tz.localize(
                    datetime(today.year, today.month, today.day, OFFICE_HOURS_START)
                )
                end_server = calendar_tz.localize(
                    datetime(today.year, today.month, today.day, OFFICE_HOURS_END)
                )
                start_user = start_server.astimezone(user_tz)
                end_user = end_server.astimezone(user_tz)
                end_user_str = end_user.strftime("%I:%M %p")
                if end_user.day != start_user.day:
                    end_user_str += " (next day)"
                office_hours_user = (
                    f"{start_user.strftime('%I:%M %p')} - {end_user_str} {user_tz.zone}"
                )
                return {
                    "error": f"The time you requested ({start_at_user.strftime('%I:%M %p %Z')}) is outside our office hours, which are {office_hours_user}. Please choose a time within these hours."
                }

            try:
                customer = Customer.objects.get(email=user_email)
            except Customer.DoesNotExist:
                try:
                    customer = Customer.objects.create(
                        email=user_email, name="Unknown", phone_number=None
                    )
                except Exception as e:
                    return {
                        "error": f"Failed to create customer for email {user_email}: {str(e)}"
                    }

            try:
                dealer = Dealer.objects.get(id=dealer_id)
            except Dealer.DoesNotExist:
                return {"error": f"Dealer with ID {dealer_id} not found."}

            technical_visit = TechnicalVisitBooking(
                dealer=dealer,
                customer=customer,
                prefered_time=start_at_server,
                visit_reason=visit_reason,
            )
            technical_visit.save()

            try:
                send_call_booking_confirmation(
                    user_email=customer,
                    event_name=event_name,
                    start_time=start_at_user.strftime("%Y-%m-%d %I:%M %p %Z"),
                    dealer=dealer,
                    visit_reason=visit_reason,
                )
            except Exception as e:
                print(f"Error sending email: {str(e)}")

            return {
                "booking_id": technical_visit.id,
                "start_time": start_at_user.strftime("%I:%M %p %Z"),
                "message": f"Technical visit booked successfully for {start_at_user.strftime('%Y-%m-%d %I:%M %p %Z')} in your timezone ({user_tz.zone}).",
            }

        except Exception as e:
            return {
                "error": f"Failed to create booking due to a technical issue: {str(e)}. Please try again or contact the dealership directly."
            }


class UpdateTechnicalVisitEventInput(BaseModel):
    booking_id: int = Field(description="ID of the technical visit booking to update")
    start_time: Optional[str] = Field(
        description="New start time in 'YYYY-MM-DD HH:MM' format in user timezone",
        default=None,
    )
    visit_reason: Optional[str] = Field(
        description="New reason for the technical visit", default=None
    )
    user_timezone: Optional[str] = Field(
        description="User's timezone (e.g., 'Asia/Dhaka')", default=None
    )
    user_location: Optional[str] = Field(
        description="User's location (e.g., 'Dhaka, Bangladesh')", default=None
    )


class UpdateTechnicalVisitEventTool(BaseTool):
    name: str = "update_technical_visit_event"
    description: str = "Updates an existing technical visit booking in the TechnicalVisitBooking model."
    args_schema: Type[BaseModel] = UpdateTechnicalVisitEventInput

    def _run(
        self,
        booking_id: int,
        start_time: Optional[str] = None,
        visit_reason: Optional[str] = None,
        user_timezone: Optional[str] = None,
        user_location: Optional[str] = None,
    ):
        try:
            calendar_tz = pytz.timezone(TIME_ZONE)
            if user_timezone and user_timezone in pytz.all_timezones:
                user_tz = pytz.timezone(user_timezone)
            elif user_location:
                user_tz = pytz.timezone(get_timezone_from_location(user_location))
            else:
                user_tz = calendar_tz

            try:
                booking = TechnicalVisitBooking.objects.get(id=booking_id)
            except TechnicalVisitBooking.DoesNotExist:
                return {"error": f"Booking with ID {booking_id} not found."}

            if start_time:
                start_at_user = user_tz.localize(parser.parse(start_time))
                start_at_server = start_at_user.astimezone(calendar_tz)

                if not (OFFICE_HOURS_START <= start_at_server.hour < OFFICE_HOURS_END):
                    today = datetime.now(calendar_tz).date()
                    start_server = calendar_tz.localize(
                        datetime(today.year, today.month, today.day, OFFICE_HOURS_START)
                    )
                    end_server = calendar_tz.localize(
                        datetime(today.year, today.month, today.day, OFFICE_HOURS_END)
                    )
                    start_user = start_server.astimezone(user_tz)
                    end_user = end_server.astimezone(user_tz)
                    end_user_str = end_user.strftime("%I:%M %p")
                    if end_user.day != start_user.day:
                        end_user_str += " (next day)"
                    office_hours_user = (
                        f"{start_user.strftime('%I:%M %p')} - {end_user_str} {user_tz.zone}"
                    )
                    return {
                        "error": f"The time you requested ({start_at_user.strftime('%I:%M %p %Z')}) is outside our office hours, which are {office_hours_user}. Please choose a time within these hours."
                    }
                booking.prefered_time = start_at_server

            if visit_reason:
                booking.visit_reason = visit_reason

            booking.save()

            try:
                send_call_booking_confirmation(
                    user_email=booking.customer,
                    event_name="Technical Visit",
                    start_time=start_at_user.strftime("%Y-%m-%d %I:%M %p %Z") if start_time else booking.prefered_time.astimezone(user_tz).strftime("%Y-%m-%d %I:%M %p %Z"),
                    dealer=booking.dealer,
                    visit_reason=booking.visit_reason,
                )
            except Exception as e:
                print(f"Error sending email: {str(e)}")

            return {
                "booking_id": booking.id,
                "message": f"Technical visit booking updated successfully for {booking.prefered_time.astimezone(user_tz).strftime('%Y-%m-%d %I:%M %p %Z')} in your timezone ({user_tz.zone}).",
            }

        except Exception as e:
            return {
                "error": f"Failed to update booking due to a technical issue: {str(e)}. Please try again or contact the dealership directly."
            }


class DeleteTechnicalVisitEventInput(BaseModel):
    booking_id: int = Field(description="ID of the technical visit booking to delete")


class DeleteTechnicalVisitEventTool(BaseTool):
    name: str = "delete_technical_visit_event"
    description: str = "Deletes an existing technical visit booking from the TechnicalVisitBooking model."
    args_schema: Type[BaseModel] = DeleteTechnicalVisitEventInput

    def _run(self, booking_id: int):
        try:
            try:
                booking = TechnicalVisitBooking.objects.get(id=booking_id)
            except TechnicalVisitBooking.DoesNotExist:
                return {"error": f"Booking with ID {booking_id} not found."}

            booking.delete()

            return {
                "message": f"Technical visit booking with ID {booking_id} deleted successfully."
            }

        except Exception as e:
            return {
                "error": f"Failed to delete booking due to a technical issue: {str(e)}. Please try again or contact the dealership directly."
            }


class ShowAllTechnicalVisitBookingsToolInput(BaseModel):
    pass


class ShowAllTechnicalVisitBookingsTool(BaseTool):
    name: str = "show_all_booking_details"
    description: str = "Checks if customer has any previous bookings details"
    args_schema: Type[BaseModel] = ShowAllTechnicalVisitBookingsToolInput
    email: Optional[str] = None
    dealer_id: Optional[str] = None

    def __init__(self, email: str, dealer_id: str, **kwargs):
        super().__init__(**kwargs)
        self.email = email
        self.dealer_id = dealer_id

    def _run(self):
        if not self.email:
            return "No email found"
        if not self.dealer_id:
            return "No dealer id found"

        bookings = TechnicalVisitBooking.objects.filter(
            dealer__id=self.dealer_id, customer__email=self.email
        ).values("id", "prefered_time", "visit_reason")
        if bookings:
            return bookings
        else:
            return "You have no previous bookings."