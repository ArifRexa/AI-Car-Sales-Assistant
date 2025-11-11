from typing import Type, Optional
from pydantic import BaseModel, Field
from langchain.tools import BaseTool
import pandas as pd
from bookings.models import TestDrive
from django.utils import timezone
from dateutil import parser
from authentication.models import User, Customer, Dealer
from inventory.models import VehicleDetails
from datetime import timedelta
from datetime import datetime
from utils.bookings.utils import is_time_available
from datetime import date
from django.utils.timezone import make_aware
import pytz


class CurrentTimeInput(BaseModel):
    """Inputs for getting the current time"""

    pass


class GetCurrentTimeTool(BaseTool):
    name: str = "get_current_time"
    description: str = """Get the current time in RFC3339 format."""
    args_schema: Type[BaseModel] = CurrentTimeInput

    def _run(self):
        return datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

    def _arun(self):
        raise NotImplementedError("Async execution not supported for get_current_time")


class TimeDeltaInput(BaseModel):
    """Inputs for getting future times"""

    delta_days: Optional[int] = Field(description="Days to add")
    delta_hours: Optional[int] = Field(description="Hours to add")
    delta_minutes: Optional[int] = Field(description="Minutes to add")
    delta_seconds: Optional[int] = Field(description="Seconds to add")


class GetCurrentYearInput(BaseModel):
    current_year: date = Field(description="Get Current Date")


class GetCurrentYearTool(BaseTool):
    name: str = "get_current_year"
    description: str = """Get Current Year"""
    args_schema: Type[BaseModel] = GetCurrentYearInput

    def _run(self):
        current_day = datetime.date.today()
        print(current_day)
        print(type(current_day))
        return current_day.year


class GetTimeDeltaTool(BaseTool):
    name: str = "get_future_time"
    description: str = """Calculate future time based on a given time delta."""
    args_schema: Type[BaseModel] = TimeDeltaInput

    def _run(
        self,
        delta_days: int = 0,
        delta_hours: int = 0,
        delta_minutes: int = 0,
        delta_seconds: int = 0,
    ):
        future_time = datetime.utcnow() + timedelta(
            days=delta_days,
            hours=delta_hours,
            minutes=delta_minutes,
            seconds=delta_seconds,
        )
        return future_time.strftime("%Y-%m-%dT%H:%M:%SZ")

    def _arun(self):
        raise NotImplementedError("Async execution not supported for get_future_time")


class SpecificTimeInput(BaseModel):
    """Inputs for setting a specific time"""

    year: int = Field(description="Year of the event")
    month: int = Field(description="Month of the event")
    day: int = Field(description="Day of the event")
    hour: int = Field(description="Hour of the event")
    minute: int = Field(description="Minute of the event")


class GetSpecificTimeTool(BaseTool):
    name: str = "set_specific_time"
    description: str = """Set a specific event time."""
    args_schema: Type[BaseModel] = SpecificTimeInput

    def _run(self, year: int, month: int, day: int, hour: int, minute: int):
        specific_time = datetime(year, month, day, hour, minute)
        return specific_time.strftime("%Y-%m-%dT%H:%M:%SZ")

    def _arun(self):
        raise NotImplementedError("Async execution not supported for set_specific_time")


class GetUserTestDriveEventsTool(BaseTool):
    name: str = "get_all_upcoming_test_drive_events_by_user_id"
    description: str = "Fetches available all test drive data for the user"
    args_schema: Type[BaseModel] = None
    email: Optional[str] = None
    dealer_id: Optional[str] = None

    def __init__(self, email: str, dealer_id: str, **kwargs):
        super().__init__(**kwargs)
        self.email = email
        self.dealer_id = dealer_id

    def _run(self):
        if not self.email:
            return "No email provided."
        if not self.dealer_id:
            return "No dealer id provided."

        current_time = timezone.now()
        upcoming_test_drives = TestDrive.objects.filter(
            dealer__id=self.dealer_id,
            customer__email=self.email,
            start_at__gte=current_time,
        ).values(
            "calendar_event_name",
            "calendar_event_id",
            "vehicle__brand",
            "vehicle__model",
            "vehicle__dealer",
            "start_at",
            "end_at",
        )

        if upcoming_test_drives:
            print(upcoming_test_drives)
            return list(upcoming_test_drives)
        return "No upcoming test drive booking found."


