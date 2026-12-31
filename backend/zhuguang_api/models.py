"""请求体模型（Pydantic）。"""
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class LoginIn(BaseModel):
    username: str
    password: str


class LeadIn(BaseModel):
    expected_version: Optional[str] = None
    company_name: str = Field(min_length=1, max_length=200)
    contact_name: Optional[str] = None
    email: Optional[str] = None
    whatsapp: Optional[str] = None
    country: Optional[str] = None
    customer_type: Optional[str] = "待分类"
    source: Optional[str] = "手动录入"
    interest: Optional[str] = None
    stage: str = "new"
    owner_name: Optional[str] = None
    next_follow_up_at: Optional[str] = None
    notes: Optional[str] = None


class ActivityIn(BaseModel):
    activity_type: str = "note"
    summary: str = Field(min_length=1, max_length=4000)


class TaskIn(BaseModel):
    agent_code: str
    task_type: str = "research"
    title: str
    input: dict = Field(default_factory=dict)


class InquiryIn(BaseModel):
    customer_name: str = Field(min_length=1, max_length=200)
    contact_name: Optional[str] = None
    email: Optional[str] = None
    whatsapp: Optional[str] = None
    country: Optional[str] = None
    product_interest: Optional[str] = None
    quantity: Optional[str] = None
    target_price: Optional[str] = None
    source: Optional[str] = "手动录入"
    status: str = "new"
    priority: str = "normal"
    notes: Optional[str] = None
    next_follow_up_at: Optional[str] = None
    lead_id: Optional[UUID] = None


class AssetUpdateIn(BaseModel):
    title: Optional[str] = Field(None, max_length=200)
    category: Optional[str] = None
    notes: Optional[str] = None


class PriceItemIn(BaseModel):
    sku: Optional[str] = None
    name: str = Field(min_length=1, max_length=300)
    description: Optional[str] = None
    unit: Optional[str] = None
    price: Optional[float] = Field(None, ge=0)
    currency: Optional[str] = None
    moq: Optional[str] = None
    notes: Optional[str] = None


class QuoteItemIn(BaseModel):
    price_item_id: Optional[UUID] = None
    sku: Optional[str] = None
    name: str = Field(min_length=1, max_length=300)
    description: Optional[str] = None
    unit: Optional[str] = None
    qty: float = Field(default=1, gt=0)
    unit_price: float = Field(gt=0, allow_inf_nan=False)
    notes: Optional[str] = None


class QuoteIn(BaseModel):
    lead_id: Optional[UUID] = None
    customer_name: Optional[str] = None
    currency: str = "USD"
    valid_until: Optional[str] = None
    notes: Optional[str] = None
    status: str = "draft"
    items: list[QuoteItemIn] = Field(min_length=1)


class QuoteUpdateIn(BaseModel):
    status: Optional[str] = None
    notes: Optional[str] = None
    valid_until: Optional[str] = None


class MarketingIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    channel: str = Field(default="Instagram", max_length=50)
    content: Optional[str] = None
    asset_id: Optional[UUID] = None
    planned_date: Optional[str] = None
    status: str = "planned"
    notes: Optional[str] = None
