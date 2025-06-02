from django.urls import path, include
from . import views
from rest_framework.routers import DefaultRouter

router = DefaultRouter()
router.register("", views.DealerInventoryAPI, basename="dealer_inventory")

urlpatterns = [
    path(
        "v1/car-sale-chat/",
        views.CarSalesAssistantAPIView.as_view(),
        name="car_sale_chat",
    ),
    path(
        "v1/dealer-vehicle-inventory-upload",
        views.DealerInventoryFileUpload.as_view(),
        name="dealer_upload_inventory",
    ),
    path("v1/dealer-vehicle-inventory-delete/<int:file_id>/",
        views.DealerInventoryFileDeleteView.as_view(),
        name="dealer_delete_inventory",
    ),
    path(
        "v1/dealer/vehicle-inventory",
        include(router.urls),
        name="dealer_vehicle_inventory",
    ),
    path('dealers/vehicles/', views.DealerVehicleInventoryView.as_view(), name='dealer-vehicle-inventory'),
    path('inventory/files/', views.DealerVehicleInventoryFileView.as_view(), name='dealer-vehicle-inventory-files'),
]
