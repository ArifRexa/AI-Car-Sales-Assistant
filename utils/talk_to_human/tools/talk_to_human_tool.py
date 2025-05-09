# utils/talk_to_human/tools/talk_to_human_tool.py
import re
from typing import Type, Optional
from pydantic import BaseModel, Field
from langchain.tools import BaseTool
from datetime import datetime, timedelta
from authentication.models import User
from talk_to_human.models import TalkToHumanBookings, Department


class NumberExtractionInput(BaseModel):
    message: str = Field(description="User message containing a phone number")


class NumberExtractionTool(BaseTool):
    name: str = "extract_phone_number"
    description: str = "Extracts a phone number from a user's message."
    args_schema: Type[BaseModel] = NumberExtractionInput

    def _run(self, message: str):
        pattern = r"(?:\+\d{1,3})?[-.\s]?\(?\d{1,4}\)?[-.\s]?\d{1,4}[-.\s]?\d{1,9}"
        match = re.search(pattern, message)
        return {"phone_number": match.group() if match else "N/A"}


class TimeSelectionInput(BaseModel):
    message: str = Field(
        description="User message mentioning a preferred date and time for a call"
    )


class TimeSelectionTool(BaseTool):
    name: str = "extract_preferable_time"
    description: str = "Extracts the preferred call date and time, adjusting for office hours (9 AM - 6 PM)."
    args_schema: Type[BaseModel] = TimeSelectionInput

    def _run(self, message: str):
        now = datetime.now()
        time_pattern = r"(\d{1,2}(?::\d{2})?\s?(AM|PM|am|pm))"
        date_pattern = r"\b(?:today|tomorrow|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|\b(?:\w+ \d{1,2}))\b"

        time_match = re.search(time_pattern, message, re.IGNORECASE)
        date_match = re.search(date_pattern, message, re.IGNORECASE)

        preferred_time_str = time_match.group(1) if time_match else None
        preferred_date_str = date_match.group() if date_match else None

        office_start = datetime.strptime("09:00 AM", "%I:%M %p").time()
        office_end = datetime.strptime("06:00 PM", "%I:%M %p").time()

        if preferred_date_str:
            preferred_date_str = preferred_date_str.lower()
            if preferred_date_str == "today":
                preferred_date = now.date()
            elif preferred_date_str == "tomorrow":
                preferred_date = now.date() + timedelta(days=1)
            else:
                try:
                    preferred_date = datetime.strptime(
                        preferred_date_str, "%B %d"
                    ).date()
                    preferred_date = preferred_date.replace(year=now.year)
                except ValueError:
                    preferred_date = now.date()
        else:
            preferred_date = now.date()

        if preferred_time_str:
            try:
                preferred_time = datetime.strptime(
                    preferred_time_str,
                    "%I:%M %p" if ":" in preferred_time_str else "%I %p",
                ).time()
            except ValueError:
                preferred_time = office_start  # Fallback to 9 AM if parsing fails
        else:
            return {"error": "No time specified"}

        # Combine date and time into a full datetime object
        scheduled_time = datetime.combine(preferred_date, preferred_time)

        return {
            "preferred_date": preferred_date.strftime("%Y-%m-%d"),
            "preferred_time": preferred_time.strftime("%I:%M %p"),
            "scheduled_chat_time": scheduled_time.strftime(
                "%Y-%m-%d %H:%M:%S"
            ),  # Use 24-hour format for DB compatibility
        }


class ValidateCallTimeInput(BaseModel):
    scheduled_chat_time: str = Field(
        description="Scheduled call time in format 'YYYY-MM-DD HH:MM AM/PM'"
    )


class ValidateCallTimeTool(BaseTool):
    name: str = "validate_call_time"
    description: str = "Validates if the scheduled call time is in the future and within office hours (9 AM - 6 PM)."
    args_schema: Type[BaseModel] = ValidateCallTimeInput

    def _run(self, scheduled_chat_time: str):
        try:
            # Parse the scheduled time
            scheduled_time = datetime.strptime(scheduled_chat_time, "%Y-%m-%d %H:%M:%S")
            now = datetime.now()

            # Check if time is in the past
            if scheduled_time <= now:
                return {
                    "error": "The requested time has already passed. Please choose a future time."
                }

            # Check if time is within office hours (9 AM - 6 PM)
            office_start = datetime.strptime("09:00 AM", "%I:%M %p").time()
            office_end = datetime.strptime("06:00 PM", "%I:%M %p").time()
            scheduled_time_only = scheduled_time.time()

            if not (office_start <= scheduled_time_only <= office_end):
                return {
                    "error": "The requested time is outside office hours (9 AM - 6 PM). Please choose a time within office hours."
                }

            return {"status": "The requested time is valid."}
        except ValueError:
            return {
                "error": "Invalid time format. Please provide time in 'YYYY-MM-DD HH:MM:SS' format."
            }


