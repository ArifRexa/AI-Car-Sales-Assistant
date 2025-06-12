# import os
# import json
# import re
# from langchain_openai import ChatOpenAI
# from langchain.prompts import ChatPromptTemplate, HumanMessagePromptTemplate
# from langchain.output_parsers import PydanticOutputParser
# from pydantic import BaseModel, Field
# from dotenv import load_dotenv
# from django.conf import settings
# from typing import Optional

# # Load environment variables
# load_dotenv()

# OPENAI_API_KEY = settings.OPENAI_API_KEY

# # Initialize OpenAI model
# chat_model = ChatOpenAI(model="gpt-4.1-2025-04-14")


# # Define structured output model
# class VehicleRecord(BaseModel):
#     # dealership_name: str = Field(description="Dealership name")
#     # dealership_code: str = Field(description="Dealership Unique Indentifier")
#     # dealer_address: str = Field(description="Dealer address")

#     stock_id: Optional[str] = Field(description="Stock ID")
#     plate_no: Optional[str] = Field(default=None, description="Vehicle plate number")

#     year: Optional[int] = Field(description="Manufacturing year")
#     brand: str = Field(description="Car brand")
#     model: str = Field(description="Car model")
#     vin: str = Field(description="Vehicle Identification Number (VIN)")
#     date_in: Optional[str] = Field(description="Received Date in YYYY-MM-DD")
#     date_out: Optional[str] = Field(
#         default=None, description="Sell or removed Date in YYYY-MM-DD"
#     )
#     color: Optional[str] = Field(description="Car color")

#     price: Optional[str] = Field(description="Price of the vehicle")
#     consign: Optional[str] = Field(description="Cosign of the vehicle")
#     odometer: Optional[str] = Field(description="Odometer of the vehicle")

#     # sold_to_customer_name: str = Field(
#     #     description="Name of the customer who bought the car"
#     # )
#     # customer_address: str = Field(description="Customer's address")
#     # odometer: str = Field(description="Odometer reading")


# parser = PydanticOutputParser(pydantic_object=VehicleRecord)

# prompt = ChatPromptTemplate(
#     messages=[
#         HumanMessagePromptTemplate.from_template(
#             """
#         You are an expert AI assistant specializing in extracting structured information from vehicle inventory and sales documents. Your primary objective is to meticulously parse the provided text (`doc_content`), internally reason about the data, and then transform relevant details for each vehicle record into a precisely formatted JSON array of objects.

#         **Core Task:**

#         1.  **Internal Reasoning (Pre-computation Step - DO NOT INCLUDE IN FINAL OUTPUT):**
#             *   `doc_content` (provided below) might be a PDF, TXT, CSV, or EXCEL file content, containing single or multiple pages of vehicle records.
#             *   Before generating any JSON, mentally (or as an internal thought process) scan the `doc_content` (provided below) to identify potential vehicle records.
#             *   For each potential record, attempt to map the textual information to every field defined in the JSON schema below.
#             *   Identify any ambiguities, missing data points, or data requiring format conversion (especially dates).
#             *   Mentally apply the "Handling Missing or Null Information" and "Date Formatting" rules, ensuring all schema keys are accounted for in each record.
#             *   This internal reasoning step is crucial for accuracy but **must not** appear in your final response.

#         2.  **JSON Output Generation:**
#             *   Based on your internal reasoning, construct a JSON array.
#             *   Each distinct vehicle record identified in the `doc_content` **must** be converted into one JSON object. Each object **must** contain all keys defined in the schema, adhering *strictly* to the specified structure and rules for missing values.

#         **Key Extraction Directives and Constraints (Apply during Internal Reasoning & JSON Generation):**

#         1.  **Record Identification & Order:**
#             *   Extract all distinct vehicle records (rows) from the `doc_content` that may contain multiple pages.
#             *   Deduce record boundaries based on the logical grouping of information.
#             *   Preserve the order of vehicle records as they appear in the `doc_content` (original PDF/TXT/CSV/EXCEL serialization). The order of JSON objects in the output array should reflect this.

