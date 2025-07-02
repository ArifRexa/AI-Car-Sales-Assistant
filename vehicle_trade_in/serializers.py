from rest_framework import serializers
from authentication.models import User
from vehicle_trade_in.models import TradeInRequest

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
    created_at = serializers.SerializerMethodField()

    class Meta:
        model = TradeInRequest
        fields = [
            'id', 'user', 'model_name',
            'manufacturing_date', 'buying_date', 'defects', 'purchase_price', "medium",
            'ai_suggested_trade_in_price', 'created_at', "is_visited"
        ]
    def get_created_at(self, obj):
        return obj.created_at.isoformat() if obj.created_at else None

