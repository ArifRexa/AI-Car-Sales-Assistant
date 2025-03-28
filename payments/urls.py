from django.urls import path
from .views import CreateSubscriptionView, CreateCheckoutSessionView, UpdateSubscriptionView, stripe_webhook

urlpatterns = [
    # path('payments/create-subscription/', CreateSubscriptionView.as_view(), name='create_subscription'),
    path('payments/create-checkout-session/', CreateCheckoutSessionView.as_view(), name='create_checkout_session'),
    path('payments/update-subscription/', UpdateSubscriptionView.as_view(), name='update_subscription'),
    path('payments/webhook/', stripe_webhook, name='stripe_webhook'),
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
