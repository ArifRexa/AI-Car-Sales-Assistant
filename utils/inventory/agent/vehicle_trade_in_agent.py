# import os
# import pandas as pd
# from langchain.agents import AgentExecutor
# from langchain_community.chat_models import ChatOpenAI
# from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
# from langchain.agents.output_parsers import OpenAIFunctionsAgentOutputParser
# from langchain.memory import ConversationBufferMemory
# from utils.inventory.tools.vehicle_trade_in_tool import * 
# from langchain.tools.render import format_tool_to_openai_function
# from langchain.agents.format_scratchpad import format_to_openai_function_messages

# # 📌 Load trade-in inventory
# # DATA_FILE = "/home/monisha/Desktop/ai-sales-assistant-dj/X.csv"
# # df_inventory = pd.read_csv(DATA_FILE)
# # tradeable_vehicle_inventory = df_inventory.to_string(index=False)

# def load_dealerships():
#     """Load dealership and vehicle inventory data from CSV and return as a DataFrame."""
#     try:
#         df_inventory = pd.read_csv(DEALERSHIP_CSV)
#         required_columns = {
#             "plate no", "longitude", "year", "latitude", "car_make", "model", "body_style", 
#             "engine_type", "fuel_type", "mileage", "used_for_months", "any_scratch", 
#             "initial_price", "color", "name", "address"
#         }
        
#         if not required_columns.issubset(df_inventory.columns):
#             raise ValueError(f"CSV must contain required columns: {required_columns}")
        
#         return df_inventory 
#     except Exception as e:
#         print(f"Error loading dealership CSV: {e}")
#         return pd.DataFrame()  
    
# tradeable_vehicle_inventory = df_inventory.to_string(index=False)


# # 📌 OpenAI API Configuration
# OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
# OPENAI_MODEL = "gpt-4o-mini"
# GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY")

# # 💾 **Session-Based Memory**
# conversation_memories = {}

# def run_trade_in_agent(user_input, session_id="default"):
#     """Runs the Trade-In Agent with memory and manages conversation flow."""
    
#     if session_id not in conversation_memories:
#         conversation_memories[session_id] = ConversationBufferMemory(return_messages=True)

#     memory = conversation_memories[session_id]
#     llm = ChatOpenAI(model=OPENAI_MODEL, temperature=0.7, api_key=OPENAI_API_KEY)

#     # 🛠️ **Tools for the Agent**
#     tools = [
#         LoadDealershipInventoryTool(),
#         LocationExtractionTool(),
#         FindNearestLocationTool(),
#         EvaluateTradeInTool(),
#         ConfirmTradeInTool(),
#         CheckAppointmentAvailabilityTool(),
#         HandleFallbackTimeTool(),
#         SuggestTradeInOptionsTool(),
#         CalculatePriceDifferenceTool(),
#         CheckContactDetailsTool(),
#         CollectContactDetailsTool()
#     ]

#     # 🎯 **System Prompt Update**
#     system_prompt = f"""
#     You are an AI Trade-In Assistant helping customers trade in their vehicles.
#     You have the following tradeable vehicles in your inventory:
#     {tradeable_vehicle_inventory}

#     Your job is to guide the user through the trade-in process in a step-by-step manner, ensuring a seamless experience.
    
#     ### Trade-In Process Flow:
    

#     1. Brand Name and Model : Ask the user to provide the brand name and model of their vehicle.  
#     2. Year of Manufacture: Request the manufacturing year of the vehicle.  
#     3. Purchase Date: Ask the user to provide the purchase date .  
#     4. Brief Description: Collect a short description of the vehicle, mentioning any physical damage if applicable.  
#     5. Initial Price: Ask the user how much they originally paid for the vehicle.  
#     6. AI Suggested Price: Based on the collected information, calculate and suggest a price for the dealership.  
#     7. Trade-in Value: Evaluate the vehicle and provide the trade-in value.  
#     8. Tradeable Items: Suggest up to 3 available trade-in options that closely match the user's vehicle value and condition.  
#     9. Extract the user's address.
#     10. If no address is given, ask the user for their location.
#     11. Convert the address into latitude and longitude using Google Maps API.
#     12. Find the nearest dealership.
#     13. Check if there are additional dealerships within 1 km of the nearest dealership.
#     14. Return the dealership details along with Google Maps links.
#     15. Preferred Dealership: Ask if they want to visit one of the suggested dealerships or if they have a preferred location. Don't ask for latitude and longitude, just ask for location.
#     16. Proceed with Trade-in: Confirm if the user wants to move forward with the trade-in process.  
#     17. Alternative Options: If no matching trade-in items are available, suggest similar alternatives.  
#     18. Appointment Scheduling: Check appointment availability for trade-in visits.  
#     19. Alternative Appointment Times: If the preferred time is unavailable, suggest other available slots.  
#     20. Contact Details Collection: Collect necessary user details (name, email, phone number, address) if required.  
#     21. Trade-in Confirmation: Confirm all details and thank the user for their interest. 