class CheckTestDriveTimeAvailabilityInput(BaseModel):
    future_time: str = Field(
        description="Check the time availavailability and validity"
    )


class CheckTestDriveTimeAvailabilityTools(BaseTool):
    name: str = "check_time_availability_for_test_drive"
    description: str = """Check the time availability and validity for a test drive"""
    args_schema: Type[BaseModel] = CheckTestDriveTimeAvailabilityInput

    def _run(
        self,
        future_time: str,
    ):
        validation_result = is_time_available(future_time)

        if isinstance(validation_result, dict):
            if "error" in validation_result:
                return validation_result["error"]
            return validation_result


class CreateTestDriveInput(BaseModel):
    """Inputs for creating a calendar event"""

    event_name: str = Field(description="Event name")
    future_time: str = Field(description="Future date and time for book test drive.")
    # end_datetime: Optional[str] = Field(description="End datetime in RFC3339 format")

    # Car details
    brand: str = Field(description="Brand of the vehicle")
    model: str = Field(description="Model of the vehicle")
    year: int = Field(description="Year of the vehicle")


# class CreateTestDriveTools(BaseTool):
#     name: str = "create_test_drive_event"
#     description: str = """Create a test drive with the given start date and time."""
#     args_schema: Type[BaseModel] = CreateTestDriveInput
#     dealer_id: Optional[str] = None
#     email: Optional[str] = None

#     def __init__(self, dealer_id: str, email: str, **kwargs):
#         super().__init__(**kwargs)
#         self.dealer_id = dealer_id
#         self.email = email

#     def _run(
#         self,
#         event_name: str,
#         future_time: str,
#         brand: str,
#         model: str,
#         year: int,
#     ):
#         print("DateTime", future_time)
#         # Convert RFC3339 string to datetime object
#         dt_obj = parser.isoparse(future_time)

#         print(dt_obj)

#         # Ensure it's timezone-aware
#         if dt_obj.tzinfo is None:
#             dt_obj = timezone.make_aware(dt_obj)

#         end_datetime = dt_obj + timedelta(hours=1)

#         # validation_result = is_time_available(future_time)

#         # if isinstance(validation_result, dict):
#         #     if "error" in validation_result:
#         #         return validation_result["error"]
#         #     return validation_result

#         try:
#             customer = Customer.objects.get(email=self.email)
#             dealer = Dealer.objects.get(id=self.dealer_id)
#             vehicle = VehicleDetails.objects.filter(
#                 dealer__id=self.dealer_id,
#                 brand__iexact=brand,
#                 model__iexact=model,
#                 year=year,
#             ).first()

#             if not vehicle:
#                 vehicle = VehicleDetails.objects.filter(
#                     dealer__id=self.dealer_id,
#                     brand__icontains=brand,
#                     model__icontains=model,
#                     year=year,
#                 ).first()

#             if not vehicle:
#                 return "Vehicle not found!"

#         except Customer.DoesNotExist:
#             return "Customer not found, Collect email and create customer."
#         except Dealer.DoesNotExist:
#             return "Dealer not found"

#         # Save the event in the database
#         test_drive = TestDrive.objects.create(
#             dealer=dealer,
#             customer=customer,
#             vehicle=vehicle,
#             calendar_event_name=event_name,
#             start_at=dt_obj,
#             end_at=end_datetime,
#         )
#         # test_drive.save()

#         return test_drive





