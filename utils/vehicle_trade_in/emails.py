from django.template.loader import render_to_string
from django.core.mail import send_mail
from django.conf import settings
import logging


logger = logging.getLogger(__name__)


def send_trade_in_request_booking_confirmation(
    customer,
    selected_vehicle,
    model_name,
    defects=None,
):
    try:
        subject = "Trade-in request Booking Information"

        context = {}

        if selected_vehicle:
            context["selected_vehicle"] = selected_vehicle.model

        if customer.name:
            context["customer_name"] = customer.name

        if model_name:
            context["model_name"] = model_name

        if defects:
            context["defects"] = defects

        # Render the email template with context
        message = render_to_string(
            "email/trade_in_request_booking_confirmation.html", context
        )

        plain_text_message = "Hi,\n\nTrade-in request Booked!\n\nThanks!"

        # Send email with HTML content
        send_mail(
            subject=subject,
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=[customer.email],
            fail_silently=False,
            # Pass HTML content
            message=plain_text_message,
            html_message=message,
        )
    except Exception as e:
        logger.error(
            f"Failed to send trade-in request booking confirmation email to {getattr(customer, 'email', 'unknown')} - {str(e)}",
            exc_info=True,
        )
        raise Exception(f"Error sending trade-in request booking email: {str(e)}")
