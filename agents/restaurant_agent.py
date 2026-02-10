import json
from typing import List, Dict, Optional
from models.schemas import Message, MessageType, MenuItem, Order, OrderItem, OrderStatus, RejectionReason
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

class RestaurantAgent:
    def __init__(self, name: str, menu_path: str = "data/menu.json"):
        self.id = "restaurant_001"
        self.name = name
        self.menu_path = menu_path
        self.menu: Dict[str, MenuItem] = {}
        self.orders: Dict[str, Order] = {}
        self.log = print # Default log
        self._load_menu()
        
        # Initialize OpenAI client
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key:
            self.client = OpenAI(api_key=api_key)
        else:
            self.client = None

    def _load_menu(self):
        if os.path.exists(self.menu_path):
            with open(self.menu_path, 'r') as f:
                data = json.load(f)
                for item_data in data:
                    item = MenuItem(**item_data)
                    self.menu[item.id] = item
        else:
            print(f"Warning: Menu file not found at {self.menu_path}")

    def request_delivery(self, order_id: str, delivery_agent_id: str) -> Message:
        if order_id not in self.orders:
            return None
        
        order = self.orders[order_id]
        order.status = OrderStatus.READY_FOR_PICKUP
        
        return Message(
            sender_id=self.id,
            recipient_id=delivery_agent_id,
            message_type=MessageType.DELIVERY_REQUEST,
            content="Order ready for pickup.",
            payload={"order_details": {"order_id": order.id, "customer_id": order.customer_id}}
        )

    def receive_message(self, message: Message) -> Message:
        self.log(f"[{self.name}] Received message type: {message.message_type}")
        
        if message.message_type == MessageType.MENU_REQUEST:
            return self._handle_menu_request(message)
        elif message.message_type == MessageType.ORDER_REQUEST:
            return self._handle_order_request(message)
        elif message.message_type == MessageType.DELIVERY_CONFIRMATION:
             self.log(f"[{self.name}] Delivery confirmed for Order {message.payload.get('order_id')}.")
             return None
        else:
            rejection = RejectionReason(
                reason=f"Message type '{message.message_type}' not supported.",
                allowed_criteria=[t.value for t in MessageType],
                suggested_next_steps=["Send MENU_REQUEST", "Send ORDER_REQUEST"]
            )
            return Message(
                sender_id=self.id,
                recipient_id=message.sender_id,
                message_type=MessageType.ORDER_REJECTION, # Or a generic ERROR type if available
                content=f"Request rejected: {rejection.reason}",
                payload=rejection.model_dump()
            )

    def _handle_menu_request(self, message: Message) -> Message:
        menu_list = [item.model_dump() for item in self.menu.values() if item.available]
        return Message(
            sender_id=self.id,
            recipient_id=message.sender_id,
            message_type=MessageType.MENU_RESPONSE,
            content="Here is our menu.",
            payload={"menu": menu_list}
        )

    def _handle_order_request(self, message: Message) -> Message:
        try:
            order_data = message.payload.get("order_items", [])
            customer_id = message.sender_id
            
            order_items = []
            total_price = 0.0
            
            for item_data in order_data:
                item_id = item_data.get("menu_item_id")
                qty = item_data.get("quantity", 1)
                
                if item_id not in self.menu:
                    rejection = RejectionReason(
                        reason=f"Item ID {item_id} not found in menu.",
                        allowed_criteria=[item.name for item in self.menu.values() if item.available],
                        suggested_next_steps=["View Menu", "Check Item ID"]
                    )
                    return Message(
                        sender_id=self.id,
                        recipient_id=customer_id,
                        message_type=MessageType.ORDER_REJECTION,
                        content=f"Request rejected: {rejection.reason}",
                        payload=rejection.model_dump()
                    )
                
                menu_item = self.menu[item_id]
                if not menu_item.available:
                    self.log(f"[{self.name}] Rejecting order: Item {menu_item.name} is unavailable.")
                    rejection = RejectionReason(
                        reason=f"Item '{menu_item.name}' is currently unavailable.",
                        allowed_criteria=[item.name for item in self.menu.values() if item.available],
                        suggested_next_steps=["Choose another item", "View Menu"]
                    )
                    return Message(
                        sender_id=self.id,
                        recipient_id=customer_id,
                        message_type=MessageType.ORDER_REJECTION,
                        content=f"Request rejected: {rejection.reason}",
                        payload=rejection.model_dump()
                    )
                
                order_items.append(OrderItem(menu_item_id=item_id, quantity=qty, price_at_time=menu_item.price))
                total_price += menu_item.price * qty
            
            # Create Order
            new_order = Order(customer_id=customer_id, items=order_items, total_price=total_price)
            self.orders[new_order.id] = new_order
            self.log(f"[{self.name}] Order {new_order.id} created. Total: ${total_price}")
            
            # Confirmation Content
            confirmation_text = f"Order confirmed! Total: ${total_price}. Preparing your food now."
            if self.client:
                # LLM confirmation
                try:
                    prompt = f"You are {self.name}. Confirm an order for {len(order_items)} items costing ${total_price}. Be friendly."
                    response = self.client.chat.completions.create(
                        model="gpt-3.5-turbo",
                        messages=[{"role": "user", "content": prompt}]
                    )
                    confirmation_text = response.choices[0].message.content
                except Exception as e:
                    self.log(f"[{self.name}] LLM Error: {e}")
            
            return Message(
                sender_id=self.id,
                recipient_id=customer_id,
                message_type=MessageType.ORDER_CONFIRMATION,
                content=confirmation_text,
                payload={"order_id": new_order.id, "total_price": total_price}
            )

        except Exception as e:
            self.log(f"[{self.name}] Error processing order: {e}")
            return Message(
                sender_id=self.id,
                recipient_id=message.sender_id,
                message_type=MessageType.UNKNOWN,
                content="Something went wrong processing your order."
            )
