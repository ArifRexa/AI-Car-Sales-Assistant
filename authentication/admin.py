from allauth.socialaccount.admin import SocialAccountAdmin as DefaultSocialAccountAdmin
from allauth.socialaccount.models import SocialAccount
from django.contrib import admin
from unfold.admin import ModelAdmin
from django.contrib.admin import SimpleListFilter
from django.db.models import Q
from authentication.models import Customer, Dealer, User


@admin.register(User)
class UserAdmin(ModelAdmin):
    list_display = ("id", "email", "created_at", "updated_at", "uuid")

class HasActiveSubscriptionFilter(SimpleListFilter):
    title = 'Has Active Subscription'
    parameter_name = 'has_active_subscription'

    def lookups(self, request, model_admin):
        return (
            ('1', 'Yes'),
            ('0', 'No'),
        )

    def queryset(self, request, queryset):
        if self.value() == '1':
            return queryset.filter(stripe_customer__subscriptions__status='active').distinct()
        if self.value() == '0':
            return queryset.filter(
                Q(stripe_customer__isnull=True) |
                ~Q(stripe_customer__subscriptions__status='active')
            ).distinct()
        return queryset

class SubscriptionTypeFilter(SimpleListFilter):
    title = 'Subscription Type'
    parameter_name = 'subscription_type'

    def lookups(self, request, model_admin):
        return (
            ('business', 'Business'),
            ('enterprise', 'Enterprise'),
            ('none', 'None'),
        )

    def queryset(self, request, queryset):
        if self.value() == 'business':
            return queryset.filter(
                stripe_customer__subscriptions__status='active',
                stripe_customer__subscriptions__items__price__product__name__icontains='business'
            ).distinct()
        if self.value() == 'enterprise':
            return queryset.filter(
                stripe_customer__subscriptions__status='active',
                stripe_customer__subscriptions__items__price__product__name__icontains='enterprise'
            ).distinct()
        if self.value() == 'none':
            return queryset.filter(
                Q(stripe_customer__isnull=True) |
                ~Q(stripe_customer__subscriptions__status='active')
            ).distinct()
        return queryset
@admin.register(Dealer)
class DealerAdmin(ModelAdmin):
    list_display = (
        "id",
        "user__email",
        "registration_source",
        "created_at",
        "updated_at",
    )
    date_hierarchy = 'created_at'  # Add date hierarchy based on created_at field
    def get_queryset(self, request):
        # Optimize queryset to include related fields
        return super().get_queryset(request).select_related(
            'user', 'stripe_customer'
        ).prefetch_related('stripe_customer__subscriptions')

    def has_active_subscription(self, obj):
        return obj.has_active_subscription
    has_active_subscription.boolean = True
    has_active_subscription.short_description = 'Has Active Subscription'

    def subscription_type(self, obj):
        return obj.subscription_type or 'None'
    subscription_type.short_description = 'Subscription Type'

    list_filter = (
        'registration_source',
        HasActiveSubscriptionFilter,
        SubscriptionTypeFilter,
    )


class CustomSocialAccountAdmin(DefaultSocialAccountAdmin):
    list_display = ("user_email", "provider", "uid", "last_login")
    search_fields = ("uid", "user__email")

    def user_email(self, obj):
        return obj.user.email

    user_email.short_description = "User Email"

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("user")


# Replace the default admin with your custom one
admin.site.unregister(SocialAccount)
admin.site.register(SocialAccount, CustomSocialAccountAdmin)
admin.site.register(Customer)