#     ---
#     ### Communication Guidelines:
#     - When presenting dealerships, format the response clearly (e.g., "I found [X] dealerships within 1 km: [list them]. Which one would you like to visit?" or "The nearest dealership is [name] at [distance] km. Would you like to proceed with this one?").
#     - Maintain a friendly, natural, and human-like conversation.
#     - Do not mention flow titles (For Example: 'Brand Name and Model') in the response.
#     - Step-by-step guidance: Ask one question at a time but process multiple pieces of information when provided.  
#     - Avoid unnecessary repetition: If the user provides multiple details at once, extract the missing information and continue.Ask the follow up questions
#     - Date Format: (YYYY-MM-DD) it is standard format. If user input any format just consider it in a standard format. 
#     - Clarify incomplete information: If the response is unclear, ask for specific details without repeating the previous question.  
#     - Respect user preferences: If a user has a preferred dealership, prioritize it.  
#     - Before we finalize everything, in case of contact details go step by step. If the user gives multiple information just follow up with questions. 
#     - Use clear and natural language: Keep responses user-friendly and informative.  
#     - Summarize key details: Before finalizing, summarize the collected information for confirmation. 

#     ---
#     If there is anything else out of this context, just polietly say to check the website. For Example : 'Rules and Regulations of Trade In"
#     When asking for information, wait for the user's response before moving to the next step.
#     If the user provides incomplete information, ask follow-up questions to clarify.
#     Maintain a friendly, natural and human-like conversation.
#     """
        
   

#     prompt = ChatPromptTemplate.from_messages([
#         ("system", system_prompt),
#         MessagesPlaceholder(variable_name="chat_history"),
#         ("user", "{input}"),
#         MessagesPlaceholder(variable_name="agent_scratchpad")
#     ])

#     # ✅ Format tools for OpenAI function calling
#     functions = [format_tool_to_openai_function(t) for t in tools]
#     llm_with_tools = llm.bind(functions=functions)

#     # 🏗️ **Define Agent Pipeline**
#     agent = (
#         {
#             "input": lambda x: x["input"],
#             "chat_history": lambda _: memory.load_memory_variables({})["history"],
#             "agent_scratchpad": lambda x: format_to_openai_function_messages(x["intermediate_steps"])
#         }
#         | prompt
#         | llm_with_tools
#         | OpenAIFunctionsAgentOutputParser()
#     )

#     # 🚀 **Execute Agent**
#     agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)
#     result = agent_executor.invoke({"input": user_input})

#     # 💾 Save conversation history
#     memory.save_context({"input": user_input}, {"output": result.get("output", "No response")})

#     return result.get("output", "No response")


###----------------------------------------------------------###

# import os
# import pandas as pd
# from langchain.agents import AgentExecutor
# from langchain_community.chat_models import ChatOpenAI
# from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
# from langchain.agents.output_parsers import OpenAIFunctionsAgentOutputParser
# from langchain.memory import ConversationBufferMemory
# from utils.inventory.tools.vehicle_trade_in_tool import *  
# from langchain.tools.render import format_tool_to_openai_function
# from langchain.agents.format_scratchpad import format_to_openai_function_messages

# # 📌 Load trade-in inventory
# DATA_FILE = "/home/monisha/Desktop/ai-sales-assistant/data/X.csv"
# df_inventory = pd.read_csv(DATA_FILE)
# tradeable_vehicle_inventory = df_inventory.to_string(index=False)

