# from djstripe.event_handlers import djstripe_receiver
# from djstripe.models import Event, Subscription
# from notification.models import Notification


# @djstripe_receiver("customer.subscription.created")
# def handle_subscription_created(sender, **kwargs):
#     event: Event = kwargs.get("event")

#     subscription_id = event.data["object"].get("id")

#     if subscription_id:
#         try:
#             subscription = Subscription.objects.get(id=subscription_id)
#             user = subscription.customer.subscriber

#             if user:
#                 Notification.objects.create(
#                     notification_type="SUBSCRIPTION",
#                     message=f"New subscription purchased by {user.get_full_name() or user.email}",
#                     content_object=subscription,
#                     is_admin_notification=True,
#                 )

#                 print(f"✅ Notification created for subscription by {user}")

#         except Subscription.DoesNotExist:
#             print(f"Subscription with ID {subscription_id} not found.")
#         except Exception as e:
#             print(str(e))
