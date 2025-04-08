from rest_framework import serializers
from .models import CallLog

class ChatRequestSerializer(serializers.Serializer):
    message = serializers.CharField(required=True, help_text="The message from the user.")

class ChatResponseSerializer(serializers.Serializer):
    session_id = serializers.CharField(help_text="The session ID assigned to this chat.")
    response = serializers.CharField(help_text="The assistant's response to the message.")

class CallLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = CallLog
        fields = ['id', 'phone_number', 'preferred_time', 'urgency', 'department', 'department_contact', 'chat_time']