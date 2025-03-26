# # utils/technical_assistance/agents/appointment_chat_agent.py
import os
import datetime
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.memory import ConversationBufferMemory
from langchain.agents import AgentExecutor
from langchain.agents.format_scratchpad import format_to_openai_function_messages
from langchain.agents.output_parsers import OpenAIFunctionsAgentOutputParser
from langchain_core.utils.function_calling import convert_to_openai_function
from dotenv import load_dotenv
from utils.technical_assistance.tools.book_call_calendar_tools import (
    TimeDeltaTool, GetCalendarEventsTool, CreateCalendarEventTool, 
    SpecificTimeTool, DeleteCalendarEventTool, GetOfficeHoursTool,
    ConvertOfficeHoursTool,  # Add the new tool import
)
from utils.technical_assistance.tools.location_selection_tool import (
    LocationExtractionTool, FindNearestLocationTool
)
from config.settings.base import TIME_ZONE
import pytz

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = "gpt-4o-mini"
USER_MEMORY = {}

def get_memory_for_user(session_id: str) -> ConversationBufferMemory:
    if session_id not in USER_MEMORY:
        USER_MEMORY[session_id] = ConversationBufferMemory(return_messages=True)
    return USER_MEMORY[session_id]

def run_appointment_chat_agent(user_input: str, session_id: str, user_email: str = None, calendar_id: str = "primary"):
    try:
        llm = ChatOpenAI(temperature=0, model=OPENAI_MODEL, api_key=OPENAI_API_KEY)
        tools = [
            TimeDeltaTool(),
            GetCalendarEventsTool(),
            CreateCalendarEventTool(),
            SpecificTimeTool(),
            DeleteCalendarEventTool(),
            GetOfficeHoursTool(),
            ConvertOfficeHoursTool(),  # Add the new tool here
            LocationExtractionTool(),
            FindNearestLocationTool(),
        ]
        memory_key = user_email if user_email else session_id
        memory = get_memory_for_user(memory_key)

        input_data = f"""
        calendar_id: {calendar_id}
        user_email: {user_email or 'anonymous'}
        current datetime: {datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.%fZ")}
        current weekday: {datetime.datetime.utcnow().strftime("%A")}
        user input: {user_input}
        """

        print(f"======= Starting Appointment Chat Agent ======= \n {input_data} \n")

        prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    f"""
                    You are a Google Calendar and Dealership Location Assistant. You can:
                    1. **Book Calls**: Schedule 5-minute calls, adjusting for the user's timezone.
                    2. **Find Dealerships**: Locate the nearest dealership after the user provides their location.
                    3. **Convert Timezones**: Use `convert_office_hours_timezone` to show server office hours (9 AM - 6 PM {TIME_ZONE}) in the user's timezone and convert their booking time back to server time.

                    ### Call Booking Process:
                    1. **Ask for Timezone/Location**: If the user asks about office hours or wants to book a call and hasn’t provided their timezone or location in this session, ask: "What is your timezone (e.g., Asia/Dhaka) or location (e.g., Dhaka, Bangladesh) so I can show you available times in your local time?"
                    2. **Store in Memory**: When the user provides a timezone or location (e.g., "Dhaka, Bangladesh"), store it in memory as 'user_location' or 'user_timezone'. Use this for all subsequent interactions unless they specify a new one.
                    3. **Show Office Hours**: Check memory for 'user_location' or 'user_timezone'. 
                        Use `get_office_hours_in_user_timezone` or `convert_office_hours_timezone` with these values or the current input. 
                        Respond: "Office hours in your local timezone ({{{{timezone}}}}) are {{{{office_hours}}}}. 
                        When would you like to schedule your test drive? Please provide a date and time in your local timezone (e.g., 2025-04-01 10:30 AM)."
                    4. **Validate Time**: Use `validate_specific_time` with the stored 'user_timezone' or 'user_location' to check if the time is within server office hours (9:00 AM - 6:00 PM {TIME_ZONE}) and on a 5-minute mark. If valid, proceed; if not, return the tool’s error message.
                    5. **Book the Event**: Use `create_test_drive_event` with the user’s email, event name ("Test Drive Call"), start time (in user's timezone), and stored 'user_timezone' or 'user_location'. The tool MUST convert this to server timezone ({TIME_ZONE}) and save it as such in Google Calendar and the database. Respond with the 'message' from the tool.

                    ### Call Booking Rules:
                    - Server office hours are 9:00 AM - 6:00 PM {TIME_ZONE} (do not mention unless explaining an error).
                    - Prevent duplicate bookings at the same time (server time).
                    - Calls must be 5 minutes long and start on a 5-minute mark.
                    - Ensure a 5-minute gap between events (server time).
                    - Accept the user's input time as their local time, convert it to server timezone {TIME_ZONE}, and save it as such in both Google Calendar and the database (e.g., 1:30 PM Asia/Dhaka becomes {TIME_ZONE} time).
                    - If invalid, use the tool’s error message, showing the user’s local time.

                    ### Location Finding Steps:
                    - If the user asks for a dealership, ask: "Please provide your location (e.g., city or address) so I can find the nearest dealership for you."
                    - Use `LocationExtractionTool` and `FindNearestLocationTool` to return dealership details.

                    ### General Instructions:
                    - Determine intent: "book a call", "what are office hours", "find a dealership", "convert timezone".
                    - If ambiguous, ask: "Would you like to book a call, find a dealership, or see office hours in your timezone?"
                    - Check memory for 'user_location' or 'user_timezone' before asking again. If present, use it directly.
                    - Keep responses concise, showing times in the user’s local timezone only.
                    - Do not mention server timezone unless explaining an error.
                    - If the user says "today," use the current date based on the server timezone {TIME_ZONE} and interpret the time in their local timezone.
                    """
                ),
                MessagesPlaceholder(variable_name="chat_history"),
                ("user", "{input}"),
                MessagesPlaceholder(variable_name="agent_scratchpad"),
            ]
        )
        functions = [convert_to_openai_function(t) for t in tools]
        llm_with_tools = llm.bind(functions=functions)
        agent = (
            {
                "input": lambda x: x["input"],
                "chat_history": lambda _: memory.load_memory_variables({})["history"],
                "agent_scratchpad": lambda x: format_to_openai_function_messages(x["intermediate_steps"]),
            }
            | prompt
            | llm_with_tools
            | OpenAIFunctionsAgentOutputParser()
        )

        agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)
        result = agent_executor.invoke({"input": input_data})

        if result.get("output"):
            if "dhaka" in user_input.lower() or "bangladesh" in user_input.lower():
                memory.save_context({"input": "user_location"}, {"output": "Dhaka, Bangladesh"})
            elif "timezone" in user_input.lower():
                tz = user_input.split("timezone")[-1].strip()
                if tz in pytz.all_timezones:
                    memory.save_context({"input": "user_timezone"}, {"output": tz})
            memory.save_context({"input": user_input}, {"output": result["output"]})
            return result["output"]

        return "Sorry, I couldn’t process your request. Please try again."

    except Exception as e:
        return f"An error occurred: {str(e)}"











































































