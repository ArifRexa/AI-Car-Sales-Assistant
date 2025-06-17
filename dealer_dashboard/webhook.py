import os
from datetime import timedelta

import stripe
from djstripe import models as djstripe_models
from djstripe.event_handlers import djstripe_receiver
from dotenv import load_dotenv

from authentication.models import Dealer
from config.settings.base import PRICING_PLAN_MINUTES_LIMIT
from dealer_dashboard.models import (
    TalkTimeBalance,
    TalkTimeBalanceType,
    TalkTimeTransaction,
)

load_dotenv()

stripe.api_key = os.getenv("STRIPE_SECRET_KEY")


def credit_talk_time_from_subscription(
    sub: djstripe_models.Subscription, dealer: Dealer
):
    key = sub.plan.product.name.lower().replace(" ", "_")
    minutes = PRICING_PLAN_MINUTES_LIMIT.get(key, 0)
    apply_talk_time(dealer, minutes, reference=sub.stripe_id, subscription=sub)


def apply_talk_time(dealer, minutes, reference, subscription=None):
    tx = TalkTimeTransaction.objects.create(
        dealer=dealer,
        type=TalkTimeBalanceType.BUY,
        minutes=timedelta(minutes=minutes),
        subscription=subscription,
        description=f"Talk time added via {reference}",
    )
    last = TalkTimeBalance.objects.filter(dealer=dealer).first()
    pre = last.remain_minutes.total_seconds() / 60 if last else 0
    remain = pre + minutes
    TalkTimeBalance.objects.update_or_create(
        dealer=dealer,
        defaults={
            "pre_minutes": timedelta(minutes=pre),
            "last_transaction_minutes": timedelta(minutes=minutes),
            "remain_minutes": timedelta(minutes=remain),
            "talk_time": tx,
        },
    )


@djstripe_receiver("checkout.session.completed")
def handle_checkout_completed(event, **kwargs):
    sess = event.data["object"]
    stripe_session = stripe.checkout.Session.retrieve(
        sess["id"], expand=["line_items.data.price.product"]
    )
    mode = stripe_session["mode"]
    customer_id = stripe_session["customer"]

    dj_customer = djstripe_models.Customer.objects.get(stripe_id=customer_id)
    dealer = Dealer.objects.get(stripe_customer=dj_customer)

    if mode == "subscription":
        
        sub = djstripe_models.Subscription.objects.get(
            stripe_id=stripe_session["subscription"]
        )
        credit_talk_time_from_subscription(sub, dealer)
    elif mode == "payment":
        
        items = stripe_session["line_items"]["data"]
        for item in items:
            prod = item["price"]["product"]
            key = prod.get("name", "").lower().replace(" ", "_")
            qty = item.get("quantity", 1)
            minutes_each = PRICING_PLAN_MINUTES_LIMIT.get(key, 0)
            total_minutes = minutes_each * qty
            apply_talk_time(dealer, total_minutes, reference=stripe_session["id"])
