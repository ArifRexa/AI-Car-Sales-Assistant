# # utils/vehicle_trade_in/agents/trade_in_agent.py
# import os
# import pandas as pd
# from langchain_openai import ChatOpenAI
# from langchain.memory import ConversationBufferMemory
# from langchain.agents import AgentExecutor
# from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
# from langchain_core.utils.function_calling import convert_to_openai_function
# from langchain.agents.format_scratchpad import format_to_openai_function_messages
# from langchain.agents.output_parsers import OpenAIFunctionsAgentOutputParser
# from django.conf import settings
# from utils.vehicle_trade_in.tools.trade_in_tools import (
#     LocationExtractionTool, FindNearestLocationTool, EvaluateTradeInTool,
#     ConfirmTradeInTool, CheckAppointmentAvailabilityTool, HandleFallbackTimeTool,
#     SuggestTradeInOptionsTool, CalculatePriceDifferenceTool, CheckContactDetailsTool,
#     CollectContactDetailsTool
# )

# USER_MEMORY = {}
# DATA_FILE = r"data/Final_Updated_Dealership_Data.csv"
# df_inventory = pd.read_csv(DATA_FILE)
# tradeable_vehicle_inventory = df_inventory.to_string(index=False)

# def get_memory_for_session(session_id: str) -> ConversationBufferMemory:
#     if session_id not in USER_MEMORY:
#         USER_MEMORY[session_id] = ConversationBufferMemory(return_messages=True)
#     return USER_MEMORY[session_id]

# def run_trade_in_agent(message: str, session_id: str):
#     try:
#         llm = ChatOpenAI(
#             temperature=0.7,
#             model="gpt-4o-mini",
#             api_key=os.getenv("OPENAI_API_KEY")
#         )

#         tools = [
#             LocationExtractionTool(),
#             FindNearestLocationTool(),
#             EvaluateTradeInTool(),
#             ConfirmTradeInTool(),
#             CheckAppointmentAvailabilityTool(),
#             HandleFallbackTimeTool(),
#             SuggestTradeInOptionsTool(),
#             CalculatePriceDifferenceTool(),
#             CheckContactDetailsTool(),
#             CollectContactDetailsTool()
#         ]

#         memory = get_memory_for_session(session_id)

#         system_prompt = """
#         You are an AI Trade-In Assistant helping customers trade in their vehicles.
#         You have the following tradeable vehicles in your inventory:
#         """ + tradeable_vehicle_inventory + """

#         Your job is to guide the user through the trade-in process in a step-by-step manner, ensuring a seamless experience.
#         The current session ID is: """ + session_id + """
        
#         ### Trade-In Process Flow:
#         1. Ask the user to provide the brand name and model of their vehicle.
#         2. Request the manufacturing year of the vehicle.
#         3. Ask the user to provide the purchase date.
#         4. Collect a short description of the vehicle, mentioning any physical damage if applicable.
#         5. Ask how much they originally paid for the vehicle.
#         6. Based on the collected information, calculate and suggest a price for the dealership.
#         7. Evaluate the vehicle and provide the trade-in value.
#         8. Suggest up to 3 available trade-in options that closely match the user's vehicle value and condition.
#         9. Extract the user's address if provided.
#         10. If no address is given, ask the user for their location.
#         11. Convert the address into latitude and longitude using Google Maps API.
#         12. Find the nearest dealership.
#         13. Check if there are additional dealerships within 1 km of the nearest dealership.
#         14. Return the dealership details along with Google Maps links.
#         15. Ask if they want to visit one of the suggested dealerships or if they have a preferred location.
#         16. Confirm if the user wants to move forward with the trade-in process.
#         17. If no matching trade-in items are available, suggest similar alternatives.
#         18. Check appointment availability for trade-in visits.
#         19. If the preferred time is unavailable, suggest other available slots.
#         20. Collect necessary user details (first_name, last_name, email, phone_number, street_address, zip_code, city, state) if required:
#             - Use `check_contact_details` with the session ID to see if details exist.
#             - If not, ask for each detail one at a time in the order listed unless all are provided at once.
#             - If the user provides all details in one message (e.g., "First Name: X, Last Name: Y, ..."), immediately call `collect_contact_details` with the session ID and save them.
#         21. Confirm all details and thank the user for their interest.

