from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class OrderItemIn(BaseModel):
    listing_id: str
    quantity:   float


class OrderCreate(BaseModel):
    site_id:               Optional[str]       = None
    items:                 List[OrderItemIn]
    delivery_cost:         float               = 0.0
    delivery_instructions: Optional[str]       = None


class OrderItemResponse(BaseModel):
    id:         str
    listing_id: str
    name:       str
    quantity:   float
    unit_price: float
    unit:       str

    class Config:
        from_attributes = True


class OrderResponse(BaseModel):
    id:                    str
    buyer_id:              str
    buyer_name:            Optional[str]             = None
    site_id:               Optional[str]             = None
    site_name:             Optional[str]             = None
    status:                str
    subtotal:              float
    delivery_cost:         float
    gst_amount:            float
    total:                 float
    savings:               float
    payment_status:        str
    payment_id:            Optional[str]             = None
    razorpay_order_id:     Optional[str]             = None
    delivery_instructions: Optional[str]             = None
    status_timestamps:     Optional[dict]            = None
    items:                 List[OrderItemResponse]   = []
    created_at:            datetime
    updated_at:            datetime

    class Config:
        from_attributes = True


class OrderStatusUpdate(BaseModel):
    status: str


class OrderTrackResponse(OrderResponse):
    transporter_name:  Optional[str] = None
    transporter_phone: Optional[str] = None
    vehicle_number:    Optional[str] = None
    pickup_address:    Optional[str] = None
    drop_address:      Optional[str] = None
    pickup_lat:        Optional[float] = None
    pickup_lng:        Optional[float] = None
    drop_lat:          Optional[float] = None
    drop_lng:          Optional[float] = None
    estimated_delivery: Optional[datetime] = None
