# utils/technical_assistance/tools/book_call_calendar_tools.py
import os
import requests
import pytz
import json
from datetime import datetime, timedelta
from django.conf import settings
from google.oauth2 import service_account
from google.auth.transport.requests import Request
from django.utils import timezone
from dateutil import parser
from typing import Type, Optional
from pydantic import BaseModel, Field
from langchain.tools import BaseTool
from dotenv import load_dotenv
from technical_assistance.models import CallBooking
from .email import send_call_booking_confirmation
from config.settings.base import TIME_ZONE
from pydantic import BaseModel, Field
from langchain.tools import BaseTool
import pytz
from datetime import datetime
from authentication.models import User  # Import User model
load_dotenv()

SERVICE_ACCOUNT_FILE = "credentials/google_calendar_api_credential.json"
CALENDAR_ID = os.getenv("SECONDARY_CALENDAR_ID")
OFFICE_HOURS_START = 9
OFFICE_HOURS_END = 18  # 6 PM

def get_access_token():
    creds = service_account.Credentials.from_service_account_file(
        SERVICE_ACCOUNT_FILE, scopes=["https://www.googleapis.com/auth/calendar"]
    )
    creds.refresh(Request())
    if creds.token:
        print(f"✅ Access Token Retrieved: {creds.token[:20]}...")
        return creds.token
    raise Exception("Failed to retrieve access token")

def get_calendar_timezone(calendar_id):
    return TIME_ZONE  # "Asia/Kolkata" from settings

def get_timezone_from_location(location: str) -> str:
    try:
        api_key = os.getenv("GOOGLE_MAPS_API_KEY")
        if not api_key:
            raise ValueError("GOOGLE_MAPS_API_KEY not set in .env")
        url = f"https://maps.googleapis.com/maps/api/geocode/json?address={location}&key={api_key}"
        response = requests.get(url)
        print(f"Geocoding API Response for '{location}': {response.status_code}, {response.text[:200]}")
        if response.status_code == 200 and response.json()["status"] == "OK":
            lat = response.json()["results"][0]["geometry"]["location"]["lat"]
            lng = response.json()["results"][0]["geometry"]["location"]["lng"]
            tz_url = f"https://maps.googleapis.com/maps/api/timezone/json?location={lat},{lng}&timestamp={int(datetime.utcnow().timestamp())}&key={api_key}"  # Fixed typo '×tamp' -> 'timestamp'
            tz_response = requests.get(tz_url)
            print(f"Timezone API Response: {tz_response.status_code}, {tz_response.text[:200]}")
            if tz_response.status_code == 200 and tz_response.json()["status"] == "OK":
                tz = tz_response.json()["timeZoneId"]
                print(f"Inferred Timezone: {tz} for {location}")
                return tz
        print(f"Failed to infer timezone for {location}, falling back to UTC")
        return "UTC"
    except Exception as e:
        print(f"Error in get_timezone_from_location: {str(e)}")
        return "UTC"

class GetOfficeHoursInput(BaseModel):
    user_timezone: Optional[str] = Field(description="User's timezone (e.g., 'Asia/Dhaka')", default=None)
    user_location: Optional[str] = Field(description="User's location (e.g., 'Dhaka, Bangladesh')", default=None)

class GetOfficeHoursTool(BaseTool):
    name: str = "get_office_hours_in_user_timezone"
    description: str = f"Converts server office hours (9 AM - 6 PM {TIME_ZONE}) to the user's local timezone."
    args_schema: Type[BaseModel] = GetOfficeHoursInput

    def _run(self, user_timezone: Optional[str] = None, user_location: Optional[str] = None):
        calendar_tz = pytz.timezone(get_calendar_timezone(CALENDAR_ID))
        print(f"Server Timezone: {calendar_tz}")

        if user_timezone and user_timezone in pytz.all_timezones:
            user_tz = pytz.timezone(user_timezone)
            print(f"Using provided timezone: {user_tz}")
        elif user_location:
            user_tz = pytz.timezone(get_timezone_from_location(user_location))
            print(f"Inferred timezone from location '{user_location}': {user_tz}")
        else:
            raise ValueError("Please provide your timezone or location.")

        today = datetime.now(calendar_tz).date()
        start_server = calendar_tz.localize(datetime(today.year, today.month, today.day, OFFICE_HOURS_START))
        end_server = calendar_tz.localize(datetime(today.year, today.month, today.day, OFFICE_HOURS_END))
        print(f"Server Office Hours: {start_server} - {end_server}")

        start_user = start_server.astimezone(user_tz)
        end_user = end_server.astimezone(user_tz)
        print(f"User Office Hours: {start_user} - {end_user}")

        return {
            "office_hours": f"{start_user.strftime('%I:%M %p')} - {end_user.strftime('%I:%M %p')} {user_tz.zone}",
            "timezone": user_tz.zone
        }

class GetCalendarEventsInput(BaseModel):
    event_date: str = Field(description="Date in 'YYYY-MM-DD' format to fetch events for")
    user_timezone: Optional[str] = Field(description="User's timezone (e.g., 'Asia/Dhaka')", default=None)
    user_location: Optional[str] = Field(description="User's location (e.g., 'Dhaka, Bangladesh')", default=None)