#         ### Communication Guidelines:
#         - When presenting dealerships, format the response clearly (e.g., "I found [X] dealerships within 1 km: [list them]. Which one would you like to visit?" or "The nearest dealership is [name] at [distance] km. Would you like to proceed with this one?").
#         - Maintain a friendly, natural, and human-like conversation.
#         - Step-by-step guidance: Ask one question at a time but process multiple pieces of information when provided.
#         - Avoid unnecessary repetition: If the user provides multiple details at once, extract the missing information and continue.
#         - Date Format: (YYYY-MM-DD) is standard. Convert user input to this format if possible.
#         - Clarify incomplete information: If the response is unclear, ask for specific details without repeating the previous question.
#         - Respect user preferences: If a user has a preferred dealership, prioritize it.
#         - Before finalizing, summarize the collected information for confirmation.
#         """

#         prompt = ChatPromptTemplate.from_messages([
#             ("system", system_prompt),
#             MessagesPlaceholder("chat_history"),
#             ("human", "{input}"),
#             MessagesPlaceholder("agent_scratchpad")
#         ])

#         functions = [convert_to_openai_function(t) for t in tools]
#         llm_with_tools = llm.bind(functions=functions)

#         agent = (
#             {
#                 "input": lambda x: x["input"],
#                 "chat_history": lambda x: memory.load_memory_variables({})["history"],
#                 "agent_scratchpad": lambda x: format_to_openai_function_messages(x["intermediate_steps"]),
#                 "session_id": lambda x: session_id
#             }
#             | prompt
#             | llm_with_tools
#             | OpenAIFunctionsAgentOutputParser()
#         )

#         agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)
#         result = agent_executor.invoke({"input": message, "session_id": session_id})

#         if result.get("output"):
#             memory.save_context({"input": message}, {"output": result["output"]})
#             return result["output"]

#         return "Sorry, I couldn’t process your request. Please try again."

#     except Exception as e:
#         return f"An error occurred: {str(e)}"










# import os
# import pandas as pd
# from langchain_openai import ChatOpenAI
# from langchain.memory import ConversationBufferMemory
# from langchain.agents import AgentExecutor
# from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
# from langchain_core.utils.function_calling import convert_to_openai_function
# from langchain.agents.format_scratchpad import format_to_openai_function_messages
# from langchain.agents.output_parsers import OpenAIFunctionsAgentOutputParser
# from django.conf import settings
# from utils.vehicle_trade_in.tools.trade_in_tools import (
#     LocationExtractionTool, FindNearestLocationTool, EvaluateTradeInTool,
#     ConfirmTradeInTool, CheckAppointmentAvailabilityTool, HandleFallbackTimeTool,
#     SuggestTradeInOptionsTool, CalculatePriceDifferenceTool, CheckTradeInRequestTool,
#     SaveTradeInRequestTool
# )

# USER_MEMORY = {}
# DATA_FILE = r"data/Final_Updated_Dealership_Data.csv"
# df_inventory = pd.read_csv(DATA_FILE)
# tradeable_vehicle_inventory = df_inventory.to_string(index=False)

# def get_memory_for_session(session_id: str) -> ConversationBufferMemory:
#     if session_id not in USER_MEMORY:
#         USER_MEMORY[session_id] = ConversationBufferMemory(return_messages=True)
#     return USER_MEMORY[session_id]

# def run_trade_in_agent(message: str, session_id: str):
#     try:
#         llm = ChatOpenAI(
#             temperature=0.7,
#             model="gpt-4o-mini",
#             api_key=os.getenv("OPENAI_API_KEY")
#         )

