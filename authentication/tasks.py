from celery import shared_task
from django.core.mail import send_mail
from django.template.loader import render_to_string
from config.settings import base as settings
import datetime
import logging

from utils.helper_functions import generate_onetime_user_token

logger = logging.getLogger(__name__)



@shared_task
def send_registration_email_verification_task(user_id):
    try:
        from authentication.models import User  # Import inside to avoid circular imports
        user = User.objects.get(id=user_id)
        
        subject = "Verify Your Email"
        uid, token = generate_onetime_user_token(user)
        verification_link = f"{settings.FRONTED_URL_PROTOCOL}{settings.FRONTED_URL}/verify-email?uid={uid}&token={token}"
        
        context = {
            "verification_link": verification_link,
            "user_email": user.email,
        }
        if user.name:
            context["user_name"] = user.name
        
        message = render_to_string(
            "email/registration_email_verification.html", context
        )
        plain_text_message = f"Hi,\n\nPlease verify your email by visiting the link below:\n{context['verification_link']}\n\nThanks!"
        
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
            f"Failed to send registration verification email to user_id {user_id} - Error: {str(e)}",
            exc_info=True,
        )
        raise Exception(f"Error sending registration verification email: {str(e)}")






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