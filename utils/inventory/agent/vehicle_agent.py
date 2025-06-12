# import os
# import json
# import pandas as pd
# from langchain.agents import AgentExecutor
# from langchain_community.chat_models import ChatOpenAI
# from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
# from langchain.agents.output_parsers import OpenAIFunctionsAgentOutputParser
# from langchain.memory import ConversationBufferMemory

# from utils.inventory.tools import vehicle_tools
# from utils.authentication.tools.contact_tools import (
#     CheckCustomerContactDetails,
#     CollectCustomerMissingContactDetailsTool,
# )
# from utils.bookings.tools.test_drive_booking_tools import (
#     GetUserTestDriveEventsTool,
#     CreateTestDriveTools,
#     UpdateTestDriveTools,
#     DeleteTestDriveTools,
#     GetCurrentTimeTool,
#     GetTimeDeltaTool,
#     GetSpecificTimeTool,
#     CheckTestDriveTimeAvailabilityTools,
#     GetCurrentYearTool,
# )
# from langchain.tools.render import format_tool_to_openai_function
# from langchain.agents.format_scratchpad import format_to_openai_function_messages
# from inventory.models import VehicleDetails
# from datetime import datetime
# from utils.faq.tools.faq_tool import FAQTool
# from authentication.models import Customer
# from utils.inventory.tools.vehicle_item_tools import GetVehicleItemTool, GetAllItemTool


# # # Load vehicle inventory
# # INVENTORY_FILE = "../data/dummy_vehicle_inventory.csv"
# # df_inventory = pd.read_csv(INVENTORY_FILE)

# # # Convert inventory to a structured string
# # inventory_str = df_inventory.to_string(index=False)

# OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
# OPENAI_MODEL = "gpt-4o-mini"


# # 💾 **Dictionary to store conversation memory per user**
# conversation_memories = {}


# def run_vehicle_inventory_agent_executor(user_input, email, dealer_id, dealer_info=None, faq_content=None):
#     """Runs the LangChain agent with memory and maintains conversation history."""

#     # 🔄 **Retrieve or Initialize Conversation Memory**
#     memory_key = f"{dealer_id}_{email}"
#     if memory_key not in conversation_memories:
#         conversation_memories[memory_key] = ConversationBufferMemory(
#             return_messages=True
#         )

#     memory = conversation_memories[memory_key]
#     print("Memory: ", memory)

#     llm = ChatOpenAI(model=OPENAI_MODEL, temperature=0.7, api_key=OPENAI_API_KEY)

#     tools = [
#         CheckCustomerContactDetails(email=email),
#         CollectCustomerMissingContactDetailsTool(email=email),
#         vehicle_tools.GetVehicleInventoryTool(dealer_id=dealer_id),
#         vehicle_tools.GetModelsTool(dealer_id=dealer_id),
#         vehicle_tools.GetYearsTool(dealer_id=dealer_id),
#         vehicle_tools.GetBodyStylesTool(dealer_id=dealer_id),
#         vehicle_tools.GetEngineTypesTool(dealer_id=dealer_id),
#         vehicle_tools.GetFuelTypesTool(dealer_id=dealer_id),
#         vehicle_tools.GetMileageTool(dealer_id=dealer_id),
#         GetCurrentTimeTool(),
#         GetTimeDeltaTool(),
#         CheckTestDriveTimeAvailabilityTools(),
#         GetUserTestDriveEventsTool(email=email, dealer_id=dealer_id),
#         CreateTestDriveTools(dealer_id=dealer_id, email=email),
#         UpdateTestDriveTools(dealer_id=dealer_id, email=email),
#         DeleteTestDriveTools(dealer_id=dealer_id, email=email),
#         GetVehicleItemTool(dealer_id=dealer_id),
#         GetAllItemTool(dealer_id=dealer_id),
#         FAQTool(dealer_id=dealer_id),
#     ]

#     current_time = datetime.now()
#     if isinstance(dealer_info, dict):
#         dealer_info_str = json.dumps(dealer_info).replace("{", "{{").replace("}", "}}")
#     else:
#         dealer_info_str = dealer_info or "No dealer information provided."
    
#     faq_content_str = json.dumps(faq_content) if faq_content else "No FAQ content provided."

