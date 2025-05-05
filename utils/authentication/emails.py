from django.template.loader import render_to_string
from django.core.mail import send_mail
from django.conf import settings
from utils.helper_functions import generate_onetime_user_token
import datetime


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
        print(str(e))
        raise Exception(f"Error sending password reset confirmation email: {str(e)}")


def send_test_drive_booking_confirmation(dealer_user_obj, customer, vehicle, dt_obj):
    try:
        subject = "Test Drive Booking Information"
        # TODO Generate token based on the user context
        # uid, token = generate_onetime_user_token(user)

        # reset_link = f"{settings.FRONTED_URL_PROTOCOL}{settings.FRONTED_URL}/reset-password?uid={uid}&token={token}"

        context = {
            "date": dt_obj.date,
            "time": dt_obj.time,
        }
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
        raise Exception(f"Error sending test drive booking email: {str(e)}")
