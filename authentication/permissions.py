from rest_framework.permissions import BasePermission

from authentication.models import Dealer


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
