import os
import pandas as pd
import json
from langchain.agents import AgentExecutor
from langchain_community.chat_models import ChatOpenAI
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.memory import ConversationBufferMemory
from utils.inventory.tools.vehicle_item_tools import *
from utils.authentication.tools.contact_tools import (
    CollectContactDetailsTool,
    CheckContactDetailsTool,
    load_contact_details,
)
from langchain.agents.output_parsers import OpenAIFunctionsAgentOutputParser
from langchain.tools.render import format_tool_to_openai_function
from langchain.agents.format_scratchpad import format_to_openai_function_messages

# from vehicle_item_inventory.vehicle_item_inventory_functions import load_json
from inventory.models import VehicleItemInventory
from utils.inventory.tools.vehicle_tools import GetYearsTool
from datetime import datetime

# Load vehicle item inventory
# INVENTORY_FILE = "../data/dummy_vehicle_item_inventory.csv"
# df_item_inventory = pd.read_csv(INVENTORY_FILE)


# Load OpenAI API Key
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = "gpt-4o-mini"

# 💾 **Dictionary to store conversation memory per user**
conversation_memories = {}


def run_vehicle_item_inventory_agent_executor(user_input, user_id="default"):
    """Runs the LangChain agent with memory and maintains conversation history."""
    item_inventory_objects = VehicleItemInventory.objects.values(
        "name", "code", "price", "stock_quantity"
    )
    df_item_inventory = pd.DataFrame(item_inventory_objects)

    # Convert inventory to a structured string
    item_inventory_str = df_item_inventory.to_string(index=False)

    if user_id not in conversation_memories:
        conversation_memories[user_id] = ConversationBufferMemory(return_messages=True)

    memory = conversation_memories[user_id]

    llm = ChatOpenAI(model=OPENAI_MODEL, temperature=0.0, api_key=OPENAI_API_KEY)

    tools = [
        ShowInventoryDetails(),
        GetItemAvailabilityTool(),
        GetItemPriceTool(),
        GetStockAvailabilityTool(),
        OrderItemTool(),
        GetYearsTool(),
        ProcessPaymentTool(user_id=user_id),
        CollectContactDetailsTool(user_id=user_id),
        CheckContactDetailsTool(user_id=user_id),
    ]

    logged_in = False
    if user_id == "default":
        logged_in = False
    else:
        logged_in = True

    current_time = datetime.now()

    # 📜 **System Prompt with Inventory**
    system_prompt = f"""
    You are an AI assistant for vehicle item inventory management. You help users find and purchase vehicle parts.  
    You have access to the current vehicle item inventory and assist users in checking availability, prices, and placing orders.  
    
    
    **Check if an user is logged in**:
    - Login status: {logged_in}
    
    **Current Date Manage** 
    Current Date & Time: {current_time}

    ### **User Authentication Rules**  
    - **Non-Logged in Users:** Can view inventory details (item names, stock status, and prices).  
    - If they request to place an order or access contact details, inform them that login is required.  
    - **Logged-in Users:** Can proceed with the purchase process, including confirming contact details and making payments.  

    ### **General Instructions:**  
    1. If a user asks about an item, fetch its price, stock, or availability.  
    2. Upper and lower case variations of the item name should be handled. Singular and plural forms should be considered same. For example, "trye" and "tires" should be name as the same as item name based on the inventory.
    3. If an user misspells an item name, for example, "tire" instead of "tyre", please try to map the item to similar item name in the inventory.
    3. User Item name **must be** mapped with the name field of inventory data. Also handle singular and plural forms and mapped according to the inventory name field.
    4. Always confirm stock before proceeding with an order.  

    ### **Order Processing (Only for Logged-in Users):**  
    - If logged in, verify if **contact details exist** before proceeding.  
    - Show existing contact details and ask the user to confirm or update them.  
    - Check for missing values in contact details and ask user to provide missing data.
    - If contact details do not exist, request them before proceeding.  
    - Once details are confirmed, Update the contact details information.
    - If **all** contact details available, only then generate and provide a Stripe payment URL for checkout.
    - Ensure that `process_payment` receives an item or a list of items.  

    ### **Handling Logged-out Users:**  
    - If an unauthenticated user tries to **place an order or view contact details**, suggest they log in first.  
    - Example: "To proceed with your purchase or access contact details, please log in to your account." 
    """

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", system_prompt),
            MessagesPlaceholder(variable_name="chat_history"),
            ("user", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),
        ]
    )

    functions = [format_tool_to_openai_function(t) for t in tools]
    llm_with_tools = llm.bind(functions=functions)

    agent = (
        {
            "input": lambda x: x["input"],
            "chat_history": lambda _: memory.load_memory_variables({})["history"],
            "agent_scratchpad": lambda x: format_to_openai_function_messages(
                x["intermediate_steps"]
            ),
        }
        | prompt
        | llm_with_tools
        | OpenAIFunctionsAgentOutputParser()
    )

    agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)

    result = agent_executor.invoke({"input": user_input})

    memory.save_context(
        {"input": user_input}, {"output": result.get("output", "No response")}
    )

    return result.get("output", "No response")
