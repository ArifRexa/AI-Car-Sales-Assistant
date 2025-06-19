from django.template.loader import render_to_string
from django.core.mail import send_mail
from django.conf import settings
from utils.helper_functions import generate_onetime_user_token
import datetime
import logging


logger = logging.getLogger(__name__)


def send_registration_email_verification_mail(user):
    try:
        subject = "Verify Your Email"
        # TODO Generate token based on the user context
        uid, token = generate_onetime_user_token(user)

        verification_link = f"{settings.FRONTED_URL_PROTOCOL}{settings.FRONTED_URL}/verify-email?uid={uid}&token={token}"

        context = {
            "verification_link": verification_link,
            "user_email": user.email,
        }
        if user.name:
            context["user_name"] = user.name

        # Render the email template with context
        message = render_to_string(
            "email/registration_email_verification.html", context
        )

        plain_text_message = f"Hi,\n\nPlease verify your email by visiting the link below:\n{context['verification_link']}\n\nThanks!"

        # Send email with HTML content
        send_mail(
            subject=subject,
            # Empty plain-text body (optional)
            # "Hello",
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=[user.email],
            fail_silently=False,
            # Pass HTML content
            message=plain_text_message,
            html_message=message,
        )
    except Exception as e:
        print(str(e))
        raise Exception(f"Error sending verification email: {str(e)}")


def send_reset_password_link(user):
    try:
        subject = "Reset Password"
        # TODO Generate token based on the user context
        uid, token = generate_onetime_user_token(user)

        reset_link = f"{settings.FRONTED_URL_PROTOCOL}{settings.FRONTED_URL}/reset-password?uid={uid}&token={token}"

        context = {
            "reset_link": reset_link,
            "user_email": user.email,
        }
        if user.name:
            context["user_name"] = user.name

        # Render the email template with context
        message = render_to_string("email/reset_password_request.html", context)

        plain_text_message = f"Hi,\n\nReset your password by visiting the link below:\n{context['reset_link']}\n\nThanks!"

        # Send email with HTML content
        send_mail(
            subject=subject,
            # Empty plain-text body (optional)
            # "Hello",
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=[user.email],
            fail_silently=False,
            # Pass HTML content
            message=plain_text_message,
            html_message=message,
        )
    except Exception as e:
        logger.error(
            f"Failed to send verification email to {getattr(user, 'email', 'unknown')} - Error: {str(e)}",
            exc_info=True,
        )
        raise Exception(f"Error sending verification email: {str(e)}")


def send_reset_password_confirmation(user, user_agent=None):
    try:
        subject = "Reset Password Confirmation"
        # TODO Generate token based on the user context
        # uid, token = generate_onetime_user_token(user)

        # reset_link = f"{settings.FRONTED_URL_PROTOCOL}{settings.FRONTED_URL}/reset-password?uid={uid}&token={token}"

        context = {
            "date": datetime.date,
            "time": datetime.time,
        }
        if user.name:
            context["user_name"] = user.name
        location_parts = []

        if user.city:
            location_parts.append(user.city)
        if user.county:
            location_parts.append(user.county)

        if location_parts:
            context["location"] = ", ".join(location_parts)

        if user_agent:
            context["device"] = user_agent

        # Render the email template with context
        message = render_to_string("email/reset_password_confirmation.html", context)

        plain_text_message = "Hi,\n\nPassword Reset Successfully!\n\nThanks!"

        # Send email with HTML content
        send_mail(
            subject=subject,
            # Empty plain-text body (optional)
            # "Hello",
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=[user.email],
            fail_silently=False,
            # Pass HTML content
            message=plain_text_message,
            html_message=message,
        )
    except Exception as e:
        logger.error(
            f"Failed to send password reset email to {getattr(user, 'email', 'unknown')} - Error: {str(e)}",
            exc_info=True,
        )
        raise Exception(f"Error sending password reset confirmation email: {str(e)}")


def send_login_alert_email(user, device=None, ip=None):
    try:
        subject = "New Login Detected"

        now = datetime.datetime.now()

        context = {
            "date": now.date,
            "time": now.time,
        }
        if user.name:
            context["user_name"] = user.name

        if device:
            context["device"] = device

        if ip:
            context["ip"] = ip

        reset_url = (
            f"{settings.FRONTED_URL_PROTOCOL}{settings.FRONTED_URL}/forget-password"
        )
        context["reset_url"] = reset_url

        message = render_to_string("email/login_alert.html", context)

        plain_text_message = "Hi,\nNew Login Detected!\n\nThanks!"

        # Send email with HTML content
        send_mail(
            subject=subject,
            # Empty plain-text body (optional)
            # "Hello",
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=[user.email],
            fail_silently=False,
            # Pass HTML content
            message=plain_text_message,
            html_message=message,
        )

    except Exception as e:
        logger.error(
            f"Failed to send login alert email to {getattr(user, 'email', 'unknown')} - Error: {str(e)}",
            exc_info=True,
        )
        raise Exception(f"Error sending login alert email: {str(e)}")
