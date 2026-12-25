"""Structured results exposed to MCP clients. Drop unrecognized backend fields."""

from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel


class Dish(BaseModel):
    id: str
    restaurant_id: str
    name: str
    veg_type: Literal["veg", "egg", "nonveg"]
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    price: int
    prep_minutes: int
    rating: float
    etaMinutes: int


class Restaurant(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    lat: float
    lng: float
    is_open: bool
    rating: float
    price_band: int
    open_hours: str
    travelMinutes: int
    destination: Literal["coordinates", "city_center"]
    items: list[Dish]
    minPrice: int | None
    etaMinutes: int | None


class SearchResults(BaseModel):
    restaurants: list[Restaurant]


class CartItem(BaseModel):
    dishId: str
    name: str
    quantity: int
    unitPrice: int
    subtotal: int


class Cart(BaseModel):
    restaurantId: str | None = None
    items: list[CartItem]
    total: int
    spendingLimit: int | None
    warnings: list[str]
    travelMinutes: int | None = None
    destination: Literal["coordinates", "city_center"] | None = None
    etaMinutes: int


class OrderPreview(Cart):
    confirmationId: UUID
    expiresAt: AwareDatetime


class Acknowledgement(BaseModel):
    acknowledged: Literal[True]


class Order(BaseModel):
    id: UUID
    status: Literal["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED", "CANCELLED"]
    total: int
    eta_minutes: int
    created_at: AwareDatetime


class OrderItem(BaseModel):
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: int


class OrderDetails(Order):
    items: list[OrderItem]


class PendingAction(BaseModel):
    pendingId: UUID
    action: Literal["confirm_order", "confirm_cancel"]
    expiresAt: AwareDatetime
    confirmationId: UUID | None = None
    orderId: UUID | None = None
    approvedTotal: int | None = None
    requiresHighValueAcknowledgement: bool = False
    requiresBudgetOverrunConsent: bool = False