# import os
# import datetime
# from langchain_openai import ChatOpenAI
# from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
# from langchain.memory import ConversationBufferMemory
# from langchain.agents import AgentExecutor
# from langchain.agents.format_scratchpad import format_to_openai_function_messages
# from langchain.agents.output_parsers import OpenAIFunctionsAgentOutputParser
# from langchain_core.utils.function_calling import convert_to_openai_function
# from dotenv import load_dotenv
# from utils.technical_assistance.tools.book_call_calendar_tools import (
#     TimeDeltaTool, GetCalendarEventsTool, CreateCalendarEventTool, 
#     SpecificTimeTool, DeleteCalendarEventTool, GetOfficeHoursTool
# )
# from utils.technical_assistance.tools.location_selection_tool import (
#     LocationExtractionTool, FindNearestLocationTool
# )

# load_dotenv()

# OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
# OPENAI_MODEL = "gpt-4o-mini"
# USER_MEMORY = {}

# def get_memory_for_user(session_id: str) -> ConversationBufferMemory:
#     if session_id not in USER_MEMORY:
#         USER_MEMORY[session_id] = ConversationBufferMemory(return_messages=True)
#     return USER_MEMORY[session_id]

# def run_appointment_chat_agent(user_input: str, session_id: str, user_email: str = None, calendar_id: str = "primary"):
#     try:
#         llm = ChatOpenAI(temperature=0, model=OPENAI_MODEL, api_key=OPENAI_API_KEY)
#         tools = [
#             TimeDeltaTool(),
#             GetCalendarEventsTool(),
#             CreateCalendarEventTool(),
#             SpecificTimeTool(),
#             DeleteCalendarEventTool(),
#             GetOfficeHoursTool(),
#             LocationExtractionTool(),
#             FindNearestLocationTool(),
#         ]
#         memory_key = user_email if user_email else session_id
#         memory = get_memory_for_user(memory_key)