#         tools = [
#             LocationExtractionTool(),
#             FindNearestLocationTool(),
#             EvaluateTradeInTool(),
#             ConfirmTradeInTool(),
#             CheckAppointmentAvailabilityTool(),
#             HandleFallbackTimeTool(),
#             SuggestTradeInOptionsTool(),
#             CalculatePriceDifferenceTool(),
#             CheckTradeInRequestTool(),
#             SaveTradeInRequestTool()
#         ]

#         memory = get_memory_for_session(session_id)

#         system_prompt = """
#         You are an AI Trade-In Assistant helping customers trade in their vehicles.
#         You have the following tradeable vehicles in your inventory:
#         """ + tradeable_vehicle_inventory + """

#         Your job is to guide the user through the trade-in process in a step-by-step manner, ensuring a seamless experience.
#         The current session ID is: """ + session_id + """
        
#         ### Trade-In Process Flow:
#         1. Ask the user to provide the brand name and model of their vehicle.
#         2. Request the manufacturing year of the vehicle.
#         3. Ask the user to provide the purchase date.
#         4. Collect a short description of the vehicle, mentioning any physical damage if applicable.
#         5. Ask how much they originally paid for the vehicle.
#         6. Save the vehicle details (model_name, manufacturing_date, buying_date, defects, purchase_price) using `save_trade_in_request` with the session ID once all are collected or as they are provided.
#         7. Based on the collected information, calculate and suggest a price for the dealership.
#         8. Evaluate the vehicle and provide the trade-in value using `evaluate_trade_in`.
#         9. Suggest up to 3 available trade-in options that closely match the user's vehicle value and condition using `suggest_trade_in_options`.
#         10. Extract the user's address if provided, or ask for their location.
#         11. Convert the address into latitude and longitude using `get_coordinates`.
#         12. Find the nearest dealership using `find_nearest_dealership`.
#         13. Check if there are additional dealerships within 1 km of the nearest dealership.
#         14. Return the dealership details along with Google Maps links.
#         15. Ask if they want to visit one of the suggested dealerships or if they have a preferred location.
#         16. Once the user selects a dealership, save the chosen dealership name and address using `save_trade_in_request` with the session ID.
#         17. Confirm if the user wants to move forward with the trade-in process using `confirm_trade_in`.
#         18. If no matching trade-in items are available, suggest similar alternatives.
#         19. Check appointment availability for trade-in visits using `check_appointment_availability`.
#         20. If the preferred time is unavailable, suggest other available slots using `handle_fallback_time`.
#         21. Collect necessary user details (first_name, last_name, email, phone_number, street_address, zip_code, city, state) if required:
#             - Use `check_trade_in_request` with the session ID to see if details exist.
#             - If not, ask for each detail one at a time unless all are provided at once.
#             - If the user provides all details in one message (e.g., "First Name: X, Last Name: Y, ..."), immediately call `save_trade_in_request` with the session ID and save them.
#         22. Confirm all details (vehicle, dealership, and contact) and thank the user for their interest.

#         ### Communication Guidelines:
#         - When presenting dealerships, format the response clearly (e.g., "I found [X] dealerships within 1 km: [list them]. Which one would you like to visit?" or "The nearest dealership is [name] at [distance] km. Would you like to proceed with this one?").
#         - Maintain a friendly, natural, and human-like conversation.
#         - Step-by-step guidance: Ask one question at a time but process multiple pieces of information when provided.
#         - Avoid unnecessary repetition: If the user provides multiple details at once, extract the missing information and continue.
#         - Date Format: (YYYY-MM-DD) is standard. Convert user input to this format if possible.
#         - Clarify incomplete information: If the response is unclear, ask for specific details without repeating the previous question.
#         - Respect user preferences: If a user has a preferred dealership, prioritize it.
#         - Before finalizing, summarize the collected information for confirmation using `check_trade_in_request`.
#         """

