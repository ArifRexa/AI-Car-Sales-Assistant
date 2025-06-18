from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes
from django.contrib.auth import get_user_model
from django.utils.encoding import force_str


User = get_user_model()


# def generate_onetime_user_token(user):
#     """
#     Generates a UID and one-time use token for the given user.
#     Can be used for email verification or password reset.
#     """
#     uid = urlsafe_base64_encode(force_bytes(user.pk))
#     token = PasswordResetTokenGenerator().make_token(user)
#     return uid, token


# def verify_onetime_user_token(uidb64, token):
#     try:
#         uid = force_str(urlsafe_base64_decode(uidb64))
#         user = User.objects.get(pk=uid)

#         is_valid = PasswordResetTokenGenerator().check_token(user, token)
#         return user if is_valid else None
#     except (TypeError, ValueError, OverflowError, User.DoesNotExist):
#         return None


class EmailVerificationTokenGenerator(PasswordResetTokenGenerator):
    def _make_hash_value(self, user, timestamp):
        return f"{user.pk}{timestamp}{user.is_verified}"

def generate_onetime_user_token(user):
    try:
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token_generator = EmailVerificationTokenGenerator()
        token = token_generator.make_token(user)
        return uid, token
    except Exception as e:
        print(f"Error generating token for user {user.pk}: {str(e)}")
        return None, None

def verify_onetime_user_token(uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
        token_generator = EmailVerificationTokenGenerator()
        is_valid = token_generator.check_token(user, token)
        print(f"Token verification for user {uid}: {'Valid' if is_valid else 'Invalid'}")
        return user if is_valid else None
    except (TypeError, ValueError, OverflowError, User.DoesNotExist) as e:
        print(f"Token verification error: {str(e)}")
        return None