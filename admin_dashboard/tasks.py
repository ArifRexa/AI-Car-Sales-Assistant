from celery import shared_task
from config.settings import base as settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

from admin_dashboard.models import NewsLetter
from authentication.models import Dealer


@shared_task
def send_news_letter_email_task(news_letter_id: int):
    try:
        news_letter = (
            NewsLetter.objects.filter(id=news_letter_id)
            .prefetch_related("dealer", "attachments")
            .first()
        )
        dealers = Dealer.objects.filter(
            is_send_offers_and_promotions=True
        ).select_related("user")
        email_send_dealer = []
        for dealer in dealers:
            print("Sending email to", dealer.user.email)
            html_content = render_to_string(
                "email/news_letter.html",
                {"news_letter": news_letter, "dealer_name": dealer.user.name},
            )
            email = EmailMultiAlternatives(
                news_letter.subject,
                "",
                settings.DEFAULT_FROM_EMAIL,
                [dealer.user.email],
            )
            email.attach_alternative(html_content, "text/html")

            for pdf_file in news_letter.attachments.all():
                email.attach_file(pdf_file.file.path)

            email.send(fail_silently=False)
            email_send_dealer.append(dealer)

        news_letter.dealer.add(*email_send_dealer)
    except Exception as e:
        print(str(e))
        raise Exception(f"Error sending login alert email: {str(e)}")