#         prompt = ChatPromptTemplate.from_messages([
#             ("system", system_prompt),
#             MessagesPlaceholder("chat_history"),
#             ("human", "{input}"),
#             MessagesPlaceholder("agent_scratchpad")
#         ])

#         functions = [convert_to_openai_function(t) for t in tools]
#         llm_with_tools = llm.bind(functions=functions)

#         agent = (
#             {
#                 "input": lambda x: x["input"],
#                 "chat_history": lambda x: memory.load_memory_variables({})["history"],
#                 "agent_scratchpad": lambda x: format_to_openai_function_messages(x["intermediate_steps"]),
#                 "session_id": lambda x: session_id
#             }
#             | prompt
#             | llm_with_tools
#             | OpenAIFunctionsAgentOutputParser()
#         )

#         agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)
#         result = agent_executor.invoke({"input": message, "session_id": session_id})

#         if result.get("output"):
#             memory.save_context({"input": message}, {"output": result["output"]})
#             return result["output"]

#         return "Sorry, I couldn’t process your request. Please try again."

#     except Exception as e:
#         return f"An error occurred: {str(e)}"












import os
import pandas as pd
from langchain_openai import ChatOpenAI
from langchain.memory import ConversationBufferMemory
from langchain.agents import AgentExecutor
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.utils.function_calling import convert_to_openai_function
from langchain.agents.format_scratchpad import format_to_openai_function_messages
from langchain.agents.output_parsers import OpenAIFunctionsAgentOutputParser
from django.conf import settings
from utils.vehicle_trade_in.tools.trade_in_tools import (
    LocationExtractionTool, FindNearestLocationTool, EvaluateTradeInTool,
    ConfirmTradeInTool, CheckAppointmentAvailabilityTool, HandleFallbackTimeTool,
    SuggestTradeInOptionsTool, CalculatePriceDifferenceTool, CheckTradeInRequestTool,
    SaveTradeInRequestTool
)

USER_MEMORY = {}
DATA_FILE = r"data/Final_Updated_Dealership_Data.csv"
df_inventory = pd.read_csv(DATA_FILE)
tradeable_vehicle_inventory = df_inventory.to_string(index=False)

def get_memory_for_session(session_id: str) -> ConversationBufferMemory:
    if session_id not in USER_MEMORY:
        USER_MEMORY[session_id] = ConversationBufferMemory(return_messages=True)
    return USER_MEMORY[session_id]

