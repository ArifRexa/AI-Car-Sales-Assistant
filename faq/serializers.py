from rest_framework import serializers


class FAQFileUploadSerializer(serializers.Serializer):
    """Serializer for Dealer to upload their own inventory data"""

    faq_file = serializers.FileField(required=True)
