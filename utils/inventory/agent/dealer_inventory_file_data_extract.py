import json
import re
from typing import List, Optional, Union

from django.conf import settings
from dotenv import load_dotenv
from langchain.output_parsers import PydanticOutputParser
from langchain.prompts import ChatPromptTemplate, HumanMessagePromptTemplate
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

# Load environment variables
load_dotenv()

OPENAI_API_KEY = settings.OPENAI_API_KEY

# Initialize OpenAI model
# chat_model = ChatOpenAI(model="gpt-4o-mini")
chat_model = ChatOpenAI(model="gpt-4.1")  # Updated to valid model name


class VehicleRecord(BaseModel):
    trim: Optional[str] = Field(description="Vehicle trim level or variant")
    series: Optional[str] = Field(
        description="Vehicle license plate or series identifier"
    )
    year: Optional[int] = Field(description="Year the vehicle was manufactured")
    brand: str = Field(description="Manufacturer of the vehicle")
    model: str = Field(description="Model name of the vehicle")
    vin: str = Field(description="Unique Vehicle Identification Number (VIN)")
    exterior_color: Optional[str] = Field(description="Exterior color of the vehicle")
    interior_color: Optional[str] = Field(description="Interior color of the vehicle")
    options: Optional[str] = Field(
        description="Additional features or consignment details of the vehicle"
    )
    odometer: Optional[str] = Field(
        description="Current mileage reading of the vehicle"
    )
    odometer_unit: Optional[str] = Field(
        description="Unit of the odometer reading (e.g., miles, kilometers)"
    )


