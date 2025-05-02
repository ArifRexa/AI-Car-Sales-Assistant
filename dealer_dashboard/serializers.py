from rest_framework import serializers
from .models import DealerSupportTicket
from authentication.models import Dealer

class DealerSupportTicketSerializer(serializers.ModelSerializer):
    dealer = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = DealerSupportTicket
        fields = ['id', 'dealer', 'ticket_id', 'subject', 'description', 'status', 'created_at', 'updated_at']
        read_only_fields = ['id', 'ticket_id', 'status', 'created_at', 'updated_at']

    