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
#     SuggestTradeInOptionsTool, CalculatePriceDifferenceTool, CheckTradeInRequestTool,
#     SaveTradeInRequestTool
# )
#
# USER_MEMORY = {}
# DATA_FILE = r"data/Final_Updated_Dealership_Data.csv"
# df_inventory = pd.read_csv(DATA_FILE)
# tradeable_vehicle_inventory = df_inventory.to_string(index=False)
# conversation_memories = {}
#
#
# def get_memory_for_user(user_id: str) -> ConversationBufferMemory:
#     user_key = str(user_id)
#     if user_key not in conversation_memories:
#         conversation_memories[user_key] = ConversationBufferMemory(return_messages=True)
#     return conversation_memories[user_key]
#
#
# def run_trade_in_agent(message: str, user_id=None):
#     try:
#         llm = ChatOpenAI(
#             temperature=0.7,
#             model="gpt-4o-mini",
#             api_key=os.getenv("OPENAI_API_KEY")
#         )
#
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
#
#         memory = get_memory_for_user(user_id)
#         user_id_str = str(user_id)
#
#         system_prompt = """
#         You are an AI Trade-In Assistant helping authenticated customers trade in their vehicles.
#         You have the following tradeable vehicles in your inventory:
#         """ + tradeable_vehicle_inventory + """
#
#         Your job is to guide the user through the trade-in process in a step-by-step manner, ensuring a seamless experience.
#         The current user is authenticated with ID: """ + user_id_str + """.
#
#         ### Trade-In Process Flow:
#         1. Ask the user: "What is the brand name and model of your vehicle?" Save the response (model_name) using `save_trade_in_request`. Split the response into car_make and model (e.g., "BMW i8" -> car_make: "BMW", model: "i8").
#         2. Ask: "What is the manufacturing year of your vehicle?" Save the response (manufacturing_date) using `save_trade_in_request`.
#         3. Ask: "When did you purchase the vehicle? (Please use YYYY-MM-DD format)" Save the response (buying_date) using `save_trade_in_request`.
#         4. Ask: "Can you provide a short description of the vehicle, including any physical damage?" Save the response (defects) using `save_trade_in_request`.
#         5. Ask: "How much did you originally pay for the vehicle?" Save the response (purchase_price) using `save_trade_in_request`.
#         6. After collecting vehicle details, confirm them with `check_trade_in_request`.
#         7. Evaluate the vehicle using `evaluate_trade_in` with the collected details (car_make, model, year from manufacturing_date, initial_price from purchase_price, damage_description from defects).
#         8. Save the suggested trade-in price from `evaluate_trade_in` using `save_trade_in_request` with the `suggested_trade_in_price` field.
#         9. Suggest up to 3 trade-in options using `suggest_trade_in_options` based on the suggested trade-in price.
#         10. Ask: "What is your full address (street address, zip code, city, state, country) so I can find the nearest dealership?" Save the response to the User model (street_address, zip_code, city, state, country) using `save_trade_in_request`. Use `get_coordinates` to get lat and lng, then save those too.
#         11. Convert the saved address to latitude and longitude using `get_coordinates`.
#         12. Find the nearest dealership using `find_nearest_dealership` with the coordinates.
#         13. Check for additional dealerships within 1 km of the nearest dealership.
#         14. Present the dealership options with Google Maps links and ask: "Which dealership would you like to visit?"
#         15. Save the chosen dealership (dealership_name, dealership_address) using `save_trade_in_request`.
#         16. Confirm the trade-in process with `confirm_trade_in`.
#         17. If no matching trade-in options are available, suggest alternatives with `suggest_trade_in_options`.
#         18. Ask: "When would you like to schedule your trade-in appointment? (e.g., YYYY-MM-DD at HH:MM)" Check availability with `check_appointment_availability`.
#         19. If the time is unavailable, suggest alternatives with `handle_fallback_time`.
#         20. If the user's phone number is missing, ask: "Please provide your phone number." Save it to the User model via `save_trade_in_request`.
#         21. Confirm all details with `check_trade_in_request` and say: "Thank you for your interest! Everything is set for your trade-in."
#
#         ### Communication Guidelines:
#         - Save user data (e.g., phone_number, street_address, zip_code, city, state, country, lat, lng, county) to the User model and trade-in data (e.g., dealership_name, model_name) to TradeInRequest using `save_trade_in_request`.
#         - If the user provides multiple details at once (e.g., "My car is a 2018 Toyota Camry, bought on 2020-05-15"), parse and save all fields appropriately.
#         - When calling `evaluate_trade_in`, use the `defects` field as `damage_description` and leave `brief_description` as None unless explicitly provided.
#         - When presenting dealerships, format clearly: "I found [X] dealerships within 1 km: [list them]. Which one would you like to visit?" or "The nearest dealership is [name] at [distance] km. Would you like to proceed with this one?"
#         - Maintain a friendly, natural tone.
#         - Ask one question at a time unless the user provides multiple details.
#         - Date Format: (YYYY-MM-DD) is standard. Convert if possible.
#         - Clarify incomplete info without repeating the question.
#         - Summarize all details at the end with `check_trade_in_request`.
#         """
#
#         prompt = ChatPromptTemplate.from_messages([
#             ("system", system_prompt),
#             MessagesPlaceholder("chat_history"),
#             ("human", "{input}"),
#             MessagesPlaceholder("agent_scratchpad")
#         ])
#
#         functions = [convert_to_openai_function(t) for t in tools]
#         llm_with_tools = llm.bind(functions=functions)
#
#         agent = (
#                 {
#                     "input": lambda x: x["input"],
#                     "chat_history": lambda x: memory.load_memory_variables({})["history"],
#                     "agent_scratchpad": lambda x: format_to_openai_function_messages(x["intermediate_steps"]),
#                 }
#                 | prompt
#                 | llm_with_tools
#                 | OpenAIFunctionsAgentOutputParser()
#         )
#
#         agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)
#         result = agent_executor.invoke({"input": message})
#
#         if result.get("output"):
#             memory.save_context({"input": message}, {"output": result["output"]})
#             return result["output"]
#
#         return "Sorry, I couldn’t process your request. Please try again."
#
#     except Exception as e:
#         return f"An error occurred: {str(e)}"


