import stripe
from django.conf import settings
from django.core.management.base import BaseCommand
from djstripe.models import Price


class Command(BaseCommand):
    help = "Creates recurring and one-time plans in Stripe and syncs to Django"

    def handle(self, *args, **options):
        # Set Stripe API key
        stripe.api_key = settings.STRIPE_SECRET_KEY

        # Define plans
        recurring_plans = [
            {
                "name": "Enterprise",
                "price": 999.00,
                "description": "Enterprise plan with advanced features",
                "recurring": {"interval": "month"},
            },
            {
                "name": "Business",
                "price": 300.00,
                "description": "Business plan for growing teams",
                "recurring": {"interval": "month"},
            },
            {
                "name": "Quick Boost",
                "price": 30,
                "description": "Quick Boost one-time plan",
                "recurring": None,
            },
            {
                "name": "Dealer Max",
                "price": 120,
                "description": "Dealer Max one-time plan",
                "recurring": None,
            },
            {
                "name": "Power Pack",
                "price": 300,
                "description": "Power Pack one-time plan",
                "recurring": None,
            },
        ]

        try:
            # Check existing products to avoid duplicates (case-insensitive)
            existing_products = stripe.Product.list(active=True)
            existing_names = {prod.name.lower() for prod in existing_products}

            # Create recurring plans
            for plan in recurring_plans:
                if plan["name"].lower() in existing_names:
                    self.stdout.write(
                        self.style.WARNING(
                            f'Product "{plan["name"]}" already exists in Stripe. Skipping.'
                        )
                    )
                    continue

                price = stripe.Price.create(
                    product_data={"name": plan["name"]},
                    unit_amount=int(plan["price"] * 100),  # Convert to cents
                    currency="usd",
                    recurring=plan["recurring"] if plan.get("recurring") else None,
                    nickname=plan["name"].lower().replace(" ", "_"),
                )
                self.stdout.write(
                    self.style.SUCCESS(
                        f"Created price for {plan['name']}: ${plan['price']}/month"
                    )
                )

                Price.sync_from_stripe_data(price)
                self.stdout.write(
                    self.style.SUCCESS(
                        f"Synced {plan['name']} product and price to Django"
                    )
                )

        except stripe.error.StripeError as e:
            self.stderr.write(self.style.ERROR(f"Stripe error: {str(e)}"))
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"Error: {str(e)}"))
