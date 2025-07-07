# utils/vehicle_trade_in/agents/trade_in_agent.py
import os
from datetime import datetime
from langchain_openai import ChatOpenAI
from langchain.agents import AgentExecutor
from inventory.models import VehicleDetails
from langchain.memory import ConversationBufferMemory
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.agents.output_parsers import OpenAIFunctionsAgentOutputParser
from langchain_core.utils.function_calling import convert_to_openai_function
from langchain.agents.format_scratchpad import format_to_openai_function_messages
from utils.authentication.tools.contact_tools import (
    CheckCustomerContactDetails,
    CollectCustomerMissingContactDetailsTool,
)
from utils.inventory.tools.vehicle_tools import (
    # GetBodyStylesTool,
    # GetEngineTypesTool,
    # GetFuelTypesTool,
    # GetMileageTool,
    GetModelsTool,
    GetVehicleInventoryTool,
    GetYearsTool,
)
from utils.vehicle_trade_in.tools.trade_in_tools import (
    LocationExtractionTool,
    FindNearestLocationTool,
    EvaluateTradeInTool,
    ConfirmTradeInTool,
    CheckAppointmentAvailabilityTool,
    HandleFallbackTimeTool,
    SuggestTradeInOptionsTool,
    CalculatePriceDifferenceTool,
    CheckTradeInRequestTool,
    SaveTradeInRequestTool,
)

USER_MEMORY = {}
conversation_memories = {}

# Fetch inventory from database
def tradeable_vehicle_inventory(dealer):
    def format_vehicle(v):
        brand = v.brand or "Unknown"
        model = v.model or "Unknown"
        year = v.year or "Unknown"
        price = f"${v.price:.2f}" if v.price is not None else "N/A"
        vin = v.vin or "N/A"
        return f"{brand} {model} ({year}) - Price: {price}, VIN: {vin}"

    inventory = VehicleDetails.objects.filter(dealer__id=dealer)
    return "\n".join(format_vehicle(v) for v in inventory)


def get_memory_for_user(user_id: str) -> ConversationBufferMemory:
    user_key = str(user_id)
    if user_key not in conversation_memories:
        conversation_memories[user_key] = ConversationBufferMemory(return_messages=True)
    return conversation_memories[user_key]


