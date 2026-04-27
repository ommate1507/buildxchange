from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class DeliveryQuoteRequest(BaseModel):
    from_lat:  float
    from_lng:  float
    to_lat:    float
    to_lng:    float
    weight_kg: float = 100.0


class DeliveryQuoteResponse(BaseModel):
    distance_km: float
    weight_kg:   float
    charge:      float


class DeliveryResponse(BaseModel):
    id:             str
    order_id:       str
    transporter_id: Optional[str]   = None
    pickup_address: str
    drop_address:   str
    pickup_lat:     Optional[float] = None
    pickup_lng:     Optional[float] = None
    drop_lat:       Optional[float] = None
    drop_lng:       Optional[float] = None
    distance_km:    Optional[float] = None
    weight_kg:      Optional[float] = None
    charge:         float
    status:         str
    estimated_delivery: Optional[datetime] = None
    completed_at:   Optional[datetime] = None
    created_at:     datetime
    # joined fields
    order_total:    Optional[float] = None
    buyer_name:     Optional[str]   = None

    class Config:
        from_attributes = True


class DeliveryStatusUpdate(BaseModel):
    status: str
