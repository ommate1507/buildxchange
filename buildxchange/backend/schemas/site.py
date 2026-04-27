from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class SiteCreate(BaseModel):
    name:    str
    address: str
    city:    Optional[str]   = None
    state:   Optional[str]   = None
    pincode: Optional[str]   = None
    lat:     Optional[float] = None
    lng:     Optional[float] = None
    type:    Optional[str]   = "residential"


class SiteUpdate(BaseModel):
    name:    Optional[str]   = None
    address: Optional[str]   = None
    city:    Optional[str]   = None
    state:   Optional[str]   = None
    pincode: Optional[str]   = None
    lat:     Optional[float] = None
    lng:     Optional[float] = None
    type:    Optional[str]   = None


class SiteResponse(BaseModel):
    id:         str
    owner_id:   str
    name:       str
    address:    str
    city:       Optional[str]   = None
    state:      Optional[str]   = None
    pincode:    Optional[str]   = None
    lat:        Optional[float] = None
    lng:        Optional[float] = None
    type:       str
    is_active:  bool
    created_at: datetime

    class Config:
        from_attributes = True