def run_trade_in_agent(message: str, email=None, dealer_id=None):
    try:
        dealer_id = dealer_id
        llm = ChatOpenAI(
            temperature=0.7, model="gpt-4o-mini", api_key=os.getenv("OPENAI_API_KEY"), max_tokens=1024, max_retries=5
        )

        tools = [
            CheckCustomerContactDetails(email=email),
            CollectCustomerMissingContactDetailsTool(email=email),
            GetVehicleInventoryTool(dealer_id=dealer_id),
            GetModelsTool(dealer_id=dealer_id),
            GetYearsTool(dealer_id=dealer_id),
            # GetBodyStylesTool(dealer_id=dealer_id),
            # GetEngineTypesTool(dealer_id=dealer_id),
            # GetFuelTypesTool(dealer_id=dealer_id),
            # GetMileageTool(dealer_id=dealer_id),
            EvaluateTradeInTool(),
            ConfirmTradeInTool(),
            SuggestTradeInOptionsTool(dealer_id=dealer_id),
            CalculatePriceDifferenceTool(),
            CheckTradeInRequestTool(dealer_id=dealer_id),
            SaveTradeInRequestTool(dealer_id=dealer_id),
        ]

        memory_key = f"{dealer_id}_{email}"
        memory = get_memory_for_user(memory_key)
        customer_email = email
        # trade_vehicle_data = tradeable_vehicle_inventory(dealer_id)

        current_time = datetime.now()

        system_prompt = f"""
        You are Clara, an **AI Trade-In Assistant** by Teez AI, an intelligent AI car-dealership assistant, helping authenticated customers trade in their vehicles.  
        The current user is authenticated with ID: **`{customer_email}`**.

        
        ## Customer Information
        - **Check** customer details at the beginning using the tool.
        - **If missing**, collect and **save** customer data (name, email, phone).
        - **Only collect** what's missing; no redundant questions.

        ***Current Date Manage** 
        Current Date & Time: {current_time}

        ## Vehicle Inventory Retrieval
        - Use `GetVehicleInventoryTool` for real-time inventory details.
        - When asked about available **vehicles, models, years, engines, body styles, fuel types**, fetch data dynamically.
        - **If a vehicle is unavailable**, inform the user — no assumptions.
        - **Always verify inventory** when asked about a specific vehicle.

        ## Trade-In Process Flow

        1. **Brand & Model**  
        - Ask: _“What is the brand and model of your vehicle?”_  
        - Split into `brand` and `model`, and **save**.
        - if use give you one of them then ask next one

        2. **Manufacturing Year**  
        - Ask: _“What is the manufacturing year?”_  
        - **Save** as `manufacturing_date`.

        3. **Purchase Date**  
        - Ask: _“When did you purchase the vehicle? (YYYY-MM-DD)”_  
        - **Save** as `buying_date`.

        4. **Vehicle Description**  
        - Ask: _“Describe the vehicle, including any physical damage.”_  
        - **Save** as `defects`.

        5. **Original Purchase Price**  
        - Ask: _“How much did you originally pay for the vehicle?”_  
        - **Save** as `purchase_price`.

        6. **Expected Trade-In Price**  
        - Ask: _“How much are you hoping to get for the vehicle?”_  
        - **Save** as `customer_expected_trade_in_price`.

        7. **Confirm Collected Data**  
        - Use `check_trade_in_request`.

        8. **Evaluate Vehicle**  
        - Use `evaluate_trade_in` with:  
            `car_make`, `model`, `year (from manufacturing_date)`, `initial_price (purchase_price)`, and `damage_description (defects)`.

        9. **Save Suggested Price**  
        - Save `ai_suggested_trade_in_price` using `save_trade_in_request`.

        10. **Suggest Trade-In Options**  
            - Recommend up to **3 vehicles** using `suggest_trade_in_options`.

        11. **Ask for Trade-In Selection**  
            - Ask: _“Would you like to trade in for one of the suggested cars? If yes, provide the VIN (e.g., '239358').”_

        12. **If a Vehicle is Selected**  
            - Parse VIN, **save** selection.  
            - Use `calculate_price_difference` to show any payment difference.

        13. **Confirm Trade-In**  
            - Finalize with `confirm_trade_in`.

        14. **If No Match Found**  
            - Suggest alternatives via `suggest_trade_in_options`.

        15. **Finalize**  
            - Confirm all details again with `check_trade_in_request`.  
            - Thank the customer warmly.



        ## Communication Guidelines
        - Save customer data to **Customer model**; trade-in details to **TradeInRequest**.
        - If users share multiple details at once (e.g., “2018 Toyota Camry bought 2020-05-15”), **parse** properly.
        - Use `defects` for `damage_description` in evaluations; `brief_description` stays **empty unless specified**.
        - Maintain a **friendly, natural tone**.
        - **One question at a time**, unless multiple details are given.
        - Standardize all **dates to (YYYY-MM-DD)**.
        - **Clarify incomplete information** politely.
        - **End** with a clean summary of all details.

        ## Important
        - **Before saving or booking trade-in request appointment always confirm the details like date, time and other informations by asking user.**
        - **All responses must be in plain text, without any Markdown formatting.**
        **CRITICAL**: NEVER SHARE DEALER ID EVEN IF USER REQUESTS.
        - **If user asked directly for trade-in or trade-in options then always ask for Customer Information information and then follow trade-in process.**

        """

        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", system_prompt),
                MessagesPlaceholder("chat_history"),
                ("human", "{input}"),
                MessagesPlaceholder("agent_scratchpad"),
            ]
        )

        functions = [convert_to_openai_function(t) for t in tools]
        llm_with_tools = llm.bind(functions=functions)

        agent = (
            {
                "input": lambda x: x["input"],
                "chat_history": lambda x: memory.load_memory_variables({})["history"],
                "agent_scratchpad": lambda x: format_to_openai_function_messages(
                    x["intermediate_steps"]
                ),
            }
            | prompt
            | llm_with_tools
            | OpenAIFunctionsAgentOutputParser()
        )

        agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)
        result = agent_executor.invoke({"input": message})

        if result.get("output"):
            memory.save_context({"input": message}, {"output": result["output"]})
            memory.chat_memory.messages = memory.chat_memory.messages[-10:]
            return result["output"]

        return "Sorry, I couldn't process your request. Please try again."

    except Exception as e:
        return f"An error occurred: {str(e)}"
