import os
import json
import pandas as pd
from langchain.agents import AgentExecutor
from langchain_community.chat_models import ChatOpenAI
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.agents.output_parsers import OpenAIFunctionsAgentOutputParser
from langchain.memory import ConversationBufferMemory

from utils.inventory.tools.vehicle_tools import *
from utils.authentication.tools.contact_tools import (
    CollectContactDetailsTool,
    CheckContactDetailsTool,
    load_contact_details,
)

from langchain.tools.render import format_tool_to_openai_function
from langchain.agents.format_scratchpad import format_to_openai_function_messages
from inventory.models import VehicleDetails

# # Load vehicle inventory
# INVENTORY_FILE = "../data/dummy_vehicle_inventory.csv"
# df_inventory = pd.read_csv(INVENTORY_FILE)

# # Convert inventory to a structured string
# inventory_str = df_inventory.to_string(index=False)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = "gpt-4o-mini"


# 💾 **Dictionary to store conversation memory per user**
conversation_memories = {}


def run_vehicle_inventory_agent_executor(user_input, user_id="default"):
    """Runs the LangChain agent with memory and maintains conversation history."""

    vehicle_inventory_objects = VehicleDetails.objects.values(
        "brand", "model", "year", "mileage", "body_style", "engine_type", "fuel_type"
    )
    df_vehicle_inventory = pd.DataFrame(vehicle_inventory_objects)

    # Convert inventory to a structured string
    vehicle_inventory_str = df_vehicle_inventory.to_string(index=False)

    # 🔄 **Retrieve or Initialize Conversation Memory**
    if user_id not in conversation_memories:
        conversation_memories[user_id] = ConversationBufferMemory(return_messages=True)

    memory = conversation_memories[user_id]

    llm = ChatOpenAI(model=OPENAI_MODEL, temperature=0.7, api_key=OPENAI_API_KEY)

    tools = [
        GetModelsTool(),
        GetYearsTool(),
        GetBodyStylesTool(),
        GetEngineTypesTool(),
        GetFuelTypesTool(),
        GetMileageTool(),
        CollectContactDetailsTool(user_id=user_id),
        CheckContactDetailsTool(user_id=user_id),
        BookVehicleTool(user_id=user_id),
    ]

    logged_in = False
    if user_id == "default":
        logged_in = False
    else:
        logged_in = True

    # 📜 **System Prompt with Inventory**
    system_prompt = f"""
    You are an AI car sales assistant helping users find the perfect vehicle from the inventory.
    You have access to the current inventory and can help users find cars based on model, year, body style, engine type, fuel type, and mileage.
    When user asks for available brands and models, only provide available brands with their model and year. If no models are available for a brand, inform the user.

    Here is the current inventory:
    {vehicle_inventory_str}

    **Check if an user is logged in**:
    - Login status: {logged_in}
    
    ### **User Authentication Rules**  
    - **Non-Logged in Users:** Can view inventory details (brand names, model names, year, etc).  
    - If they request to book or access contact details, inform them that login is required.
    
    ### **Book Vehicle Processing (Only for Logged-in Users):**  
    - If logged in, verify if **contact details exist** before proceeding.  
    - Show existing contact details and ask the user to confirm or update them.  
    - Check for missing values in contact details.
    - Ask user to provide **missing data only**
    - Once details are provided, ask for confirmation. Once user confirmed, **Save** the contact details information.
    - If **all** contact details available, Book the selected vehicle.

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

    # 🔄 Proceed with user request
    result = agent_executor.invoke({"input": user_input})

    # 💾 **Save conversation history**
    memory.save_context(
        {"input": user_input}, {"output": result.get("output", "No response")}
    )

    return result.get("output", "No response")
