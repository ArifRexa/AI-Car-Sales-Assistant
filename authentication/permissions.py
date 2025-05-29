from rest_framework.permissions import BasePermission

from authentication.models import Dealer


# class IsDealer(BasePermission):
#     """
#     Permission Class to check a user is dealer or not
#     """

#     def has_permission(self, request, view):
#         return bool(
#             request.user
#             and request.user.is_authenticated
#             and request.user.user_type == "dealer"
#         )

class IsDealer(BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        try:
            return Dealer.objects.filter(user=request.user).exists()
        except Dealer.DoesNotExist:
            return False
# class HasSubscription(BasePermission):
#     """
#     Permission Class to check a dealer has subscription or not.
#     """
