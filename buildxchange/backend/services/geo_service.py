import math


def haversine(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Return distance in kilometres between two GPS coordinates."""
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(lat1))
         * math.cos(math.radians(lat2))
         * math.sin(dlng / 2) ** 2)
    return R * 2 * math.asin(math.sqrt(a))


def estimate_delivery_cost(distance_km: float, weight_kg: float = 100.0) -> float:
    """
    Simple delivery cost model:
      Base charge  : ₹150
      Per km       : ₹12
      Per kg       : ₹0.05
    """
    base      = 150.0
    per_km    = 12.0
    per_kg    = 0.05
    cost      = base + distance_km * per_km + weight_kg * per_kg
    return round(cost, 2)