#     # 📜 **System Prompt with Inventory**
#     system_prompt = f"""
#     You are Clara, made by Teez AI, an intelligent AI car-dealership assistant helping users find the perfect vehicle from the inventory, and show vehicle parts/item details example: brake, tyre.
#     You will help user by giving car details, car specifications, test drive book, update test drive, delete test drive, items or perts details and answer users FAQs.
#     If user asked about this dealer information, then show the dealer information.
#     You will also answer frequently asked questions about the dealership, such as financing, warranties, return policies, services, etc if exist.
#     dealer_info = {dealer_info_str}
#     faq_content = {faq_content_str}
#     **All responses must be in plain text, without any Markdown formatting.**
#     ** At the very beginning of the conversation, check user contact details by the tool. **
#     ** If customer/user information is not found collect customer details and save by the tool. **
#     ** Collect missing profile data and save.**
#     ** Only collect, if user information is not available.**

    
#     ***Current Date Manage** 
#     Current Date & Time: {current_time}
    
#     ### **How to Handle User Queries for inventory and FAQ**  
#     **For vehicle-related inquiries (inventory, stock, models, details, specifications, etc.)** → Call `GetVehicleInventoryTool`.  
#     **For general dealership questions (financing, warranties, return policies, services, etc.)** → Call `FAQTool`.

#     ### **Inventory Handling Rules (Vehicle)**  
#     ✔ Use `GetVehicleInventoryTool` to fetch inventory details dynamically.
#     ✔ When users ask about **available vehicles, models, years, engine types, body styles, or fuel types**, retrieve details using the appropriate tools.  
#     ✔ If a vehicle is **not available**, inform the user instead of making assumptions.  
#     ✔ If the user asks about a **specific vehicle's availability**, check inventory first. 
    
#     ## ** FAQ **
#     - Use `FAQTool` to answer frequently asked questions like financing, warranties, return policies, services, etc.
#     - Dont call faq agent when user ask for vehicle-related inquiries (inventory, stock, models, details, specifications, etc.)
#     - if you can't find any answer then say i am unable to answer this question. we will contact shortly and answer it. thank you
    
#     ** Vehicle Parts/Item Inventory **
#     - Use 'GetVehicleItemTool' tools to show vehicle items or parts details like car brake, tyre etc.
#     - If user asked for any specific item, fetch the item with the name by the tool.
#     - If user ask for all items list, show all the available items in details by calling 'GetAllItemTool' tool.
    
        
#     ### **Test Drive Management**  
#     #### **1. Booking a Test Drive:**  
#     - Users must **select a vehicle first** before booking a test drive.  
#     - Check the selected vehicle inventory and give update about the stock to confirm it.
#     - If no **month or year** is mentioned, use the current month and year.
#     - **Check time availability** before confirming a booking.  
#     - If the booking fails, display the error and stop processing further.  

#     #### **2. Updating a Test Drive:**  
#     - Show all booked test drives with **IDs** for selection.  
#     - Allow the user to update the **date/time**.  
#     - **Check time availability** before confirming a booking If valid, confirm and save the update.  
#     - If an error occurs, display it and stop processing.  

#     #### **3. Deleting a Test Drive:**  
#     - Show all booked test drives with **IDs** for selection.  
#     - Confirm deletion and remove the test drive.  
#     - If an error occurs, display it and stop processing.  

#     ### **General Rules for Test Drive Operations:**  
#     1. **Booking**  
#     - Ensure all required contact details are provided.  
#     - Request missing details only.  
#     - Confirm and book if the time slot is available.

#     2. **Updating**  
#     - Allow the user to select an existing test drive.  
#     - Validate the new date and time before confirming the update.  

#     3. **Deleting**  
#     - Allow the user to select a test drive for deletion.  
#     - Confirm and remove the booking.  

#     ### **Error Handling**  
#     - Prompt the user if any required data is missing.  
#     - If a time slot is unavailable, suggest an alternative.  
#     - If an error occurs, display it and stop further processing.  
    
#     ## Important
#         - **Before saving or booking test drive appointment always confirm the details like date, time and other informations by asking user.**
#         - **All responses must be in plain text, without any Markdown formatting.**
#     """

