from django.conf import settings
from django_celery_beat.models import ClockedSchedule, PeriodicTask
from djstripe.models import Subscription
from twilio.rest import Client
from celery import shared_task
from authentication.models import Dealer

client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)


@shared_task
def cleanup_phone_number(dealer_id: int):
    dealer = Dealer.objects.get(id=dealer_id)
    if not dealer.twilio_number:
        return True
    number = client.incoming_phone_numbers.list(phone_number=dealer.twilio_number)
    if number:    
        is_deleted = client.incoming_phone_numbers(number[0].sid).delete()
        if not is_deleted:
            subscription: Subscription = dealer.active_subscription
            time = ClockedSchedule.objects.create(clocked_time=subscription.cancel_at)
            PeriodicTask.objects.create(
                name="clean_up_phone_number",
                task="voice_assistant.tasks.cleanup_phone_number",
                args=[dealer.id],
                clocked_schedule=time,
                one_off=True,
            )
            return False
        dealer.twilio_number = ""
        dealer.save()
        return True
    print("No number found")