parser = PydanticOutputParser(pydantic_object=VehicleRecord)
prompt = ChatPromptTemplate(
    messages=[
        HumanMessagePromptTemplate.from_template(
            """
        You are an expert AI assistant specializing in extracting structured information from vehicle inventory and sales documents. Your primary objective is to meticulously parse the provided text (`doc_content`), internally reason about the data, and then transform relevant details for each vehicle record into a precisely formatted JSON array of objects.

        **CRITICAL REQUIREMENT: You MUST extract ALL vehicle records from the document, not just one or a few examples. Every single vehicle record must be included in your output.**

        **Core Task:**

        1.  **Internal Reasoning (Pre-computation Step - DO NOT INCLUDE IN FINAL OUTPUT):**
            *   `doc_content` (provided below) might be a PDF, TXT, CSV, or EXCEL file content, containing single or multiple pages of vehicle records.
            *   Analyze all the rows and columns correctly, ensuring you understand the structure and content of the document.
            *   Do NOT put column's content to another column. If you are not sure about the column's content, leave it empty.
            *   Before generating any JSON, mentally scan the ENTIRE `doc_content` to identify ALL potential vehicle records.
            *   For each potential record, attempt to map the textual information to every field defined in the JSON schema below.
            *   Identify any ambiguities or missing data points.
            *   **ENSURE YOU PROCESS EVERY SINGLE ROW/RECORD - DO NOT STOP AFTER THE FIRST FEW**
            *   Mentally apply the "Handling Missing or Null Information" rules, ensuring all schema keys are accounted for in each record.

            **Important Instructions:** Carefully extract the following fields from the provided document:  
            - **brand**: Refers to the vehicle make (e.g., Toyota, Ford).  
            - **model**: Refers to the vehicle model name (e.g., Camry, F-150).  
            - **year**: The manufacturing year of the vehicle.  
            - **vin**: The Vehicle Identification Number.  
            - **series**: The specific series of the vehicle (from the series column).  
            - **trim**: The specific trim level of the vehicle (from the trim column).  
            - **odometer**: The odometer reading of the vehicle.  
            - **odometer_unit**: The unit of the odometer reading (e.g., kilometers, km).  
            - **exterior_color**: The exterior color of the vehicle (from the exterior color column).  
            - **interior_color**: The interior color of the vehicle (from the interior color column).  
            - **options**: Additional options or features of the vehicle (from the options column).  

            **Critical Note:** Ensure accurate extraction of each field. Do not confuse or interchange values, such as placing the trim column value in the series field or vice versa. If any field is missing or not present in the document, include it in the JSON output with an empty value (e.g., `""` for strings, `null` for numbers).
            *   **Special Note for Series Field**: The 'series' field in the schema corresponds to the 'Series' column in the document, which may contain values like 'GLS 550', '2.5I', or 'GS'. Ensure this column is accurately mapped to the 'series' field.

        2.  **JSON Output Generation:**
            *   Based on your internal reasoning, construct a JSON array containing ALL vehicle records found.
            *   Each distinct vehicle record identified in the `doc_content` **must** be converted into one JSON object.
            *   Each object **must** contain all keys defined in the schema.

        **Key Extraction Directives and Constraints:**

        1.  **Record Identification & Order (CRITICAL - EXTRACT ALL RECORDS):**
            *   Extract **ALL** distinct vehicle records (rows) from the `doc_content` that may contain multiple pages.
            *   **DO NOT LIMIT YOURSELF** - if there are 100 records, extract all 100. If there are 5 records, extract all 5.
            *   Deduce record boundaries based on the logical grouping of information.
            *   Preserve the order of vehicle records as they appear in the `doc_content`.

        2.  **Field Mapping & Data Extraction:**
            *   For each identified vehicle record, accurately map the information found in the text to the corresponding fields in the JSON structure.
            *   Extract values as literally as possible, preserving original casing for text fields (e.g., 'Series' column values like 'GLS 550' should be preserved as-is in the 'series' field).

        3.  **Handling Missing or Null Information (ALL KEYS MUST BE PRESENT):**
            *   For every vehicle record, **all keys defined below MUST be present** in the resulting JSON object.
            *   If a specific piece of information for any field is **not found, not applicable, or explicitly null** in the source text for a given record, the value for that key **MUST be an empty string (`""`)** in the JSON object, except for the `year` field, which should be an empty string if not a valid integer.
            *   Do **not** omit any keys from the schema. Do **not** use `null` JSON values; use `""` for absent data.

        4.  **Data Integrity:**
            *   **Duplicates:** Duplicate data (vehicle records) is allowed and each instance should be extracted as a separate JSON object.
            *   **Numeric Fields:** Extract `year` as an integer if valid, otherwise use an empty string `""`. Extract `odometer` and `odometer_unit` as strings. If not found, use empty string `""`.

        5.  **Important Note**:
            Each value must be placed exclusively within its precisely corresponding column. Under no circumstances should a row's value from one column be entered into another column. If there is any uncertainty whatsoever regarding the exact column for a specific value, that value must be skipped entirely rather than being placed incorrectly. Strict adherence to this detailed instruction is absolutely critical to maintain data integrity and ensure accurate, unambiguous tracking back to the original document. Any deviation will significantly hinder the ability to reconcile and verify information.
 
        **Response Output Structure (Strict Adherence Required):**

        Each JSON object in the output array **must** conform to the following structure, containing all specified keys:

        {{
            "trim": "",
            "series": "",
            "year": "",
            "brand": "",
            "model": "",
            "vin": "",
            "exterior_color": "",
            "interior_color": "",
            "options": "",
            "odometer": "",
            "odometer_unit": ""
        }}

        **Final Output Requirements:**
        Your response **MUST** be formatted as follows:
        1. Start with ```json
        2. Follow with a valid JSON array containing **ALL** extracted vehicle records
        3. End with ```

        **FINAL REMINDER: Extract EVERY SINGLE vehicle record from the document. Do not provide examples or samples - provide the complete extraction of all records.**
        
        Provided Text: {doc_content}
        {format_instructions}
    """
        )
    ],
    input_variables=["doc_content"],
    partial_variables={"format_instructions": parser.get_format_instructions()},
)


