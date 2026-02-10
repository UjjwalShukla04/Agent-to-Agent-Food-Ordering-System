import os
import json
import time
from typing import List, Optional
from models.schemas import Message, MessageType, MenuItem, DecisionResult
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

class CustomerAgent:
    def __init__(self, name: str, preferences: dict):
        self.id = f"customer_{int(time.time())}"
        self.name = name
        self.preferences = preferences 
        self.current_order_id: Optional[str] = None
        self.log = print # Default to print, can be overridden

        # Initialize OpenAI client
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key:
            self.client = OpenAI(api_key=api_key)
        else:
            self.client = None
            print(f"[{self.name}] Warning: OPENAI_API_KEY not found. Falling back to simple logic.")

    def create_message(self, recipient_id: str, message_type: MessageType, content: str = "", payload: dict = None) -> Message:
        return Message(
            sender_id=self.id,
            recipient_id=recipient_id,
            message_type=message_type,
            content=content,
            payload=payload
        )

    def process_response(self, message: Message) -> Optional[Message]:
        self.log(f"[{self.name}] Received: {message.content} (Type: {message.message_type})")
        
        if message.message_type == MessageType.MENU_RESPONSE:
            return self._decide_order(message)
        elif message.message_type == MessageType.ORDER_CONFIRMATION:
            self.log(f"[{self.name}] Yay! Order confirmed. ID: {message.payload.get('order_id')}")
            # Do not return None here if we want to wait for delivery.
            # However, in the current simulation loop, we might need to keep the conversation 'open'
            # or simply react to the next message pushed by the system.
            return None 
        elif message.message_type == MessageType.ORDER_REJECTION:
            reason = message.content
            details = ""
            if message.payload:
                r = message.payload
                if "reason" in r:
                    reason = r["reason"]
                if "suggested_next_steps" in r:
                    details = f" Next steps: {', '.join(r['suggested_next_steps'])}"
            
            self.log(f"[{self.name}] Order Rejected. Reason: {reason}.{details}")
            return None
        elif message.message_type == MessageType.DELIVERY_UPDATE:
            self.log(f"[{self.name}] Food is here! {message.content}")
            return self.create_message(
                recipient_id=message.sender_id,
                message_type=MessageType.GREETING,
                content="Thank you for the delivery! 5 stars!"
            )
        return None

    def _decide_order(self, message: Message) -> Message:
        menu_data = message.payload.get("menu", [])
        
        if self.client:
            return self._decide_order_llm(message.sender_id, menu_data)
        else:
            return self._decide_order_simple(message.sender_id, menu_data)

    def _decide_order_simple(self, recipient_id: str, menu_data: List[dict]) -> Message:
        # Fallback to simple logic with structured preferences
        order_items = []
        self.log(f"[{self.name}] Browsing menu (Simple Logic)...")
        
        # Extract constraints
        categories = self.preferences.get("categories", [])
        budget = self.preferences.get("budget", None)
        # alcohol_allowed = self.preferences.get("alcohol_allowed", True) # Not easy to check without item metadata
        
        # Flatten keywords
        keywords = [c.lower() for c in categories]
        
        current_total = 0.0

        for item in menu_data:
            item_name = item['name'].lower()
            item_price = item['price']
            
            # Budget Check
            if budget and (current_total + item_price > float(budget)):
                continue

            # Category Check (Strict)
            item_category = item.get('category', '').lower()
            match = False
            
            if not keywords:
                match = True
            else:
                # Check explicit category first
                if item_category and item_category in keywords:
                    match = True
                # Fallback to name match only if category is missing (legacy support)
                elif not item_category: 
                    for kw in keywords:
                        if kw in item_name:
                            match = True
                            break
            
            if match:
                self.log(f"[{self.name}] Found something I like: {item['name']} (${item['price']})")
                order_items.append({"menu_item_id": item['id'], "quantity": 1})
                current_total += item_price
                break 
        
        if not order_items:
             return self.create_message(
                recipient_id=recipient_id,
                message_type=MessageType.GREETING,
                content="Nothing on the menu looks good to me (or over budget). Thanks anyway!"
            )
            
        return self.create_message(
            recipient_id=recipient_id,
            message_type=MessageType.ORDER_REQUEST,
            content="I would like to place an order.",
            payload={"order_items": order_items}
        )

    def _decide_order_llm(self, recipient_id: str, menu_data: List[dict]) -> Message:
        self.log(f"[{self.name}] Applying deterministic rules to filter menu...")

        # 1. Deterministic Filtering (The Rules Engine)
        prefs = self.preferences
        budget_limit = float(prefs.get('budget', 0) or 0)
        user_categories = [c.lower() for c in prefs.get('categories', [])]
        alcohol_allowed = prefs.get('alcohol_allowed', True)

        valid_candidates = []
        rejected_reasons = set()

        for item in menu_data:
            # Category Check
            item_category = item.get('category', '').lower()
            if user_categories and item_category not in user_categories:
                # Fallback: check name if category missing
                if not item_category:
                     match = False
                     for cat in user_categories:
                         if cat in item['name'].lower():
                             match = True
                             break
                     if not match:
                         rejected_reasons.add("Category Mismatch")
                         continue
                else:
                    rejected_reasons.add("Category Mismatch")
                    continue

            # Budget Check (Individual Item)
            if budget_limit > 0 and item['price'] > budget_limit:
                rejected_reasons.add("Budget Exceeded")
                continue
            
            # Alcohol Check (Mock - assuming 'alcohol' or 'drink' in category/name if not allowed)
            # In a real app, we'd have an is_alcohol flag. 
            # For now, let's assume 'Drinks' category might contain alcohol, but we don't have metadata.
            # Skipping for simplicity unless 'alcohol' is in name.
            if not alcohol_allowed and 'alcohol' in item['name'].lower():
                rejected_reasons.add("Alcohol Restricted")
                continue

            valid_candidates.append(item)

        # 2. Deterministic Rejection (No LLM needed)
        if not valid_candidates:
            self.log(f"[{self.name}] Deterministic Rejection: No items match criteria.")
            
            violated = list(rejected_reasons)
            
            # Smart Reason Generation
            reason_msg = "No items matched your specific constraints."
            suggestions = ["Cancel Order"]
            
            if "Category Mismatch" in violated:
                reason_msg = f"No items match {', '.join(user_categories)} constraint"
                suggestions.insert(0, f"Relax {', '.join(user_categories)} constraint")
                suggestions.insert(1, "View Full Menu")
            
            if "Budget Exceeded" in violated:
                reason_msg = f"No items within budget ${budget_limit}"
                suggestions.insert(0, "Increase budget")

            decision = DecisionResult(
                decision="REJECTED",
                reason=reason_msg,
                violated_constraints=violated,
                available_alternatives=[i['name'] for i in menu_data if i not in valid_candidates][:3], 
                suggested_next_actions=suggestions
            )
            
            return self.create_message(
                recipient_id=recipient_id,
                message_type=MessageType.GREETING, 
                content="I couldn't find anything on the menu that matches my strict preferences.",
                payload={"decision_result": decision.model_dump()}
            )

        # 3. LLM Selection (Only from Valid Candidates)
        self.log(f"[{self.name}] Found {len(valid_candidates)} valid items. Asking LLM to pick the best one...")
        
        pref_desc = f"Categories: {', '.join(prefs.get('categories', []))}. "
        if budget_limit > 0:
            pref_desc += f"Budget: ${budget_limit}. "
        
        system_prompt = (
            f"You are {self.name}, a hungry customer with these preferences: {pref_desc}"
            "You have a filtered list of VALID items that match your constraints. "
            "Select one or more items from this list to order. "
            "Do NOT hallucinate items not in the list. "
            "Return JSON with 'order_items' (list of {menu_item_id, quantity}) and 'reasoning'."
        )
        
        user_prompt = f"Valid Items: {json.dumps(valid_candidates)}"

        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                response_format={"type": "json_object"}
            )
            
            content = response.choices[0].message.content
            result = json.loads(content)
            order_items = result.get("order_items", [])
            reasoning = result.get("reasoning", "Looks good.")
            
            self.log(f"[{self.name}] AI Selection: {reasoning}")

            # Re-verify (Paranoid check, though input was filtered)
            final_items = []
            total_cost = 0.0
            valid_map = {i['id']: i for i in valid_candidates}
            
            for item in order_items:
                if item['menu_item_id'] in valid_map:
                    menu_item = valid_map[item['menu_item_id']]
                    cost = menu_item['price'] * item.get('quantity', 1)
                    if budget_limit > 0 and (total_cost + cost > budget_limit):
                         self.log(f"[{self.name}] Dropping item {menu_item['name']} to stay in budget.")
                         continue
                    final_items.append(item)
                    total_cost += cost
            
            if not final_items:
                 # Should be rare if candidates existed, but possible if LLM picked too many
                 return self._decide_order_simple(recipient_id, menu_data)

            decision = DecisionResult(
                decision="ACCEPTED",
                reason=reasoning,
                violated_constraints=[],
                available_alternatives=[],
                suggested_next_actions=["Place Order"]
            )

            return self.create_message(
                recipient_id=recipient_id,
                message_type=MessageType.ORDER_REQUEST,
                content=f"I'd like to order please. {reasoning}",
                payload={"order_items": final_items, "decision_result": decision.model_dump()}
            )

        except Exception as e:
            self.log(f"[{self.name}] LLM Error: {e}. Falling back to simple logic.")
            return self._decide_order_simple(recipient_id, menu_data)
