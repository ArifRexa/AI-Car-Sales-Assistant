from typing import Type, Optional
import re
import json
import csv
import os
from pydantic import BaseModel, Field
from langchain.tools import BaseTool
from datetime import datetime, timedelta
import pandas as pd


# Utility function to log call details
LOG_FILE_CSV = "call_log.csv"
LOG_FILE_JSON = "call_log.json"

def log_call_details(data):
    """Logs call details to a CSV and JSON file."""
    csv_exists = os.path.exists(LOG_FILE_CSV)

    # Append data to CSV
    with open(LOG_FILE_CSV, mode="a", newline="") as file:
        writer = csv.writer(file)
        if not csv_exists:
            writer.writerow(["Phone Number", "Preferred Call Time", "Urgency", "Department", "Department Contact Number", "Chat Time"])
        writer.writerow([data.get("phone_number", ""), data.get("preferred_time", ""), data.get("urgency", ""), data.get("department", ""), data.get("department_contact", ""), data.get("scheduled_chat_time", "")])

    # Append data to JSON
    existing_data = []
    if os.path.exists(LOG_FILE_JSON):
        with open(LOG_FILE_JSON, "r") as file:
            try:
                existing_data = json.load(file)
            except json.JSONDecodeError:
                existing_data = []
    
    existing_data.append(data)
    with open(LOG_FILE_JSON, "w") as file:
        json.dump(existing_data, file, indent=4)


# 1. User Number Extraction Tool
class NumberExtractionInput(BaseModel):
    message: str = Field(description="User message containing a phone number")

class NumberExtractionTool(BaseTool):
    name: str = "extract_phone_number"
    description: str = "Extracts a phone number from a user's message."
    args_schema: Type[BaseModel] = NumberExtractionInput

    def _run(self, message: str):
        pattern = r"(?:\+\d{1,3})?[-.\s]?\(?\d{1,4}\)?[-.\s]?\d{1,4}[-.\s]?\d{1,9}"
        match = re.search(pattern, message)
        return {"phone_number": match.group() if match else "No phone number found."}


# 2. Improved Time Selection Tool with Date and Office Hours Logic
class TimeSelectionInput(BaseModel):
    message: str = Field(description="User message mentioning a preferred date and time for a call")

class TimeSelectionTool(BaseTool):
    name: str = "extract_preferable_time"
    description: str = "Extracts the preferred call date and time. If outside office hours (9 AM - 6 PM), schedules for the next working day."
    args_schema: Type[BaseModel] = TimeSelectionInput

    def _run(self, message: str):
        now = datetime.now()

        # Patterns for time and date recognition
        time_pattern = r"(\d{1,2}:\d{2}\s?(AM|PM)?)"
        date_pattern = r"\b(?:today|tomorrow|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|\b(?:\w+ \d{1,2}))\b"

        # Match time and date from user message
        time_match = re.search(time_pattern, message, re.IGNORECASE)
        date_match = re.search(date_pattern, message, re.IGNORECASE)

        preferred_time_str = time_match.group() if time_match else None
        preferred_date_str = date_match.group() if date_match else None

        # Office hours constraints (9 AM - 6 PM)
        office_start = datetime.strptime("09:00 AM", "%I:%M %p").time()
        office_end = datetime.strptime("06:00 PM", "%I:%M %p").time()

        # Determine preferred date
        if preferred_date_str:
            preferred_date_str = preferred_date_str.lower()

            if preferred_date_str == "today":
                preferred_date = now.date()
            elif preferred_date_str == "tomorrow":
                preferred_date = now.date() + timedelta(days=1)
            else:
                try:
                    preferred_date = datetime.strptime(preferred_date_str, "%B %d").date()
                    preferred_date = preferred_date.replace(year=now.year)  # Assume current year
                except ValueError:
                    preferred_date = now.date()  # Default to today if parsing fails

        else:
            preferred_date = now.date()  # Default to today if no date is provided

        # Determine preferred time
        if preferred_time_str:
            preferred_time = datetime.strptime(preferred_time_str, "%I:%M %p").time()

            # Adjust if outside office hours
            if not (office_start <= preferred_time <= office_end):
                preferred_date += timedelta(days=1)  # Move to next day

        else:
            return {
                "preferred_date": "No preferred date found.",
                "preferred_time": "No preferred time found.",
                "scheduled_chat_time": "No scheduled time."
            }

        # Format output
        return {
            "preferred_date": preferred_date.strftime("%Y-%m-%d"),
            "preferred_time": preferred_time.strftime("%I:%M %p"),
            "scheduled_chat_time": f"{preferred_date.strftime('%Y-%m-%d')} {preferred_time.strftime('%I:%M %p')}"
        }


