from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes
from django.contrib.auth import get_user_model
from django.utils.encoding import force_str


User = get_user_model()


def generate_onetime_user_token(user):
    """
    Generates a UID and one-time use token for the given user.
    Can be used for email verification or password reset.
    """
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = PasswordResetTokenGenerator().make_token(user)
    return uid, token


def verify_onetime_user_token(uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)

        print(uid)
        print(user)

        is_valid = PasswordResetTokenGenerator().check_token(user, token)
        return user if is_valid else None
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        return None