class GetCalendarEventsTool(BaseTool):
    name: str = "get_calendar_events"
    description: str = "Fetches events from Google Calendar for a specific date, showing times in user timezone."
    args_schema: Type[BaseModel] = GetCalendarEventsInput

    def _run(self, event_date: str, user_timezone: Optional[str] = None, user_location: Optional[str] = None):
        access_token = get_access_token()
        calendar_tz = pytz.timezone(get_calendar_timezone(CALENDAR_ID))

        if user_timezone and user_timezone in pytz.all_timezones:
            user_tz = pytz.timezone(user_timezone)
        elif user_location:
            user_tz = pytz.timezone(get_timezone_from_location(user_location))
        else:
            user_tz = calendar_tz

        if not event_date:
            event_date = datetime.now(calendar_tz).strftime("%Y-%m-%d")

        start_dt = calendar_tz.localize(datetime.strptime(event_date, "%Y-%m-%d"))
        start_time = start_dt.replace(hour=0, minute=0, second=0).astimezone(pytz.UTC).isoformat()
        end_time = start_dt.replace(hour=23, minute=59, second=59).astimezone(pytz.UTC).isoformat()

        endpoint = f"https://www.googleapis.com/calendar/v3/calendars/{CALENDAR_ID}/events"
        headers = {"Authorization": f"Bearer {access_token}", "Accept": "application/json"}
        params = {"timeMin": start_time, "timeMax": end_time, "orderBy": "startTime", "singleEvents": True}

        response = requests.get(endpoint, headers=headers, params=params)
        events = response.json().get("items", [])

        adjusted_events = []
        for event in events:
            start_dt = parser.parse(event["start"]["dateTime"]).astimezone(user_tz)
            adjusted_events.append({
                "summary": event["summary"],
                "start": start_dt.strftime("%I:%M %p %Z")
            })
        return adjusted_events

class TimeDeltaInput(BaseModel):
    start_time: str = Field(description="Start time in 'YYYY-MM-DD HH:MM' format in user timezone")
    user_timezone: Optional[str] = Field(description="User's timezone (e.g., 'Asia/Dhaka')", default=None)
    user_location: Optional[str] = Field(description="User's location (e.g., 'Dhaka, Bangladesh')", default=None)

class TimeDeltaTool(BaseTool):
    name: str = "calculate_end_time"
    description: str = "Calculates the end time for a 5-minute test drive given a start time in user's timezone."
    args_schema: Type[BaseModel] = TimeDeltaInput

    def _run(self, start_time: str, user_timezone: Optional[str] = None, user_location: Optional[str] = None):
        calendar_tz = pytz.timezone(get_calendar_timezone(CALENDAR_ID))
        user_tz = pytz.timezone(user_timezone) if user_timezone and user_timezone in pytz.all_timezones else \
                  pytz.timezone(get_timezone_from_location(user_location)) if user_location else calendar_tz
        
        start_dt = user_tz.localize(parser.parse(start_time))
        end_dt = start_dt + timedelta(minutes=5)
        return end_dt.strftime("%Y-%m-%d %I:%M %p %Z")




class CreateCalendarEventInput(BaseModel):
    user_email: str = Field(description="User's email address")
    event_name: str = Field(description="Name of the test drive event")
    start_time: str = Field(description="Start time in 'YYYY-MM-DD HH:MM' format in user timezone")
    customer_phone: str = Field(default="N/A", description="Customer's phone number (optional)")
    dealer: str = Field(default="Primary Dealer", description="Dealer name (optional)")
    user_timezone: Optional[str] = Field(description="User's timezone (e.g., 'Asia/Dhaka')", default=None)
    user_location: Optional[str] = Field(description="User's location (e.g., 'Dhaka, Bangladesh')", default=None)

class CreateCalendarEventTool(BaseTool):
    name: str = "create_test_drive_event"
    description: str = "Creates a 5-minute test drive event in Google Calendar, converting user time to server time."
    args_schema: Type[BaseModel] = CreateCalendarEventInput

    def _run(self, user_email: str, event_name: str, start_time: str, customer_phone: str = "N/A", dealer: str = "Primary Dealer",
             user_timezone: Optional[str] = None, user_location: Optional[str] = None):
        try:
            access_token = get_access_token()
            calendar_tz = pytz.timezone(get_calendar_timezone(CALENDAR_ID))

            # Determine user timezone
            if user_timezone and user_timezone in pytz.all_timezones:
                user_tz = pytz.timezone(user_timezone)
            elif user_location:
                user_tz = pytz.timezone(get_timezone_from_location(user_location))
            else:
                user_tz = calendar_tz  # Fallback to server timezone

            start_at_user = user_tz.localize(parser.parse(start_time))
            end_at_user = start_at_user + timedelta(minutes=5)
            start_at_server = start_at_user.astimezone(calendar_tz)
            end_at_server = end_at_user.astimezone(calendar_tz)

            print(f"Debug: User TZ: {user_tz}, Start (user): {start_at_user}, Start (server): {start_at_server}")

            if not (OFFICE_HOURS_START <= start_at_server.hour < OFFICE_HOURS_END):
                return {"error": f"Time must be between 9 AM and 6 PM in server timezone ({calendar_tz.zone}), which is {start_at_user.strftime('%I:%M %p %Z')} for you."}
            if start_at_server.minute % 5 != 0:
                return {"error": "Time must be on a 5-minute mark (e.g., 10:00, 10:05)."}
            if end_at_server.hour >= OFFICE_HOURS_END:
                return {"error": f"Test drives cannot extend beyond 6 PM in server timezone ({calendar_tz.zone})."}

            events = GetCalendarEventsTool()._run(start_at_server.strftime("%Y-%m-%d"), user_timezone=user_tz.zone)
            for event in events:
                event_start = parser.parse(f"{start_at_server.strftime('%Y-%m-%d')} {event['start']}")
                event_start_server = user_tz.localize(event_start).astimezone(calendar_tz)
                if start_at_server <= event_start_server < end_at_server:
                    return {"error": f"This slot ({start_at_user.strftime('%I:%M %p %Z')}) is already booked. Please choose another time."}

            event_data = {
                "summary": event_name,
                "start": {"dateTime": start_at_server.isoformat(), "timeZone": calendar_tz.zone},
                "end": {"dateTime": end_at_server.isoformat(), "timeZone": calendar_tz.zone},
            }

            response = requests.post(
                f"https://www.googleapis.com/calendar/v3/calendars/{CALENDAR_ID}/events",
                headers={"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"},
                json=event_data,
            )

            if response.status_code != 200:
                return {"error": f"Failed to create event: {response.json().get('error', {}).get('message', 'Unknown error')}"}

            event = response.json()
            if "id" in event:
                # Fetch the User instance using the provided email
                try:
                    user = User.objects.get(email=user_email)
                except User.DoesNotExist:
                    return {"error": f"No user found with email {user_email}. Please register first."}

                call_booking = CallBooking(
                    user=user,  # Set the user field
                    customer_phone=customer_phone,
                    call_start_time=start_at_server.time(),
                    call_date=start_at_server.date(),
                    dealer=dealer,
                )
                call_booking.save()
                send_call_booking_confirmation(
                    user_email=user_email,
                    event_name=event_name,
                    start_time=start_at_user.strftime("%Y-%m-%d %I:%M %p %Z"),
                    dealer=dealer,
                )
                return {
                    "event_id": event["id"],
                    "start_time": start_at_user.strftime("%I:%M %p %Z"),
                    "message": f"Event booked successfully for {start_at_user.strftime('%Y-%m-%d %I:%M %p %Z')} in your timezone ({user_tz.zone})."
                }
            return {"error": "Failed to create event: No event ID returned"}

        except Exception as e:
            return {"error": f"Failed to create event: {str(e)}"}















