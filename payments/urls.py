from django.urls import path, include

# from .views import CreateCheckoutSessionView, UpdateSubscriptionView, stripe_webhook
from . import views
from rest_framework.routers import DefaultRouter

router = DefaultRouter()

router.register(r"subscriptions", views.SubscriptionViewSets, basename="subscription")

urlpatterns = [
    # path('payments/create-subscription/', CreateSubscriptionView.as_view(), name='create_subscription'),
    # path('payments/create-checkout-session/', CreateCheckoutSessionView.as_view(), name='create_checkout_session'),
    # path('payments/update-subscription/', UpdateSubscriptionView.as_view(), name='update_subscription'),
    # path('payments/webhook/', stripe_webhook, name='stripe_webhook'),
    path("stripe/", include(router.urls), name="subscription"),
    # path(
    #     "stripe-subscription-webhook",
    #     stripe_subscription_webhook,
    #     name="stripe_subscription_webhook",
    # ),
]


# from django.urls import path
# from . import views

# urlpatterns = [
#     path(
#         "inventory-item-stripe-webhook/",
#         views.inventory_item_stripe_webhook,
#         name="car_sale_chat",
#     ),
# ]
