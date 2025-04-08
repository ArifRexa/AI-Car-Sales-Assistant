from django.core.management.base import BaseCommand
import stripe
from django.conf import settings
import os
from dotenv import load_dotenv

load_dotenv()

stripe.api_key = os.getenv("STRIPE_SECRET_KEY")

class Command(BaseCommand):
    help = 'Set up Stripe products and prices'

    def handle(self, *args, **kwargs):
        plans = [
            # Monthly Plans
            {"name": "Basic Monthly", "amount": 1000, "interval": "month", "description": "Perfect for selling used cars"},
            {"name": "Enterprise Monthly", "amount": 2000, "interval": "month", "description": "Perfect for brands who sell new cars"},
            {"name": "Executive Assistant Monthly", "amount": 4000, "interval": "month", "description": "Perfect for teams with multiple members"},
            # Yearly Plans
            {"name": "Basic Yearly", "amount": 5000, "interval": "year", "description": "Perfect for selling used cars"},
            {"name": "Enterprise Yearly", "amount": 10000, "interval": "year", "description": "Perfect for brands who sell new cars"},
            {"name": "Executive Assistant Yearly", "amount": 30000, "interval": "year", "description": "Perfect for teams with multiple members"},
        ]

        for plan in plans:
            # Create Product
            product = stripe.Product.create(name=plan["name"], description=plan["description"])
            # Create Price
            price = stripe.Price.create(
                product=product.id,
                unit_amount=plan["amount"],  # Amount in cents
                currency="usd",
                recurring={"interval": plan["interval"]},
            )
            print(f"Created {plan['name']} - Price ID: {price.id}")