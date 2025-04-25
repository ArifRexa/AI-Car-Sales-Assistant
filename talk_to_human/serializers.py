# from rest_framework import serializers
# from .models import TalkToHumanBookings
#
# class ChatRequestSerializer(serializers.Serializer):
#     message = serializers.CharField(required=True, help_text="The message from the user.")
#
# class ChatResponseSerializer(serializers.Serializer):
#     session_id = serializers.CharField(help_text="The session ID assigned to this chat.")
#     response = serializers.CharField(help_text="The assistant's response to the message.")
#
# class TalkToHumanBookingsSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = TalkToHumanBookings
#         fields = ['preferred_date_time']


from rest_framework import serializers
from .models import TalkToHumanBookings, Department

class ChatRequestSerializer(serializers.Serializer):
    message = serializers.CharField(required=True, help_text="The message from the user.")
    customer_email = serializers.CharField(required=False, help_text="Customer email.")
    dealer_id = serializers.IntegerField(required=False, help_text="Dealer id.")

class ChatResponseSerializer(serializers.Serializer):
    session_id = serializers.CharField(help_text="The session ID assigned to this chat.", required=False)
    response = serializers.CharField(help_text="The assistant's response to the message.")
    booking_id = serializers.IntegerField(help_text="The ID of the created booking.", required=False)

class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ['id', 'department_name', 'department_email', 'department_phone_number']

class TalkToHumanBookingsSerializer(serializers.ModelSerializer):
    department = DepartmentSerializer(read_only=True)
    dealer = serializers.StringRelatedField(read_only=True)
    customer = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = TalkToHumanBookings
        fields = ['id', 'dealer', 'customer', 'preferred_date_time', 'department', 'is_talked', 'created_at']

