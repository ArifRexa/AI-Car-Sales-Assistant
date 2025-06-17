# 🚗 **Vehicle Inventory Agent Executor**
from rest_framework.generics import ListAPIView
from . import models, serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.filters import SearchFilter


class NotificationListAPI(ListAPIView):
    serializer_class = serializers.NotificationSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [SearchFilter]
    search_fields = ["message", "notification_type"]

    def get_queryset(self):
        user = self.request.user
        if user.user_type == "admin":
            return (
                models.Notification.objects.filter(is_admin_notification=True)
                .prefetch_related("dealer", "dealer__user")
                .order_by("-created_at")
            )
        else:
            return (
                models.Notification.objects.filter(dealer__user=user)
                .prefetch_related("dealer", "dealer__user")
                .order_by("-created_at")
            )


class CurrentUserNotificationCount(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        user = request.user

        try:
            notification_count, created = (
                models.NotificationCount.objects.get_or_create(user=user)
            )
            return Response(
                {"total_count": notification_count.total_count},
                status=status.HTTP_200_OK,
            )

        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class MarkAllNotificationsReadAPI(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        """
        Marks all unread notifications as read for the authenticated user.
        Also resets the user's notification count to zero.
        """
        try:
            user = self.request.user
            notification_count_obj, created = (
                models.NotificationCount.objects.get_or_create(user=user)
            )
            if user.user_type == "admin":
                models.Notification.objects.filter(
                    is_admin_notification=True, is_read=False
                ).update(is_read=True)

            else:
                models.Notification.objects.filter(
                    dealer__user=user, is_read=False
                ).update(is_read=True)

            # Handle notification count
            notification_count_obj.total_count = 0
            notification_count_obj.save()

            return Response({"detail": "Success"}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
