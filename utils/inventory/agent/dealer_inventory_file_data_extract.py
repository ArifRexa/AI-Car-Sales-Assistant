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
chat_model = ChatOpenAI(model="gpt-4o-mini")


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
    - Date **must** be formate as YYYY-MM-DD
    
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
