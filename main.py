import time
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from agents.restaurant_agent import RestaurantAgent
from agents.customer_agent import CustomerAgent
from agents.delivery_agent import DeliveryAgent
from models.schemas import MessageType, Message

console = Console()

def print_message(sender_name: str, content: str, style: str = "white"):
    console.print(Panel(Text(content, style=style), title=sender_name, expand=False))

def main():
    console.print("[bold blue]Starting Agent-to-Agent Food Ordering System Simulation...[/bold blue]\n")

    # 1. Initialize Agents
    restaurant = RestaurantAgent(name="Luigi's Pizza")
    customer = CustomerAgent(name="Alice", preferences=["Pizza", "Coke"])
    delivery = DeliveryAgent(name="Speedy Deliveries")

    console.print(f"[bold green]System:[/bold green] Agents initialized.")
    console.print(f" - Restaurant: {restaurant.name} (ID: {restaurant.id})")
    console.print(f" - Customer: {customer.name} (ID: {customer.id}, Likes: {customer.preferences})")
    console.print(f" - Delivery: {delivery.name} (ID: {delivery.id})")
    print("\n")

    # 2. Start Interaction: Customer asks for menu
    initial_msg = customer.create_message(
        recipient_id=restaurant.id,
        message_type=MessageType.MENU_REQUEST,
        content="Hello! Can I see the menu?"
    )
    
    print_message(customer.name, initial_msg.content, "cyan")
    
    # Simulation Loop
    current_msg = initial_msg
    active_agent = restaurant # Next one to process

    # Step 1: Customer <-> Restaurant Loop (Ordering)
    while current_msg:
        time.sleep(1) 
        
        if active_agent == restaurant:
            response = restaurant.receive_message(current_msg)
            if response:
                print_message(restaurant.name, response.content, "yellow")
                current_msg = response
                active_agent = customer
            else:
                break
        elif active_agent == customer:
            response = customer.process_response(current_msg)
            if response:
                print_message(customer.name, response.content, "cyan")
                current_msg = response
                active_agent = restaurant
            else:
                # Customer finished (either confirmed or rejected)
                # If confirmed, we check if we need delivery
                if current_msg.message_type == MessageType.ORDER_CONFIRMATION:
                     # Check the last message to see if it was a confirmation
                     pass
                current_msg = None 
                break

    # Step 2: Delivery Workflow (Explicit hand-off for simulation)
    # Ideally, this would be event-driven, but for this linear script:
    
    # Find the confirmed order (if any)
    last_order_id = None
    if restaurant.orders:
        # Get the most recent order
        last_order_id = list(restaurant.orders.keys())[-1]
    
    if last_order_id:
        console.print("\n[bold green]System:[/bold green] Order confirmed. Initiating delivery sequence...\n")
        
        # Restaurant requests delivery
        delivery_req = restaurant.request_delivery(last_order_id, delivery.id)
        if delivery_req:
            print_message(restaurant.name, delivery_req.content, "yellow")
            
            # Delivery Agent accepts
            delivery_resp = delivery.receive_message(delivery_req)
            print_message(delivery.name, delivery_resp.content, "magenta")
            
            # Simulate Delivery
            time.sleep(2)
            delivery_update = delivery.deliver_order(customer.id)
            print_message(delivery.name, delivery_update.content, "magenta")
            
            # Customer Reacts
            customer_resp = customer.process_response(delivery_update)
            if customer_resp:
                 print_message(customer.name, customer_resp.content, "cyan")

    console.print("\n[bold blue]Simulation Finished.[/bold blue]")

if __name__ == "__main__":
    main()
