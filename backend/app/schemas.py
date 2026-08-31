"""Pydantic request/response models.

These mirror the mock-repository record shapes exactly (see app/repositories).
In Phase 2 the same shapes become the Postgres tables, so keep them aligned.
"""
from __future__ import annotations

from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, EmailStr, Field

Role = Literal["admin", "rep"]


# --------------------------------------------------------------------------- #
# Profiles (sales team + admins)
# --------------------------------------------------------------------------- #
class ProfileBase(BaseModel):
    role: Role = "rep"
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    commission_pct: float = Field(ge=0, le=100, default=0)


class ProfileCreate(ProfileBase):
    password: str = Field(min_length=6, max_length=128)


class ProfileUpdate(BaseModel):
    role: Optional[Role] = None
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    email: Optional[EmailStr] = None
    commission_pct: Optional[float] = Field(default=None, ge=0, le=100)
    password: Optional[str] = Field(default=None, min_length=6, max_length=128)
    is_active: Optional[bool] = None


class ProfilePublic(ProfileBase):
    id: str
    is_active: bool
    created_at: str


# --------------------------------------------------------------------------- #
# Auth
# --------------------------------------------------------------------------- #
class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: ProfilePublic


# --------------------------------------------------------------------------- #
# Customers
# --------------------------------------------------------------------------- #
class CustomerBase(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, max_length=40)
    assigned_rep_id: Optional[str] = None
    notes: Optional[str] = Field(default=None, max_length=2000)


class CustomerCreate(CustomerBase):
    pass


class CustomerUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=160)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, max_length=40)
    assigned_rep_id: Optional[str] = None
    notes: Optional[str] = Field(default=None, max_length=2000)
    is_active: Optional[bool] = None


class CustomerPublic(CustomerBase):
    id: str
    is_active: bool
    created_at: str


# --------------------------------------------------------------------------- #
# Products
# --------------------------------------------------------------------------- #
class ProductBase(BaseModel):
    sku: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=160)
    cost_price: float = Field(ge=0, description="Landed cost per box")
    wholesale_price: float = Field(ge=0, description="Price a rep sells to an account at")
    retail_price: float = Field(ge=0, description="Storefront / MSRP per box")
    stock_qty: int = Field(ge=0, default=0)
    low_stock_threshold: int = Field(ge=0, default=10)


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    sku: Optional[str] = Field(default=None, min_length=1, max_length=40)
    name: Optional[str] = Field(default=None, min_length=1, max_length=160)
    cost_price: Optional[float] = Field(default=None, ge=0)
    wholesale_price: Optional[float] = Field(default=None, ge=0)
    retail_price: Optional[float] = Field(default=None, ge=0)
    stock_qty: Optional[int] = Field(default=None, ge=0)
    low_stock_threshold: Optional[int] = Field(default=None, ge=0)
    is_active: Optional[bool] = None


class ProductRestock(BaseModel):
    quantity: int = Field(gt=0, description="Units to add to stock_qty")


class ProductPublic(ProductBase):
    id: str
    is_active: bool
    is_low_stock: bool
    created_at: str


# --------------------------------------------------------------------------- #
# Sales
# --------------------------------------------------------------------------- #
class SaleCreate(BaseModel):
    product_id: str  # id or SKU
    customer_id: str
    rep_id: Optional[str] = None  # defaults to the acting rep when omitted
    quantity: int = Field(gt=0)
    sale_date: Optional[date] = None  # defaults to today
    order_id: Optional[str] = None  # groups line items; generated when omitted


class SaleUpdate(BaseModel):
    """Corrections only. unit_price stays frozen at sale time; commission is
    always recomputed from the shared tier schedule."""

    quantity: Optional[int] = Field(default=None, gt=0)
    customer_id: Optional[str] = None
    sale_date: Optional[date] = None


class SalePublic(BaseModel):
    id: str
    order_id: str
    product_id: str
    customer_id: str
    rep_id: str
    sale_date: str
    quantity: int
    unit_price: float  # snapshot at sale time
    unit_cost: float  # snapshot at sale time, so historical profit is stable
    created_at: str
    # computed on read
    line_total: float
    line_profit: float
    commission_amount: float  # from the tier schedule + rep's month-to-date volume
    commission_pct: float  # effective blended rate for this sale


class SaleDetail(SalePublic):
    """SalePublic plus resolved names, for list/table rendering."""

    product_name: str
    product_sku: str
    customer_name: str
    rep_name: str


# --------------------------------------------------------------------------- #
# Commission
# --------------------------------------------------------------------------- #
class CommissionTier(BaseModel):
    from_box: int
    to_box: Optional[int]  # None = no upper bound
    rate_pct: float


# --------------------------------------------------------------------------- #
# Dashboard & reports
# --------------------------------------------------------------------------- #
class Period(BaseModel):
    date_from: str
    date_to: str


class DashboardTotals(BaseModel):
    revenue: float
    cost: float
    profit: float
    commission: float
    units: int
    orders: int
    sales_count: int


class RevenuePoint(BaseModel):
    date: str
    revenue: float
    units: int
    commission: float


class LeaderboardRow(BaseModel):
    rep_id: str
    rep_name: str
    revenue: float
    units: int
    commission: float
    orders: int


class DashboardResponse(BaseModel):
    period: Period
    totals: DashboardTotals
    revenue_series: list[RevenuePoint]
    leaderboard: list[LeaderboardRow]


class CommissionReportRow(BaseModel):
    rep_id: str
    rep_name: str
    units: int
    revenue: float
    commission: float
    sales_count: int
    effective_pct: float


class CommissionReportResponse(BaseModel):
    period: Period
    rows: list[CommissionReportRow]
    totals: CommissionReportRow