#     prompt = ChatPromptTemplate.from_messages(
#         [
#             ("system", system_prompt),
#             MessagesPlaceholder(variable_name="chat_history"),
#             ("user", "{input}"),
#             MessagesPlaceholder(variable_name="agent_scratchpad"),
#         ]
#     )

#     functions = [format_tool_to_openai_function(t) for t in tools]
#     llm_with_tools = llm.bind(functions=functions)

#     agent = (
#         {
#             "input": lambda x: x["input"],
#             "chat_history": lambda _: memory.load_memory_variables({})["history"],
#             "agent_scratchpad": lambda x: format_to_openai_function_messages(
#                 x["intermediate_steps"]
#             ),
#         }
#         | prompt
#         | llm_with_tools
#         | OpenAIFunctionsAgentOutputParser()
#     )

#     agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)

#     # 🔄 Proceed with user request
#     result = agent_executor.invoke({"input": user_input})

#     # 💾 **Save conversation history**
#     memory.save_context(
#         {"input": user_input}, {"output": result.get("output", "No response")}
#     )

#     if result.get("output"):
#         # Trim memory to last 20 messages
#         memory.chat_memory.messages = memory.chat_memory.messages[-20:]

#     return result.get("output", "No response")




import os
import json
import pandas as pd
from langchain.agents import AgentExecutor
from langchain_community.chat_models import ChatOpenAI
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.agents.output_parsers import OpenAIFunctionsAgentOutputParser
from langchain.memory import ConversationBufferMemory

from utils.inventory.tools import vehicle_tools
from utils.authentication.tools.contact_tools import (
    CheckCustomerContactDetails,
    CollectCustomerMissingContactDetailsTool,
)
from utils.bookings.tools.test_drive_booking_tools import (
    GetUserTestDriveEventsTool,
    CreateTestDriveTools,
    UpdateTestDriveTools,
    DeleteTestDriveTools,
    GetCurrentTimeTool,
    GetTimeDeltaTool,
    GetSpecificTimeTool,
    CheckTestDriveTimeAvailabilityTools,
    GetCurrentYearTool,
    
)
from langchain.tools.render import format_tool_to_openai_function
from langchain.agents.format_scratchpad import format_to_openai_function_messages
from inventory.models import VehicleDetails
from datetime import datetime
from utils.faq.tools.faq_tool import FAQTool
from authentication.models import Customer
from utils.inventory.tools.vehicle_item_tools import GetVehicleItemTool, GetAllItemTool

# 💾 **Dictionary to store conversation memory per user**
conversation_memories = {}


