# import stripe
# from django.conf import settings
# from django.core.management.base import BaseCommand
# from djstripe.models import Price, Product


# class Command(BaseCommand):
#     help = "Creates Enterprise and Business plans with monthly prices in Stripe and syncs to Django"

#     def handle(self, *args, **options):
#         # Set Stripe API key
#         stripe.api_key = settings.STRIPE_SECRET_KEY

#         plans = [
#             {
#                 "name": "enterprise",
#                 "price": 999.00,
#                 "description": "Enterprise plan with advanced features",
#             },
#             {
#                 "name": "business",
#                 "price": 300.00,
#                 "description": "Business plan for growing teams",
#             },
#         ]

#         try:
#             # Check existing products to avoid duplicates
#             existing_products = stripe.Product.list()
#             existing_names = {prod.name for prod in existing_products}

#             for plan in plans:
#                 if plan["name"] in existing_names:
#                     self.stdout.write(
#                         self.style.WARNING(
#                             f'Product "{plan["name"]}" already exists in Stripe. Skipping.'
#                         )
#                     )
#                     continue

#                 # Create product in Stripe
#                 product = stripe.Product.create(
#                     name=plan["name"],
#                     description=plan["description"],
#                     type="service",  # For subscriptions
#                 )
#                 self.stdout.write(
#                     self.style.SUCCESS(
#                         f'Created product "{plan["name"]}" in Stripe: {product.id}'
#                     )
#                 )

#                 # Create monthly price
#                 price = stripe.Price.create(
#                     product=product.id,
#                     unit_amount=int(plan["price"] * 100),  # Convert to cents
#                     currency="usd",
#                     recurring={"interval": "month"},
#                     nickname=f"{plan['name']} Monthly",
#                 )
#                 self.stdout.write(
#                     self.style.SUCCESS(
#                         f"Created price for {plan['name']}: ${plan['price']}/month"
#                     )
#                 )

#                 # Sync with dj-stripe
#                 Product.sync_from_stripe_data(product)
#                 Price.sync_from_stripe_data(price)
#                 self.stdout.write(
#                     self.style.SUCCESS(
#                         f"Synced {plan['name']} product and price to Django"
#                     )
#                 )

#         except stripe.error.StripeError as e:
#             self.stderr.write(self.style.ERROR(f"Stripe error: {str(e)}"))
#         except Exception as e:
#             self.stderr.write(self.style.ERROR(f"Error: {str(e)}"))











import os
import stripe
from django.conf import settings
from django.core.management.base import BaseCommand
from djstripe.models import Price, Product

