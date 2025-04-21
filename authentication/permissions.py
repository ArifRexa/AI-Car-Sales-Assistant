from rest_framework.permissions import BasePermission


class IsDealer(BasePermission):
    """
    Permission Class to check a user is dealer or not
    """

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.user_type == "dealer"
        )


# class HasSubscription(BasePermission):
#     """
#     Permission Class to check a dealer has subscription or not.
#     """
