import os
from typing import Sequence

from dotenv import load_dotenv
from twilio.rest import Client

load_dotenv()

account_sid = os.environ["TWILIO_ACCOUNT_SID"]
auth_token = os.environ["TWILIO_AUTH_TOKEN"]
client = Client(account_sid, auth_token)


def get_available_phone_number(
    client: Client, country_code: str = "US"
) -> Sequence[str]:
    numbers = client.available_phone_numbers(country_code).local.list()
    return {number.phone_number for number in numbers}


def purchase_phone_number(request, client: Client, phone_number: str) -> None:
    voice_response_path = "incoming-call"
    voice_url = request.build_absolute_uri(voice_response_path)
    try:
        client.incoming_phone_numbers.create(phone_number=phone_number, voice_url=voice_url, voice_method="POST")
        return True
    except Exception as e:
        print(f"Error purchasing phone number: {e}")
        return False