# class CreateCalendarEventInput(BaseModel):
#     user_email: str = Field(description="User's email address")
#     event_name: str = Field(description="Name of the test drive event")
#     start_time: str = Field(description="Start time in 'YYYY-MM-DD HH:MM' format in user timezone")
#     customer_phone: str = Field(default="N/A", description="Customer's phone number (optional)")
#     dealer: str = Field(default="Primary Dealer", description="Dealer name (optional)")
#     user_timezone: Optional[str] = Field(description="User's timezone (e.g., 'Asia/Dhaka')", default=None)
#     user_location: Optional[str] = Field(description="User's location (e.g., 'Dhaka, Bangladesh')", default=None)


# class CreateCalendarEventTool(BaseTool):
#     name: str = "create_test_drive_event"
#     description: str = "Creates a 5-minute test drive event in Google Calendar, converting user time to server time."
#     args_schema: Type[BaseModel] = CreateCalendarEventInput
#
#     def _run(self, user_email: str, event_name: str, start_time: str, customer_phone: str = "N/A", dealer: str = "Primary Dealer",
#              user_timezone: Optional[str] = None, user_location: Optional[str] = None):
#         try:
#             access_token = get_access_token()
#             calendar_tz = pytz.timezone(get_calendar_timezone(CALENDAR_ID))
#
#             if user_timezone and user_timezone in pytz.all_timezones:
#                 user_tz = pytz.timezone(user_timezone)
#             elif user_location:
#                 user_tz = pytz.timezone(get_timezone_from_location(user_location))
#             else:
#                 return {"error": "Please provide your timezone or location so I can schedule accurately."}
#
#             start_at_user = user_tz.localize(parser.parse(start_time))
#             end_at_user = start_at_user + timedelta(minutes=5)
#             start_at_server = start_at_user.astimezone(calendar_tz)
#             end_at_server = end_at_user.astimezone(calendar_tz)
#
#             print(f"Debug: User TZ: {user_tz}, Start (user): {start_at_user}, Start (server): {start_at_server}")
#
#             if not (OFFICE_HOURS_START <= start_at_server.hour < OFFICE_HOURS_END):
#                 return {"error": f"Time must be between 9 AM and 6 PM in server timezone ({calendar_tz.zone}), which is {start_at_user.strftime('%I:%M %p %Z')} for you."}
#             if start_at_server.minute % 5 != 0:
#                 return {"error": "Time must be on a 5-minute mark (e.g., 10:00, 10:05)."}
#             if end_at_server.hour >= OFFICE_HOURS_END:
#                 return {"error": f"Test drives cannot extend beyond 6 PM in server timezone ({calendar_tz.zone})."}
#
#             events = GetCalendarEventsTool()._run(start_at_server.strftime("%Y-%m-%d"), user_timezone=user_tz.zone)
#             for event in events:
#                 event_start = parser.parse(f"{start_at_server.strftime('%Y-%m-%d')} {event['start']}")
#                 event_start_server = user_tz.localize(event_start).astimezone(calendar_tz)
#                 if start_at_server <= event_start_server < end_at_server:
#                     return {"error": f"This slot ({start_at_user.strftime('%I:%M %p %Z')}) is already booked. Please choose another time."}
#
#             event_data = {
#                 "summary": event_name,
#                 "start": {"dateTime": start_at_server.isoformat(), "timeZone": calendar_tz.zone},
#                 "end": {"dateTime": end_at_server.isoformat(), "timeZone": calendar_tz.zone},
#             }
#
#             response = requests.post(
#                 f"https://www.googleapis.com/calendar/v3/calendars/{CALENDAR_ID}/events",
#                 headers={"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"},
#                 json=event_data,
#             )
#
#             if response.status_code != 200:
#                 return {"error": f"Failed to create event: {response.json().get('error', {}).get('message', 'Unknown error')}"}
#
#             event = response.json()
#             if "id" in event:
#                 call_booking = CallBooking(
#                     customer_phone=customer_phone,
#                     call_start_time=start_at_server.time(),
#                     call_date=start_at_server.date(),
#                     dealer=dealer,
#                 )
#                 call_booking.save()
#                 send_call_booking_confirmation(
#                     user_email=user_email,
#                     event_name=event_name,
#                     start_time=start_at_user.strftime("%Y-%m-%d %I:%M %p %Z"),
#                     dealer=dealer,
#                 )
#                 return {
#                     "event_id": event["id"],
#                     "start_time": start_at_user.strftime("%I:%M %p %Z"),
#                     "message": f"Event booked successfully for {start_at_user.strftime('%Y-%m-%d %I:%M %p %Z')} in your timezone ({user_tz.zone})."
#                 }
#             return {"error": "Failed to create event: No event ID returned"}
#
#         except Exception as e:
#             return {"error": f"Failed to create event: {str(e)}"}

