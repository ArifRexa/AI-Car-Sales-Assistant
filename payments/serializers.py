from rest_framework import serializers
from djstripe.models import Product, Price, Subscription
# from . import models


# class VehicleItemOrderPaymentSerializer(serializers.ModelSerializer):
#     """Serializer for Vehicle Item Order Payment model"""

#     class Meta:
#         model = models.VehicleItemOrderPayment
#         fields = "__all__"


# PRICE_IDS = {
#     "basic_monthly": "price_1R6mPpPB9pbNYRr0wDTxN12X",
#     "enterprise_monthly": "price_1R6mPqPB9pbNYRr0yROgsOgA",
#     "executive_monthly": "price_1R6mPqPB9pbNYRr0QJ4V2dm0",
#     "basic_yearly": "price_1R6mPrPB9pbNYRr0hhSMLpEv",
#     "enterprise_yearly": "price_1R6mPsPB9pbNYRr0eBnC1Aqm",
#     "executive_yearly": "price_1R6mPsPB9pbNYRr0nqqLh6xo",
# }
# class SubscriptionSerializer(serializers.Serializer):
#     plan = serializers.ChoiceField(choices=[
#         ("basic_monthly", "Basic Monthly"),
#         ("enterprise_monthly", "Enterprise Monthly"),
#         ("executive_monthly", "Executive Assistant Monthly"),
#         ("basic_yearly", "Basic Yearly"),
#         ("enterprise_yearly", "Enterprise Yearly"),
#         ("executive_yearly", "Executive Assistant Yearly"),
#     ])
#     payment_method = serializers.CharField(max_length=100)
#     email = serializers.EmailField(default="customer@example.com")


# # class CheckoutSessionSerializer(serializers.Serializer):
# #     plan = serializers.ChoiceField(choices=list(PRICE_IDS.keys()))
# #     currency = serializers.CharField(default="usd")
# class CheckoutSessionSerializer(serializers.Serializer):
#     plan = serializers.ChoiceField(choices=list(PRICE_IDS.keys()))
#     currency = serializers.CharField()  # No default, will be set dynamically

#     def validate_currency(self, value):
#         # List of Stripe-supported currencies (partial example, expand as needed)
#         supported_currencies = ['usd', 'eur', 'gbp', 'cad', 'aud', 'jpy', 'inr']
#         if value.lower() not in supported_currencies:
#             raise serializers.ValidationError(f"Currency {value} is not supported by Stripe.")
#         return value.lower()


# class UpdateSubscriptionSerializer(serializers.Serializer):
#     subscription_id = serializers.CharField(max_length=100)
#     new_plan = serializers.ChoiceField(choices=list(PRICE_IDS.keys()))


class CreateSubscriptionSerializer(serializers.Serializer):
    price_id = serializers.CharField()
    success_url = serializers.URLField()
    cancel_url = serializers.URLField()


class UpdateSubscriptionSerializer(serializers.Serializer):
    new_price_id = serializers.CharField()


class PriceSerializer(serializers.ModelSerializer):
    convert_amount = serializers.SerializerMethodField()

    def get_convert_amount(self, obj):
        return round(obj.unit_amount / 100, 2)
    class Meta:
        model = Price
        fields = ["id", "nickname", "unit_amount", "convert_amount", "currency", "recurring"]


class ProductSerializer(serializers.ModelSerializer):
    prices = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = ["id", "name", "description", "prices"]

    def get_prices(self, obj):
        prices = Price.objects.filter(product=obj, active=True)
        return PriceSerializer(prices, many=True).data


class SubscriptionSerializer(serializers.ModelSerializer):
    product = ProductSerializer(source="plan.product")
    class Meta:
        model = Subscription
        fields = [
            "id",
            "product",
            "status",
            "current_period_start",
            "current_period_end",
            "cancel_at_period_end",
            "canceled_at",
        ]
