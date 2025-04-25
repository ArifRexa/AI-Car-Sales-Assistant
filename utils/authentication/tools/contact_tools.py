from typing import Type, Optional
from pydantic import BaseModel, Field
from langchain.tools import BaseTool
from authentication.models import User, Customer


def load_contact_details(user_id):
    """Loads contact details from the database if available."""
    try:
        contact = User.objects.get(
            id=user_id
        )  # Ensure this matches your model's primary key field
        return {
            "name": contact.name,
            "email": contact.email,
            "phone_number": contact.phone_number,
            "street_address": contact.street_address,
            "zip_code": contact.zip_code,
            "city": contact.city,
            "state": contact.state,
            # "country": contact.country,
        }
    except User.DoesNotExist:
        return None


class CheckContactDetailsInput(BaseModel):
    pass  # No input required


class ContactDetailsInput(BaseModel):
    # name: str = Field(description="First name of the user")
    # email: str = Field(description="User's email address")
    phone_number: str = Field(description="User's phone number")
    street_address: str = Field(description="User's street address")
    zip_code: str = Field(description="User's zip code")
    city: str = Field(description="User's city")
    state: str = Field(description="User's state")


class CheckContactDetailsTool(BaseTool):
    name: str = "check_contact_details"
    description: str = (
        "Checks if user contact details exist and returns them if available."
    )
    args_schema: Type[BaseModel] = CheckContactDetailsInput
    user_id: Optional[int] = None

    def __init__(self, user_id: int, **kwargs):
        super().__init__(**kwargs)
        self.user_id = user_id

    def _run(self):
        if self.user_id == "default" or self.user_id == "None":
            return "Please Login first for process order and contact information"

        contact_details = load_contact_details(self.user_id)
        if contact_details:
            return (
                f"✅ **Existing Contact Details Found:**\n"
                f"👤 **Name:** {contact_details['name']}\n"
                f"📧 **Email:** {contact_details['email']}\n"
                f"📞 **Phone:** {contact_details['phone_number']}\n"
                f"🏠 **Street address:** {contact_details['street_address']}\n"
                f"📪 **Zip code:** {contact_details['zip_code']}\n"
                f"🌆 **City:** {contact_details['city']}\n"
                f"🌐 **State:** {contact_details['state']}\n"
                # f"{contact_details['user_city']}, {contact_details['user_state']} - {contact_details['user_zip_code']}\n"
                "Would you like to update any information? If so, specify the field(s) to update."
            )
        return "Please Login first for process order and contact information"


class CollectContactDetailsTool(BaseTool):
    name: str = "collect_contact_details"  # ✅ FIXED: Added explicit type annotation
    description: str = "Collects and saves user contact details if user logged in."
    args_schema: Type[BaseModel] = ContactDetailsInput
    user_id: Optional[int] = None

    def __init__(self, user_id: int, **kwargs):
        super().__init__(**kwargs)
        self.user_id = user_id

    def _run(
        self,
        # name: str,
        # email: str,
        phone_number: str,
        street_address: str,
        zip_code: str,
        city: str,
        state: str,
    ) -> str:
        if not self.user_id or self.user_id in ["default", "None"]:
            return (
                "Please log in first to process the order and save contact information."
            )

        try:
            user = User.objects.get(id=self.user_id)

            missing_fields = []
            if not phone_number and not user.phone_number:
                missing_fields.append("phone_number")
            if not street_address and not user.street_address:
                missing_fields.append("street_address")
            if not zip_code and not user.zip_code:
                missing_fields.append("zip_code")
            if not city and not user.city:
                missing_fields.append("city")
            if not state and not user.state:
                missing_fields.append("state")

            if missing_fields:
                return f"Please provide the following missing contact details: {', '.join(missing_fields)}"

            # Update user's contact details only if they are provided
            if phone_number:
                user.phone_number = phone_number
            if street_address:
                user.street_address = street_address
            if zip_code:
                user.zip_code = zip_code
            if city:
                user.city = city
            if state:
                user.state = state

            user.save()
            return "Contact details saved successfully!"

        except User.DoesNotExist:
            return "User not found. Please log in first."


# New Architecture tools for Customer Contact informations.


class CheckCustomerContactDetailsInput(BaseModel):
    pass  # No input required


class CustomerContactDetailsInput(BaseModel):
    name: str = Field(description="Name of the Customer")
    phone_number: str = Field(description="User's phone number")


class CheckCustomerContactDetails(BaseTool):
    name: str = "check_customer_contact_details"
    description: str = (
        "Checks if customer contact details exist and returns them if available."
    )
    args_schema: Type[BaseModel] = CheckCustomerContactDetailsInput
    email: Optional[str] = None

    def __init__(self, email: str, **kwargs):
        super().__init__(**kwargs)
        self.email = email

    def _run(self):
        if not self.email:
            return "No email found"

        user, created = Customer.objects.get_or_create(email=self.email)

        if user:
            return (
                f"✅ **Existing Contact Details Found:**\n"
                f"👤 **Name:** {user.name}\n"
                f"📧 **Email:** {user.email}\n"
                f"📞 **Phone:** {user.phone_number}\n"
                "Would you like to update any information? If so, specify the field(s) to update."
            )
        return "Collect customer contact details"


class CollectCustomerMissingContactDetailsTool(BaseTool):
    name: str = "collect_and_save_missing_contact_details"
    description: str = "Collect and save csutomer missing contact details."
    args_schema: Type[BaseModel] = CustomerContactDetailsInput
    email: Optional[str] = None

    def __init__(self, email: str, **kwargs):
        super().__init__(**kwargs)
        self.email = email

    def _run(
        self,
        name: str,
        # email: str,
        phone_number: str,
    ) -> str:
        if not self.email:
            return "No email found."

        user, created = Customer.objects.get_or_create(email=self.email)

        missing_fields = []
        if not phone_number and not user.phone_number:
            missing_fields.append("phone_number")
        if not name and not user.name:
            missing_fields.append("name")

        if missing_fields:
            return f"Please provide the following missing contact details: {', '.join(missing_fields)}"

        if phone_number:
            user.phone_number = phone_number
        if name:
            user.name = name

        user.save()
        return "Contact details saved successfully!"
