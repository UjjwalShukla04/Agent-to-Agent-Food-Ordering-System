# Agent-to-Agent Food Ordering System

This project demonstrates a multi-agent system where a Customer Agent autonomously interacts with a Restaurant Agent to order food.

## Project Structure

- `agents/`: Contains the agent implementations.
    - `restaurant_agent.py`: Manages the menu and processes orders.
    - `customer_agent.py`: Simulates a customer with preferences who places orders.
- `models/`: Contains Pydantic data models (`Order`, `MenuItem`, `Message`) for structured communication.
- `data/`: Contains the data files (e.g., `menu.json`).
- `main.py`: The orchestrator script that runs the simulation.

## How it Works

1. **Initialization**: 
    - The **Restaurant Agent** loads its menu from `data/menu.json`.
    - The **Customer Agent** is initialized with a set of food preferences (e.g., "Pizza", "Coke").
2. **Interaction**:
    - The Customer sends a `MENU_REQUEST` to the Restaurant.
    - The Restaurant replies with a `MENU_RESPONSE` containing the available items.
    - The Customer filters the menu based on its preferences and sends an `ORDER_REQUEST`.
    - The Restaurant validates the order, calculates the total, and sends an `ORDER_CONFIRMATION`.

## Running the Simulation

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Run the simulation:
   ```bash
   python main.py
   ```

## Future Enhancements
- Add a Delivery Agent.
- Integrate LLMs (e.g., OpenAI, Gemini) for natural language processing instead of structured logic.
- Build a FastAPI backend to allow agents to run as separate services.