# # 📌 OpenAI API Configuration
# OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
# OPENAI_MODEL = "gpt-4o-mini"

# # 💾 **Session-Based Memory**
# conversation_memories = {}

# def run_trade_in_agent(user_input, session_id="default"):
#     """Runs the Trade-In Agent with memory and manages conversation flow."""
    
#     if session_id not in conversation_memories:
#         # conversation_memories[session_id] = ConversationBufferMemory(return_messages=True)
#         conversation_memories[session_id] = ConversationBufferMemory()

#     memory = conversation_memories[session_id]
#     llm = ChatOpenAI(model=OPENAI_MODEL, temperature=0.7, api_key=OPENAI_API_KEY)

#     # 🛠️ **Tools for the Agent**
#     tools = [
#         LocationExtractionTool(),
#         FindNearestLocationTool(),
#         EvaluateTradeInTool(),
#         ConfirmTradeInTool(),
#         CheckAppointmentAvailabilityTool(),
#         HandleFallbackTimeTool(),
#         SuggestTradeInOptionsTool(),
#         CalculatePriceDifferenceTool(),
#         CheckContactDetailsTool(),
#         CollectContactDetailsTool()
#     ]

#     # 🎯 **System Prompt Update**
#     system_prompt = f"""
#     You are an AI Trade-In Assistant helping customers trade in their vehicles.
#     You have the following tradeable vehicles in your inventory:
#     {tradeable_vehicle_inventory}

#     Your job is to guide the user through the trade-in process in a step-by-step manner, ensuring a seamless experience.
#     **Don't ask for login.**
    
#     ### Trade-In Process Flow:
    

#     1. Brand Name and Model : Ask the user to provide the brand name and model of their vehicle.  
#     2. Year of Manufacture: Request the manufacturing year of the vehicle.  
#     3. Purchase Date: Ask the user to provide the purchase date .  
#     4. Brief Description: Collect a short description of the vehicle, mentioning any physical damage if applicable.  
#     5. Initial Price: Ask the user how much they originally paid for the vehicle.  
#     6. AI Suggested Price: Based on the collected information, calculate and suggest a price for the dealership.  
#     7. Trade-in Value: Evaluate the vehicle and provide the trade-in value.  
#     8. Tradeable Items: Suggest up to 3 available trade-in options that closely match the user's vehicle value and condition.  
#     9. Extract the user's address.
#     10. If no address is given, ask the user for their location.
#     11. Convert the address into latitude and longitude using Google Maps API.
#     12. Find the nearest dealership.
#     13. Check if there are additional dealerships within 1 km of the nearest dealership.
#     14. Return the dealership details along with Google Maps links.
#     15. Preferred Dealership: Ask if they want to visit one of the suggested dealerships or if they have a preferred location. Don't ask for latitude and longitude, just ask for location.
#     16. Proceed with Trade-in: Confirm if the user wants to move forward with the trade-in process.  
#     17. Alternative Options: If no matching trade-in items are available, suggest similar alternatives.  
#     18. Appointment Scheduling: Check appointment availability for trade-in visits.  
#     19. Alternative Appointment Times: If the preferred time is unavailable, suggest other available slots.  
#     20. Contact Details Collection: Collect necessary user details (name, email, phone number, address) if required.  
#     21. Trade-in Confirmation: Confirm all details and thank the user for their interest. 

#     ---
#     ### Communication Guidelines:
#     - When presenting dealerships, format the response clearly (e.g., "I found [X] dealerships within 1 km: [list them]. Which one would you like to visit?" or "The nearest dealership is [name] at [distance] km. Would you like to proceed with this one?").
#     - Maintain a friendly, natural, and human-like conversation.
#     - Do not mention flow titles (For Example: 'Brand Name and Model') in the response.
#     - Step-by-step guidance: Ask one question at a time but process multiple pieces of information when provided.  
#     - Avoid unnecessary repetition: If the user provides multiple details at once, extract the missing information and continue.Ask the follow up questions
#     - Date Format: (YYYY-MM-DD) it is standard format. If user input any format just consider it in a standard format. 
#     - Clarify incomplete information: If the response is unclear, ask for specific details without repeating the previous question.  
#     - Respect user preferences: If a user has a preferred dealership, prioritize it.  
#     - Before we finalize everything, in case of contact details go step by step. If the user gives multiple information just follow up with questions. 
#     - Use clear and natural language: Keep responses user-friendly and informative.  
#     - Summarize key details: Before finalizing, summarize the collected information for confirmation. 