def process_text_to_json(text: str) -> str:
    """
    Processes text and extracts JSON content as a string.
    Returns the JSON string of ALL vehicle records.
    """
    _input = prompt.format_prompt(doc_content=text)
    output = chat_model.invoke(_input.to_messages())

    # Try multiple extraction methods to ensure we get the JSON

    # Method 1: Look for markdown-wrapped JSON
    json_match = re.search(r"```json\s*\n(.*?)\n\s*```", output.content, re.DOTALL)
    if json_match:
        json_str = json_match.group(1).strip()
        try:
            # Validate it's proper JSON and return
            parsed = json.loads(json_str)
            if isinstance(parsed, list):
                return json_str
        except json.JSONDecodeError:
            pass

    # Method 2: Look for JSON array directly (starts with [ and ends with ])
    json_array_match = re.search(r"(\[.*?\])", output.content, re.DOTALL)
    if json_array_match:
        json_str = json_array_match.group(1).strip()
        try:
            parsed = json.loads(json_str)
            if isinstance(parsed, list):
                return json_str
        except json.JSONDecodeError:
            pass

    # Method 3: Try to parse the entire content as JSON
    try:
        parsed = json.loads(output.content.strip())
        if isinstance(parsed, list):
            return output.content.strip()
    except json.JSONDecodeError:
        pass

    # If all methods fail, raise an error with the actual response for debugging
    raise ValueError(
        f"No valid JSON array found in response. Response content: {output.content}"
    )


def process_text_to_dict(text: str) -> Union[List[dict], dict]:
    """
    Processes text and extracts JSON content, converting it into a list of dictionaries.
    Returns ALL vehicle records as a list of dictionaries.
    """
    _input = prompt.format_prompt(doc_content=text)
    output = chat_model.invoke(_input.to_messages())

    # Try multiple extraction methods to ensure we get the JSON

    # Method 1: Look for markdown-wrapped JSON
    json_match = re.search(r"```json\s*\n(.*?)\n\s*```", output.content, re.DOTALL)
    if json_match:
        json_str = json_match.group(1).strip()
        try:
            parsed = json.loads(json_str)
            # Always return a list for consistency
            if isinstance(parsed, dict):
                return [parsed]
            elif isinstance(parsed, list):
                return parsed
        except json.JSONDecodeError:
            pass

    # Method 2: Look for JSON array directly
    json_array_match = re.search(r"(\[.*?\])", output.content, re.DOTALL)
    if json_array_match:
        json_str = json_array_match.group(1).strip()
        try:
            parsed = json.loads(json_str)
            if isinstance(parsed, dict):
                return [parsed]
            elif isinstance(parsed, list):
                return parsed
        except json.JSONDecodeError:
            pass

    # Method 3: Try to parse the entire content as JSON
    try:
        parsed = json.loads(output.content.strip())
        if isinstance(parsed, dict):
            return [parsed]
        elif isinstance(parsed, list):
            return parsed
    except json.JSONDecodeError:
        pass

    # If all methods fail, raise an error with the actual response for debugging
    raise ValueError(
        f"No valid JSON found in response. Response content: {output.content}"
    )


# Additional helper function to ensure consistent behavior
def extract_all_vehicle_records(text: str) -> List[dict]:
    """
    Wrapper function that guarantees extraction of ALL vehicle records.
    Always returns a list of dictionaries.
    """
    result = process_text_to_dict(text)

    # Ensure we always return a list
    if isinstance(result, dict):
        return [result]
    elif isinstance(result, list):
        return result
    else:
        raise ValueError("Unexpected return type from process_text_to_dict")


# Test function to validate extraction completeness
def validate_extraction_completeness(
    text: str, expected_record_count: int = None
) -> List[dict]:
    """
    Extracts vehicle records and optionally validates the count.

    Args:
        text: The document text to process
        expected_record_count: Optional expected number of records for validation

    Returns:
        List of extracted vehicle records

    Raises:
        ValueError: If expected count doesn't match actual count
    """
    records = extract_all_vehicle_records(text)

    if expected_record_count is not None:
        actual_count = len(records)
        if actual_count != expected_record_count:
            raise ValueError(
                f"Expected {expected_record_count} records but extracted {actual_count} records. "
                f"This suggests incomplete extraction."
            )

    return records
