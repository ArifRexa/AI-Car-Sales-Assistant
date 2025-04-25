import requests
import pytz
import json
from datetime import datetime, timedelta
from langchain_community.chat_models import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage
import os
from google.oauth2 import service_account
from googleapiclient.discovery import build
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from email.mime.text import MIMEText
import base64
from dateutil import parser
from django.utils import timezone

# File containing user contact details and access tokens
CONTACT_DETAILS_FILE = "../conntact_details.json"
# Path to the service account JSON file
SERVICE_ACCOUNT_FILE = os.getenv("GOOGLE_CALENDAR_CREDENTIALS_FILE_PATH")

calendar_id = os.getenv("SECONDARY_CALENDAR_ID")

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
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/json",
        }
        endpoint = f"https://www.googleapis.com/calendar/v3/calendars/{calendar_id}"

        response = requests.get(endpoint, headers=headers)
        calendar_details = response.json()

        return calendar_details.get("timeZone", "UTC")
    except Exception as e:
        print(f"Error fetching calendar timezone: {str(e)}")
        return "UTC"


def get_calendar_events_for_a_date(
    user_email=None, event_date=None, include_event_ids=False
):
    """
    Fetches events from a Google Calendar for a specific date.

    Args:
        user_email (str): The user's email address (not used in the API request).
        event_date (str, optional): Date in 'YYYY-MM-DD' format. Defaults to today's date.
        include_event_ids (bool, optional): Whether to include event IDs in the result. Defaults to False.

    Returns:
        list: A list of dictionaries containing event summaries and start times.
    """
    access_token = get_access_token()

    if not event_date:
        event_date = datetime.utcnow().strftime("%Y-%m-%d")

    # Define start and end times for the given date in ISO format
    start_time = datetime.strptime(event_date, "%Y-%m-%d").isoformat() + "T00:00:00Z"
    end_time = datetime.strptime(event_date, "%Y-%m-%d").isoformat() + "T23:59:59Z"

    endpoint = f"https://www.googleapis.com/calendar/v3/calendars/{calendar_id}/events"
    headers = {"Authorization": f"Bearer {access_token}", "Accept": "application/json"}
    params = {
        "timeMin": start_time,
        "timeMax": end_time,
        "orderBy": "startTime",
        "singleEvents": True,
    }

    response = requests.get(endpoint, headers=headers, params=params)
    events = response.json().get("items", [])

    if include_event_ids:
        return [
            {
                "summary": event["summary"],
                "start": event["start"],
                "event_id": event["id"],
            }
            for event in events
        ]
    return [{"summary": event["summary"], "start": event["start"]} for event in events]


def create_calendar_event(user_email, calendar_event_name, start_at, end_at=None):
    """
    Creates a new event in Google Calendar, ensuring it matches the user's calendar timezone.
    """
    try:
        print("Start creating calendar event...")

        access_token = get_access_token()

        # Ensure datetime objects are timezone-aware
        if timezone.is_naive(start_at):
            start_at = timezone.make_aware(start_at, timezone=pytz.UTC)

        if end_at:
            if timezone.is_naive(end_at):
                end_at = timezone.make_aware(end_at, timezone=pytz.UTC)
        else:
            end_at = start_at + timedelta(hours=1)

        # Fetch user's Google Calendar timezone
        calendar_timezone = get_calendar_timezone(calendar_id)

        # Convert UTC time to the user's Google Calendar timezone
        target_tz = pytz.timezone(calendar_timezone)
        start_at = start_at.astimezone(target_tz)
        end_at = end_at.astimezone(target_tz)

        # Prepare event data
        event_data = {
            "summary": calendar_event_name,
            "start": {
                "dateTime": start_at.isoformat(),
                "timeZone": calendar_timezone,
            },
            "end": {
                "dateTime": end_at.isoformat(),
                "timeZone": calendar_timezone,
            },
        }

        print(f"Event Data: {event_data}")  # Debugging

        # Send request to Google Calendar API
        response = requests.post(
            f"https://www.googleapis.com/calendar/v3/calendars/{calendar_id}/events",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
            json=event_data,
        )

        event = response.json()
        print(event)  # Debugging

        if "id" in event:
            return event
    except Exception as e:
        print(f"Error creating calendar event: {str(e)}")
        return {"error": f"Failed to create event: {str(e)}"}


def update_calendar_event(event_id, calendar_event_name=None, start_at=None):
    """Updates an existing event in Google Calendar."""
    try:
        access_token = get_access_token()

        # If both start_at and end_at are provided, ensure they are timezone-aware
        if start_at:
            if timezone.is_naive(start_at):
                start_at = timezone.make_aware(start_at, timezone=pytz.UTC)
                end_at = start_at + timedelta(hours=1)
        else:
            raise ValueError("Start time is required for updating the event")

        end_at = start_at + timedelta(hours=1)

        # Ensure start_at is before end_at
        if start_at >= end_at:
            return {"error": "Start time must be earlier than end time."}

        # Fetch user's Google Calendar timezone
        calendar_timezone = get_calendar_timezone(calendar_id)

        # Convert UTC time to the user's Google Calendar timezone
        target_tz = pytz.timezone(calendar_timezone)
        start_at = start_at.astimezone(pytz.UTC)  # Ensure start_at is in UTC
        end_at = end_at.astimezone(pytz.UTC)  # Ensure end_at is in UTC

        # Prepare the updated event data
        event_data = {}

        if calendar_event_name:
            event_data["summary"] = calendar_event_name

        # Set the new start and end times
        event_data["start"] = {
            "dateTime": start_at.isoformat(),
            "timeZone": calendar_timezone,  # Use the calendar timezone instead of str(tzinfo)
        }

        event_data["end"] = {
            "dateTime": end_at.isoformat(),
            "timeZone": calendar_timezone,  # Use the calendar timezone instead of str(tzinfo)
        }

        # Send the request to update the event
        response = requests.put(
            f"https://www.googleapis.com/calendar/v3/calendars/{calendar_id}/events/{event_id}",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
            json=event_data,
        )

        event = response.json()

        if "id" in event:
            return event  # Event updated successfully
        else:
            return {"error": "Event update failed", "details": event}

    except Exception as e:
        return {"error": f"Failed to update event: {str(e)}"}


def delete_calendar_event(event_id):
    """
    Deletes a Google Calendar event using its event ID.

    Args:
        event_id (str): The unique identifier of the event to be deleted.

    Returns:
        dict: A success message if the event was deleted successfully, otherwise an error message.
    """
    try:
        endpoint = f"https://www.googleapis.com/calendar/v3/calendars/{calendar_id}/events/{event_id}"
        headers = {
            "Authorization": f"Bearer {get_access_token()}",
            "Accept": "application/json",
        }

        response = requests.delete(endpoint, headers=headers)

        if response.status_code == 204:
            return {"message": "Event deleted successfully."}

        error_details = response.json()
        return {
            "error": "Failed to delete event. Google API responded with: "
            + json.dumps(error_details)
        }

    except requests.exceptions.RequestException as e:
        return {"error": f"Request error occurred: {str(e)}"}

    except json.JSONDecodeError:
        return {"error": "Failed to parse response from Google API. JSON format issue."}


def parse_datetime(user_input):
    """
    Parses a user's input into a datetime object.

    Args:
        user_input (str): The date/time string provided by the user.

    Returns:
        datetime | None: Parsed datetime object if successful, otherwise None.
    """
    try:
        return parser.parse(user_input)
    except ValueError:
        return None  # Handle error when the input is not a valid date/time
