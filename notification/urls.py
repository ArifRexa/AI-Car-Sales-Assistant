from . import views
from django.urls import path

urlpatterns = [
    # path(
    #     "v1/get-contact",
    #     views.AutomatedNotificationConfigurationContactDetailsAPI.as_view(),
    #     name="get_contact",
    # ),
    # path(
    #     "v1/automated-notification-configuration",
    #     views.AutomatedNotificationConfigurationAPI.as_view(),
    #     name="automated_notification_configuration",
    # ),
    path("v1/notifications", views.NotificationListAPI.as_view(), name="notifications"),
    path(
        "v1/notifications/mark-all-read",
        views.MarkAllNotificationsReadAPI.as_view(),
        name="mark_all_notifications_read",
    ),
    path(
        "v1/notifications/unread-count",
        views.CurrentUserNotificationCount.as_view(),
        name="notification_count",
    ),
]
