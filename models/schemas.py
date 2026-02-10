from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field
import uuid

class WorkflowState(str, Enum):
    IDLE = "IDLE"
    MENU_SHOWN = "MENU_SHOWN"
    ORDER_PENDING = "ORDER_PENDING"
    ORDER_CONFIRMED = "ORDER_CONFIRMED"
    DELIVERY_ASSIGNED = "DELIVERY_ASSIGNED"
    COMPLETED = "COMPLETED"

class MessageType(str, Enum):
    GREETING = "greeting"
    MENU_REQUEST = "menu_request"
    MENU_RESPONSE = "menu_response"
    ORDER_REQUEST = "order_request"
    ORDER_CONFIRMATION = "order_confirmation"
    ORDER_REJECTION = "order_rejection"
    STATUS_UPDATE = "status_update"
    PAYMENT_REQUEST = "payment_request"
    PAYMENT_CONFIRMATION = "payment_confirmation"
    DELIVERY_REQUEST = "delivery_request"
    DELIVERY_CONFIRMATION = "delivery_confirmation"
    DELIVERY_UPDATE = "delivery_update"
    UNKNOWN = "unknown"

class MenuItem(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    price: float
    description: str
    category: Optional[str] = None
    available: bool = True

class OrderItem(BaseModel):
    menu_item_id: str
    quantity: int = 1
    notes: Optional[str] = None

class OrderStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    PREPARING = "preparing"
    READY_FOR_PICKUP = "ready_for_pickup"
    OUT_FOR_DELIVERY = "out_for_delivery"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    REJECTED = "rejected"

class Order(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    customer_id: str
    items: List[OrderItem]
    status: OrderStatus = OrderStatus.PENDING
    total_price: float = 0.0

class Message(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    sender_id: str
    recipient_id: str
    message_type: MessageType
    content: str  # Human readable content
    payload: Optional[dict] = None  # Structured data (e.g., JSON menu, order details)
    timestamp: float = Field(default_factory=lambda: __import__("time").time())

class RejectionReason(BaseModel):
    reason: str
    allowed_criteria: Optional[List[str]] = None
    suggested_next_steps: List[str]

class DecisionResult(BaseModel):
    decision: str  # "ACCEPTED", "REJECTED"
    reason: str
    violated_constraints: Optional[List[str]] = None
    available_alternatives: Optional[List[str]] = None
    suggested_next_actions: Optional[List[str]] = None