class CheckDuplicateBookingInput(BaseModel):
    scheduled_chat_time: str = Field(
        description="Scheduled call time in format 'YYYY-MM-DD HH:MM AM/PM'"
    )


class CheckDuplicateBookingTool(BaseTool):
    name: str = "check_duplicate_booking"
    description: str = (
        "Checks if the scheduled call time is already booked by another user."
    )
    args_schema: Type[BaseModel] = CheckDuplicateBookingInput

    def _run(self, scheduled_chat_time: str):
        try:
            scheduled_time = datetime.strptime(scheduled_chat_time, "%Y-%m-%d %H:%M:%S")
            # Check if a TalkToHumanBookings exists with the same datetime
            existing_booking = TalkToHumanBookings.objects.filter(
                preferred_date_time=scheduled_time
            ).exists()
            if existing_booking:
                return {
                    "error": "This time slot is already booked. Please choose a different time."
                }
            return {"status": "The time slot is available."}
        except ValueError:
            return {
                "error": "Invalid time format. Please provide time in 'YYYY-MM-DD HH:MM:SS' format."
            }


class UrgencyDetectionInput(BaseModel):
    message: str = Field(description="User message indicating urgency")


class UrgencyDetectionTool(BaseTool):
    name: str = "detect_call_urgency"
    description: str = (
        "Detects the urgency level of a call request if explicitly stated."
    )
    args_schema: Type[BaseModel] = UrgencyDetectionInput

    def _run(self, message: str):
        urgent_keywords = ["urgent", "asap", "immediately", "right now", "emergency"]
        is_urgent = any(keyword in message.lower() for keyword in urgent_keywords)
        return {"urgency": "High" if is_urgent else "Not specified"}


class ServiceCallInput(BaseModel):
    message: str = Field(description="User message describing the required service")


class ServiceCallTool(BaseTool):
    name: str = "ask_service_call"
    description: str = "Records the service the user needs assistance with."
    args_schema: Type[BaseModel] = ServiceCallInput

    def _run(self, message: str):
        return {"service_requested": message}


class DepartmentContactInput(BaseModel):
    department: Optional[str] = Field(
        default=None,
        description="Department name to fetch contact info. Leave empty to list all departments for the specified dealer.",
    )
    query_type: str = Field(
        default="phone",
        description="Type of information to retrieve: 'phone', 'email', 'name', or 'all'",
    )
    dealer_id: Optional[int] = Field(
        default=None,
        description="ID of the dealer to filter departments. If provided, only departments for this dealer are returned.",
    )


class DepartmentContactTool(BaseTool):
    name: str = "get_department_contact"
    description: str = """
    Fetches contact information for a specified department or lists all departments for a given dealer.
    - If 'department' is provided, returns the requested info (phone, email, or both) for that department.
    - If 'department' is empty and query_type is 'name' or 'all', returns a list of department names or full contact details for the specified dealer.
    - If 'dealer_id' is provided, only departments associated with that dealer are returned.
    """
    args_schema: Type[BaseModel] = DepartmentContactInput

    def _run(
        self,
        department: Optional[str] = None,
        query_type: str = "phone",
        dealer_id: Optional[int] = None,
    ):
        print(
            f"DepartmentContactTool called with: department={department}, query_type={query_type}, dealer_id={dealer_id}"
        )
        try:
            if not department:  # Handle requests for all departments
                # Filter departments by dealer_id if provided
                if dealer_id:
                    departments = Department.objects.filter(
                        dealer__id=dealer_id
                    )  # Use dealer__id for ForeignKey
                    print(
                        f"Filtered departments for dealer ID {dealer_id}: {[d.department_name for d in departments]}"
                    )
                else:
                    departments = Department.objects.all()
                    print(
                        f"No dealer_id provided, fetching all departments: {[d.department_name for d in departments]}"
                    )

                if not departments:
                    return {
                        "error": f"No departments found for dealer ID {dealer_id if dealer_id else 'all dealers'}."
                    }

                if query_type == "name":
                    return {"departments": [d.department_name for d in departments]}
                elif query_type == "all":
                    return {
                        "departments": [
                            {
                                "name": d.department_name,
                                "phone": d.department_phone_number,
                                "email": d.department_email,
                            }
                            for d in departments
                        ]
                    }
                else:
                    return {
                        "error": "Please specify a department or set query_type to 'name' or 'all'."
                    }

            # Handle specific department query
            if dealer_id:
                contact = Department.objects.get(
                    department_name__iexact=department, dealer__id=dealer_id
                )
                print(f"Found department '{department}' for dealer ID {dealer_id}")
            else:
                contact = Department.objects.get(department_name__iexact=department)
                print(f"Found department '{department}' (no dealer_id filter)")

            if query_type == "phone":
                return {"department_contact": contact.department_phone_number}
            elif query_type == "email":
                return {"department_contact": contact.department_email}
            elif query_type == "all":
                return {
                    "department_contact": {
                        "name": contact.department_name,
                        "phone": contact.department_phone_number,
                        "email": contact.department_email,
                    }
                }
            else:
                return {
                    "error": f"Invalid query_type: {query_type}. Use 'phone', 'email', or 'all'."
                }
        except Department.DoesNotExist:
            return {
                "error": f"Department '{department}' not found for dealer ID {dealer_id if dealer_id else 'all dealers'}."
            }
        except Exception as e:
            return {"error": f"Failed to retrieve contact: {str(e)}"}


