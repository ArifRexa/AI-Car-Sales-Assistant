import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from . import models
from rest_framework_simplejwt.authentication import JWTAuthentication


class NotificationConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        # Authenticate user from JWT token
        user = await self.get_user_from_jwt()

        self.scope["user"] = user

        # Validate authentication and determine group name
        group_name_result = await self.get_group_name(user)
        if not group_name_result:
            # logger.warning(
            #     f"Connection rejected for user {user.username if user and user.is_authenticated else 'anonymous'}: Invalid user or role"
            # )
            await self.accept()  # Accept briefly to send error
            await self.send(
                text_data=json.dumps(
                    {"error": "Authentication required or invalid role"}
                )
            )
            await self.close(code=4000)
            return

        self.group_name = group_name_result

        # Add to group
        try:
            await self.channel_layer.group_add(self.group_name, self.channel_name)
            # logger.info(
            #     f"User {user.username if user else 'anonymous'} connected to group {self.group_name}"
            # )
        except Exception as e:
            # logger.error(f"Error adding to group {self.group_name}: {e}")
            await self.close(code=4001)
            return

        await self.accept()
        print(self.group_name)

    async def disconnect(self, close_code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)
            # user = self.scope.get("user")
            # logger.info(
            #     f"User {user.username if user else 'anonymous'} disconnected from group {self.group_name} with code {close_code}"
            # )

    async def receive(self, text_data):
        pass

    async def send_notification(self, event):
        user = self.scope.get("user")
        notification = event["notification"]

        unread_count = await self.get_user_unread_notification_count(user)

        await self.send(
            text_data=json.dumps(
                {
                    "id": notification["id"],
                    "notification_type": notification["notification_type"],
                    "message": notification["message"],
                    "created_at": notification["created_at"],
                    "is_read": notification["is_read"],
                    "unread_count": unread_count,
                    # "content_object": notification.get(
                    #     "content_object", None
                    # ),  # Include content_object
                }
            )
        )

    @database_sync_to_async
    def get_user_from_jwt(self):
        query_string = self.scope.get("query_string", b"").decode()
        token = None
        for param in query_string.split("&"):
            if param.startswith("token="):
                token = param.split("=")[1]
                break

        if not token:
            return None

        try:
            jwt_auth = JWTAuthentication()
            validated_token = jwt_auth.get_validated_token(token)
            user = jwt_auth.get_user(validated_token)
            return user
        except Exception as e:
            # logger.error(f"JWT authentication error: {e}")
            return None

    @database_sync_to_async
    def get_group_name(self, user):
        if not user or not user.is_authenticated:
            return None
        if user.is_staff:
            return "admins"
        # Assume non-staff users are Dealers; adjust if needed
        return f"dealer_{user.id}"

    @database_sync_to_async
    def get_user_unread_notification_count(self, user):
        try:
            notification_count_obj = models.NotificationCount.objects.get(user=user)
            return int(notification_count_obj.total_count)
        except models.NotificationCount.DoesNotExist:
            return 0


def send_websocket_notification(notification):
    channel_layer = get_channel_layer()
    group_name = (
        "admins"
        if notification.notification_type
        in ["SUBSCRIPTION", "NEW_DEALER_REG", "SUPPORT_TICKET"]
        else f"dealer_{notification.dealer.user.id}"
    )
    # group_name = "admin"
    async_to_sync(channel_layer.group_send)(
        group_name,
        {
            "type": "send_notification",
            "notification": {
                "id": notification.id,
                "notification_type": notification.get_notification_type_display(),
                "message": notification.message,
                "created_at": notification.created_at.isoformat(),
                "is_read": notification.is_read,
            },
        },
    )
    # async_to_sync(channel_layer.group_send)(
    #     group_name,
    #     {
    #         "type": "send_notification",
    #         "notification": {
    #             "id": notification.id,
    #             "type": notification.notification_type,
    #             "message": notification.message,
    #             "created_at": notification.created_at.isoformat(),
    #         },
    #     },
    # )
