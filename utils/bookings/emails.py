from django.template.loader import render_to_string
from django.core.mail import send_mail
from django.conf import settings
import logging


logger = logging.getLogger(__name__)


def send_test_drive_booking_confirmation(
    dealer_user_obj, customer, vehicle, dt_obj=None
):
    try:
        subject = "Test Drive Booking Information"

        context = {}
        if dt_obj:
            context["date"] = dt_obj.date
            context["time"] = dt_obj.time

        if customer.name:
            context["customer_name"] = customer.name
        location_parts = []

        # Dealer deatils
        if dealer_user_obj.city:
            location_parts.append(dealer_user_obj.city)
        if dealer_user_obj.county:
            location_parts.append(dealer_user_obj.county)

        if location_parts:
            context["location"] = ", ".join(location_parts)

        if dealer_user_obj.phone_number:
            context["phone_number"] = dealer_user_obj.phone_number
        else:
            context["phone_number"] = dealer_user_obj.email

        # vehicle details
        if vehicle and vehicle.model:
            context["vehicle_model"] = vehicle.model

        # Render the email template with context
        message = render_to_string("email/test_drive_booking.html", context)

        plain_text_message = "Hi,\n\nTest Drive Booked!\n\nThanks!"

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
            f"Failed to send test drive booking confirmation email to {getattr(customer, 'email', 'unknown')} - {str(e)}",
            exc_info=True,
        )
        raise Exception(f"Error sending test drive booking email: {str(e)}")
