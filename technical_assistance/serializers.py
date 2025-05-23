# technical_assistance/serializers.py
from rest_framework import serializers
from technical_assistance.models import TechnicalVisitBooking
from authentication.models import Customer




class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ['id', 'name', 'email', 'phone_number']

class TechnicalVisitBookingSerializer(serializers.ModelSerializer):
    customer = CustomerSerializer(read_only=True)  # Ensure read-only for nested serializer

    class Meta:
        model = TechnicalVisitBooking
        fields = [
            'id',
            'dealer',
            'customer',
            'prefered_time',
            'visit_reason',
            'is_visited',
            'created_at',
            'updated_at',
        ]


class TechnicalVisitStatusUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = TechnicalVisitBooking
        fields = ['is_visited']

