from pydantic import BaseModel, field_validator
from typing import Optional, List
from datetime import datetime


class ListingCreate(BaseModel):
    name:             str
    category_id:      Optional[str]   = None
    description:      Optional[str]   = None
    brand:            Optional[str]   = None
    condition:        str              # "new" or "surplus"
    condition_detail: Optional[str]   = None
    price:            float
    market_price:     Optional[float] = None
    unit:             str
    quantity:         float
    gst_rate:         float           = 18.0
    lat:              Optional[float] = None
    lng:              Optional[float] = None

    @field_validator("condition")
    @classmethod
    def validate_condition(cls, v):
        if v not in ("new", "surplus"):
            raise ValueError("condition must be 'new' or 'surplus'")
        return v

    @field_validator("price", "quantity")
    @classmethod
    def validate_positive(cls, v):
        if v <= 0:
            raise ValueError("must be greater than 0")
        return v


class ListingUpdate(BaseModel):
    name:             Optional[str]   = None
    description:      Optional[str]   = None
    brand:            Optional[str]   = None
    price:            Optional[float] = None
    market_price:     Optional[float] = None
    quantity:         Optional[float] = None
    unit:             Optional[str]   = None
    is_active:        Optional[bool]  = None
    condition:        Optional[str]   = None
    condition_detail: Optional[str]   = None


class ListingResponse(BaseModel):
    id:               str
    seller_id:        str
    seller_name:      Optional[str]   = None
    seller_type:      Optional[str]   = None
    seller_rating:    Optional[float] = None
    category_id:      Optional[str]   = None
    category_name:    Optional[str]   = None
    category_icon:    Optional[str]   = None
    name:             str
    description:      Optional[str]   = None
    brand:            Optional[str]   = None
    condition:        str
    condition_detail: Optional[str]   = None
    price:            float
    market_price:     Optional[float] = None
    unit:             str
    quantity:         float
    gst_rate:         float
    image_urls:       List[str]       = []
    lat:              Optional[float] = None
    lng:              Optional[float] = None
    is_active:        bool
    total_sold:       float
    views:            int
    distance_km:      Optional[float] = None
    delivery_cost:    Optional[float] = None
    created_at:       datetime
    updated_at:       datetime

    class Config:
        from_attributes = True


class ListingSearchParams(BaseModel):
    q:            Optional[str]   = None
    category:     Optional[str]   = None
    condition:    Optional[str]   = None
    price_min:    Optional[float] = None
    price_max:    Optional[float] = None
    distance_max: Optional[float] = 50.0
    lat:          Optional[float] = None
    lng:          Optional[float] = None
    sort:         Optional[str]   = "recent"
    page:         int             = 1
    limit:        int             = 12
