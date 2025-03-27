from django.urls import path
from .views import CreateSubscriptionView

urlpatterns = [
    path('payments/create-subscription/', CreateSubscriptionView.as_view(), name='create_subscription'),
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
