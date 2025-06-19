from django.template.loader import render_to_string
from django.core.mail import send_mail
from django.conf import settings
import logging


logger = logging.getLogger(__name__)


def send_technical_visit_booking_confirmation(
    book_id,
    dealer_user_obj,
    customer,
    visit_reason,
    dt_obj=None,
):
    try:
        subject = "Technical Visit Booking Information"

        context = {
            "purpose": visit_reason,
            "reference_number": book_id,
        }
        if dt_obj:
            context["date"] = dt_obj.date
            context["time"] = dt_obj.time

        if customer.name:
            context["customer_name"] = customer.name

        # Dealer deatils
        location_parts = []

        if dealer_user_obj.city:
            location_parts.append(dealer_user_obj.city)
        if dealer_user_obj.county:
            location_parts.append(dealer_user_obj.county)

        if location_parts:
            context["location"] = ", ".join(location_parts)

        # Render the email template with context
        message = render_to_string(
            "email/technical_visit_booking_confirmation.html", context
        )

        plain_text_message = "Hi,\n Technical Visit Appointment Booked!\n\nThanks!"

        # Send email with HTML content
        send_mail(
            subject=subject,
            # Empty plain-text body (optional)
            # "Hello",
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=[customer.email],
            fail_silently=False,
            # Pass HTML content
            message=plain_text_message,
            html_message=message,
        )
    except Exception as e:
        logger.error(
            f"Failed to send technical assistant booking confirmation email to {getattr(customer, 'email', 'unknown')} - {str(e)}",
            exc_info=True,
        )
        raise Exception(f"Error sending talk to human booking email: {str(e)}")
