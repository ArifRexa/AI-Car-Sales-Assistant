from django.db import models
from config.mixins.models import BaseModel


class CallHistory(BaseModel):
    """This model will hold all the call history"""

    # TODO: Call History will be saved under Dealers

    call_sid = models.CharField(max_length=512, db_index=True, unique=True)
    call_type = models.CharField(
        choices=[
            ("incoming", "Incoming"),
            ("outgoing", "Outgoing"),
        ],
        default="incoming",
    )
    status_choices = [
        ("busy", "Busy"),
        ("completed", "Completed"),
        ("failed", "Failed"),
        ("no-answer", "No Answer"),
    ]

    call_status = models.CharField(
        max_length=12, choices=status_choices, db_index=True, null=True, blank=True
    )

    call_duration = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    call_record = models.FileField(upload_to="recordings/", blank=True, null=True)

    # Number Fields
    sender_number = models.CharField(max_length=15)
    receiver_number = models.CharField(max_length=15)

    call_picked_up_choices = [
        ("ai_picked_up", "AI Picked Up"),
        ("human_picked_up", "Human Picked Up"),
    ]
    call_picked_up_by = models.CharField(
        max_length=15, choices=call_picked_up_choices, default="ai_picked_up"
    )
    call_at = models.DateTimeField()

    # User Information
    user_name = models.CharField(max_length=255, null=True, blank=True)
    user_email = models.EmailField(null=True, blank=True)
    user_phone_number = models.CharField(max_length=18, null=True, blank=True)
    user_address = models.TextField(null=True, blank=True)

    # TODO will be removed
    # purpose_choices = [
    #     ("test_drive", "Test Drive"),
    #     ("technical_assistance", "Technical Assistance"),
    #     ("trade_in", "Trade-In"),
    #     ("general_inquiry", "General Inquiry"),
    # ]
    # purpose = models.CharField(
    #     max_length=20, choices=purpose_choices, default="general_inquiry"
    # )

    # # Dynamic purpose-specific details (stored as JSON)
    # purpose_details = models.JSONField(
    #     default=dict,
    #     blank=True,
    #     null=True,
    #     help_text="Stores dynamic data like test drive details, vehicle details, etc.",
    # )

    # user feedback about the call
    is_user_happy = models.BooleanField(null=True, blank=True)

    def __str__(self):
        return f"{self.call_sid} - {self.call_status}"


class CallPurpose(BaseModel):
    call = models.ForeignKey(
        CallHistory, related_name="call_puposes", on_delete=models.CASCADE
    )
    # Purpose of Call
    purpose_choices = [
        ("test_drive", "Test Drive"),
        ("technical_assistance", "Technical Assistance"),
        ("trade_in", "Trade-In"),
        ("general_inquiry", "General Inquiry"),
    ]
    purpose = models.CharField(
        max_length=20, choices=purpose_choices, default="general_inquiry"
    )

    purpose_details = models.JSONField(
        default=dict,
        blank=True,
        null=True,
        help_text="Stores dynamic data like test drive details, vehicle details, etc.",
    )

    def __str__(self):
        return str(self.call)
