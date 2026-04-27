from pydantic import BaseModel
from typing import List, Optional


class MonthlyRevenue(BaseModel):
    month:  str
    amount: float


class TopProduct(BaseModel):
    id:         str
    name:       str
    unit:       str
    total_sold: float
    revenue:    float


class AnalyticsSummary(BaseModel):
    total_revenue:      float
    month_revenue:      float
    revenue_change_pct: float
    total_orders:       int
    month_orders:       int
    pending_orders:     int
    active_listings:    int
    avg_rating:         float
    monthly_revenue:    List[MonthlyRevenue]


class TopProductsResponse(BaseModel):
    data: List[TopProduct]
