from rest_framework import serializers
from vehicle_trade_in.models import ContactDetails, TradeInRequest

# class TradeInChatRequestSerializer(serializers.Serializer):
#     message = serializers.CharField(required=True, help_text="The message from the user.")

# class TradeInChatResponseSerializer(serializers.Serializer):
#     response = serializers.CharField(help_text="The assistant's response to the message.")

# class ContactDetailsSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = ContactDetails
#         fields = ['session_id', 'first_name', 'last_name', 'email', 'phone_number', 'street_address', 'zip_code', 'city', 'state', 'created_at']




# class TradeInChatRequestSerializer(serializers.Serializer):
#     message = serializers.CharField(required=True, help_text="The message from the user.")

# class TradeInChatResponseSerializer(serializers.Serializer):
#     response = serializers.CharField(help_text="The assistant's response to the message.")

# class TradeInRequestSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = TradeInRequest
#         fields = [
#             'session_id', 'first_name', 'last_name', 'email', 'phone_number',
#             'street_address', 'zip_code', 'city', 'state', 'dealership_name',
#             'dealership_address', 'model_name', 'manufacturing_date', 'buying_date',
#             'defects', 'purchase_price', 'created_at'
#         ]

class TradeInChatRequestSerializer(serializers.Serializer):
    message = serializers.CharField(required=True, help_text="The message from the user.")

class TradeInChatResponseSerializer(serializers.Serializer):
    response = serializers.CharField(help_text="The assistant's response to the message.")

class TradeInRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = TradeInRequest
        fields = [
            'session_id', 'first_name', 'last_name', 'email', 'phone_number',
            'street_address', 'zip_code', 'city', 'state', 'dealership_name',
            'dealership_address', 'model_name', 'manufacturing_date', 'buying_date',
            'defects', 'purchase_price', 'suggested_trade_in_price', 'created_at'
        ]