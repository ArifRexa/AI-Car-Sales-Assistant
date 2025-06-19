# utils/technical_assistance/tools/email.py
from django.conf import settings
from django.core.mail import send_mail

def send_call_booking_confirmation(user_email, event_name, start_time, dealer=None, visit_reason=None):
    """
    Sends a confirmation email for a successful call booking.

    Args:
        user_email (str): Recipient's email address.
        event_name (str): Name of the event (e.g., "Call Booking").
        start_time (str): Start time of the call in ISO format.
        dealer (str, optional): Name of the dealer (if applicable).
    """
    subject = f"Call Booking Confirmation: {event_name}"
    message = (
        f"Dear Customer,\n\n"
        f"Your call has been successfully booked!\n"
        f"Details:\n"
        f"- Event: {event_name}\n"
        f"- Date & Time: {start_time}\n"
        f"- Dealer: {dealer or 'Not specified'}\n\n"
        f"Visit Reason: {visit_reason or 'Not specified'}\n\n"
        f"Thank you for choosing us!\n"
        f"Best regards,\n"
        f"Your Technical Assistance Team"
    )
    from_email = settings.DEFAULT_FROM_EMAIL
    recipient_list = [user_email]

    try:
        send_mail(
            subject,
            message,
            from_email,
            recipient_list,
            fail_silently=False,
        )
        print(f"✅ Email sent to {user_email}")
    except Exception as e:
        print(f"❌ Failed to send email to {user_email}: {str(e)}")