class Command(BaseCommand):
    help = "Creates recurring and one-time plans in Stripe and syncs to Django"

    def handle(self, *args, **options):
        # Set Stripe API key
        stripe.api_key = settings.STRIPE_SECRET_KEY

        # Define plans
        recurring_plans = [
            {
                "name": "enterprise",
                "price": 999.00,
                "description": "Enterprise plan with advanced features",
                "recurring": {"interval": "month"},
            },
            {
                "name": "business",
                "price": 300.00,
                "description": "Business plan for growing teams",
                "recurring": {"interval": "month"},
            },
        ]

        one_time_plans = [
            {
                "name": "Quick Boost",
                "price": float(os.environ.get("PRICING_PLAN_QUICK_BOOST_MINUTES", 150.00)),
                "description": "Quick Boost one-time plan",
            },
            {
                "name": "Dealer Max",
                "price": float(os.environ.get("PRICING_PLAN_DEALER_MAX_MINUTES", 600.00)),
                "description": "Dealer Max one-time plan",
            },
            {
                "name": "Power Pack",
                "price": float(os.environ.get("PRICING_PLAN_POWER_PACK_MINUTES", 2000.00)),
                "description": "Power Pack one-time plan",
            },
        ]

        try:
            # Check existing products to avoid duplicates (case-insensitive)
            existing_products = stripe.Product.list()
            existing_names = {prod.name.lower() for prod in existing_products}
            existing_product_map = {prod.name.lower(): prod for prod in existing_products}  # noqa: F841

            # Handle known duplicates
            duplicates = [
                {"id": "prod_SVZO4U5gEO6UH1", "name": "Business Plan", "price_id": "price_1RaYFPPB9pbNYRr0HvTdzl2B"},
                {"id": "prod_SMXJDrvUnjVVWR", "name": "Enterprise Plan", "price_id": "price_1RRoEgPB9pbNYRr0BM20mRAt"},
            ]
            for dup in duplicates:
                if dup["name"].lower() in existing_names:
                    # Check for active subscriptions
                    subscriptions = stripe.Subscription.list(price=dup["price_id"])
                    if not subscriptions.data:
                        # Deactivate price
                        stripe.Price.modify(dup["price_id"], active=False)
                        self.stdout.write(
                            self.style.SUCCESS(f"Deactivated price {dup['price_id']} for duplicate {dup['name']}")
                        )
                        # Delete product
                        stripe.Product.delete(dup["id"])
                        self.stdout.write(
                            self.style.SUCCESS(f"Deleted duplicate product {dup['name']} ({dup['id']})")
                        )
                    else:
                        self.stdout.write(
                            self.style.WARNING(f"Cannot delete {dup['name']} ({dup['id']}) due to active subscriptions")
                        )

            # Create recurring plans
            for plan in recurring_plans:
                if plan["name"].lower() in existing_names:
                    self.stdout.write(
                        self.style.WARNING(f'Product "{plan["name"]}" already exists in Stripe. Skipping.')
                    )
                    continue

                # Create product in Stripe
                product = stripe.Product.create(
                    name=plan["name"],
                    description=plan["description"],
                    type="service",
                )
                self.stdout.write(
                    self.style.SUCCESS(f'Created product "{plan["name"]}" in Stripe: {product.id}')
                )

                # Create monthly price
                price = stripe.Price.create(
                    product=product.id,
                    unit_amount=int(plan["price"] * 100),  # Convert to cents
                    currency="usd",
                    recurring=plan["recurring"],
                    nickname=f"{plan['name']} Monthly",
                )
                self.stdout.write(
                    self.style.SUCCESS(f"Created price for {plan['name']}: ${plan['price']}/month")
                )

                # Sync with dj-stripe
                Product.sync_from_stripe_data(product)
                Price.sync_from_stripe_data(price)
                self.stdout.write(
                    self.style.SUCCESS(f"Synced {plan['name']} product and price to Django")
                )

            # Create one-time plans
            for plan in one_time_plans:
                if plan["name"].lower() in existing_names:
                    self.stdout.write(
                        self.style.WARNING(f'Product "{plan["name"]}" already exists in Stripe. Skipping.')
                    )
                    continue

                # Create product in Stripe
                product = stripe.Product.create(
                    name=plan["name"],
                    description=plan["description"],
                    type="service",
                )
                self.stdout.write(
                    self.style.SUCCESS(f'Created product "{plan["name"]}" in Stripe: {product.id}')
                )

                # Create one-time price
                price = stripe.Price.create(
                    product=product.id,
                    unit_amount=int(plan["price"] * 100),  # Convert to cents
                    currency="usd",
                    nickname=f"{plan['name']} One-Time",
                )
                self.stdout.write(
                    self.style.SUCCESS(f"Created price for {plan['name']}: ${plan['price']} (one-time)")
                )

                # Sync with dj-stripe
                Product.sync_from_stripe_data(product)
                Price.sync_from_stripe_data(price)
                self.stdout.write(
                    self.style.SUCCESS(f"Synced {plan['name']} product and price to Django")
                )

        except stripe.error.StripeError as e:
            self.stderr.write(self.style.ERROR(f"Stripe error: {str(e)}"))
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"Error: {str(e)}"))