# # admin_dashboard/views.py
from django.db.models import Sum
from djstripe.models import Charge
from rest_framework import serializers
from authentication.models import Dealer
from dealer_dashboard.models import DealerSupportTicket
from admin_dashboard.models import NewsLetter, NewsLetterAttachment, ChatHistory

class ChatHistorySerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source='user.email', read_only=True, allow_null=True)

    class Meta:
        model = ChatHistory
        fields = ['question', 'answer', 'created_at', 'user_email']
        read_only_fields = ['question', 'answer', 'created_at', 'user_email']

class TotalDealersCountSerializer(serializers.Serializer):
    """
    Serializer for the response of the total dealers count API.
    """

    status = serializers.CharField(max_length=20)
    message = serializers.CharField(max_length=255)
    dealer_count = serializers.IntegerField()


class LastMonthDealersCountSerializer(serializers.Serializer):
    """
    Serializer for the response of the last month's dealer count API.
    """

    status = serializers.CharField(max_length=20)
    message = serializers.CharField(max_length=255)
    dealer_count = serializers.IntegerField()
    period = serializers.DictField(
        child=serializers.CharField(max_length=10),
        help_text="Date range of the last month (start and end dates)",
    )


class AIPickedCallDurationSerializer(serializers.Serializer):
    """
    Serializer for the total call duration of AI-picked calls.
    """

    status = serializers.CharField(max_length=20)
    message = serializers.CharField(max_length=255)
    total_duration = serializers.DecimalField(max_digits=12, decimal_places=2)
    call_count = serializers.IntegerField()


class DealerSerializer(serializers.ModelSerializer):
    status = serializers.CharField(read_only=True)
    subscription_name = serializers.CharField(
        read_only=True, source="subscription_type"
    )
    profile_picture = serializers.ImageField(
        read_only=True, source="user.profile_picture"
    )

    class Meta:
        model = Dealer
        exclude = ("stripe_customer",)
        ref_name = "admin_dashboard_dealer"

    def to_representation(self, instance):
        total_spend = Charge.objects.filter(
            customer=instance.stripe_customer
        ).aggregate(total=Sum("amount"))

        data = super().to_representation(instance)
        data["total_spend"] = (
            total_spend.get("total", 0) if total_spend.get("total") else 0
        )

        return data


class ChatbotSerializer(serializers.Serializer):
    question = serializers.CharField(max_length=500)
    answer = serializers.CharField(read_only=True)


class DealerInfoSerializer(serializers.ModelSerializer):
    email = serializers.SerializerMethodField()
    phone = serializers.SerializerMethodField()
    name = serializers.SerializerMethodField()
    profile_picture = serializers.ImageField(
        read_only=True, source="user.profile_picture"
    )

    def get_email(self, obj: Dealer):
        return obj.business_email or obj.user.email

    def get_phone(self, obj: Dealer):
        return obj.user.phone_number

    def get_name(self, obj: Dealer):
        return obj.business_name or obj.user.name

    class Meta:
        model = Dealer
        fields = ("id", "name", "phone", "email", "profile_picture")


class DealerSupportTicketSerializer(serializers.ModelSerializer):
    dealer = DealerInfoSerializer(read_only=True)

    class Meta:
        model = DealerSupportTicket
        fields = [
            "id",
            "dealer",
            "ticket_id",
            "subject",
            "description",
            "status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "ticket_id", "status", "created_at", "updated_at"]
        ref_name = "admin_dashboard_ticket"


class NewsLetterSerializer(serializers.ModelSerializer):
    files = serializers.ListField(child=serializers.FileField(), write_only=True, required=False, allow_empty=True)
    dealer = DealerInfoSerializer(read_only=True, many=True)


    # def validate_files(self, value):
    #     allowed_extensions = {'.pdf', '.doc', '.docx', '.xls', '.xlsx', '.csv', '.txt', '.jpg', '.jpeg', '.png', '.heif', '.heic'}
    #     for file in value:
    #         if file:
    #             extension = f".{file.name.split('.')[-1].lower()}"
    #             if extension not in allowed_extensions:
    #                 raise serializers.ValidationError(
    #                     f"Invalid file extension for {file.name}. "
    #                     f"Allowed extensions are: {', '.join(allowed_extensions)}"
    #                 )
    #     return value
    
    class Meta:
        model = NewsLetter
        fields = "__all__"

    def create(self, validated_data):
        files = validated_data.pop("files")
        news_letter = super().create(validated_data)
        file_list = []
        for file in files:
            file_list.append(
                NewsLetterAttachment(name=file.name, file=file, news_letter=news_letter)
            )
        NewsLetterAttachment.objects.bulk_create(file_list)
        return news_letter

    def to_representation(self, instance):
        request = self.context.get("request")
        schema = "https" if request.is_secure() else "http"
        host = request.get_host()
        data = super().to_representation(instance)
        data["files"] = [f"{schema}://{host}/media/{file}" for file in instance.attachments.values_list("file", flat=True)]
        return data

    def update(self, instance, validated_data):
        files = validated_data.pop("files")
        instance = super().update(instance, validated_data)
        file_list = []
        for file in files:
            file_list.append(
                NewsLetterAttachment(name=file.name, file=file, news_letter=instance)
            )
        NewsLetterAttachment.objects.bulk_create(file_list)
        return instance