class CreateTestDriveTools(BaseTool):
    name: str = "create_test_drive_event"
    description: str = """Create a test drive with the given start date and time."""
    args_schema: Type[BaseModel] = CreateTestDriveInput
    dealer_id: Optional[str] = None
    email: Optional[str] = None

    def __init__(self, dealer_id: str, email: str, **kwargs):
        super().__init__(**kwargs)
        self.dealer_id = dealer_id
        self.email = email

    def _run(
        self,
        event_name: str,
        future_time: str,
        brand: str,
        model: str,
        year: int,
    ):
        # Parse the input time as local Toronto time
        toronto_tz = pytz.timezone("America/Toronto")
        try:
            dt_obj = parser.isoparse(future_time)
            if dt_obj.tzinfo is None:
                # If no timezone is provided, assume it's in America/Toronto
                dt_obj = toronto_tz.localize(dt_obj)
            else:
                # Convert to America/Toronto if a different timezone is provided
                dt_obj = dt_obj.astimezone(toronto_tz)
        except ValueError:
            return "Invalid datetime format. Expected ISO format (YYYY-MM-DDTHH:MM:SS) or (YYYY-MM-DDTHH:MM:SSZ)."

        # Calculate end time (1 hour later)
        end_datetime = dt_obj + timedelta(hours=1)

        # Validate time availability
        validation_result = is_time_available(dt_obj.isoformat())
        if isinstance(validation_result, dict) and "error" in validation_result:
            return validation_result["error"]

        try:
            customer = Customer.objects.get(email=self.email)
            dealer = Dealer.objects.get(id=self.dealer_id)
            vehicle = VehicleDetails.objects.filter(
                dealer__id=self.dealer_id,
                brand__iexact=brand,
                model__iexact=model,
                year=year,
            ).first()

            if not vehicle:
                vehicle = VehicleDetails.objects.filter(
                    dealer__id=self.dealer_id,
                    brand__icontains=brand,
                    model__icontains=model,
                    year=year,
                ).first()

            if not vehicle:
                return "Vehicle not found!"

        except Customer.DoesNotExist:
            return "Customer not found, Collect email and create customer."
        except Dealer.DoesNotExist:
            return "Dealer not found"

        # Save the test drive event in the database
        test_drive = TestDrive.objects.create(
            dealer=dealer,
            customer=customer,
            vehicle=vehicle,
            calendar_event_name=event_name,
            start_at=dt_obj,
            end_at=end_datetime,
        )

        # Prepare calendar event data in America/Toronto
        event_data = {
            "summary": event_name,
            "start": {
                "dateTime": dt_obj.isoformat(),
                "timeZone": "America/Toronto",
            },
            "end": {
                "dateTime": end_datetime.isoformat(),
                "timeZone": "America/Toronto",
            },
        }

        # Note: Assuming a calendar API call is made here
        # Replace with actual calendar API integration
        print("Event Data:", event_data)

        return f"Test drive for {brand} {model}, {year}, booked successfully for {dt_obj.strftime('%Y-%m-%d %I:%M %p')} in America/Toronto."




class UpdateTestDriveInput(BaseModel):
    """Inputs for updating a test drive booking"""

    # user_email: str = Field(description="Email of the user")
    # event_id: Optional[str] = Field(None, description="If user ask")
    event_name: Optional[str] = Field(
        None, description="Event name (optional, used to find a test drive)"
    )
    date: Optional[str] = Field(
        None,
        description="Date in YYYY-MM-DD format (optional, used to find a test drive)",
    )
    time: Optional[str] = Field(
        None, description="Time in HH:MM format (optional, used to find a test drive)"
    )

    # New details for update
    new_date: Optional[str] = Field(
        None, description="New Date in YYYY-MM-DD format (if updating the date)"
    )
    new_start_time: Optional[str] = Field(
        None, description="New start time in HH:MM format"
    )
    # new_end_time: Optional[str] = Field(
    #     None, description="New end time in HH:MM format"
    # )
    new_event_name: Optional[str] = Field(
        None, description="New event name (if renaming)"
    )