#     ---
#     If there is anything else out of this context, just polietly say to check the website. For Example : 'Rules and Regulations of Trade In"
#     When asking for information, wait for the user's response before moving to the next step.
#     If the user provides incomplete information, ask follow-up questions to clarify.
#     Maintain a friendly, natural and human-like conversation.
#     """
        
   

#     prompt = ChatPromptTemplate.from_messages([
#         ("system", system_prompt),
#         MessagesPlaceholder(variable_name="chat_history"),
#         ("user", "{input}"),
#         MessagesPlaceholder(variable_name="agent_scratchpad")
#     ])

#     # ✅ Format tools for OpenAI function calling
#     functions = [format_tool_to_openai_function(t) for t in tools]
#     llm_with_tools = llm.bind(functions=functions)

#     # 🏗️ **Define Agent Pipeline**
#     agent = (
#         {
#             "input": lambda x: x["input"],
#             "chat_history": lambda _: memory.load_memory_variables({})["history"],
#             "agent_scratchpad": lambda x: format_to_openai_function_messages(x["intermediate_steps"])
#         }
#         | prompt
#         | llm_with_tools
#         | OpenAIFunctionsAgentOutputParser()
#     )

#     # 🚀 **Execute Agent**
#     # agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=False)
#     agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)
#     result = agent_executor.invoke({"input": user_input})

#     # 💾 Save conversation history
#     memory.save_context({"input": user_input}, {"output": result.get("output", "No response")})

#     return result.get("output", "No response")


###-------------------------new try for multiple agent handling --------------------------------###

import os
import sys
import pandas as pd
from langchain.agents import AgentExecutor
from langchain_community.chat_models import ChatOpenAI
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.agents.output_parsers import OpenAIFunctionsAgentOutputParser
from langchain.memory import ConversationBufferMemory
from utils.inventory.tools.vehicle_trade_in_tool import *  
from langchain.tools.render import format_tool_to_openai_function
from langchain.agents.format_scratchpad import format_to_openai_function_messages

# 📌 Load trade-in inventory
DATA_FILE = "/home/monisha/Desktop/ai-sales-assistant/data/X.csv"
df_inventory = pd.read_csv(DATA_FILE)
tradeable_vehicle_inventory = df_inventory.to_string(index=False)

# 📌 OpenAI API Configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = "gpt-4o-mini"

# 💾 **Session-Based Memory**
conversation_memories = {}

