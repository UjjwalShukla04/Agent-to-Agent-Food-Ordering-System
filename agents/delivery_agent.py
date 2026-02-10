import time
from models.schemas import Message, MessageType, RejectionReason
from typing import Optional

class DeliveryAgent:
    def __init__(self, name: str):
        self.id = "delivery_001"
        self.name = name
        self.current_order: Optional[dict] = None
        self.log = print

    def receive_message(self, message: Message) -> Message:
        self.log(f"[{self.name}] Received message type: {message.message_type}")
        
        if message.message_type == MessageType.DELIVERY_REQUEST:
            return self._handle_delivery_request(message)
        else:
             rejection = RejectionReason(
                reason=f"Message type '{message.message_type}' not supported by Delivery Agent.",
                allowed_criteria=["DELIVERY_REQUEST"],
                suggested_next_steps=["Send DELIVERY_REQUEST"]
             )
             return Message(
                sender_id=self.id,
                recipient_id=message.sender_id,
                message_type=MessageType.ORDER_REJECTION, # Or generic error
                content=f"Request rejected: {rejection.reason}",
                payload=rejection.model_dump()
            )

    def _handle_delivery_request(self, message: Message) -> Message:
        order_details = message.payload.get("order_details", {})
        order_id = order_details.get("order_id")
        
        self.log(f"[{self.name}] Delivery request received for Order {order_id}. I'm on it!")
        self.current_order = order_details
        
        return Message(
            sender_id=self.id,
            recipient_id=message.sender_id,
            message_type=MessageType.DELIVERY_CONFIRMATION,
            content="Delivery accepted! I'll pick it up shortly.",
            payload={"order_id": order_id, "status": "assigned"}
        )

    def deliver_order(self, customer_id: str) -> Message:
        """Simulates the delivery process."""
        if not self.current_order:
            return None
            
        self.log(f"[{self.name}] 🛵 Zooming to customer...")
        time.sleep(1) # Simulate travel
        self.log(f"[{self.name}] 📦 Arrived at destination!")
        
        order_id = self.current_order.get("order_id")
        self.current_order = None # Clear job
        
        return Message(
            sender_id=self.id,
            recipient_id=customer_id,
            message_type=MessageType.DELIVERY_UPDATE,
            content="Your food has arrived! Enjoy!",
            payload={"order_id": order_id, "status": "delivered"}
        )