class UpdateTestDriveTools(BaseTool):
    name: str = "update_test_drive"  # Explicitly annotate the name field
    description: str = (
        "Update a test drive booking by selecting an event via name or date/time."
    )
    args_schema: Type[BaseModel] = UpdateTestDriveInput
    dealer_id: Optional[str] = None
    email: Optional[str] = None

    def __init__(self, dealer_id: str, email: str, **kwargs):
        super().__init__(**kwargs)
        self.dealer_id = dealer_id
        self.email = email

    def _run(
        self,
        event_name: Optional[str] = None,
        date: Optional[str] = None,
        time: Optional[str] = None,
        new_date: Optional[str] = None,
        new_start_time: Optional[str] = None,
        new_event_name: Optional[str] = None,
        selected_id: Optional[int] = None,
    ):
        try:
            customer = Customer.objects.get(email=self.email)
            dealer = Dealer.objects.get(id=self.dealer_id)
            test_drives = TestDrive.objects.filter(dealer=dealer, customer=customer)

            # Filter by event name if provided
            if event_name:
                test_drives = test_drives.filter(calendar_event_name__icontains=event_name)

            # Filter by date and time if provided
            if date and time:
                toronto_tz = pytz.timezone("America/Toronto")
                date_obj = datetime.fromisoformat(date).date()
                time_obj = datetime.strptime(time, "%H:%M").time()
                combined_datetime = datetime.combine(date_obj, time_obj)
                aware_datetime = toronto_tz.localize(combined_datetime)
                test_drives = test_drives.filter(start_at=aware_datetime)

            # If no events are found after filtering
            if not test_drives.exists():
                return f"No test drives found for {self.email} with the given criteria."

            # If multiple events and ID is provided
            if test_drives.count() > 1 and selected_id:
                try:
                    test_drive = test_drives.get(id=selected_id)
                except TestDrive.DoesNotExist:
                    return f"No test drive found with ID {selected_id}."
            elif test_drives.count() > 1:
                available_events = "\n".join(
                    [f"{td.id}: {td.calendar_event_name} on {td.start_at}" for td in test_drives]
                )
                return f"Multiple test drives found. Please select one by ID to update:\n{available_events}"
            else:
                test_drive = test_drives.first()

            # Update the test drive details
            toronto_tz = pytz.timezone("America/Toronto")
            if new_date and new_start_time:
                date_obj = datetime.fromisoformat(new_date).date()
                time_obj = datetime.strptime(new_start_time, "%H:%M").time()
                new_datetime = toronto_tz.localize(datetime.combine(date_obj, time_obj))
                validation_result = is_time_available(new_datetime.isoformat())
                if isinstance(validation_result, dict) and "error" in validation_result:
                    return validation_result["error"]
                test_drive.start_at = new_datetime
                test_drive.end_at = new_datetime + timedelta(hours=1)
            elif new_date:
                date_obj = datetime.fromisoformat(new_date).date()
                time_obj = test_drive.start_at.time()
                new_datetime = toronto_tz.localize(datetime.combine(date_obj, time_obj))
                validation_result = is_time_available(new_datetime.isoformat())
                if isinstance(validation_result, dict) and "error" in validation_result:
                    return validation_result["error"]
                test_drive.start_at = new_datetime
                test_drive.end_at = new_datetime + timedelta(hours=1)
            elif new_start_time:
                time_obj = datetime.strptime(new_start_time, "%H:%M").time()
                date_obj = test_drive.start_at.date()
                new_datetime = toronto_tz.localize(datetime.combine(date_obj, time_obj))
                validation_result = is_time_available(new_datetime.isoformat())
                if isinstance(validation_result, dict) and "error" in validation_result:
                    return validation_result["error"]
                test_drive.start_at = new_datetime
                test_drive.end_at = new_datetime + timedelta(hours=1)

            if new_event_name:
                test_drive.calendar_event_name = new_event_name

            test_drive.save()
            return f"Test drive '{test_drive.calendar_event_name}' updated successfully for {test_drive.start_at.strftime('%Y-%m-%d %I:%M %p')} in America/Toronto."

        except Dealer.DoesNotExist:
            return "Dealer not found."
        except Customer.DoesNotExist:
            return "Customer not found with the email, create customer."
        except Exception as e:
            return f"Error updating test drive: {str(e)}"

    # def _run(
    #     self,
    #     event_name: Optional[str] = None,
    #     date: Optional[str] = None,
    #     time: Optional[str] = None,
    #     new_date: Optional[str] = None,
    #     new_start_time: Optional[str] = None,
    #     # new_end_time: Optional[str] = None,
    #     new_event_name: Optional[str] = None,
    #     selected_id: Optional[int] = None,
    # ):
    #     try:
    #         customer = Customer.objects.get(email=self.email)
    #         dealer = Dealer.objects.get(id=self.dealer_id)

    #         test_drives = TestDrive.objects.filter(dealer=dealer, customer=customer)

    #         # Filter by event name if provided
    #         if event_name:
    #             test_drives = test_drives.filter(
    #                 calendar_event_name__icontains=event_name
    #             )

    #         # Filter by date if provided
    #         if date:
    #             date_obj = datetime.fromisoformat(date).date()
    #             test_drives = test_drives.filter(start_at__date=date_obj)

    #         # Filter by time if provided
    #         if time:
    #             time_obj = datetime.strptime(time, "%H:%M").time()
    #             test_drives = test_drives.filter(start_at__time=time_obj)

    #         # If both date and time are provided, combine the filters
    #         if date and time:
    #             future_time = datetime.combine(date, time)
    #             validation_result = is_time_available(future_time)

    #             if isinstance(validation_result, dict):
    #                 if "error" in validation_result:
    #                     return validation_result["error"]
    #                 return validation_result

    #             date_obj = datetime.fromisoformat(date).date()
    #             time_obj = datetime.strptime(time, "%H:%M").time()
    #             test_drives = test_drives.filter(
    #                 start_at__date=date_obj, start_at__time=time_obj
    #             )

    #         # If no events are found after filtering
    #         if not test_drives.exists():
    #             return "No test drives found for you with the given criteria."

    #         # If multiple events and ID is provided, fetch the selected test drive
    #         if selected_id:
    #             try:
    #                 test_drive = test_drives.get(id=selected_id)
    #             except TestDrive.DoesNotExist:
    #                 return f"No test drive found with ID {selected_id}."

    #         # If multiple events are found, list them
    #         if test_drives.count() > 1:
    #             available_events = "\n".join(
    #                 [
    #                     f"{td.id}: {td.calendar_event_name} on {td.start_at}"
    #                     for td in test_drives
    #                 ]
    #             )
    #             return f"Multiple test drives found. Please select one by ID to delete:\n{available_events}"

    #         # If only one event, proceed to update
    #         test_drive = test_drives.first()

    #         # Update the test drive details
    #         if new_date:
    #             test_drive.start_at = datetime.fromisoformat(new_date)
    #         if new_start_time:
    #             test_drive.start_at = test_drive.start_at.replace(
    #                 hour=int(new_start_time.split(":")[0]),
    #                 minute=int(new_start_time.split(":")[1]),
    #             )
    #         # if new_end_time:
    #         #     test_drive.end_at = test_drive.start_at.replace(
    #         #         hour=int(new_end_time.split(":")[0]),
    #         #         minute=int(new_end_time.split(":")[1]),
    #         #     )
    #         if new_event_name:
    #             test_drive.calendar_event_name = new_event_name

    #         test_drive.save()
    #         return (
    #             f"Test drive '{test_drive.calendar_event_name}' updated successfully."
    #         )

    #     except Dealer.DoesNotExist:
    #         return "Dealer not found."
    #     except Customer.DoesNotExist:
    #         return "Customer not found with the email, create customer."
    #     except Exception as e:
    #         return f"Error updating test drive: {str(e)}"


