# technical_assistance/serializers.py
from rest_framework import serializers
from .models import CallBooking


class ChatInputSerializer(serializers.Serializer):
    """Serializer for chat input"""
    message = serializers.CharField()



class CallBookingSerializer(serializers.ModelSerializer):
    class Meta:
        model = CallBooking
        fields = ['id', 'customer_phone', 'call_start_time', 'call_end_time', 'call_date', 'created_at', 'dealer']
        read_only_fields = ['call_end_time', 'created_at']

    # def validate(self, data):
    #     """Ensure no overlapping bookings exist on the same date and time, regardless of dealer."""
    #     call_date = data['call_date']
    #     call_start_time = data['call_start_time']
    #
    #     # Check for existing bookings at the same time, ignoring dealer
    #     existing_bookings = CallBooking.objects.filter(
    #         call_date=call_date,
    #         call_start_time=call_start_time
    #     )
    #     if existing_bookings.exists():
    #         raise serializers.ValidationError("This time slot is already booked on this date, regardless of dealer.")
    #
    #     return data
    def validate(self, data):
        """Ensure no overlapping bookings exist."""
        call_date = data['call_date']
        call_start_time = data['call_start_time']
        dealer = data['dealer']

        # Check for existing bookings at the same time and dealer
        existing_bookings = CallBooking.objects.filter(
            call_date=call_date,
            call_start_time=call_start_time,
            dealer=dealer
        )
        if existing_bookings.exists():
            raise serializers.ValidationError("This time slot is already booked for the selected dealer.")

        return data