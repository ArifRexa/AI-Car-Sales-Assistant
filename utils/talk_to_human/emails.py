from django.template.loader import render_to_string
from django.core.mail import send_mail
from django.conf import settings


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

        plain_text_message = "Hi,\n\Talk To Human Appointment Drive Booked!\n\nThanks!"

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
        print(str(e))
        raise Exception(f"Error sending talk to human booking email: {str(e)}")
