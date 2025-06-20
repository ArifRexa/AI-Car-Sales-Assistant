import logging
import os

from django.http import HttpRequest
from dotenv import load_dotenv
from geopy.geocoders import Nominatim
from twilio.rest import Client

load_dotenv()
logger = logging.getLogger(__name__)
client = Client(os.getenv("TWILIO_ACCOUNT_SID"), os.getenv("TWILIO_AUTH_TOKEN"))


def purchase_nearest_phone_number(
    latitude: float,
    longitude: float,
    request: HttpRequest = None,
    voice: str = "shimmer",
) -> str | None:
    """Reverse-geocode coordinates, get an available Twilio number in that country,
    purchase the first available one, and return it—or None on failure."""
    country = None
    # Step 1: reverse-geocode country code
    if latitude and longitude:
        geolocator = Nominatim(user_agent="teezai.com")
        coords = f"{latitude}, {longitude}"
        loc = geolocator.reverse(coords, exactly_one=True)
        if loc and loc.raw.get("address"):

            country = loc.raw["address"].get("country_code", "").upper()
        if not country:
            logger.info(
                "address and country code not found for coordinates and set country to US"
            )
    else:
        country = "US"

    # Step 2: fetch available local phone numbers in that country
    client = Client(os.getenv("TWILIO_ACCOUNT_SID"), os.getenv("TWILIO_AUTH_TOKEN"))
    available = client.available_phone_numbers(country).local.list(limit=1)
    if not available:
        logger.info(f"No available phone numbers in {country}. Falling back to US.")
        available = client.available_phone_numbers("US").local.list(limit=1)

    number = available[0].phone_number

    # Step 3: purchase the number
    host = request.build_absolute_uri("/") if request else os.environ.get("BASE_URL")
    voice_url = f"{host}api/incoming-call?voice={voice}"
    try:
        client.incoming_phone_numbers.create(
            phone_number=number, voice_url=voice_url, voice_method="POST"
        )
        return number
    except Exception as e:
        logger.error(
            f"Error purchasing phone number: {e}, function name: {purchase_nearest_phone_number.__name__}"
        )
        return None
