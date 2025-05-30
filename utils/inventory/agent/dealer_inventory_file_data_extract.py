import os
import json
import re
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate, HumanMessagePromptTemplate
from langchain.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from django.conf import settings
from typing import Optional

# Load environment variables
load_dotenv()

OPENAI_API_KEY = settings.OPENAI_API_KEY

# Initialize OpenAI model
chat_model = ChatOpenAI(model="gpt-4.1-2025-04-14")


# Define structured output model
class VehicleRecord(BaseModel):
    # dealership_name: str = Field(description="Dealership name")
    # dealership_code: str = Field(description="Dealership Unique Indentifier")
    # dealer_address: str = Field(description="Dealer address")

    stock_id: Optional[str] = Field(description="Stock ID")
    plate_no: Optional[str] = Field(default=None, description="Vehicle plate number")

    year: Optional[int] = Field(description="Manufacturing year")
    brand: str = Field(description="Car brand")
    model: str = Field(description="Car model")
    vin: str = Field(description="Vehicle Identification Number (VIN)")
    date_in: Optional[str] = Field(description="Received Date in YYYY-MM-DD")
    date_out: Optional[str] = Field(
        default=None, description="Sell or removed Date in YYYY-MM-DD"
    )
    color: Optional[str] = Field(description="Car color")

    price: Optional[str] = Field(description="Price of the vehicle")
    consign: Optional[str] = Field(description="Cosign of the vehicle")
    odometer: Optional[str] = Field(description="Odometer of the vehicle")

    # sold_to_customer_name: str = Field(
    #     description="Name of the customer who bought the car"
    # )
    # customer_address: str = Field(description="Customer's address")
    # odometer: str = Field(description="Odometer reading")


parser = PydanticOutputParser(pydantic_object=VehicleRecord)

prompt = ChatPromptTemplate(
    messages=[
        HumanMessagePromptTemplate.from_template(
            """
    Extract structured information from the provided text and return it as a valid JSON object.

    - Extract all rows from the document.
    - If any row has a null value, **Must Remove key with null value** for the record.
    - Duplicate data is allowed.
    - Try to fetch the data according to the original PDF serialization.
    - Date **must** be formated as YYYY-MM-DD
    
    **Response Output Structure** - **Always** gives response in this same format. 
    ** Do not** change the structure of the response.
    {{
        "stock_id": "",
        "plate_no": "",
        "year": "",
        "brand": "",
        "model": "",
        "vin": "",
        "date_in": "YYYY-MM-DD",
        "date_out": "YYYY-MM-DD",
        "color": "",
        "price": "",   
        "consign": "",   
        "odometer": ""
    }}

    Provided Text: {doc_content}  
    {format_instructions}  
    """
        )
    ],
    input_variables=["doc_content"],
    partial_variables={"format_instructions": parser.get_format_instructions()},
)