class DeleteTestDriveInput(BaseModel):
    """Inputs for deleting a test drive booking"""

    # user_email: str = Field(description="Email of the user")
    event_name: Optional[str] = Field(
        None, description="Event name (optional, used to find a test drive)"
    )
    date: Optional[str] = Field(
        None,
        description="Date in YYYY-MM-DD format (optional, used to find a test drive)",
    )
    time: Optional[str] = Field(
        None, description="Time in HH:MM format (optional, used to find a test drive)"
    )


class DeleteTestDriveTools(BaseTool):
    name: str = "delete_test_drive"  # Explicitly annotate the name field
    description: str = (
        "Delete a test drive booking by selecting an event via name or date/time."
    )
    args_schema: Type[BaseModel] = DeleteTestDriveInput
    dealer_id: Optional[str] = None
    email: Optional[str] = None

    def __init__(self, dealer_id: str, email: str, **kwargs):
        super().__init__(**kwargs)
        self.dealer_id = dealer_id
        self.email = email


    def _run(
        self,
        event_name: Optional[str] = None,
        date: Optional[str] = None,
        time: Optional[str] = None,
        selected_id: Optional[int] = None,
    ):
        try:
            customer = Customer.objects.get(email=self.email)
            dealer = Dealer.objects.get(id=self.dealer_id)
            test_drives = TestDrive.objects.filter(dealer=dealer, customer=customer)

            # Filter by event name if provided
            if event_name:
                test_drives = test_drives.filter(calendar_event_name__icontains=event_name)

            # Filter by date and time if provided
            if date and time:
                toronto_tz = pytz.timezone("America/Toronto")
                date_obj = datetime.fromisoformat(date).date()
                time_obj = datetime.strptime(time, "%H:%M").time()
                combined_datetime = toronto_tz.localize(datetime.combine(date_obj, time_obj))
                test_drives = test_drives.filter(start_at=combined_datetime)

            # If no events are found after filtering
            if not test_drives.exists():
                return f"No test drives found for {self.email} with the given criteria."

            # Handle multiple events
            if test_drives.count() > 1 and not selected_id:
                available_events = "\n".join(
                    [f"{td.id}: {td.calendar_event_name} on {td.start_at}" for td in test_drives]
                )
                return f"Multiple test drives found. Please select one by ID to delete:\n{available_events}"

            # If multiple events and ID is provided
            if selected_id:
                try:
                    test_drive = test_drives.get(id=selected_id)
                except TestDrive.DoesNotExist:
                    return f"No test drive found with ID {selected_id}."
            else:
                test_drive = test_drives.first()

            test_drive.delete()
            return f"Test drive with ID {test_drive.id} has been deleted successfully."

        except Customer.DoesNotExist:
            return f"User with email {self.email} not found."
        except Dealer.DoesNotExist:
            return "Dealer not found."
        except Exception as e:
            return f"Error deleting test drive: {str(e)}"

    # def _run(
    #     self,
    #     event_name: Optional[str] = None,
    #     date: Optional[str] = None,
    #     time: Optional[str] = None,
    #     selected_id: Optional[int] = None,
    # ):
    #     try:
    #         customer = Customer.objects.get(email=self.email)
    #         dealer = Dealer.objects.get(id=self.dealer_id)
    #         test_drives = TestDrive.objects.filter(dealer=dealer, customer=customer)

    #         # Filter by event name if provided
    #         if event_name:
    #             test_drives = test_drives.filter(
    #                 calendar_event_name__icontains=event_name
    #             )

    #         # Filter by date and time if provided
    #         if date and time:
    #             date_obj = datetime.fromisoformat(date).date()
    #             time_obj = datetime.strptime(time, "%H:%M").time()
    #             combined_datetime = datetime.combine(date_obj, time_obj)
    #             # Make the datetime UTC-aware
    #             aware_start = combined_datetime.replace(tzinfo=pytz.UTC)
    #             test_drives = test_drives.filter(start_at=aware_start)

    #         # If no events are found after filtering
    #         if not test_drives.exists():
    #             return f"No test drives found for {self.email} with the given criteria."

    #         # Handle multiple events
    #         if test_drives.count() > 1:
    #             available_events = "\n".join(
    #                 [
    #                     f"{td.id}: {td.calendar_event_name} on {td.start_at}"
    #                     for td in test_drives
    #                 ]
    #             )
    #             return f"Multiple test drives found. Please select one by ID to delete:\n{available_events}"

    #         # If multiple events and ID is provided
    #         if test_drives.count() > 1 and selected_id:
    #             try:
    #                 test_drive = test_drives.get(id=selected_id)
    #             except TestDrive.DoesNotExist:
    #                 return f"No test drive found with ID {selected_id}."
    #         else:
    #             test_drive = test_drives.first()

    #         print("Test Drive", test_drive)
    #         test_drive.delete()
    #         return f"Test drive with ID {test_drive.id} has been deleted successfully."

    #     except Customer.DoesNotExist:
    #         return f"User with email {self.email} not found."
    #     except Dealer.DoesNotExist:
    #         return "Dealer not found."
    #     except Exception as e:
    #         return f"Error deleting test drive: {str(e)}"
