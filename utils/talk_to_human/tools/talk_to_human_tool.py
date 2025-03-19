import re
from typing import Type, Optional
from pydantic import BaseModel, Field
from langchain.tools import BaseTool
from datetime import datetime, timedelta
from talk_to_human.models import CallLog, OfficeContacts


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
    message: str = Field(description="User message mentioning a preferred date and time for a call")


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
                    preferred_date = datetime.strptime(preferred_date_str, "%B %d").date()
                    preferred_date = preferred_date.replace(year=now.year)
                except ValueError:
                    preferred_date = now.date()
        else:
            preferred_date = now.date()

        if preferred_time_str:
            try:
                preferred_time = datetime.strptime(preferred_time_str,
                                                   "%I:%M %p" if ":" in preferred_time_str else "%I %p").time()
                if not (office_start <= preferred_time <= office_end):
                    preferred_date += timedelta(days=1)
            except ValueError:
                preferred_time = office_start  # Fallback to 9 AM if parsing fails
        else:
            return {"error": "No time specified"}

        scheduled_time = datetime.combine(preferred_date, preferred_time)
        return {
            "preferred_date": preferred_date.strftime("%Y-%m-%d"),
            "preferred_time": preferred_time.strftime("%I:%M %p"),
            "scheduled_chat_time": scheduled_time.strftime("%Y-%m-%d %I:%M %p")
        }


class UrgencyDetectionInput(BaseModel):
    message: str = Field(description="User message indicating urgency")


class UrgencyDetectionTool(BaseTool):
    name: str = "detect_call_urgency"
    description: str = "Detects the urgency level of a call request if explicitly stated."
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
    department: str = Field(description="Department name to fetch contact info")


class DepartmentContactTool(BaseTool):
    name: str = "get_department_contact"
    description: str = "Fetches the contact number of a specified department from the database."
    args_schema: Type[BaseModel] = DepartmentContactInput

    def _run(self, department: str):
        try:
            contact = OfficeContacts.objects.get(department_name__iexact=department)
            return {"department_contact": contact.phone_number}
        except OfficeContacts.DoesNotExist:
            return {"error": f"Department '{department}' not found in the database."}
        except Exception as e:
            return {"error": f"Failed to retrieve contact: {str(e)}"}


