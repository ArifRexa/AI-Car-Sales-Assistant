import pytz
from datetime import datetime, timedelta
from django.utils.timezone import get_current_timezone
from bookings.models import TestDrive

# Office Hours (9 AM - 6 PM)
OFFICE_HOURS_START = 9
OFFICE_HOURS_END = 18  # 6 PM


def is_time_available(future_time):
    """
    Validates a future time received from `TimeDeltaTool` using the server's timezone.

    Args:
        future_time_str (str): ISO format time string (e.g., "2025-03-11T14:00:00Z").

    Returns:
        dict | bool: Error message if invalid, otherwise True.
    """
    try:
        # Parse the input string to a datetime object (assumes UTC)
        future_time = datetime.strptime(future_time, "%Y-%m-%dT%H:%M:%SZ")

        # Auto-detect timezone from Django settings
        local_tz = get_current_timezone()

        # Convert future_time from UTC to local timezone
        future_time = future_time.replace(tzinfo=pytz.utc).astimezone(local_tz)

        # Define the end time (1-hour duration)
        end_time = future_time + timedelta(hours=1)

        # Get the current time in the server's timezone
        current_time = datetime.now(local_tz)

        print("Future Time:", future_time)
        print("Current Time:", current_time)

        # 1. Ensure the time is in the future
        if future_time <= current_time:
            return {
                "error": "Selected time is in the past. Please choose a future time."
            }
        print(future_time.hour)

        # # 2. Ensure booking starts at full-hour marks
        # if future_time.minute != 0 or future_time.second != 0:
        #     return {
        #         "error": "Appointments must start at full-hour marks (e.g., 9:00, 10:00, etc.)."
        #     }

        # 3. Ensure it's within office hours
        if not (OFFICE_HOURS_START <= future_time.hour < OFFICE_HOURS_END):
            return {"error": "Appointments must be within office hours (9 AM - 6 PM)."}

        # 4. Ensure it does not extend beyond office hours
        if end_time.hour > OFFICE_HOURS_END or (
            end_time.hour == OFFICE_HOURS_END and end_time.minute > 0
        ):
            return {
                "error": "Appointments cannot extend beyond 6 PM. Please select an earlier time."
            }

        # 5. Check for existing bookings (overlapping check)
        if TestDrive.objects.filter(
            start_at__lt=end_time, start_at__gte=future_time
        ).exists():
            return {
                "error": "This time slot is already booked. Please choose another time."
            }

        # 6. Test drive can be only books for saturday and Sunday
        # weekday for saturday and Sunday are 5,6
        current_weekday = datetime.weekday(future_time)

        if current_weekday in [5, 6]:
            return {"error": "Test drives cannot be booked on Saturday and Sunday."}

        return True

    except ValueError:
        return {
            "error": "Invalid datetime format. Expected ISO format (YYYY-MM-DDTHH:MM:SSZ)."
        }


# def is_time_available(future_time_str):
#     """
#     Validates a future time received in ISO format (UTC) and ensures:
#     - It is in the future
#     - It is during office hours (9 AM - 6 PM)
#     - It is not on Saturday or Sunday
#     - It does not overlap with existing bookings
#     """

#     try:
#         # Parse and convert to datetime (assumes UTC input)
#         utc_time = datetime.strptime(future_time_str, "%Y-%m-%dT%H:%M:%SZ")
#         utc_time = utc_time.replace(tzinfo=pytz.UTC)

#         # Convert to local timezone
#         local_tz = get_current_timezone()
#         future_time = utc_time.astimezone(local_tz)
#         end_time = future_time + timedelta(hours=1)

#         current_time = datetime.now(local_tz)

#         print("UTC Time:", utc_time)
#         print("Local Time:", future_time)
#         print("End Time:", end_time)

#         # 1. Must be in the future
#         if future_time <= current_time:
#             return {
#                 "error": "Selected time is in the past. Please choose a future time."
#             }

#         # 2. Must be within office hours
#         if not (OFFICE_HOURS_START <= future_time.hour < OFFICE_HOURS_END):
#             return {"error": "Appointments must be within office hours (9 AM - 6 PM)."}

#         # 3. End time must not exceed 6 PM
#         if end_time.hour > OFFICE_HOURS_END or (
#             end_time.hour == OFFICE_HOURS_END and end_time.minute > 0
#         ):
#             return {"error": "Appointments cannot extend beyond 6 PM."}

#         # 4. Must not be on Saturday or Sunday (weekday: 5=Saturday, 6=Sunday)
#         weekday = future_time.weekday()
#         if weekday in [5, 6]:
#             return {"error": "Test drives cannot be booked on Saturday and Sunday."}

#         # 5. Overlapping check (within existing bookings)
#         if TestDrive.objects.filter(
#             start_at__lt=end_time, start_at__gte=future_time
#         ).exists():
#             return {
#                 "error": "This time slot is already booked. Please choose another time."
#             }

#         return True

#     except ValueError:
#         return {
#             "error": "Invalid datetime format. Expected ISO (YYYY-MM-DDTHH:MM:SSZ)."
#         }
