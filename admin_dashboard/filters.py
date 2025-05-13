from django_filters.rest_framework import filterset, filters
from authentication.models import Dealer
from django_filters import rest_framework as dj_filters


class DealerFilterSet(dj_filters.FilterSet):
    subscription_name = filters.CharFilter(source="get_by_subscription")

    def get_by_subscription(self, queryset, name, val):
        return queryset.filter(
            stripe_customer__subscriptions__price__product__name__icontains=val
        ).distinct()

    class Meta:
        model = Dealer
        fields = ("subscription_name", "stripe_customer")