class ChatTimeTool(BaseTool):
    name: str = "get_current_chat_time"
    description: str = "Records the start time of the chat."

    def _run(self):
        return {"current_chat_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}


class LogCallInfoInput(BaseModel):
    phone_number: Optional[str] = Field(default="N/A")
    preferred_time: Optional[str] = Field(default="N/A")
    urgency: Optional[str] = Field(default="Normal")
    department: Optional[str] = Field(default="N/A")
    department_contact: Optional[str] = Field(default="N/A")
    scheduled_chat_time: Optional[str] = Field(default="N/A")


class LogCallInfoTool(BaseTool):
    name: str = "log_call_information"
    description: str = "Logs the final call information to the database."
    args_schema: Type[BaseModel] = LogCallInfoInput

    def _run(self, phone_number: str, preferred_time: str, urgency: str, department: str, department_contact: str,
             scheduled_chat_time: str):
        call_log = CallLog(
            phone_number=phone_number,
            preferred_time=preferred_time,
            urgency=urgency,
            department=department,
            department_contact=department_contact,
        )
        call_log.save()
        return {"status": f"Call information logged successfully with ID {call_log.id}."}






































# import re
# from typing import Type, Optional
# from pydantic import BaseModel, Field
# from langchain.tools import BaseTool
# from datetime import datetime, timedelta
# from django.conf import settings
# from technical_assistance.models import CallBooking  # Assuming shared models
# from talk_to_human.models import CallLog
#
# # Path to CSV file (optional, if you keep it for reference)
# CONTACT_CSV_PATH = os.path.join(settings.BASE_DIR, 'data', 'office_contact_info.csv')
#
#
# # 1. User Number Extraction Tool
# class NumberExtractionInput(BaseModel):
#     message: str = Field(description="User message containing a phone number")
#
#
# class NumberExtractionTool(BaseTool):
#     name: str = "extract_phone_number"
#     description: str = "Extracts a phone number from a user's message."
#     args_schema: Type[BaseModel] = NumberExtractionInput
#
#     def _run(self, message: str):
#         pattern = r"(?:\+\d{1,3})?[-.\s]?\(?\d{1,4}\)?[-.\s]?\d{1,4}[-.\s]?\d{1,9}"
#         match = re.search(pattern, message)
#         return {"phone_number": match.group() if match else "N/A"}
#
#
# # 2. Time Selection Tool
# class TimeSelectionInput(BaseModel):
#     message: str = Field(description="User message mentioning a preferred date and time for a call")
#
#
# class TimeSelectionTool(BaseTool):
#     name: str = "extract_preferable_time"
#     description: str = "Extracts the preferred call date and time, adjusting for office hours (9 AM - 6 PM)."
#     args_schema: Type[BaseModel] = TimeSelectionInput
#
#     def _run(self, message: str):
#         now = datetime.now()
#
#         time_pattern = r"(\d{1,2}:\d{2}\s?(AM|PM)?)"
#         date_pattern = r"\b(?:today|tomorrow|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|\b(?:\w+ \d{1,2}))\b"
#
#         time_match = re.search(time_pattern, message, re.IGNORECASE)
#         date_match = re.search(date_pattern, message, re.IGNORECASE)
#
#         preferred_time_str = time_match.group() if time_match else None
#         preferred_date_str = date_match.group() if date_match else None
#
#         office_start = datetime.strptime("09:00 AM", "%I:%M %p").time()
#         office_end = datetime.strptime("06:00 PM", "%I:%M %p").time()
#
#         if preferred_date_str:
#             preferred_date_str = preferred_date_str.lower()
#             if preferred_date_str == "today":
#                 preferred_date = now.date()
#             elif preferred_date_str == "tomorrow":
#                 preferred_date = now.date() + timedelta(days=1)
#             else:
#                 try:
#                     preferred_date = datetime.strptime(preferred_date_str, "%B %d").date()
#                     preferred_date = preferred_date.replace(year=now.year)
#                 except ValueError:
#                     preferred_date = now.date()
#         else:
#             preferred_date = now.date()
#
#         if preferred_time_str:
#             preferred_time = datetime.strptime(preferred_time_str, "%I:%M %p").time()
#             if not (office_start <= preferred_time <= office_end):
#                 preferred_date += timedelta(days=1)
#         else:
#             preferred_time = office_start  # Default to 9 AM
#
#         scheduled_time = datetime.combine(preferred_date, preferred_time)
#         return {
#             "preferred_date": preferred_date.strftime("%Y-%m-%d"),
#             "preferred_time": preferred_time.strftime("%I:%M %p"),
#             "scheduled_chat_time": scheduled_time.strftime("%Y-%m-%d %I:%M %p")
#         }
#
#
# # 3. Urgency Detection Tool
# class UrgencyDetectionInput(BaseModel):
#     message: str = Field(description="User message indicating urgency")
#
#
# class UrgencyDetectionTool(BaseTool):
#     name: str = "detect_call_urgency"
#     description: str = "Detects the urgency level of a call request."
#     args_schema: Type[BaseModel] = UrgencyDetectionInput
#
#     def _run(self, message: str):
#         urgent_keywords = ["urgent", "asap", "immediately", "right now", "emergency", "today"]
#         now = datetime.now()
#         is_urgent = any(keyword in message.lower() for keyword in urgent_keywords) or (9 <= now.hour <= 18)
#         return {"urgency": "High" if is_urgent else "Normal"}
#
#
# # 4. Service Call Tool
# class ServiceCallInput(BaseModel):
#     message: str = Field(description="User message describing the required service")
#
#
# class ServiceCallTool(BaseTool):
#     name: str = "ask_service_call"
#     description: str = "Records the service the user needs assistance with."
#     args_schema: Type[BaseModel] = ServiceCallInput
#
#     def _run(self, message: str):
#         return {"service_requested": message}
#
#
# # 5. Department Contact Tool
# class DepartmentContactInput(BaseModel):
#     department: str = Field(description="Department name to fetch contact info")
#
#
# class DepartmentContactTool(BaseTool):
#     name: str = "get_department_contact"
#     description: str = "Fetches the contact number of a specified department from a CSV."
#     args_schema: Type[BaseModel] = DepartmentContactInput
#
#     def _run(self, department: str):
#         if not os.path.exists(CONTACT_CSV_PATH):
#             return {"error": f"CSV file not found at {CONTACT_CSV_PATH}"}
#
#         contact_info = {}
#         with open(CONTACT_CSV_PATH, "r") as file:
#             reader = csv.reader(file)
#             next(reader)  # Skip header if exists
#             for row in reader:
#                 if len(row) >= 2:
#                     dept, phone = row[0], row[1]
#                     contact_info[dept.lower()] = phone
#
#         return {"department_contact": contact_info.get(department.lower(), "Department not found.")}
#
#
# # 6. Chat Time Tool
# class ChatTimeTool(BaseTool):
#     name: str = "get_current_chat_time"
#     description: str = "Records the start time of the chat."
#
#     def _run(self):
#         return {"current_chat_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
#
#
# # 7. Log Call Info Tool
# class LogCallInfoInput(BaseModel):
#     phone_number: Optional[str] = Field(default="N/A")
#     preferred_time: Optional[str] = Field(default="N/A")
#     urgency: Optional[str] = Field(default="Normal")
#     department: Optional[str] = Field(default="N/A")
#     department_contact: Optional[str] = Field(default="N/A")
#     scheduled_chat_time: Optional[str] = Field(default="N/A")
#
#
# class LogCallInfoTool(BaseTool):
#     name: str = "log_call_information"
#     description: str = "Logs the final call information to the database."
#     args_schema: Type[BaseModel] = LogCallInfoInput
#
#     def _run(self, phone_number: str, preferred_time: str, urgency: str, department: str, department_contact: str,
#              scheduled_chat_time: str):
#         call_log = CallLog(
#             phone_number=phone_number,
#             preferred_time=preferred_time,
#             urgency=urgency,
#             department=department,
#             department_contact=department_contact,
#         )
#         call_log.save()
#         return {"status": f"Call information logged successfully with ID {call_log.id}."}