# 3. Call Urgency Detection Tool (Includes Real-Time Consideration)
class UrgencyDetectionInput(BaseModel):
    message: str = Field(description="User message indicating urgency")

class UrgencyDetectionTool(BaseTool):
    name: str = "detect_call_urgency"
    description: str = "Detects the urgency level of a call request. "
    args_schema: Type[BaseModel] = UrgencyDetectionInput

    def _run(self, message: str):
        urgent_keywords = ["urgent", "asap", "immediately", "right now", "emergency","today"]
        now = datetime.now()
        is_urgent = any(keyword in message.lower() for keyword in urgent_keywords) or now.hour >= 9 and now.hour <= 18

        return {"urgency": "High" if is_urgent else "Normal"}


# 4. Ask for Required Service Call
class ServiceCallInput(BaseModel):
    message: str = Field(description="User message describing the required service")

class ServiceCallTool(BaseTool):
    name: str = "ask_service_call"
    description: str = "Asks the user which service they need for the call."
    args_schema: Type[BaseModel] = ServiceCallInput

    def _run(self, message: str):
        return {"service_requested": message}


# 5. Department Contact Retrieval Tool
class DepartmentContactInput(BaseModel):
    department: str = Field(description="Department name to fetch contact info")

class DepartmentContactTool(BaseTool):
    name: str = "get_department_contact"
    description: str = "Fetches the contact number of a specified department."
    args_schema: Type[BaseModel] = DepartmentContactInput

    def _run(self, department: str):
        file_path = "/home/monisha/Desktop/ai-sales-assistant/data/office_contact_info.csv"
        if not os.path.exists(file_path):
            return {"error": f"CSV file not found at {file_path}"}
        
        contact_info = {}
        with open(file_path, "r") as file:
            reader = csv.reader(file)
            for row in reader:
                if len(row) == 2:
                    dept, phone = row
                    contact_info[dept.lower()] = phone
        
        return {"department_contact": contact_info.get(department.lower(), "Department not found.")}




# 6. Current Chat Time Tool
class ChatTimeTool(BaseTool):
    name: str = "get_current_chat_time"
    description: str = "Retrieves the current date and time during the chat.Just record the starting time of the chat."

    def _run(self):
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return {"current_chat_time": current_time}


# 7. Log Final Call Information
class LogCallInfoInput(BaseModel):
    phone_number: Optional[str] = None
    preferred_time: Optional[str] = None
    urgency: Optional[str] = None
    department: Optional[str] = None
    department_contact: Optional[str] = None
    scheduled_chat_time: Optional[str] = None

class LogCallInfoTool(BaseTool):
    name: str = "log_call_information"
    description: str = "Logs the final call information to a CSV and JSON file."
    args_schema: Type[BaseModel] = LogCallInfoInput

    def _run(self, phone_number: str, preferred_time: str, urgency: str, department: str, department_contact: str, scheduled_chat_time: str):
        data = {
            "phone_number": phone_number,
            "preferred_time": preferred_time,
            "urgency": urgency,
            "department": department,
            "department_contact": department_contact,
            "scheduled_chat_time": scheduled_chat_time
        }
        log_call_details(data)
        return {"status": "Call information logged successfully."}



#----------------Added a CSV Reader---------------------#

# 🛠️ **Input Schema** to accept the file path (which will be hardcoded)
class CsvFilePathInput(BaseModel):
    file_path: str = Field(description="The path to the CSV file to read.")

# 🛠️ **CSV Reading Tool** - now hardcoded to read from the specific CSV file
class CsvReaderTool(BaseTool):
    name: str = "csv_reader_tool"
    description: str = "Reads data from a specific CSV file."
    args_schema: Type[BaseModel] = CsvFilePathInput

    def _run(self, file_path: str = "/home/monisha/Desktop/ai-sales-assistant-dj/office_contact_info.csv"):
        try:
            # The file path is hardcoded to this specific CSV
            file_path = "/home/monisha/Desktop/ai-sales-assistant-dj/office_contact_info.csv"

            # Check if the file exists
            if not os.path.exists(file_path):
                return [f"CSV file at path '{file_path}' not found."]

            # Read the CSV file from the provided path into a DataFrame
            df = pd.read_csv(file_path)
            
            # Convert the DataFrame to a list of dictionaries for easy access
            data = df.to_dict(orient='records')

            # If the file has no data, return an appropriate message
            if len(data) == 0:
                return ["No data available in this file."]
            
            # Return the data as a list of records
            return data
        
        except Exception as e:
            # Handle errors (like file not found or invalid CSV format)
            return [f"Error reading CSV file: {str(e)}"]

    async def _arun(self, file_path: str = "/home/monisha/Desktop/ai-sales-assistant-dj/office_contact_info.csv"):
        return self._run(file_path)