class SpecificTimeInput(BaseModel):
    time_str: str = Field(description="Time string to validate (e.g., '2025-04-01 10:00')")
    user_timezone: Optional[str] = Field(description="User's timezone (e.g., 'Asia/Dhaka')", default=None)
    user_location: Optional[str] = Field(description="User's location (e.g., 'Dhaka, Bangladesh')", default=None)

class SpecificTimeTool(BaseTool):
    name: str = "validate_specific_time"
    description: str = "Validates if a specific time is within office hours in server timezone, showing user time."
    args_schema: Type[BaseModel] = SpecificTimeInput

    def _run(self, time_str: str, user_timezone: Optional[str] = None, user_location: Optional[str] = None):
        try:
            calendar_tz = pytz.timezone(get_calendar_timezone(CALENDAR_ID))
            if user_timezone and user_timezone in pytz.all_timezones:
                user_tz = pytz.timezone(user_timezone)
            elif user_location:
                user_tz = pytz.timezone(get_timezone_from_location(user_location))
            else:
                return {"error": "Please provide your timezone or location."}

            dt_user = user_tz.localize(parser.parse(time_str))
            dt_server = dt_user.astimezone(calendar_tz)

            if not (OFFICE_HOURS_START <= dt_server.hour < OFFICE_HOURS_END):
                return {"error": f"Time must be between 9 AM and 6 PM in server timezone ({calendar_tz.zone}), which is {dt_user.strftime('%I:%M %p %Z')} for you."}
            if dt_server.minute % 5 != 0:
                return {"error": "Time must be on a 5-minute mark (e.g., 10:00, 10:05)."}
            return dt_user.strftime("%Y-%m-%d %I:%M %p %Z")
        except Exception as e:
            return {"error": f"Invalid time format: {str(e)}"}

class DeleteCalendarEventInput(BaseModel):
    event_id: str = Field(description="ID of the event to delete")

class DeleteCalendarEventTool(BaseTool):
    name: str = "delete_test_drive_event"
    description: str = "Deletes a test drive event from Google Calendar using its event ID."
    args_schema: Type[BaseModel] = DeleteCalendarEventInput

    def _run(self, event_id: str):
        try:
            endpoint = f"https://www.googleapis.com/calendar/v3/calendars/{CALENDAR_ID}/events/{event_id}"
            headers = {"Authorization": f"Bearer {get_access_token()}", "Accept": "application/json"}
            response = requests.delete(endpoint, headers=headers)
            if response.status_code == 204:
                return {"message": "Event deleted successfully."}
            error_details = response.json()
            return {"error": f"Failed to delete event: {json.dumps(error_details)}"}
        except Exception as e:
            return {"error": f"Request error occurred: {str(e)}"}
        
class TimezoneConversionInput(BaseModel):
    user_timezone: str = Field(description="The timezone of the user (e.g., 'Europe/Oslo')")
    booking_datetime_user: str = Field(
        description="The date and time the user wants to book (RFC3339 format, e.g., '2025-03-26T04:50:00')"
    )
    user_email: str = Field(description="User's email address for booking confirmation")

