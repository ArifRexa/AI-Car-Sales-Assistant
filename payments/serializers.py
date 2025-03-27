# from rest_framework import serializers
# from . import models


# class VehicleItemOrderPaymentSerializer(serializers.ModelSerializer):
#     """Serializer for Vehicle Item Order Payment model"""

#     class Meta:
#         model = models.VehicleItemOrderPayment
#         fields = "__all__"


from rest_framework import serializers

class SubscriptionSerializer(serializers.Serializer):
    plan = serializers.ChoiceField(choices=[
        ("basic_monthly", "Basic Monthly"),
        ("enterprise_monthly", "Enterprise Monthly"),
        ("executive_monthly", "Executive Assistant Monthly"),
        ("basic_yearly", "Basic Yearly"),
        ("enterprise_yearly", "Enterprise Yearly"),
        ("executive_yearly", "Executive Assistant Yearly"),
    ])
    payment_method = serializers.CharField(max_length=100)
    email = serializers.EmailField(default="customer@example.com")