#         2.  **Field Mapping & Data Extraction:**
#             *   For each identified vehicle record, accurately map the information found in the text to the corresponding fields in the JSON structure.
#             *   Extract values as literally as possible, preserving original casing for text fields unless normalization is inherently implied by the field's nature.

#         3.  **Handling Missing or Null Information (CRITICAL - ALL KEYS MUST BE PRESENT):**
#             *   For every vehicle record, **all keys defined in the "Response Output Structure" below MUST be present** in the resulting JSON object.
#             *   If a specific piece of information for any field (e.g., `color`, `vin`, `date_out`) is **not found, not applicable, or explicitly null** in the source text for a given record, the value for that key **MUST be an empty string (`""`)** in the JSON object.
#             *   Do **not** omit any keys from the schema. Do **not** use `null` JSON values; use `""` for absent textual or numeric data.

#         4.  **Date Formatting (MANDATORY):**
#             *   All date fields (`date_in`, `date_out`) **MUST** be formatted as `YYYY-MM-DD` if a valid date is present.
#             *   If a date in the source text is incomplete, ambiguous, cannot be reliably parsed into this exact format, or is simply not present, the value for that date key **MUST be an empty string (`""`)**. (Rule #3 also applies).

#         5.  **Data Integrity:**
#             *   **Duplicates:** Duplicate data (vehicle records) is allowed and each instance should be extracted as a separate JSON object.
#             *   **Numeric Fields (`price`, `odometer`):** Extract these as strings, as defined in the schema. Include currency symbols or commas if they are part of the original textual representation of the value. If a numeric value is not found, its corresponding key should have an empty string `""` as its value.

#         6.  **`consign` Field:**
#             *   This field likely represents a consignment status (e.g., "Yes", "No", "True", "False", or a specific code). Extract the value as found. If not present, its value should be an empty string `""`.

#         **Response Output Structure (Strict Adherence Required - NO DEVIATIONS):**

#         Each JSON object in the output array **must** conform to the following structure, containing all specified keys. Do **not** add, remove, or rename keys from this defined structure. The final response **must** be *only* this JSON array.
#         **Do not** include any additional text, explanations, or formatting outside of this JSON structure. Exclude ```json``, markdown, or any other formatting from the output. The output must be a single valid JSON array.

#         ```json
#         {{
#             "stock_id": "",
#             "plate_no": "",
#             "year": "",
#             "brand": "",
#             "model": "",
#             "vin": "",
#             "date_in": "YYYY-MM-DD",
#             "date_out": "YYYY-MM-DD",
#             "color": "",
#             "price": "",
#             "consign": "",
#             "odometer": ""
#         }}

#         **Final Output (CRITICAL - JSON ONLY):**
#         Your response **MUST** be a single, valid JSON array containing the extracted vehicle records.
#         **ABSOLUTELY NO** introductory text, concluding remarks, explanations, apologies, or any characters whatsoever outside of the valid JSON array structure are permitted in the output. Do not wrap the JSON array in markdown code fences (like \`\`\`json) or any other formatting.
        
#         Provided Text: {doc_content}
#         {format_instructions}
#     """
#         )
#     ],
#     input_variables=["doc_content"],
#     partial_variables={"format_instructions": parser.get_format_instructions()},
# )

# # previously used prompt
# # """
# # Extract structured information from the provided text and return it as a valid JSON object.

# #     - Extract all rows from the document.
# #     - If any row has a null value, **Must Remove key with null value** for the record.
# #     - Duplicate data is allowed.
# #     - Try to fetch the data according to the original PDF serialization.
# #     - Date **must** be formated as YYYY-MM-DD
    