class ConvertOfficeHoursTool(BaseTool):
    name: str = "convert_office_hours_timezone"
    description: str = (
        f"Convert server-side office hours ({TIME_ZONE}, 9AM to 6PM) into user's local time. "
        f"Check availability and, if free, book a 5-minute test drive event in Google Calendar using the server time ({TIME_ZONE})."
    )
    args_schema: Type[BaseModel] = TimezoneConversionInput

    # def _run(self, user_timezone: str, booking_datetime_user: str, user_email: str) -> dict:
    #     try:
    #         # Define timezones
    #         server_timezone = pytz.timezone(TIME_ZONE)  # Asia/Kolkata from settings
    #         if user_timezone not in pytz.all_timezones:
    #             return {"error": f"❌ Invalid timezone: '{user_timezone}'. Please provide a valid timezone (e.g., 'Europe/Oslo')."}
    #         user_tz = pytz.timezone(user_timezone)
    #
    #         # Server office hours
    #         today = datetime.now(server_timezone).date()
    #         server_office_start = server_timezone.localize(datetime.combine(today, datetime.min.time().replace(hour=9)))
    #         server_office_end = server_timezone.localize(datetime.combine(today, datetime.min.time().replace(hour=18)))
    #
    #         # Convert office hours to user's timezone
    #         user_office_start = server_office_start.astimezone(user_tz).strftime("%H:%M %Z")
    #         user_office_end = server_office_end.astimezone(user_tz).strftime("%H:%M %Z")
    #
    #         # Convert user's booking time to server time
    #         user_booking_naive = datetime.strptime(booking_datetime_user, "%Y-%m-%dT%H:%M:%S")
    #         user_booking_local = user_tz.localize(user_booking_naive)
    #         server_booking_time = user_booking_local.astimezone(server_timezone)
    #         server_booking_end = server_booking_time + timedelta(minutes=5)
    #
    #         # Debug print to verify times
    #         print(f"Debug: User TZ: {user_tz}, Start (user): {user_booking_local}, Start (server): {server_booking_time}")
    #
    #         # Validate time within office hours and 5-minute mark
    #         if not (9 <= server_booking_time.hour < 18):
    #             return {
    #                 "error": (
    #                     f"❌ Booking time {user_booking_local.strftime('%Y-%m-%d %H:%M %Z')} is outside server office hours "
    #                     f"(9:00 AM - 6:00 PM {TIME_ZONE}), which is {user_office_start} - {user_office_end} in your timezone."
    #                 )
    #             }
    #         if server_booking_time.minute % 5 != 0:
    #             return {
    #                 "error": f"❌ Booking time must be on a 5-minute mark (e.g., 10:00, 10:05). You provided {user_booking_local.strftime('%H:%M %Z')}."
    #             }
    #         if server_booking_end.hour >= 18:
    #             return {
    #                 "error": (
    #                     f"❌ Booking time {user_booking_local.strftime('%Y-%m-%d %H:%M %Z')} extends beyond server office hours "
    #                     f"(6:00 PM {TIME_ZONE}), which is {user_office_end} in your timezone."
    #                 )
    #             }
    #
    #         # Check availability in Google Calendar using server time
    #         access_token = get_access_token()
    #         print(f"Debug: Access Token: {access_token}...")
    #
    #
    #         event_data = {
    #             "summary": "Test Drive Call",
    #             "start": {"dateTime": server_booking_time.isoformat(),},
    #             "end": {"dateTime": server_booking_end.isoformat(),},
    #         }
    #
    #         response = requests.post(
    #             f"https://www.googleapis.com/calendar/v3/calendars/{CALENDAR_ID}/events",
    #             headers={"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"},
    #             json=event_data,
    #         )
    #
    #         # response = requests.get(endpoint, headers=headers, params=params)
    #         events = response.json().get("items", [])
    #
    #         for event in events:
    #             event_start = parser.parse(event["start"]["dateTime"]).astimezone(server_timezone)
    #             event_end = parser.parse(event["end"]["dateTime"]).astimezone(server_timezone)
    #             if (server_booking_time < event_end and server_booking_end > event_start):
    #                 return {
    #                     "error": (
    #                         f"❌ The slot at {user_booking_local.strftime('%Y-%m-%d %H:%M %Z')} "
    #                         f"({server_booking_time.strftime('%H:%M %Z')} server time) is already booked. Please choose another time."
    #                     )
    #                 }
    #
    #         if response.status_code == 200:
    #             event = response.json()
    #             # Save to database using server_booking_time
    #             call_booking = CallBooking(
    #                 customer_phone="N/A",
    #                 call_start_time=server_booking_time.time(),  # Saves 09:20:00
    #                 call_date=server_booking_time.date(),        # Saves 2025-03-26
    #                 dealer="Primary Dealer",
    #             )
    #             call_booking.save()
    #
    #             # Send confirmation email using user's local time
    #             send_call_booking_confirmation(
    #                 user_email=user_email,
    #                 event_name="Test Drive Call",
    #                 start_time=user_booking_local.strftime("%Y-%m-%d %H:%M %Z"),  # Shows 04:50 AM CET
    #                 dealer="Primary Dealer",
    #             )
    #
    #             # Return response with server_booking_time saved in calendar
    #             return {
    #                 "event_id": event["id"],
    #                 "start_time": server_booking_time.strftime("%I:%M %p %Z"),  # 09:20 AM IST
    #                 "message": (
    #                     f"Event booked successfully for {user_booking_local.strftime('%Y-%m-%d %I:%M %p %Z')} "
    #                     f"in your timezone ({user_tz.zone}). "
    #                     f"It has been saved in the calendar as {server_booking_time.strftime('%I:%M %p %Z')} ({TIME_ZONE})."
    #                 )
    #             }
    #         else:
    #             return {
    #                 "error": f"❌ Failed to create event: {response.json().get('error', {}).get('message', 'Unknown error')}"
    #             }
    #
    #     except Exception as e:
    #         return {"error": f"❌ Error processing your request: {str(e)}"}

    def _run(self, user_timezone: str, booking_datetime_user: str, user_email: str) -> dict:
        try:
            # Define timezones
            server_timezone = pytz.timezone(TIME_ZONE)  # Asia/Kolkata from settings
            if user_timezone not in pytz.all_timezones:
                return {
                    "error": f"❌ Invalid timezone: '{user_timezone}'. Please provide a valid timezone (e.g., 'Europe/Oslo')."}
            user_tz = pytz.timezone(user_timezone)

            # Server office hours
            today = datetime.now(server_timezone).date()
            server_office_start = server_timezone.localize(datetime.combine(today, datetime.min.time().replace(hour=9)))
            server_office_end = server_timezone.localize(datetime.combine(today, datetime.min.time().replace(hour=18)))

            # Convert office hours to user's timezone
            user_office_start = server_office_start.astimezone(user_tz).strftime("%H:%M %Z")
            user_office_end = server_office_end.astimezone(user_tz).strftime("%H:%M %Z")

            # Convert user's booking time to server time
            user_booking_naive = datetime.strptime(booking_datetime_user, "%Y-%m-%dT%H:%M:%S")
            user_booking_local = user_tz.localize(user_booking_naive)
            server_booking_time = user_booking_local.astimezone(server_timezone)
            server_booking_end = server_booking_time + timedelta(minutes=5)

            # Debug print to verify times
            print(
                f"Debug: User TZ: {user_tz}, Start (user): {user_booking_local}, Start (server): {server_booking_time}")

            # Validate time within office hours and 5-minute mark
            if not (9 <= server_booking_time.hour < 18):
                return {
                    "error": (
                        f"❌ Booking time {user_booking_local.strftime('%Y-%m-%d %H:%M %Z')} is outside server office hours "
                        f"(9:00 AM - 6:00 PM {TIME_ZONE}), which is {user_office_start} - {user_office_end} in your timezone."
                    )
                }
            if server_booking_time.minute % 5 != 0:
                return {
                    "error": f"❌ Booking time must be on a 5-minute mark (e.g., 10:00, 10:05). You provided {user_booking_local.strftime('%H:%M %Z')}."
                }
            if server_booking_end.hour >= 18:
                return {
                    "error": (
                        f"❌ Booking time {user_booking_local.strftime('%Y-%m-%d %H:%M %Z')} extends beyond server office hours "
                        f"(6:00 PM {TIME_ZONE}), which is {user_office_end} in your timezone."
                    )
                }

            # Check availability in Google Calendar using server time
            access_token = get_access_token()
            print(f"Debug: Access Token: {access_token}...")

            event_data = {
                "summary": "Test Drive Call",
                "start": {"dateTime": server_booking_time.isoformat()},
                "end": {"dateTime": server_booking_end.isoformat()},
            }

            response = requests.post(
                f"https://www.googleapis.com/calendar/v3/calendars/{CALENDAR_ID}/events",
                headers={"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"},
                json=event_data,
            )

            if response.status_code == 200:
                event = response.json()
                # Fetch the User instance
                try:
                    user = User.objects.get(email=user_email)
                except User.DoesNotExist:
                    return {"error": f"No user found with email {user_email}. Please register first."}

                # Save to database using server_booking_time
                call_booking = CallBooking(
                    user=user,  # Set the user field
                    customer_phone="N/A",
                    call_start_time=server_booking_time.time(),
                    call_date=server_booking_time.date(),
                    dealer="Primary Dealer",
                )
                call_booking.save()

                # Send confirmation email using user's local time
                send_call_booking_confirmation(
                    user_email=user_email,
                    event_name="Test Drive Call",
                    start_time=user_booking_local.strftime("%Y-%m-%d %H:%M %Z"),
                    dealer="Primary Dealer",
                )

                # Return response with server_booking_time saved in calendar
                return {
                    "event_id": event["id"],
                    "start_time": server_booking_time.strftime("%I:%M %p %Z"),
                    "message": (
                        f"Event booked successfully for {user_booking_local.strftime('%Y-%m-%d %I:%M %p %Z')} "
                        f"in your timezone ({user_tz.zone}). "
                        f"It has been saved in the calendar as {server_booking_time.strftime('%I:%M %p %Z')} ({TIME_ZONE})."
                    )
                }
            else:
                return {
                    "error": f"❌ Failed to create event: {response.json().get('error', {}).get('message', 'Unknown error')}"
                }

        except Exception as e:
            return {"error": f"❌ Error processing your request: {str(e)}"}






        
        
