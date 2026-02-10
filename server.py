from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict
import os

from agents.restaurant_agent import RestaurantAgent
from agents.customer_agent import CustomerAgent
from agents.delivery_agent import DeliveryAgent
from models.schemas import MessageType, Message, WorkflowState

app = FastAPI()

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- State Management ---
class SimulationState:
    def __init__(self):
        self.restaurant: Optional[RestaurantAgent] = None
        self.customer: Optional[CustomerAgent] = None
        self.delivery: Optional[DeliveryAgent] = None
        self.messages: List[Dict] = []
        self.logs: List[str] = [] # Layer 2: Agent Reasoning Logs
        self.current_msg: Optional[Message] = None
        self.active_agent: str = "init" # init, restaurant, customer, delivery, done
        self.workflow_state: WorkflowState = WorkflowState.IDLE
        self.step_count: int = 0

state = SimulationState()

def log_event(message: str):
    """Helper to add log events to the state."""
    state.logs.append(message)
    # Also print to console for debugging
    print(f"[LOG] {message}")

# --- API Models ---
class CustomerPreferences(BaseModel):
    categories: List[str]
    dietary_restrictions: List[str] = []
    budget: Optional[float] = None
    alcohol_allowed: bool = True

class InitRequest(BaseModel):
    customer_name: str
    preferences: CustomerPreferences
    api_key: Optional[str] = None

class MessageDTO(BaseModel):
    sender: str
    content: str
    type: str # user, assistant, system
    payload: Optional[Dict] = None

class StateResponse(BaseModel):
    messages: List[MessageDTO]
    logs: List[str]
    active_agent: str
    workflow_state: WorkflowState
    step_count: int
    is_active: bool

# --- Endpoints ---

@app.post("/api/init")
def init_simulation(req: InitRequest):
    global state
    state = SimulationState()
    
    if req.api_key:
        os.environ["OPENAI_API_KEY"] = req.api_key
    
    # Initialize Agents with Logger
    state.restaurant = RestaurantAgent(name="Luigi's Pizza")
    state.customer = CustomerAgent(name=req.customer_name, preferences=req.preferences.model_dump())
    # Monkey-patch or inject logger if possible, or just log from here for now
    # Ideally, modify agents to accept a logger callback.
    # For now, I'll log key events from the server side where possible, 
    # and maybe monkey-patch print in agents if I really want to capture their internal print statements?
    # Better: Let's modify agents to accept a log_callback.
    
    # Inject log callback
    state.customer.log = log_event
    state.restaurant.log = log_event
    state.delivery = DeliveryAgent(name="Speedy Deliveries")
    state.delivery.log = log_event

    log_event(f"Simulation initialized with Customer: {state.customer.name}")
    log_event(f"Preferences: {req.preferences.categories}, Budget: {req.preferences.budget}")
    
    # Start interaction
    initial_msg = state.customer.create_message(
        recipient_id=state.restaurant.id,
        message_type=MessageType.MENU_REQUEST,
        content="Hello! Can I see the menu?"
    )
    
    state.messages.append({
        "sender": state.customer.name, 
        "content": initial_msg.content, 
        "type": "user" # Customer is "user" in UI
    })
    log_event(f"{state.customer.name} sent MENU_REQUEST")
    
    state.current_msg = initial_msg
    state.active_agent = "restaurant"
    state.workflow_state = WorkflowState.IDLE # Initially IDLE until menu is shown? Or maybe starting triggers it.
    
    return {"status": "initialized", "active_agent": state.active_agent}

@app.get("/api/state", response_model=StateResponse)
def get_state():
    return StateResponse(
        messages=[MessageDTO(**m) for m in state.messages],
        logs=state.logs,
        active_agent=state.active_agent,
        workflow_state=state.workflow_state,
        step_count=state.step_count,
        is_active=state.active_agent != "done"
    )

