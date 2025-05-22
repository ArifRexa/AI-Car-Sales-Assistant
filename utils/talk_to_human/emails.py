from django.template.loader import render_to_string
from django.core.mail import send_mail
from django.conf import settings
import logging


logger = logging.getLogger(__name__)


def send_talk_to_human_booking_confirmation(customer, dt_obj=None):
    try:
        subject = "Talk To Human Booking Information"

        context = {}
        if dt_obj:
            context["date"] = dt_obj.date
            context["time"] = dt_obj.time

        if customer.name:
            context["customer_name"] = customer.name

        # Render the email template with context
        message = render_to_string(
            "email/talk_to_human_booking_confirmation.html", context
        )

        plain_text_message = "Hi,\nTalk To Human Appointment Drive Booked!\n\nThanks!"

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
            f"Failed to send talk to human booking confirmation email to {getattr(customer, 'email', 'unknown')} - {str(e)}",
            exc_info=True,
        )
        raise Exception(f"Error sending talk to human booking email: {str(e)}")