# class TimezoneConversionInput(BaseModel):
#     user_timezone: str = Field(description="The timezone of the user (e.g., 'Europe/London')")
#     booking_datetime_user: str = Field(
#         description="The date and time the user wants to book (RFC3339 format, e.g., '2025-03-25T10:30:00')"
#     )

# class ConvertOfficeHoursTool(BaseTool):
#     name: str = "convert_office_hours_timezone"
#     description: str = (
#         f"Convert server-side office hours ({TIME_ZONE}, 9AM to 6PM) into user's local time. "
#         "Also reconvert user's selected booking time back into {TIME_ZONE} time."
#     )
#     args_schema: Type[BaseModel] = TimezoneConversionInput

#     def _run(self, user_timezone: str, booking_datetime_user: str) -> str:
#         try:
#             # Define server office hours
#             server_timezone = pytz.timezone(TIME_ZONE)  # Changed to Asia/Kolkata as per your system
#             user_tz = pytz.timezone(user_timezone)

#             today = datetime.now(server_timezone).date()
#             server_office_start = server_timezone.localize(datetime.combine(today, datetime.min.time().replace(hour=9)))
#             server_office_end = server_timezone.localize(datetime.combine(today, datetime.min.time().replace(hour=18)))

#             # Convert office hours to user's timezone
#             user_office_start = server_office_start.astimezone(user_tz).strftime("%Y-%m-%d %H:%M:%S %Z")
#             user_office_end = server_office_end.astimezone(user_tz).strftime("%Y-%m-%d %H:%M:%S %Z")