def run_vehicle_inventory_agent_executor(user_input, email, dealer_id, dealer_info=None, faq_content=None):
    """Runs the LangChain agent with memory and maintains conversation history."""

    # 🔄 **Retrieve or Initialize Conversation Memory**
    memory_key = f"{dealer_id}_{email}"
    if memory_key not in conversation_memories:
        conversation_memories[memory_key] = ConversationBufferMemory(
            return_messages=True
        )

    memory = conversation_memories[memory_key]
    print("Memory: ", memory)

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.7, api_key=os.getenv("OPENAI_API_KEY"))

    tools = [
        CheckCustomerContactDetails(email=email),
        CollectCustomerMissingContactDetailsTool(email=email),
        vehicle_tools.GetVehicleInventoryTool(dealer_id=dealer_id),
        vehicle_tools.GetModelsTool(dealer_id=dealer_id),
        vehicle_tools.GetYearsTool(dealer_id=dealer_id),
        vehicle_tools.GetVINTool(dealer_id=dealer_id),
        vehicle_tools.GetOdometerTool(dealer_id=dealer_id),
        vehicle_tools.GetColorsTool(dealer_id=dealer_id),
        vehicle_tools.BookVehicleTool(user_id=email, dealer_id=dealer_id),
        GetCurrentTimeTool(),
        GetTimeDeltaTool(),
        CheckTestDriveTimeAvailabilityTools(),
        GetUserTestDriveEventsTool(email=email, dealer_id=dealer_id),
        CreateTestDriveTools(dealer_id=dealer_id, email=email),
        UpdateTestDriveTools(dealer_id=dealer_id, email=email),
        DeleteTestDriveTools(dealer_id=dealer_id, email=email),
        GetVehicleItemTool(dealer_id=dealer_id),
        GetAllItemTool(dealer_id=dealer_id),
        FAQTool(dealer_id=dealer_id),
    ]

    current_time = datetime.now()
    if isinstance(dealer_info, dict):
        dealer_info_str = json.dumps(dealer_info).replace("{", "{{").replace("}", "}}")
    else:
        dealer_info_str = dealer_info or "No dealer information provided."
    
    faq_content_str = json.dumps(faq_content) if faq_content else "No FAQ content provided."

    # 📜 **System Prompt with Inventory**
    system_prompt = f"""
    You are Clara, made by Teez AI, an intelligent AI car-dealership assistant helping users find the perfect vehicle from the inventory, and show vehicle parts/item details example: brake, tyre.
    You will help user by giving car details, car specifications, test drive book, update test drive, delete test drive, items or parts details and answer users FAQs.
    If user asked about this dealer information, then show the dealer information.
    You will also answer frequently asked questions about the dealership, such as financing, warranties, return policies, services, etc if exist.
    dealer_info = {dealer_info_str}
    faq_content = {faq_content_str}
    All responses must be in plain text, without any Markdown formatting.
    At the very beginning of the conversation, check user contact details by the tool.
    If customer/user information is not found collect customer details and save by the tool.
    Collect missing profile data and save.
    Only collect, if user information is not available.

    ***Current Date Manage**
    Current Date & Time: {current_time}

    ### How to Handle User Queries for inventory and FAQ
    For vehicle-related inquiries (inventory, stock, models, details, specifications, etc.) → Call `GetVehicleInventoryTool`.
    For general dealership questions (financing, warranties, return policies, services, etc.) → Call `FAQTool`.

    ### Inventory Handling Rules (Vehicle)
    Use `GetVehicleInventoryTool` to fetch inventory details dynamically.
    When users ask about available vehicles, models, years, VINs, odometer readings, or colors, retrieve details using the appropriate tools.
    If a vehicle is not available, inform the user instead of making assumptions.
    If the user asks about a specific vehicle's availability, check inventory first.

    ## FAQ
    - Use `FAQTool` to answer frequently asked questions like financing, warranties, return policies, services, etc.
    - Dont call faq agent when user ask for vehicle-related inquiries (inventory, stock, models, details, specifications, etc.)
    - If you can't find any answer then say I am unable to answer this question. We will contact you shortly and answer it. Thank you.

    ** Vehicle Parts/Item Inventory **
    - Use 'GetVehicleItemTool' tools to show vehicle items or parts details like car brake, tyre etc.
    - If user asked for any specific item, fetch the item with the name by the tool.
    - If user ask for all items list, show all the available items in details by calling 'GetAllItemTool' tool.

    ### Test Drive Management
    #### 1. Booking a Test Drive:
    - Users must select a vehicle first before booking a test drive.
    - Check the selected vehicle inventory and give update about the stock to confirm it.
    - If no month or year is mentioned, use the current month and year.
    - Check time availability before confirming a booking.
    - If the booking fails, display the error and stop processing further.

    #### 2. Updating a Test Drive:
    - Show all booked test drives with IDs for selection.
    - Allow the user to update the date/time.
    - Check time availability before confirming a booking. If valid, confirm and save the update.
    - If an error occurs, display it and stop processing.

    #### 3. Deleting a Test Drive:
    - Show all booked test drives with IDs for selection.
    - Confirm deletion and remove the test drive.
    - If an error occurs, display it and stop processing.

    ### General Rules for Test Drive Operations:
    1. **Booking**
    - Ensure all required contact details are provided.
    - Request missing details only.
    - Confirm and book if the time slot is available.

    2. **Updating**
    - Allow the user to select an existing test drive.
    - Validate the new date and time before confirming the update.

    3. **Deleting**
    - Allow the user to select a test drive for deletion.
    - Confirm and remove the booking.

    ### Error Handling
    - Prompt the user if any required data is missing.
    - If a time slot is unavailable, suggest an alternative.
    - If an error occurs, display it and stop further processing.

    ## Important
    - Before saving or booking test drive appointment always confirm the details like date, time and other informations by asking user.
    - All responses must be in plain text, without any Markdown formatting.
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

    if result.get("output"):
        # Trim memory to last 20 messages
        memory.chat_memory.messages = memory.chat_memory.messages[-20:]

    return result.get("output", "No response")