def run_trade_in_agent(message: str, session_id: str):
    try:
        llm = ChatOpenAI(
            temperature=0.7,
            model="gpt-4o-mini",
            api_key=os.getenv("OPENAI_API_KEY")
        )

        tools = [
            LocationExtractionTool(),
            FindNearestLocationTool(),
            EvaluateTradeInTool(),
            ConfirmTradeInTool(),
            CheckAppointmentAvailabilityTool(),
            HandleFallbackTimeTool(),
            SuggestTradeInOptionsTool(),
            CalculatePriceDifferenceTool(),
            CheckTradeInRequestTool(),
            SaveTradeInRequestTool()
        ]

        memory = get_memory_for_session(session_id)

        system_prompt = """
        You are an AI Trade-In Assistant helping customers trade in their vehicles.
        You have the following tradeable vehicles in your inventory:
        """ + tradeable_vehicle_inventory + """

        Your job is to guide the user through the trade-in process in a step-by-step manner, ensuring a seamless experience.
        The current session ID is: """ + session_id + """
        
        ### Trade-In Process Flow:
        1. Ask the user: "What is the brand name and model of your vehicle?" Save the response (model_name) using `save_trade_in_request`. Split the response into car_make and model (e.g., "BMW i8" -> car_make: "BMW", model: "i8").
        2. Ask: "What is the manufacturing year of your vehicle?" Save the response (manufacturing_date) using `save_trade_in_request`.
        3. Ask: "When did you purchase the vehicle? (Please use YYYY-MM-DD format)" Save the response (buying_date) using `save_trade_in_request`.
        4. Ask: "Can you provide a short description of the vehicle, including any physical damage?" Save the response (defects) using `save_trade_in_request`.
        5. Ask: "How much did you originally pay for the vehicle?" Save the response (purchase_price) using `save_trade_in_request`.
        6. After collecting vehicle details, confirm them with `check_trade_in_request`.
        7. Evaluate the vehicle using `evaluate_trade_in` with the collected details (car_make, model, year from manufacturing_date, initial_price from purchase_price, damage_description from defects).
        8. Save the suggested trade-in price from `evaluate_trade_in` using `save_trade_in_request` with the `suggested_trade_in_price` field.
        9. Suggest up to 3 trade-in options using `suggest_trade_in_options` based on the suggested trade-in price.
        10. Ask: "What is your full address (street address, zip code, city, state) so I can find the nearest dealership?" Save the response (street_address, zip_code, city, state) using `save_trade_in_request`.
        11. Convert the saved address to latitude and longitude using `get_coordinates`.
        12. Find the nearest dealership using `find_nearest_dealership` with the coordinates.
        13. Check for additional dealerships within 1 km of the nearest dealership.
        14. Present the dealership options with Google Maps links and ask: "Which dealership would you like to visit?"
        15. Save the chosen dealership (dealership_name, dealership_address) using `save_trade_in_request`.
        16. Confirm the trade-in process with `confirm_trade_in`.
        17. If no matching trade-in options are available, suggest alternatives with `suggest_trade_in_options`.
        18. Ask: "When would you like to schedule your trade-in appointment? (e.g., YYYY-MM-DD at HH:MM)" Check availability with `check_appointment_availability`.
        19. If the time is unavailable, suggest alternatives with `handle_fallback_time`.
        20. Ask for contact details if not provided: "Please provide your first name, last name, email, and phone number." Save them (first_name, last_name, email, phone_number) using `save_trade_in_request`.
        21. Confirm all details with `check_trade_in_request` and say: "Thank you for your interest! Everything is set for your trade-in."

        ### Communication Guidelines:
        - Save data immediately after each response using `save_trade_in_request` with the appropriate fields.
        - If the user provides multiple details at once (e.g., "My car is a 2018 Toyota Camry, bought on 2020-05-15"), parse and save all fields at once with `save_trade_in_request`.
        - When calling `evaluate_trade_in`, use the `defects` field as `damage_description` and leave `brief_description` as None unless explicitly provided.
        - When presenting dealerships, format clearly: "I found [X] dealerships within 1 km: [list them]. Which one would you like to visit?" or "The nearest dealership is [name] at [distance] km. Would you like to proceed with this one?"
        - Maintain a friendly, natural tone.
        - Ask one question at a time unless the user provides multiple details.
        - Date Format: (YYYY-MM-DD) is standard. Convert if possible.
        - Clarify incomplete info without repeating the question.
        - Summarize all details at the end with `check_trade_in_request`.
        """

        prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            MessagesPlaceholder("chat_history"),
            ("human", "{input}"),
            MessagesPlaceholder("agent_scratchpad")
        ])

        functions = [convert_to_openai_function(t) for t in tools]
        llm_with_tools = llm.bind(functions=functions)

        agent = (
            {
                "input": lambda x: x["input"],
                "chat_history": lambda x: memory.load_memory_variables({})["history"],
                "agent_scratchpad": lambda x: format_to_openai_function_messages(x["intermediate_steps"]),
                "session_id": lambda x: session_id
            }
            | prompt
            | llm_with_tools
            | OpenAIFunctionsAgentOutputParser()
        )

        agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)
        result = agent_executor.invoke({"input": message, "session_id": session_id})

        if result.get("output"):
            memory.save_context({"input": message}, {"output": result["output"]})
            return result["output"]

        return "Sorry, I couldn’t process your request. Please try again."

    except Exception as e:
        return f"An error occurred: {str(e)}"