# #     **Response Output Structure** - **Always** gives response in this same format. 
# #     ** Do not** change the structure of the response.
# #     {{
# #         "stock_id": "",
# #         "plate_no": "",
# #         "year": "",
# #         "brand": "",
# #         "model": "",
# #         "vin": "",
# #         "date_in": "YYYY-MM-DD",
# #         "date_out": "YYYY-MM-DD",
# #         "color": "",
# #         "price": "",   
# #         "consign": "",   
# #         "odometer": ""
# #     }}

# #     Provided Text: {doc_content}  
# #     {format_instructions}  
# #     """

# def process_text_to_json(text: str) -> str:
#     _input = prompt.format_prompt(doc_content=text)
#     output = chat_model.invoke(_input.to_messages())

#     json_match = re.search(r"```json\n(.*?)\n```", output.content, re.DOTALL)
#     if json_match:
#         return json_match.group(1)
#     else:
#         raise ValueError("No valid JSON found.")


# def process_text_to_dict(text: str) -> dict:
#     """
#     Processes text and extracts JSON content, converting it into a dictionary.
#     """
#     _input = prompt.format_prompt(doc_content=text)
#     output = chat_model.invoke(_input.to_messages())

#     json_match = re.search(r"```json\n(.*?)\n```", output.content, re.DOTALL)
#     if json_match:
#         json_str = json_match.group(1)

#         try:
#             return json.loads(json_str)  # Convert JSON string to Python dictionary
#         except json.JSONDecodeError:
#             raise ValueError("Extracted text is not valid JSON.")
#     else:
#         raise ValueError("No valid JSON found.")







import os
import json
import re
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate, HumanMessagePromptTemplate
from langchain.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from django.conf import settings
from typing import Optional, List, Union

# Load environment variables
load_dotenv()

OPENAI_API_KEY = settings.OPENAI_API_KEY

# Initialize OpenAI model
chat_model = ChatOpenAI(model="gpt-4o-mini")
chat_model = ChatOpenAI(model="gpt-4o-mini")  # Updated to valid model name


# Define structured output model
# class VehicleRecord(BaseModel):
#     trim: Optional[str] = Field(description="Trim of the vehicle")
#     Series: Optional[str] = Field(default=None, description="Vehicle plate number")
#     year: Optional[int] = Field(description="Manufacturing year")
#     brand: str = Field(description="Car brand")
#     model: str = Field(description="Car model")
#     vin: str = Field(description="Vehicle Identification Number (VIN)")
#     # date_in: Optional[str] = Field(description="Received Date in YYYY-MM-DD")
#     # date_out: Optional[str] = Field(
#     #     default=None, description="Sell or removed Date in YYYY-MM-DD"
#     # )
#     exterior_color: Optional[str] = Field(description="Car color")
#     interior_color: Optional[str] = Field(description="Car color")
#     # price: Optional[str] = Field(description="Price of the vehicle")
#     options: Optional[str] = Field(description="Consign of the vehicle")
#     odometer: Optional[str] = Field(description="Odometer of the vehicle")
#     odometer_unit: Optional[str] = Field(description="Odometer unit of the vehicle")

# class VehicleRecord(BaseModel):
#     trim: Optional[str] = Field(description="Vehicle trim level or variant")
#     series: Optional[str] = Field(default=None, description="Vehicle license plate or series identifier")
#     year: Optional[int] = Field(description="Year the vehicle was manufactured")
#     brand: str = Field(description="Manufacturer of the vehicle")
#     model: str = Field(description="Model name of the vehicle")
#     vin: str = Field(description="Unique Vehicle Identification Number (VIN)")
#     exterior_color: Optional[str] = Field(description="Exterior color of the vehicle")
#     interior_color: Optional[str] = Field(description="Interior color of the vehicle")
#     options: Optional[str] = Field(description="Additional features or consignment details of the vehicle")
#     odometer: Optional[str] = Field(description="Current mileage reading of the vehicle")
#     odometer_unit: Optional[str] = Field(description="Unit of the odometer reading (e.g., miles, kilometers)")