#             # Convert user booking time back to server time
#             user_booking_naive = datetime.strptime(booking_datetime_user, "%Y-%m-%dT%H:%M:%S")
#             user_booking_local = user_tz.localize(user_booking_naive)
#             server_booking_time = user_booking_local.astimezone(server_timezone).strftime("%Y-%m-%d %H:%M:%S %Z")

#             return (
#                 f"🕑 Server office hours (Asia/Kolkata): 09:00 - 18:00\n"
#                 f"🌍 Your local time: {user_office_start} - {user_office_end}\n\n"
#                 f"📅 Your booking at {booking_datetime_user} will be:\n"
#                 f"🕘 Server time: {server_booking_time}\n\n"
#                 f"✅ Please confirm if you'd like to book the call during your local hours."
#             )

#         except Exception as e:
#             return f"❌ Error converting timezones: {e}"






























































# # utils/technical_assistance/tools/book_call_calendar_tools.py
# import os
# import requests
# import pytz
# import json
# from datetime import datetime, timedelta
# from google.oauth2 import service_account
# from google.auth.transport.requests import Request
# from django.utils import timezone
# from dateutil import parser
# from typing import Type
# from pydantic import BaseModel, Field
# from langchain.tools import BaseTool
# from dotenv import load_dotenv
#
# load_dotenv()
#
# # Configuration
# # SERVICE_ACCOUNT_FILE = os.getenv("GOOGLE_CALENDAR_CREDENTIALS_FILE_PATH")
# SERVICE_ACCOUNT_FILE = "credentials/google_calendar_api_credential.json"
# CALENDAR_ID = os.getenv("SECONDARY_CALENDAR_ID")
#
# # Office Hours (9 AM - 6 PM)
# OFFICE_HOURS_START = 9
# OFFICE_HOURS_END = 18  # 6 PM
#
# def get_access_token():
#     """
#     Retrieve an access token using a Google Service Account.
#
#     Returns:
#         str: Access token for Google Calendar API authentication.
#     """
#     creds = service_account.Credentials.from_service_account_file(
#         SERVICE_ACCOUNT_FILE, scopes=["https://www.googleapis.com/auth/calendar"]
#     )
#     creds.refresh(Request())
#     if creds.token:
#         print(f"✅ Access Token Retrieved: {creds.token[:20]}...")
#         return creds.token
#     raise Exception("Failed to retrieve access token")
#
# def get_calendar_timezone(calendar_id):
#     """
#     Fetch the calendar's timezone from the Google Calendar API.
#
#     Args:
#         calendar_id (str): The ID of the Google Calendar.
#
#     Returns:
#         str: Timezone of the specified calendar, defaults to UTC if not found.
#     """
#     try:
#         access_token = get_access_token()
#         headers = {"Authorization": f"Bearer {access_token}", "Accept": "application/json"}
#         endpoint = f"https://www.googleapis.com/calendar/v3/calendars/{calendar_id}"
#         response = requests.get(endpoint, headers=headers)
#         calendar_details = response.json()
#         return calendar_details.get("timeZone", "UTC")
#     except Exception as e:
#         print(f"Error fetching calendar timezone: {str(e)}")
#         return "UTC"
#
# # Tool 1: Get Calendar Events
# class GetCalendarEventsInput(BaseModel):
#     event_date: str = Field(description="Date in 'YYYY-MM-DD' format to fetch events for")
#
# class GetCalendarEventsTool(BaseTool):
#     name: str = "get_calendar_events"
#     description: str = "Fetches events from Google Calendar for a specific date."
#     args_schema: Type[BaseModel] = GetCalendarEventsInput
#
#     def _run(self, event_date: str):
#         access_token = get_access_token()
#         if not event_date:
#             event_date = datetime.utcnow().strftime("%Y-%m-%d")
#
#         start_time = datetime.strptime(event_date, "%Y-%m-%d").isoformat() + "T00:00:00Z"
#         end_time = datetime.strptime(event_date, "%Y-%m-%d").isoformat() + "T23:59:59Z"
#
#         endpoint = f"https://www.googleapis.com/calendar/v3/calendars/{CALENDAR_ID}/events"
#         headers = {"Authorization": f"Bearer {access_token}", "Accept": "application/json"}
#         params = {
#             "timeMin": start_time,
#             "timeMax": end_time,
#             "orderBy": "startTime",
#             "singleEvents": True,
#         }
#
#         response = requests.get(endpoint, headers=headers, params=params)
#         events = response.json().get("items", [])
#         return [{"summary": event["summary"], "start": event["start"]} for event in events]
#
# # Tool 2: Time Delta (for 5-minute test drives)
# class TimeDeltaInput(BaseModel):
#     start_time: str = Field(description="Start time in ISO format")
#
# class TimeDeltaTool(BaseTool):
#     name: str = "calculate_end_time"
#     description: str = "Calculates the end time for a 5-minute test drive given a start time."
#     args_schema: Type[BaseModel] = TimeDeltaInput
#
#     def _run(self, start_time: str):
#         start_dt = parser.parse(start_time)
#         end_dt = start_dt + timedelta(minutes=5)
#         return end_dt.isoformat()
#
# # Tool 3: Create Calendar Event
# class CreateCalendarEventInput(BaseModel):
#     user_email: str = Field(description="User's email address")
#     event_name: str = Field(description="Name of the test drive event")
#     start_time: str = Field(description="Start time in ISO format")
#
# class CreateCalendarEventTool(BaseTool):
#     name: str = "create_test_drive_event"
#     description: str = "Creates a 5-minute test drive event in Google Calendar."
#     args_schema: Type[BaseModel] = CreateCalendarEventInput
#
#     def _run(self, user_email: str, event_name: str, start_time: str):
#         try:
#             access_token = get_access_token()
#             start_at = parser.parse(start_time)
#             end_at = start_at + timedelta(minutes=5)  # 5-minute duration
#
#             # Ensure timezone awareness
#             if timezone.is_naive(start_at):
#                 start_at = timezone.make_aware(start_at, timezone=pytz.UTC)
#             if timezone.is_naive(end_at):
#                 end_at = timezone.make_aware(end_at, timezone=pytz.UTC)
#
#             # Validate office hours and 5-minute mark
#             calendar_timezone = get_calendar_timezone(CALENDAR_ID)
#             tz = pytz.timezone(calendar_timezone)
#             start_at_local = start_at.astimezone(tz)
#             end_at_local = end_at.astimezone(tz)
#
#             print(f"Debug: Start time (local): {start_at_local}, End time (local): {end_at_local}")
#
#             if not (OFFICE_HOURS_START <= start_at_local.hour < OFFICE_HOURS_END):
#                 return {"error": "Test drives must be scheduled between 9 AM and 6 PM."}
#             if start_at_local.minute % 5 != 0:
#                 return {"error": "Test drives must start on a 5-minute mark (e.g., 10:00, 10:05)."}
#             if end_at_local.hour > OFFICE_HOURS_END or (end_at_local.hour == OFFICE_HOURS_END and end_at_local.minute > 0):
#                 return {"error": "Test drives cannot extend beyond 6 PM."}
#
#             # Check availability
#             events = GetCalendarEventsTool()._run(start_at_local.strftime("%Y-%m-%d"))
#             for event in events:
#                 event_start = parser.parse(event["start"]["dateTime"])
#                 if start_at_local <= event_start < end_at_local:
#                     return {"error": "This time slot is already booked. Please choose another time."}
#
#             # Prepare event data (without attendees)
#             event_data = {
#                 "summary": event_name,
#                 "start": {"dateTime": start_at_local.isoformat(), "timeZone": calendar_timezone},
#                 "end": {"dateTime": end_at_local.isoformat(), "timeZone": calendar_timezone},
#             }
#
#             print(f"Debug: Event data being sent: {json.dumps(event_data, indent=2)}")
#
#             # Send request to Google Calendar API
#             response = requests.post(
#                 f"https://www.googleapis.com/calendar/v3/calendars/{CALENDAR_ID}/events",
#                 headers={
#                     "Authorization": f"Bearer {access_token}",
#                     "Accept": "application/json",
#                     "Content-Type": "application/json",
#                 },
#                 json=event_data,
#             )
#
#             if response.status_code != 200:
#                 error_details = response.json()
#                 print(f"Debug: API Error Response: {json.dumps(error_details, indent=2)}")
#                 return {"error": f"Failed to create event: {error_details.get('error', {}).get('message', 'Unknown error')}"}
#
#             event = response.json()
#             if "id" in event:
#                 print(f"Debug: Event created successfully: {event['id']}")
#                 return event
#             return {"error": "Failed to create event: No event ID returned"}
#
#         except Exception as e:
#             print(f"Debug: Exception occurred: {str(e)}")
#             return {"error": f"Failed to create event: {str(e)}"}
#
# # Tool 4: Specific Time Validation
# class SpecificTimeInput(BaseModel):
#     time_str: str = Field(description="Time string to validate (e.g., '10:00 AM')")
#
# class SpecificTimeTool(BaseTool):
#     name: str = "validate_specific_time"
#     description: str = "Validates if a specific time is within office hours and on a 5-minute mark."
#     args_schema: Type[BaseModel] = SpecificTimeInput
#
#     def _run(self, time_str: str):
#         try:
#             dt = parser.parse(time_str)
#             tz = pytz.timezone(get_calendar_timezone(CALENDAR_ID))
#             dt_local = tz.localize(dt) if timezone.is_naive(dt) else dt.astimezone(tz)
#             if not (OFFICE_HOURS_START <= dt_local.hour < OFFICE_HOURS_END):
#                 return {"error": "Time must be between 9 AM and 6 PM."}
#             if dt_local.minute % 5 != 0:
#                 return {"error": "Time must be on a 5-minute mark (e.g., 10:00, 10:05)."}
#             return dt_local.isoformat()
#         except Exception as e:
#             return {"error": f"Invalid time format: {str(e)}"}
#
# # Tool 5: Delete Calendar Event
# class DeleteCalendarEventInput(BaseModel):
#     event_id: str = Field(description="ID of the event to delete")
#
# class DeleteCalendarEventTool(BaseTool):
#     name: str = "delete_test_drive_event"
#     description: str = "Deletes a test drive event from Google Calendar using its event ID."
#     args_schema: Type[BaseModel] = DeleteCalendarEventInput
#
#     def _run(self, event_id: str):
#         try:
#             endpoint = f"https://www.googleapis.com/calendar/v3/calendars/{CALENDAR_ID}/events/{event_id}"
#             headers = {"Authorization": f"Bearer {get_access_token()}", "Accept": "application/json"}
#             response = requests.delete(endpoint, headers=headers)
#             if response.status_code == 204:
#                 return {"message": "Event deleted successfully."}
#             error_details = response.json()
#             return {"error": f"Failed to delete event: {json.dumps(error_details)}"}
#         except Exception as e:
#             return {"error": f"Request error occurred: {str(e)}"}