@app.post("/api/step")
def step_simulation():
    global state
    if state.active_agent == "done" or not state.current_msg:
        return {"status": "done", "message": "Simulation finished"}

    current_msg = state.current_msg
    active_agent_name = state.active_agent
    
    response = None
    
    # Logic similar to main.py / streamlit_app.py
    
    # 1. Restaurant Turn
    if active_agent_name == "restaurant":
        response = state.restaurant.receive_message(current_msg)
        if response:
            state.messages.append({"sender": state.restaurant.name, "content": response.content, "type": "assistant"})
            
            # State Transition Logic
            if response.message_type == MessageType.MENU_RESPONSE:
                state.workflow_state = WorkflowState.MENU_SHOWN
            elif response.message_type == MessageType.ORDER_CONFIRMATION:
                state.workflow_state = WorkflowState.ORDER_CONFIRMED
            elif response.message_type == MessageType.ORDER_REJECTION:
                state.workflow_state = WorkflowState.IDLE # Reset to IDLE or stay in previous state? IDLE forces restart/retry.

            if response.message_type == MessageType.ORDER_CONFIRMATION:
                state.active_agent = "customer_wait" # Transition state
                state.current_msg = response
            else:
                state.current_msg = response
                state.active_agent = "customer"
        else:
            state.active_agent = "done"

    # 2. Customer Turn
    elif active_agent_name == "customer":
        response = state.customer.process_response(current_msg)
        if response:
            state.messages.append({"sender": state.customer.name, "content": response.content, "type": "user", "payload": response.payload})
            
            # Check for Rejection/Termination
            if response.payload and "decision_result" in response.payload:
                decision = response.payload["decision_result"]
                if decision.get("decision") == "REJECTED":
                    log_event(f"Simulation ended: Customer rejected menu. Reason: {decision.get('reason')}")
                    state.active_agent = "done"
                    # Optionally reset workflow state or keep it to show context
                    # state.workflow_state = WorkflowState.IDLE 
                    return get_state()

            # State Transition Logic
            if response.message_type == MessageType.ORDER_REQUEST:
                state.workflow_state = WorkflowState.ORDER_PENDING
            
            state.current_msg = response
            state.active_agent = "restaurant"
        else:
            # Customer might return None if satisfied or rejected (legacy)
            state.active_agent = "done"

    # 3. Delivery Trigger
    elif active_agent_name == "customer_wait":
        # Customer silently processes confirmation
        state.customer.process_response(current_msg)
        
        # Restaurant requests delivery
        if state.restaurant.orders:
            last_order_id = list(state.restaurant.orders.keys())[-1]
            delivery_req = state.restaurant.request_delivery(last_order_id, state.delivery.id)
            
            if delivery_req:
                state.messages.append({"sender": state.restaurant.name, "content": delivery_req.content, "type": "assistant"})
                state.current_msg = delivery_req
                state.active_agent = "delivery"
                # Not a visible state change for user yet, still confirmed/preparing
            else:
                state.active_agent = "done"
        else:
            state.active_agent = "done"

    # 4. Delivery Agent Turn
    elif active_agent_name == "delivery":
        response = state.delivery.receive_message(current_msg)
        if response:
             state.messages.append({"sender": state.delivery.name, "content": response.content, "type": "assistant"})
             
             if response.message_type == MessageType.DELIVERY_CONFIRMATION:
                 state.workflow_state = WorkflowState.DELIVERY_ASSIGNED
                 
             state.current_msg = response
             state.active_agent = "delivery_delivering"
        else:
            state.active_agent = "done"

    # 5. Delivery Execution
    elif active_agent_name == "delivery_delivering":
        delivery_update = state.delivery.deliver_order(state.customer.id)
        if delivery_update:
            state.messages.append({"sender": state.delivery.name, "content": delivery_update.content, "type": "assistant"})
            
            if delivery_update.message_type == MessageType.DELIVERY_UPDATE:
                 state.workflow_state = WorkflowState.COMPLETED
            
            state.current_msg = delivery_update
            state.active_agent = "customer_receive"
        else:
            state.active_agent = "done"

    # 6. Customer Final Receipt
    elif active_agent_name == "customer_receive":
        response = state.customer.process_response(current_msg)
        if response:
            state.messages.append({"sender": state.customer.name, "content": response.content, "type": "user"})
        
        state.active_agent = "done"

    state.step_count += 1
    return get_state()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
