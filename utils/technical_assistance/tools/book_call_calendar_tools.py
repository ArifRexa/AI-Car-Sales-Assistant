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











# utils/technical_assistance/tools/book_call_calendar_tools.py
import os
import requests
import pytz
import json
from datetime import datetime, timedelta
from google.oauth2 import service_account
from google.auth.transport.requests import Request
from django.utils import timezone
from dateutil import parser
from typing import Type
from pydantic import BaseModel, Field
from langchain.tools import BaseTool
from dotenv import load_dotenv
from technical_assistance.models import CallBooking  # Import the model
from .email import send_call_booking_confirmation  # Import the email function

load_dotenv()

# Configuration
SERVICE_ACCOUNT_FILE = "credentials/google_calendar_api_credential.json"
CALENDAR_ID = os.getenv("SECONDARY_CALENDAR_ID")

# Office Hours (9 AM - 6 PM)
OFFICE_HOURS_START = 9
OFFICE_HOURS_END = 18  # 6 PM

def get_access_token():
    """
    Retrieve an access token using a Google Service Account.

    Returns:
        str: Access token for Google Calendar API authentication.
    """
    creds = service_account.Credentials.from_service_account_file(
        SERVICE_ACCOUNT_FILE, scopes=["https://www.googleapis.com/auth/calendar"]
    )
    creds.refresh(Request())
    if creds.token:
        print(f"✅ Access Token Retrieved: {creds.token[:20]}...")
        return creds.token
    raise Exception("Failed to retrieve access token")

def get_calendar_timezone(calendar_id):
    """
    Fetch the calendar's timezone from the Google Calendar API.

    Args:
        calendar_id (str): The ID of the Google Calendar.

    Returns:
        str: Timezone of the specified calendar, defaults to UTC if not found.
    """
    try:
        access_token = get_access_token()
        headers = {"Authorization": f"Bearer {access_token}", "Accept": "application/json"}
        endpoint = f"https://www.googleapis.com/calendar/v3/calendars/{calendar_id}"
        response = requests.get(endpoint, headers=headers)
        calendar_details = response.json()
        return calendar_details.get("timeZone", "UTC")
    except Exception as e:
        print(f"Error fetching calendar timezone: {str(e)}")
        return "UTC"

# Tool 1: Get Calendar Events
class GetCalendarEventsInput(BaseModel):
    event_date: str = Field(description="Date in 'YYYY-MM-DD' format to fetch events for")

class GetCalendarEventsTool(BaseTool):
    name: str = "get_calendar_events"
    description: str = "Fetches events from Google Calendar for a specific date."
    args_schema: Type[BaseModel] = GetCalendarEventsInput

    def _run(self, event_date: str):
        access_token = get_access_token()
        if not event_date:
            event_date = datetime.utcnow().strftime("%Y-%m-%d")

        start_time = datetime.strptime(event_date, "%Y-%m-%d").isoformat() + "T00:00:00Z"
        end_time = datetime.strptime(event_date, "%Y-%m-%d").isoformat() + "T23:59:59Z"

        endpoint = f"https://www.googleapis.com/calendar/v3/calendars/{CALENDAR_ID}/events"
        headers = {"Authorization": f"Bearer {access_token}", "Accept": "application/json"}
        params = {
            "timeMin": start_time,
            "timeMax": end_time,
            "orderBy": "startTime",
            "singleEvents": True,
        }

        response = requests.get(endpoint, headers=headers, params=params)
        events = response.json().get("items", [])
        return [{"summary": event["summary"], "start": event["start"]} for event in events]

# Tool 2: Time Delta (for 5-minute test drives)
class TimeDeltaInput(BaseModel):
    start_time: str = Field(description="Start time in ISO format")

class TimeDeltaTool(BaseTool):
    name: str = "calculate_end_time"
    description: str = "Calculates the end time for a 5-minute test drive given a start time."
    args_schema: Type[BaseModel] = TimeDeltaInput

    def _run(self, start_time: str):
        start_dt = parser.parse(start_time)
        end_dt = start_dt + timedelta(minutes=5)
        return end_dt.isoformat()

# Tool 3: Create Calendar Event
class CreateCalendarEventInput(BaseModel):
    user_email: str = Field(description="User's email address")
    event_name: str = Field(description="Name of the test drive event")
    start_time: str = Field(description="Start time in ISO format")
    customer_phone: str = Field(default="N/A", description="Customer's phone number (optional)")
    dealer: str = Field(default="Primary Dealer", description="Dealer name (optional)")