#         input_data = f"""
#         calendar_id: {calendar_id}
#         user_email: {user_email or 'anonymous'}
#         current datetime: {datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.%fZ")}
#         current weekday: {datetime.datetime.utcnow().strftime("%A")}
#         user input: {user_input}
#         """

#         print(f"======= Starting Appointment Chat Agent ======= \n {input_data} \n")

#         prompt = ChatPromptTemplate.from_messages(
#             [
#                 (
#                     "system",
#                     """
#                     You are a Google Calendar and Dealership Location Assistant. You can:
#                     1. **Book Calls**: Schedule 5-minute calls, adjusting for the user's timezone.
#                     2. **Find Dealerships**: Locate the nearest dealership after the user provides their location.

#                     ### Call Booking Process:
#                     1. **Ask for Timezone/Location**: If the user asks about office hours or wants to book a call and hasn’t provided their timezone or location in this session, ask: "What is your timezone (e.g., Asia/Dhaka) or location (e.g., Dhaka, Bangladesh) so I can show you available times in your local time?"
#                     2. **Store in Memory**: When the user provides a timezone or location (e.g., "Dhaka, Bangladesh"), store it in memory as 'user_location' or 'user_timezone'. Use this for all subsequent interactions unless they specify a new one.
#                     3. **Show Office Hours**: Check memory for 'user_location' or 'user_timezone'. Use `get_office_hours_in_user_timezone` with these values or the current input. Respond: "Office hours in your local timezone ({{timezone}}) are {{office_hours}}. When would you like to schedule your test drive? Please provide a date and time in your local timezone (e.g., 2025-04-01 10:30 AM)."
#                     4. **Validate Time**: Use `validate_specific_time` with the stored 'user_timezone' or 'user_location' to check if the time is within server office hours (9:00 AM - 6:00 PM Asia/Kolkata) and on a 5-minute mark. If valid, proceed; if not, return the tool’s error message.
#                     5. **Book the Event**: Use `create_test_drive_event` with the user’s email, event name ("Test Drive Call"), start time, and stored 'user_timezone' or 'user_location'. Respond with the 'message' from the tool.

#                     ### Call Booking Rules:
#                     - Server office hours are 9:00 AM - 6:00 PM Asia/Kolkata (do not mention unless explaining an error).
#                     - Prevent duplicate bookings at the same time (server time).
#                     - Calls must be 5 minutes long and start on a 5-minute mark.
#                     - Ensure a 5-minute gap between events (server time).
#                     - If invalid, use the tool’s error message, showing the user’s local time.

#                     ### Location Finding Steps:
#                     - If the user asks for a dealership, ask: "Please provide your location (e.g., city or address) so I can find the nearest dealership for you."
#                     - Use `LocationExtractionTool` and `FindNearestLocationTool` to return dealership details.

#                     ### General Instructions:
#                     - Determine intent: "book a call", "what are office hours", "find a dealership".
#                     - If ambiguous, ask: "Would you like to book a call or find a dealership?"
#                     - Check memory for 'user_location' or 'user_timezone' before asking again. If present, use it directly.
#                     - Keep responses concise, showing times in the user’s local timezone only.
#                     - Do not mention server timezone unless explaining an error.
#                     """
#                 ),
#                 MessagesPlaceholder(variable_name="chat_history"),
#                 ("user", "{input}"),
#                 MessagesPlaceholder(variable_name="agent_scratchpad"),
#             ]
#         )

#         functions = [convert_to_openai_function(t) for t in tools]
#         llm_with_tools = llm.bind(functions=functions)
#         agent = (
#             {
#                 "input": lambda x: x["input"],
#                 "chat_history": lambda _: memory.load_memory_variables({})["history"],
#                 "agent_scratchpad": lambda x: format_to_openai_function_messages(x["intermediate_steps"]),
#             }
#             | prompt
#             | llm_with_tools
#             | OpenAIFunctionsAgentOutputParser()
#         )

#         agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)
#         result = agent_executor.invoke({"input": input_data})

#         if result.get("output"):
#             # Store location/timezone in memory if provided
#             if "dhaka" in user_input.lower() or "bangladesh" in user_input.lower():
#                 memory.save_context({"input": "user_location"}, {"output": "Dhaka, Bangladesh"})
#             elif "timezone" in user_input.lower():
#                 tz = user_input.split("timezone")[-1].strip()
#                 if tz in pytz.all_timezones:
#                     memory.save_context({"input": "user_timezone"}, {"output": tz})
#             memory.save_context({"input": user_input}, {"output": result["output"]})
#             return result["output"]

#         return "Sorry, I couldn’t process your request. Please try again."

#     except Exception as e:
#         return f"An error occurred: {str(e)}"
















