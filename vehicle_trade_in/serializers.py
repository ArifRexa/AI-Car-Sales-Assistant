from rest_framework import serializers
from vehicle_trade_in.models import TradeInRequest
from authentication.models import User

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'name', 'email', 'phone_number', 'street_address', 'zip_code', 'city', 'state', 'country', 'lat', 'lng', 'county']

class TradeInChatRequestSerializer(serializers.Serializer):
    message = serializers.CharField(required=True, help_text="The message from the user.")
    email = serializers.EmailField(required=True, help_text="This is customer email")
    dealer_id = serializers.IntegerField(required=True, help_text="This is dealer database primary key", min_value=1)

class TradeInChatResponseSerializer(serializers.Serializer):
    response = serializers.CharField(help_text="The assistant's response to the message.")

class TradeInRequestSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = TradeInRequest
        fields = [
            'id', 'user', 'dealership_name', 'dealership_address', 'model_name',
            'manufacturing_date', 'buying_date', 'defects', 'purchase_price',
            'suggested_trade_in_price', 'created_at'
        ]