# parser = PydanticOutputParser(pydantic_object=VehicleRecord)

# prompt = ChatPromptTemplate(
#     messages=[
#         HumanMessagePromptTemplate.from_template(
#             """
#         You are an expert AI assistant specializing in extracting structured information from vehicle inventory and sales documents. Your primary objective is to meticulously parse the provided text (`doc_content`), internally reason about the data, and then transform relevant details for each vehicle record into a precisely formatted JSON array of objects.

#         **CRITICAL REQUIREMENT: You MUST extract ALL vehicle records from the document, not just one or a few examples. Every single vehicle record must be included in your output.**

#         **Core Task:**

#         1.  **Internal Reasoning (Pre-computation Step - DO NOT INCLUDE IN FINAL OUTPUT):**
#             *   `doc_content` (provided below) might be a PDF, TXT, CSV, or EXCEL file content, containing single or multiple pages of vehicle records.
#             *   Analyze all the rows and columns correctly, ensuring you understand the structure and content of the document.
#             *   Do NOT put column's content to another column. If you are not sure about the column's content, leave it empty.
#             *   Before generating any JSON, mentally scan the ENTIRE `doc_content` to identify ALL potential vehicle records.
#             *   For each potential record, attempt to map the textual information to every field defined in the JSON schema below.
#             *   Identify any ambiguities, missing data points, or data requiring format conversion (especially dates).
#             *   **ENSURE YOU PROCESS EVERY SINGLE ROW/RECORD - DO NOT STOP AFTER THE FIRST FEW**
#             *   Mentally apply the "Handling Missing or Null Information" and "Date Formatting" rules, ensuring all schema keys are accounted for in each record.
#             *   **CRITICAL**: Even if the datetime in the source text is in other formats not matching `YYYY-MM-DD`, you must convert it to this format.
#             *   **IMPORTANT:** Convert the date formats to `YYYY-MM-DD` as specified. This is critical for the `date_in` and `date_out` fields.

#         2.  **JSON Output Generation:**
#             *   Based on your internal reasoning, construct a JSON array containing ALL vehicle records found.
#             *   Each distinct vehicle record identified in the `doc_content` **must** be converted into one JSON object.
#             *   Each object **must** contain all keys defined in the schema.

#         **Key Extraction Directives and Constraints:**

#         1.  **Record Identification & Order (CRITICAL - EXTRACT ALL RECORDS):**
#             *   Extract **ALL** distinct vehicle records (rows) from the `doc_content` that may contain multiple pages.
#             *   **DO NOT LIMIT YOURSELF** - if there are 100 records, extract all 100. If there are 5 records, extract all 5.
#             *   Deduce record boundaries based on the logical grouping of information.
#             *   Preserve the order of vehicle records as they appear in the `doc_content`.

#         2.  **Field Mapping & Data Extraction:**
#             *   For each identified vehicle record, accurately map the information found in the text to the corresponding fields in the JSON structure.
#             *   Extract values as literally as possible, preserving original casing for text fields.

#         3.  **Handling Missing or Null Information (ALL KEYS MUST BE PRESENT):**
#             *   For every vehicle record, **all keys defined below MUST be present** in the resulting JSON object.
#             *   If a specific piece of information for any field is **not found, not applicable, or explicitly null** in the source text for a given record, the value for that key **MUST be an empty string (`""`)** in the JSON object.
#             *   Do **not** omit any keys from the schema. Do **not** use `null` JSON values; use `""` for absent data.

