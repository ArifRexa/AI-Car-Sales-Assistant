from allauth.socialaccount.admin import SocialAccountAdmin as DefaultSocialAccountAdmin
from allauth.socialaccount.models import SocialAccount
from django.contrib import admin
from unfold.admin import ModelAdmin

from authentication.models import Customer, Dealer, User


@admin.register(User)
class UserAdmin(ModelAdmin):
    list_display = ("id", "email", "created_at", "updated_at", "uuid")


@admin.register(Dealer)
class DealerAdmin(ModelAdmin):
    list_display = (
        "id",
        "user__email",
        "registration_source",
        "created_at",
        "updated_at",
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