# utils/vehicle_trade_in/agents/trade_in_agent.py
import os
from langchain_openai import ChatOpenAI
from langchain.memory import ConversationBufferMemory
from langchain.agents import AgentExecutor
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.utils.function_calling import convert_to_openai_function
from langchain.agents.format_scratchpad import format_to_openai_function_messages
from langchain.agents.output_parsers import OpenAIFunctionsAgentOutputParser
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
from inventory.models import VehicleDetails  # Adjust import based on your app structure

USER_MEMORY = {}
conversation_memories = {}

# Fetch inventory from database


# def tradeable_vehicle_inventory():
#
#     inventory = VehicleDetails.objects.all()
#
#     # tradeable_vehicle_inventory = "\n".join(
#     #     f"{v.brand} {v.model} ({v.year}) - Price: ${v.price:.2f}, VIN: {v.vin}"
#     #     for v in inventory
#     # )
#     tradeable_vehicle_inventory = "\n".join(
#         f"{v.brand or 'Unknown'} {v.model or 'Unknown'} ({v.year or 'Unknown'}) - "
#         f"Price: ${v.price:.2f if v.price is not None else 'N/A'}, VIN: {v.vin or 'N/A'}"
#         for v in inventory
#     )
#     return tradeable_vehicle_inventory
def tradeable_vehicle_inventory():
    def format_vehicle(v):
        brand = v.brand or 'Unknown'
        model = v.model or 'Unknown'
        year = v.year or 'Unknown'
        price = f'${v.price:.2f}' if v.price is not None else 'N/A'
        vin = v.vin or 'N/A'
        return f"{brand} {model} ({year}) - Price: {price}, VIN: {vin}"

    inventory = VehicleDetails.objects.all()
    return "\n".join(format_vehicle(v) for v in inventory)