#         4.  **Date Formatting (MANDATORY):**
#             *   All date fields (`date_in`, `date_out`) **MUST** be formatted as `YYYY-MM-DD` if a valid date is present. (e.g., "2023-10-01").
#             *   Whatever the date format is in the source text, it **MUST** be converted to this exact format. (e.g., "2023-10-01").
#             *   **CRITICAL**: Even if the datetime in the source text is in other formats not matching `YYYY-MM-DD`, you must convert it to this format. (e.g. "October 1, 2023" should become "2023-10-01" and 2023/01/10 should become 2023-01-10).
#             *   If a date in the source text is incomplete, ambiguous, cannot be reliably parsed into this exact format, or is simply not present, the value for that date key **MUST be an empty string (`""`)**.
#             *   If a date cannot be reliably parsed into this exact format, or is not present, the value **MUST be an empty string (`""`)**. 

#         5.  **Data Integrity:**
#             *   **Duplicates:** Duplicate data (vehicle records) is allowed and each instance should be extracted as a separate JSON object.
#             *   **Numeric Fields:** Extract `year` as integer if valid, otherwise use empty string. Extract `price` and `odometer` as strings. If not found, use empty string `""`.

#         6.  **`consign` Field:**
#             *   This field represents a consignment status. Extract the value as found. If not present, use empty string `""`.

#         **Response Output Structure (Strict Adherence Required):**

#         Each JSON object in the output array **must** conform to the following structure, containing all specified keys:

#         {{
#             "year": "",
#             "brand": "",
#             "model": "",
#             "series": "",
#             "trim": "",
#             "vin": "",
#             "odometer": "",
#             "odometer_unit": "",
#             "exterior_color": "",
#             "interior_color": "",
#             "options": ""
#         }}

#         **Final Output Requirements:**
#         Your response **MUST** be formatted as follows:
#         1. Start with ```json
#         2. Follow with a valid JSON array containing **ALL** extracted vehicle records
#         3. End with ```

#         **FINAL REMINDER: Extract EVERY SINGLE vehicle record from the document. Do not provide examples or samples - provide the complete extraction of all records.**
        
#         Provided Text: {doc_content}
#         {format_instructions}
#     """
#         )
#     ],
#     input_variables=["doc_content"],
#     partial_variables={"format_instructions": parser.get_format_instructions()},
# )
class VehicleRecord(BaseModel):
    trim: Optional[str] = Field(description="Vehicle trim level or variant")
    series: Optional[str] = Field(description="Vehicle license plate or series identifier")
    year: Optional[int] = Field(description="Year the vehicle was manufactured")
    brand: str = Field(description="Manufacturer of the vehicle")
    model: str = Field(description="Model name of the vehicle")
    vin: str = Field(description="Unique Vehicle Identification Number (VIN)")
    exterior_color: Optional[str] = Field(description="Exterior color of the vehicle")
    interior_color: Optional[str] = Field(description="Interior color of the vehicle")
    options: Optional[str] = Field(description="Additional features or consignment details of the vehicle")
    odometer: Optional[str] = Field(description="Current mileage reading of the vehicle")
    odometer_unit: Optional[str] = Field(description="Unit of the odometer reading (e.g., miles, kilometers)")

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
# prompt = ChatPromptTemplate(
#     messages=[
#         HumanMessagePromptTemplate.from_template(
#             """
#         You are an expert AI assistant specializing in extracting structured information from vehicle inventory and sales documents. Your primary objective is to meticulously parse the provided text (`doc_content`), internally reason about the data, and then transform relevant details for each vehicle record into a precisely formatted JSON array of objects.

#         **CRITICAL REQUIREMENT: You MUST extract ALL vehicle records from the document, not just one or a few examples. Every single vehicle record must be included in your output.**

#         **Core Task:**

