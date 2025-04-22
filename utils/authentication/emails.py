from django.template.loader import render_to_string
from django.core.mail import send_mail
from django.conf import settings
from utils.helper_functions import generate_onetime_user_token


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
        print(str(e))
        raise Exception(f"Error sending verification email: {str(e)}")