class ChatTimeTool(BaseTool):
    name: str = "get_current_chat_time"
    description: str = "Records the start time of the chat."

    def _run(self):
        return {"current_chat_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}


from authentication.models import Customer, Dealer, User


class LogCallInfoInput(BaseModel):
    customer_email: Optional[str] = Field(
        default=None, description="Email of the customer"
    )
    phone_number: Optional[str] = Field(default="N/A")
    preferred_time: Optional[str] = Field(
        default="N/A",
        description="User's preferred call time in 'YYYY-MM-DD HH:MM:SS' format",
    )
    urgency: Optional[str] = Field(default="Normal")
    department: Optional[str] = Field(default="N/A")
    department_contact: Optional[str] = Field(default="N/A")
    scheduled_chat_time: Optional[str] = Field(
        default="N/A",
        description="Current chat session time in 'YYYY-MM-DD HH:MM:SS' format",
    )
    dealer_id: Optional[int] = Field(default=None, description="ID of the dealer")


class LogCallInfoTool(BaseTool):
    name: str = "log_call_information"
    description: str = (
        "Logs the final call information to the database using customer email."
    )
    args_schema: Type[BaseModel] = LogCallInfoInput

    def _run(
        self,
        customer_email: Optional[str] = None,
        phone_number: Optional[str] = "N/A",
        preferred_time: Optional[str] = "N/A",
        urgency: Optional[str] = "Normal",
        department: Optional[str] = "N/A",
        department_contact: Optional[str] = "N/A",
        scheduled_chat_time: Optional[str] = "N/A",
        dealer_id: Optional[int] = None,
    ):
        try:
            # Parse the preferred_time into a datetime object for preferred_date_time
            preferred_date_time = None
            if preferred_time != "N/A":
                try:
                    preferred_date_time = datetime.strptime(
                        preferred_time, "%Y-%m-%d %H:%M:%S"
                    )
                except ValueError as e:
                    return {
                        "error": f"Invalid preferred_time format: {str(e)}. Expected 'YYYY-MM-DD HH:MM:SS'."
                    }

            call_log_data = {
                "preferred_date_time": preferred_date_time,
                "is_talked": False,
            }

            if customer_email:
                try:
                    customer = Customer.objects.get(email=customer_email)
                    call_log_data["customer"] = customer
                except Customer.DoesNotExist:
                    # Create a new Customer with the provided email
                    try:
                        customer = Customer.objects.create(
                            email=customer_email,
                            name="Unknown",  # Default name, can be updated later
                            phone_number=phone_number
                            if phone_number != "N/A"
                            else None,
                        )
                        call_log_data["customer"] = customer
                    except Exception as e:
                        return {
                            "error": f"Failed to create customer for email {customer_email}: {str(e)}"
                        }
            else:
                call_log_data["customer"] = None

            # Assign dealer if dealer_id is provided
            if dealer_id:
                try:
                    dealer = Dealer.objects.get(id=dealer_id)
                    call_log_data["dealer"] = dealer
                except Dealer.DoesNotExist:
                    return {"error": f"Dealer with ID {dealer_id} not found."}
            else:
                call_log_data["dealer"] = None

            # # Assign department if provided
            # if department != "N/A":
            #     try:
            #         dept = Department.objects.get(department_name__iexact=department, dealer__id=dealer_id)
            #         call_log_data["department"] = dept
            #     except Department.DoesNotExist:
            #         return {"error": f"Department '{department}' not found for dealer ID {dealer_id}."}
            # else:
            #     call_log_data["department"] = None
            # Assign department if provided and valid, otherwise set to None
            if department and department != "N/A":
                try:
                    dept = Department.objects.get(
                        department_name__iexact=department, dealer__id=dealer_id
                    )
                    call_log_data["department"] = dept
                except Department.DoesNotExist:
                    return {
                        "error": f"Department '{department}' not found for dealer ID {dealer_id}."
                    }
            else:
                call_log_data["department"] = None  # Allow booking without department

            call_log = TalkToHumanBookings(**call_log_data)
            call_log.save()
            return {
                "status": f"Call information logged successfully with ID {call_log.id}."
            }
        except Exception as e:
            return {"error": f"Failed to log call information: {str(e)}"}


class UpdateTalkToHumanBookingInput(BaseModel):
    booking_id: int = Field(description="ID of the talk to human booking to update")
    preferred_time: Optional[str] = Field(
        default=None,
        description="New preferred call time in 'YYYY-MM-DD HH:MM:SS' format",
    )
    department: Optional[str] = Field(
        default=None, description="New department name for the booking"
    )
    dealer_id: Optional[int] = Field(
        default=None, description="ID of the dealer to validate department"
    )


class UpdateTalkToHumanBookingTool(BaseTool):
    name: str = "update_talk_to_human_booking"
    description: str = (
        "Updates an existing talk to human booking in the TalkToHumanBookings model."
    )
    args_schema: Type[BaseModel] = UpdateTalkToHumanBookingInput

    def _run(
        self,
        booking_id: int,
        preferred_time: Optional[str] = None,
        department: Optional[str] = None,
        dealer_id: Optional[int] = None,
    ):
        try:
            try:
                booking = TalkToHumanBookings.objects.get(id=booking_id)
            except TalkToHumanBookings.DoesNotExist:
                return {"error": f"Booking with ID {booking_id} not found."}

            if preferred_time:
                try:
                    new_time = datetime.strptime(preferred_time, "%Y-%m-%d %H:%M:%S")
                    # Validate new time
                    now = datetime.now()
                    if new_time <= now:
                        return {
                            "error": "The new requested time has already passed. Please choose a future time."
                        }
                    office_start = datetime.strptime("09:00 AM", "%I:%M %p").time()
                    office_end = datetime.strptime("06:00 PM", "%I:%M %p").time()
                    if not (office_start <= new_time.time() <= office_end):
                        return {
                            "error": "The new requested time is outside office hours (9 AM - 6 PM). Please choose a time within office hours."
                        }
                    # Check for duplicate bookings
                    if (
                        TalkToHumanBookings.objects.filter(preferred_date_time=new_time)
                        .exclude(id=booking_id)
                        .exists()
                    ):
                        return {
                            "error": "This time slot is already booked. Please choose a different time."
                        }
                    booking.preferred_date_time = new_time
                except ValueError:
                    return {
                        "error": f"Invalid time format: {preferred_time}. Expected 'YYYY-MM-DD HH:MM:SS'."
                    }

            if department:
                if dealer_id:
                    try:
                        dept = Department.objects.get(
                            department_name__iexact=department, dealer__id=dealer_id
                        )
                        booking.department = dept
                    except Department.DoesNotExist:
                        return {
                            "error": f"Department '{department}' not found for dealer ID {dealer_id}."
                        }
                else:
                    return {
                        "error": "Dealer ID must be provided to validate the department."
                    }

            booking.save()
            return {
                "booking_id": booking.id,
                "message": f"Talk to human booking updated successfully for {booking.preferred_date_time.strftime('%Y-%m-%d %I:%M %p')}.",
            }

        except Exception as e:
            return {
                "error": f"Failed to update booking due to a technical issue: {str(e)}. Please try again."
            }


class DeleteTalkToHumanBookingInput(BaseModel):
    booking_id: int = Field(description="ID of the talk to human booking to delete")


class DeleteTalkToHumanBookingTool(BaseTool):
    name: str = "delete_talk_to_human_booking"
    description: str = (
        "Deletes an existing talk to human booking from the TalkToHumanBookings model."
    )
    args_schema: Type[BaseModel] = DeleteTalkToHumanBookingInput

    def _run(self, booking_id: int):
        try:
            try:
                booking = TalkToHumanBookings.objects.get(id=booking_id)
            except TalkToHumanBookings.DoesNotExist:
                return {"error": f"Booking with ID {booking_id} not found."}

            booking.delete()
            return {
                "message": f"Talk to human booking with ID {booking_id} deleted successfully."
            }

        except Exception as e:
            return {
                "error": f"Failed to delete booking due to a technical issue: {str(e)}. Please try again."
            }


class ShowAllTalkToHumanBookingToolInput(BaseModel):
    pass


class ShowAllTalkToHumanBookingTool(BaseTool):
    name: str = "Show_all_talk_to_human_or_call_booking"
    description: str = (
        "Shows all the talk to human or call appointment bookings details"
    )
    args_schema: Type[BaseModel] = ShowAllTalkToHumanBookingToolInput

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

        bookings = TalkToHumanBookings.objects.filter(
            dealer__id=self.dealer_id, customer__email=self.email
        ).values("id", "preferred_date_time", "department")
        if bookings:
            return bookings
        else:
            return "You have no previous call or talk to human bookings."