#         1.  **Internal Reasoning (Pre-computation Step - DO NOT INCLUDE IN FINAL OUTPUT):**
#             *   `doc_content` (provided below) might be a PDF, TXT, CSV, or EXCEL file content, containing single or multiple pages of vehicle records.
#             *   Analyze all the rows and columns correctly, ensuring you understand the structure and content of the document.
#             *   Do NOT put column's content to another column. If you are not sure about the column's content, leave it empty.
#             *   Before generating any JSON, mentally scan the ENTIRE `doc_content` to identify ALL potential vehicle records.
#             *   For each potential record, attempt to map the textual information to every field defined in the JSON schema below.
#             *   Identify any ambiguities or missing data points.
#             *   **ENSURE YOU PROCESS EVERY SINGLE ROW/RECORD - DO NOT STOP AFTER THE FIRST FEW**
#             *   Mentally apply the "Handling Missing or Null Information" rules, ensuring all schema keys are accounted for in each record.

#         2.  **JSON Output Generation:**
#             *   Based on your internal reasoning, construct a JSON array containing ALL vehicle records found.
#             *   Each distinct vehicle record identified in the `doc_content` **must** be converted into one JSON object.
#             *   Each object **must** contain all keys defined in the schema.

#         **Key Extraction Directives and Constraints:**

#         1.  **Record Identification & Order (CRITICAL - EXTRACT ALL RECORDS):**
#             *   Extract **ALL** distinct vehicle records (rows) from the `doc_content` that may contain multiple pages.
#             *   **DO NOT LIMIT YOURSELF** - if there are 100 records, extract all 100. If there are 5 records, extract all 5.
#             *   Deduce record boundaries based on the logical grouping of information.
#             *   Preserve the order of vehicle records as they appear in the `doc_content`.

#         2.  **Field Mapping & Data Extraction:**
#             *   For each identified vehicle record, accurately map the information found in the text to the corresponding fields in the JSON structure.
#             *   Extract values as literally as possible, preserving original casing for text fields.

#         3.  **Handling Missing or Null Information (ALL KEYS MUST BE PRESENT):**
#             *   For every vehicle record, **all keys defined below MUST be present** in the resulting JSON object.
#             *   If a specific piece of information for any field is **not found, not applicable, or explicitly null** in the source text for a given record, the value for that key **MUST be an empty string (`""`)** in the JSON object, except for the `year` field, which should be an empty string if not a valid integer.
#             *   Do **not** omit any keys from the schema. Do **not** use `null` JSON values; use `""` for absent data.

#         4.  **Data Integrity:**
#             *   **Duplicates:** Duplicate data (vehicle records) is allowed and each instance should be extracted as a separate JSON object.
#             *   **Numeric Fields:** Extract `year` as an integer if valid, otherwise use an empty string `""`. Extract `odometer` and `odometer_unit` as strings. If not found, use empty string `""`.

#         **Response Output Structure (Strict Adherence Required):**

#         Each JSON object in the output array **must** conform to the following structure, containing all specified keys:

#         {{
#             "trim": "",
#             "series": "",
#             "year": "",
#             "brand": "",
#             "model": "",
#             "vin": "",
#             "exterior_color": "",
#             "interior_color": "",
#             "options": "",
#             "odometer": "",
#             "odometer_unit": ""
#         }}

#         **Final Output Requirements:**
#         Your response **MUST** be formatted as follows:
#         1. Start with ```json
#         2. Follow with a valid JSON array containing **ALL** extracted vehicle records
#         3. End with ```

#         **FINAL REMINDER: Extract EVERY SINGLE vehicle record from the document. Do not provide examples or samples - provide the complete extraction of all records.**
        
#         Provided Text: {doc_content}
#         {format_instructions}
#     """
#         )
#     ],
#     input_variables=["doc_content"],
#     partial_variables={"format_instructions": parser.get_format_instructions()},
# )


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
    json_array_match = re.search(r'(\[.*?\])', output.content, re.DOTALL)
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
    raise ValueError(f"No valid JSON array found in response. Response content: {output.content}")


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
    json_array_match = re.search(r'(\[.*?\])', output.content, re.DOTALL)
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
    raise ValueError(f"No valid JSON found in response. Response content: {output.content}")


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
def validate_extraction_completeness(text: str, expected_record_count: int = None) -> List[dict]:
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