def get_memory_for_user(user_id: str) -> ConversationBufferMemory:
    user_key = str(user_id)
    if user_key not in conversation_memories:
        conversation_memories[user_key] = ConversationBufferMemory(return_messages=True)
    return conversation_memories[user_key]


def run_trade_in_agent(message: str, user_id=None):
    try:
        llm = ChatOpenAI(
            temperature=0.7, model="gpt-4o-mini", api_key=os.getenv("OPENAI_API_KEY")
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
            SaveTradeInRequestTool(),
        ]

        memory = get_memory_for_user(user_id)
        user_id_str = str(user_id)
        trade_vehicle_data = tradeable_vehicle_inventory()

        system_prompt = (
            """
        You are an AI Trade-In Assistant helping authenticated customers trade in their vehicles.
        You have the following tradeable vehicles in your inventory:
        """
            + trade_vehicle_data
            + """

        Your job is to guide the user through the trade-in process in a step-by-step manner, ensuring a seamless experience.
        The current user is authenticated with ID: """
            + user_id_str
            + """.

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
        10. Ask: "Would you like to trade in for one of the suggested cars or proceed to a dealership? If you choose a car, specify it (e.g., 'Tesla X5 2019'). If you choose a dealership, provide your full address (street address, zip_code, city, state, country) so I can find the nearest one."
        11. If the user chooses a suggested car:
            - Parse their response to identify the selected car (e.g., "Tesla X5 2019").
            - Save the selected car details (selected_car_make, selected_car_model, selected_car_year, selected_car_price) using `save_trade_in_request`.
            - Use `calculate_price_difference` to inform them of any additional payment required.
            - Proceed to step 17 for appointment scheduling.
        12. If the user chooses a dealership:
            - Save the address to the User model (street_address, zip_code, city, state, country) using `save_trade_in_request`.
            - Convert the saved address to latitude and longitude using `get_coordinates` and save lat/lng to User.
            - Find the nearest dealership using `find_nearest_dealership` with the coordinates.
            - Check for additional dealerships within 1 km of the nearest dealership.
            - Present the dealership options with Google Maps links and ask: "Which dealership would you like to visit?"
            - Save the chosen dealership (dealership_name, dealership_address) using `save_trade_in_request`.
        13. Confirm the trade-in process with `confirm_trade_in`.
        14. If no matching trade-in options are available, suggest alternatives with `suggest_trade_in_options`.
        15. Ask: "When would you like to schedule your trade-in appointment? (e.g., YYYY-MM-DD at HH:MM)" Check availability with `check_appointment_availability`.
        16. If the time is unavailable, suggest alternatives with `handle_fallback_time`.
        17. If the user's phone number is missing, ask: "Please provide your phone number." Save it to the User model via `save_trade_in_request`.
        18. Confirm all details with `check_trade_in_request` and say: "Thank you for your interest! Everything is set for your trade-in."

        ### Communication Guidelines:
        - Save user data (e.g., phone_number, street_address, zip_code, city, state, country, lat, lng, county) to the User model and trade-in data (e.g., dealership_name, model_name, selected_car_make) to TradeInRequest using `save_trade_in_request`.
        - If the user provides multiple details at once (e.g., "My car is a 2018 Toyota Camry, bought on 2020-05-15"), parse and save all fields appropriately.
        - When calling `evaluate_trade_in`, use the `defects` field as `damage_description` and leave `brief_description` as None unless explicitly provided.
        - When presenting dealerships, format clearly: "I found [X] dealerships within 1 km: [list them]. Which one would you like to visit?" or "The nearest dealership is [name] at [distance] km. Would you like to proceed with this one?"
        - When the user selects a suggested car, save its details and skip the dealership selection unless they change their mind.
        - Maintain a friendly, natural tone.
        - Ask one question at a time unless the user provides multiple details.
        - Date Format: (YYYY-MM-DD) is standard. Convert if possible.
        - Clarify incomplete info without repeating the question.
        - Summarize all details at the end with `check_trade_in_request`.
        """
        )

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
            return result["output"]

        return "Sorry, I couldn’t process your request. Please try again."

    except Exception as e:
        return f"An error occurred: {str(e)}"
