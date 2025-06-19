from inventory.models import VehicleDetails
from authentication.models import Dealer


def check_dealer_inventory_vehicle_count(dealer_id):
    vehicles = VehicleDetails.objects.filter(dealer__id=dealer_id).count()
    return vehicles
