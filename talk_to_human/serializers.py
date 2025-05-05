from rest_framework import serializers
from .models import TalkToHumanBookings, Department


class ChatRequestSerializer(serializers.Serializer):
    message = serializers.CharField(required=True)
    customer_email = serializers.EmailField(
        required=False, allow_blank=True, allow_null=True
    )
    dealer_id = serializers.CharField(required=True)


class ChatResponseSerializer(serializers.Serializer):
    session_id = serializers.CharField(
        help_text="The session ID assigned to this chat.", required=False
    )
    response = serializers.CharField(
        help_text="The assistant's response to the message."
    )
    booking_id = serializers.IntegerField(
        help_text="The ID of the created booking.", required=False
    )


class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = [
            "id",
            "department_name",
            "department_email",
            "department_phone_number",
        ]


class TalkToHumanBookingsSerializer(serializers.ModelSerializer):
    department = DepartmentSerializer(read_only=True)
    dealer = serializers.StringRelatedField(read_only=True)
    customer = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = TalkToHumanBookings
        fields = [
            "id",
            "dealer",
            "customer",
            "preferred_date_time",
            "department",
            "is_talked",
            "created_at",
        ]
