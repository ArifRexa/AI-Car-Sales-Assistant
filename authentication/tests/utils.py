# authentication/tests/utils.py
from django.db.models.signals import post_save
from functools import wraps

def disable_signals():
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            original_receivers = post_save.receivers
            post_save.receivers = []
            try:
                return func(*args, **kwargs)
            finally:
                post_save.receivers = original_receivers
        return wrapper
    return decorator