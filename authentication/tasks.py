from celery import shared_task
from django.core.mail import send_mail
from django.template.loader import render_to_string
from config.settings import base as settings
import datetime
import logging

logger = logging.getLogger(__name__)

@shared_task
def send_login_alert_email_task(user_id, device_info=None, ip=None):
    try:
        from authentication.models import User  # Import inside to avoid circular imports
        user = User.objects.get(id=user_id)
        
        subject = "New Login Detected"
        now = datetime.datetime.now()
        
        context = {
            "date": now.date,
            "time": now.time,
        }
        if user.name:
            context["user_name"] = user.name
        if device_info:
            context["device"] = device_info
        if ip:
            context["ip"] = ip
        
        reset_url = f"{settings.FRONTED_URL_PROTOCOL}{settings.FRONTED_URL}/forget-password"
        context["reset_url"] = reset_url
        
        message = render_to_string("email/login_alert.html", context)
        plain_text_message = "Hi,\nNew Login Detected!\n\nThanks!"
        
        send_mail(
            subject=subject,
            message=plain_text_message,
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=[user.email],
            fail_silently=False,
            html_message=message,
        )
    except Exception as e:
        logger.error(
            f"Failed to send login alert email to user_id {user_id} - Error: {str(e)}",
            exc_info=True,
        )
        raise Exception(f"Error sending login alert email: {str(e)}")