# new prompt by mushfiq (30 may 2025)

    #         """
    #     You are an expert AI assistant specializing in extracting structured information from vehicle inventory and sales documents. Your primary objective is to meticulously parse the provided text (`doc_content`), internally reason about the data, and then transform relevant details for each vehicle record into a precisely formatted JSON array of objects.

    #     **Core Task:**

    #     1.  **Internal Reasoning (Pre-computation Step - DO NOT INCLUDE IN FINAL OUTPUT):**
    #         *   `doc_content` (provided below) might be a PDF, TXT, CSV, or EXCEL file content, containing single or multiple pages of vehicle records.
    #         *   Before generating any JSON, mentally (or as an internal thought process) scan the `doc_content` (provided below) to identify potential vehicle records.
    #         *   For each potential record, attempt to map the textual information to every field defined in the JSON schema below.
    #         *   Identify any ambiguities, missing data points, or data requiring format conversion (especially dates).
    #         *   Mentally apply the "Handling Missing or Null Information" and "Date Formatting" rules, ensuring all schema keys are accounted for in each record.
    #         *   This internal reasoning step is crucial for accuracy but **must not** appear in your final response.

    #     2.  **JSON Output Generation:**
    #         *   Based on your internal reasoning, construct a JSON array.
    #         *   Each distinct vehicle record identified in the `doc_content` **must** be converted into one JSON object. Each object **must** contain all keys defined in the schema, adhering *strictly* to the specified structure and rules for missing values.

    #     **Key Extraction Directives and Constraints (Apply during Internal Reasoning & JSON Generation):**

    #     1.  **Record Identification & Order:**
    #         *   Extract all distinct vehicle records (rows) from the `doc_content` that may contain multiple pages.
    #         *   Deduce record boundaries based on the logical grouping of information.
    #         *   Preserve the order of vehicle records as they appear in the `doc_content` (original PDF/TXT/CSV/EXCEL serialization). The order of JSON objects in the output array should reflect this.

    #     2.  **Field Mapping & Data Extraction:**
    #         *   For each identified vehicle record, accurately map the information found in the text to the corresponding fields in the JSON structure.
    #         *   Extract values as literally as possible, preserving original casing for text fields unless normalization is inherently implied by the field's nature.

    #     3.  **Handling Missing or Null Information (CRITICAL - ALL KEYS MUST BE PRESENT):**
    #         *   For every vehicle record, **all keys defined in the "Response Output Structure" below MUST be present** in the resulting JSON object.
    #         *   If a specific piece of information for any field (e.g., `color`, `vin`, `date_out`) is **not found, not applicable, or explicitly null** in the source text for a given record, the value for that key **MUST be an empty string (`""`)** in the JSON object.
    #         *   Do **not** omit any keys from the schema. Do **not** use `null` JSON values; use `""` for absent textual or numeric data.

    #     4.  **Date Formatting (MANDATORY):**
    #         *   All date fields (`date_in`, `date_out`) **MUST** be formatted as `YYYY-MM-DD` if a valid date is present.
    #         *   If a date in the source text is incomplete, ambiguous, cannot be reliably parsed into this exact format, or is simply not present, the value for that date key **MUST be an empty string (`""`)**. (Rule #3 also applies).

    #     5.  **Data Integrity:**
    #         *   **Duplicates:** Duplicate data (vehicle records) is allowed and each instance should be extracted as a separate JSON object.
    #         *   **Numeric Fields (`price`, `odometer`):** Extract these as strings, as defined in the schema. Include currency symbols or commas if they are part of the original textual representation of the value. If a numeric value is not found, its corresponding key should have an empty string `""` as its value.

    #     6.  **`consign` Field:**
    #         *   This field likely represents a consignment status (e.g., "Yes", "No", "True", "False", or a specific code). Extract the value as found. If not present, its value should be an empty string `""`.

    #     **Response Output Structure (Strict Adherence Required - NO DEVIATIONS):**

    #     Each JSON object in the output array **must** conform to the following structure, containing all specified keys. Do **not** add, remove, or rename keys from this defined structure. The final response **must** be *only* this JSON array.
    #     **VERY CRITICAL:** **DO NOT** include any additional text, explanations, or formatting outside of this JSON structure. Exclude ```json``, markdown, or any other formatting from the output. The output must be a single valid JSON array.
    #     {{
    #         "stock_id": "",
    #         "plate_no": "",
    #         "year": "",
    #         "brand": "",
    #         "model": "",
    #         "vin": "",
    #         "date_in": "YYYY-MM-DD",
    #         "date_out": "YYYY-MM-DD",
    #         "color": "",
    #         "price": "",
    #         "consign": "",
    #         "odometer": ""
    #     }}

    #     **Final Output (CRITICAL - JSON ONLY):**
    #     Your response **MUST** be a single, valid JSON array containing the extracted vehicle records.
    #     **ABSOLUTELY NO** introductory text, concluding remarks, explanations, apologies, or any characters whatsoever outside of the valid JSON array structure are permitted in the output. Do not wrap the JSON array in markdown code fences (like \`\`\`json) or any other formatting.
        
    #     Provided Text: {doc_content}
    #     {format_instructions}
    # """

def process_text_to_json(text: str) -> str:
    _input = prompt.format_prompt(doc_content=text)
    output = chat_model.invoke(_input.to_messages())

    json_match = re.search(r"```json\n(.*?)\n```", output.content, re.DOTALL)
    if json_match:
        return json_match.group(1)
    else:
        raise ValueError("No valid JSON found.")


def process_text_to_dict(text: str) -> dict:
    """
    Processes text and extracts JSON content, converting it into a dictionary.
    """
    _input = prompt.format_prompt(doc_content=text)
    output = chat_model.invoke(_input.to_messages())

    json_match = re.search(r"```json\n(.*?)\n```", output.content, re.DOTALL)
    if json_match:
        json_str = json_match.group(1)

        try:
            return json.loads(json_str)  # Convert JSON string to Python dictionary
        except json.JSONDecodeError:
            raise ValueError("Extracted text is not valid JSON.")
    else:
        raise ValueError("No valid JSON found.")