class CreateCalendarEventTool(BaseTool):
    name: str = "create_test_drive_event"
    description: str = "Creates a 5-minute test drive event in Google Calendar and records it in the database."
    args_schema: Type[BaseModel] = CreateCalendarEventInput

    def _run(self, user_email: str, event_name: str, start_time: str, customer_phone: str = "N/A", dealer: str = "Primary Dealer"):
        try:
            access_token = get_access_token()
            start_at = parser.parse(start_time)
            end_at = start_at + timedelta(minutes=5)  # 5-minute duration

            # Ensure timezone awareness
            if timezone.is_naive(start_at):
                start_at = timezone.make_aware(start_at, timezone=pytz.UTC)
            if timezone.is_naive(end_at):
                end_at = timezone.make_aware(end_at, timezone=pytz.UTC)

            # Validate office hours and 5-minute mark
            calendar_timezone = get_calendar_timezone(CALENDAR_ID)
            tz = pytz.timezone(calendar_timezone)
            start_at_local = start_at.astimezone(tz)
            end_at_local = end_at.astimezone(tz)

            print(f"Debug: Start time (local): {start_at_local}, End time (local): {end_at_local}")

            if not (OFFICE_HOURS_START <= start_at_local.hour < OFFICE_HOURS_END):
                return {"error": "Test drives must be scheduled between 9 AM and 6 PM."}
            if start_at_local.minute % 5 != 0:
                return {"error": "Test drives must start on a 5-minute mark (e.g., 10:00, 10:05)."}
            if end_at_local.hour > OFFICE_HOURS_END or (end_at_local.hour == OFFICE_HOURS_END and end_at_local.minute > 0):
                return {"error": "Test drives cannot extend beyond 6 PM."}

            # Check availability
            events = GetCalendarEventsTool()._run(start_at_local.strftime("%Y-%m-%d"))
            for event in events:
                event_start = parser.parse(event["start"]["dateTime"])
                if start_at_local <= event_start < end_at_local:
                    return {"error": "This time slot is already booked. Please choose another time."}

            # Prepare event data (without attendees)
            event_data = {
                "summary": event_name,
                "start": {"dateTime": start_at_local.isoformat(), "timeZone": calendar_timezone},
                "end": {"dateTime": end_at_local.isoformat(), "timeZone": calendar_timezone},
            }

            print(f"Debug: Event data being sent: {json.dumps(event_data, indent=2)}")

            # Send request to Google Calendar API
            response = requests.post(
                f"https://www.googleapis.com/calendar/v3/calendars/{CALENDAR_ID}/events",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                },
                json=event_data,
            )

            if response.status_code != 200:
                error_details = response.json()
                print(f"Debug: API Error Response: {json.dumps(error_details, indent=2)}")
                return {"error": f"Failed to create event: {error_details.get('error', {}).get('message', 'Unknown error')}"}

            event = response.json()
            if "id" in event:
                print(f"Debug: Event created successfully: {event['id']}")

                # Save to CallBooking model
                call_booking = CallBooking(
                    customer_phone=customer_phone,
                    call_start_time=start_at_local.time(),
                    call_date=start_at_local.date(),
                    dealer=dealer,
                )
                call_booking.save()
                print(f"Debug: Call booking saved to database: {call_booking.id}")

                # Send email confirmation
                send_call_booking_confirmation(
                    user_email=user_email,
                    event_name=event_name,
                    start_time=start_at_local.isoformat(),
                    dealer=dealer,
                )

                return event
            return {"error": "Failed to create event: No event ID returned"}

        except Exception as e:
            print(f"Debug: Exception occurred: {str(e)}")
            return {"error": f"Failed to create event: {str(e)}"}

# Tool 4: Specific Time Validation
class SpecificTimeInput(BaseModel):
    time_str: str = Field(description="Time string to validate (e.g., '10:00 AM')")

class SpecificTimeTool(BaseTool):
    name: str = "validate_specific_time"
    description: str = "Validates if a specific time is within office hours and on a 5-minute mark."
    args_schema: Type[BaseModel] = SpecificTimeInput

    def _run(self, time_str: str):
        try:
            dt = parser.parse(time_str)
            tz = pytz.timezone(get_calendar_timezone(CALENDAR_ID))
            dt_local = tz.localize(dt) if timezone.is_naive(dt) else dt.astimezone(tz)
            if not (OFFICE_HOURS_START <= dt_local.hour < OFFICE_HOURS_END):
                return {"error": "Time must be between 9 AM and 6 PM."}
            if dt_local.minute % 5 != 0:
                return {"error": "Time must be on a 5-minute mark (e.g., 10:00, 10:05)."}
            return dt_local.isoformat()
        except Exception as e:
            return {"error": f"Invalid time format: {str(e)}"}

# Tool 5: Delete Calendar Event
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