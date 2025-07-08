from rest_framework import serializers

from .models import FAQFile


class FAQFileUploadSerializer(serializers.Serializer):
    """Serializer for Dealer to upload their own inventory data"""

    faq_file = serializers.FileField(required=True)
    id = serializers.IntegerField(read_only=True)
    class Meta:
        models =  FAQFile
        fields = "__all__"