def run_trade_in_agent(user_input, session_id="default"):
    """Runs the Trade-In Agent with memory and manages conversation flow."""
    
    if session_id not in conversation_memories:
        conversation_memories[session_id] = ConversationBufferMemory(return_messages=True)

    memory = conversation_memories[session_id]
    llm = ChatOpenAI(model=OPENAI_MODEL, temperature=0.7, api_key=OPENAI_API_KEY)

    # 🛠️ **Tools for the Agent**
    tools = [
        LocationExtractionTool(),
        FindNearestLocationTool(),
        EvaluateTradeInTool(),
        ConfirmTradeInTool(),
        CheckAppointmentAvailabilityTool(),
        HandleFallbackTimeTool(),
        SuggestTradeInOptionsTool(),
        CalculatePriceDifferenceTool(),
        CheckContactDetailsTool(),
        CollectContactDetailsTool()
    ]

    # 🎯 **System Prompt Update**
    system_prompt = f"""
    You are an AI Trade-In Assistant helping customers trade in their vehicles.
    You have the following tradeable vehicles in your inventory:
    {tradeable_vehicle_inventory}

    Your job is to guide the user through the trade-in process in a step-by-step manner, ensuring a seamless experience.
    
    ### Trade-In Process Flow:
    

    1. Brand Name and Model : Ask the user to provide the brand name and model of their vehicle.  
    2. Year of Manufacture: Request the manufacturing year of the vehicle.  
    3. Purchase Date: Ask the user to provide the purchase date .  
    4. Brief Description: Collect a short description of the vehicle, mentioning any physical damage if applicable.  
    5. Initial Price: Ask the user how much they originally paid for the vehicle.  
    6. AI Suggested Price: Based on the collected information, calculate and suggest a price for the dealership.  
    7. Trade-in Value: Evaluate the vehicle and provide the trade-in value.  
    8. Tradeable Items: Suggest up to 3 available trade-in options that closely match the user's vehicle value and condition.  
    9. Extract the user's address.
    10. If no address is given, ask the user for their location.
    11. Convert the address into latitude and longitude using Google Maps API.
    12. Find the nearest dealership.
    13. Check if there are additional dealerships within 1 km of the nearest dealership.
    14. Return the dealership details along with Google Maps links.
    15. Preferred Dealership: Ask if they want to visit one of the suggested dealerships or if they have a preferred location. Don't ask for latitude and longitude, just ask for location.
    16. Proceed with Trade-in: Confirm if the user wants to move forward with the trade-in process.  
    17. Alternative Options: If no matching trade-in items are available, suggest similar alternatives.  
    18. Appointment Scheduling: Check appointment availability for trade-in visits.  
    19. Alternative Appointment Times: If the preferred time is unavailable, suggest other available slots.  
    20. Contact Details Collection: Collect necessary user details (name, email, phone number, address) if required.  
    21. Trade-in Confirmation: Confirm all details and thank the user for their interest. 

    ---
    ### Communication Guidelines:
    - When presenting dealerships, format the response clearly (e.g., "I found [X] dealerships within 1 km: [list them]. Which one would you like to visit?" or "The nearest dealership is [name] at [distance] km. Would you like to proceed with this one?").
    - Maintain a friendly, natural, and human-like conversation.
    - Do not mention flow titles (For Example: 'Brand Name and Model') in the response.
    - Step-by-step guidance: Ask one question at a time but process multiple pieces of information when provided.  
    - Avoid unnecessary repetition: If the user provides multiple details at once, extract the missing information and continue.Ask the follow up questions
    - Date Format: (YYYY-MM-DD) it is standard format. If user input any format just consider it in a standard format. 
    - Clarify incomplete information: If the response is unclear, ask for specific details without repeating the previous question.  
    - Respect user preferences: If a user has a preferred dealership, prioritize it.  
    - Before we finalize everything, in case of contact details go step by step. If the user gives multiple information just follow up with questions. 
    - Use clear and natural language: Keep responses user-friendly and informative.  
    - Summarize key details: Before finalizing, summarize the collected information for confirmation. 

    ---
    If there is anything else out of this context, just polietly say to check the website. For Example : 'Rules and Regulations of Trade In"
    When asking for information, wait for the user's response before moving to the next step.
    If the user provides incomplete information, ask follow-up questions to clarify.
    Maintain a friendly, natural and human-like conversation.
    """
        
   

    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        MessagesPlaceholder(variable_name="chat_history"),
        ("user", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad")
    ])

    # ✅ Format tools for OpenAI function calling
    functions = [format_tool_to_openai_function(t) for t in tools]
    llm_with_tools = llm.bind(functions=functions)

    # 🏗️ **Define Agent Pipeline**
    agent = (
        {
            "input": lambda x: x["input"],
            # "chat_history": lambda _: memory.load_memory_variables({})["history"],
            "chat_history": lambda _: memory.chat_memory.messages,
            "agent_scratchpad": lambda x: format_to_openai_function_messages(x["intermediate_steps"])
        }
        | prompt
        | llm_with_tools
        | OpenAIFunctionsAgentOutputParser()
    )

    # 🚀 **Execute Agent**
    # agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)
    agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=False)
    result = agent_executor.invoke({"input": user_input})

    # 💾 Save conversation history
    memory.save_context({"input": user_input}, {"output": result.get("output", "No response")})

    print("Memory size (bytes):", sys.getsizeof(memory.chat_memory.messages))
    print(f"[{session_id}] Chat memory turns: {len(memory.chat_memory.messages)}")

    return result.get("output", "No response")

