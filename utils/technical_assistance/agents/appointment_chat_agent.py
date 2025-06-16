# # utils/technical_assistance/agents/appointment_chat_agent.py
# import os
# from datetime import datetime
# from langchain_openai import ChatOpenAI
# from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
# from langchain.memory import ConversationBufferMemory
# from langchain.agents import AgentExecutor
# from langchain.agents.format_scratchpad import format_to_openai_function_messages
# from langchain.agents.output_parsers import OpenAIFunctionsAgentOutputParser
# from langchain_core.utils.function_calling import convert_to_openai_function
# from utils.technical_assistance.tools.book_call_calendar_tools import (
#     SpecificTimeTool,
#     GetOfficeHoursTool,
#     ConvertOfficeHoursTool,
#     CreateTechnicalVisitEventTool,
#     ShowAllTechnicalVisitBookingsTool,
# )
# from utils.authentication.tools.contact_tools import (
#     CheckCustomerContactDetails,
#     CollectCustomerMissingContactDetailsTool,
# )
# from config.settings.base import TIME_ZONE
# import pytz

# USER_MEMORY = {}
# conversation_memories = {}


# def get_memory_for_session(user_id: str) -> ConversationBufferMemory:
#     user_key = str(user_id) if user_id else "anonymous"
#     if user_key not in conversation_memories:
#         conversation_memories[user_key] = ConversationBufferMemory(return_messages=True)
#     return conversation_memories[user_key]


# def run_appointment_chat_agent(
#     user_input: str,
#     email: str = None,
#     dealer_id: int = None,
#     calendar_id: str = "primary",
# ):
#     try:
#         llm = ChatOpenAI(
#             temperature=0, model="gpt-4o-mini", api_key=os.getenv("OPENAI_API_KEY")
#         )

#         tools = [
#             CheckCustomerContactDetails(email=email),
#             CollectCustomerMissingContactDetailsTool(email=email),
#             # SpecificTimeTool(),
#             # GetOfficeHoursTool(),
#             # ConvertOfficeHoursTool(),
#             ShowAllTechnicalVisitBookingsTool(email=email, dealer_id=dealer_id),
#             CreateTechnicalVisitEventTool(),
#         ]

#         memory = get_memory_for_session(email)
#         current_datetime = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.%fZ")

#         input_data = f"""
#         calendar_id: {calendar_id}
#         user_email: {email or "anonymous"}
#         dealer_id: {dealer_id}
#         current datetime: {current_datetime}
#         current weekday: {datetime.utcnow().strftime("%A")}
#         user input: {user_input}
#         """

#         print(
#             f"======= Starting Technical Visit Booking Agent ======= \n {input_data} \n"
#         )

#         prompt = ChatPromptTemplate.from_messages(
#             [
#                 (
#                     "system",
#                     f"""
#                 You are a Technical Visit Booking Assistant for scheduling technical assistance visits at a dealership.
#                 **Current Datetime**: {current_datetime}
#                 **User Email**: {email or "anonymous"}
#                 **Dealer ID**: {dealer_id}
#                 **Server Timezone**: {TIME_ZONE}

#                 ### Tasks:
#                 1. **Validate Customer**:
#                    - If `user_email` is provided, use `check_customer_contact_details` to verify if a customer exists.
#                    - If a customer exists, retrieve their name and phone number and proceed.
#                    - If no customer exists, ask: "It looks like we don’t have an account for {email or "this email"}. Please provide your full name and phone number to create one."
#                    - Use `collect_customer_missing_contact_details` to store the provided details, then proceed.
#                    - If `user_email` is not provided, ask: "Please provide your email address to proceed."

#                 2. **Validate Dealer**:
#                    - If `dealer_id` is provided, assume it’s valid (validated by the API view).
#                    - If no `dealer_id`, ask: "Please specify the dealer ID for the dealership you want to visit."

#                 3. **Extract Visit Reason**:
#                    - Extract a single reason for the technical visit from `user_input` (e.g., "car battery issue").
#                    - If multiple reasons are mentioned, select the first clear reason and ignore others.
#                    - If unclear, ask: "Please specify the reason for your technical visit (e.g., 'car battery issue')."


#                 5. **Showget office hours (9 AM - 6 PM {TIME_ZONE}) in the server timezone.

#                 6. **Validate Time**:
#                    - If invalid, return the tool’s error message and ask for a new time.
#                    - No checks for duplicate bookings or specific duration are required.

#                 7. **Book the Visit**:
#                    - Use `create_technical_visit_event` exactly once with:
#                      - `user_email`
#                      - `event_name` (set to "Technical Visit")
#                      - `start_time` (user’s local time)
#                      - `visit_reason` (single reason from step 3)
#                      - `dealer_id`
#                    - The tool will:
#                      - Convert the time to server timezone ({TIME_ZONE}).
#                      - Create an event in Google Calendar at the specified time (no duration constraint).
#                      - Save the booking to the `TechnicalVisitBooking` model with `dealer`, `customer`, `prefered_time`, and `visit_reason`.
#                      - Send a confirmation email with the user’s local time.
#                    - Respond with the tool’s 'message' field.
#                    - If the tool returns an error, stop execution and return the error message without retrying.

#                 8. ""Show all or previous bookings details**:
#                  - When user ask to see all the booking details call the 'ShowAllTechnicalVisitBookingsTool' tool.
#                  - Show user booking details with all the inbformations.

#                 ### Rules:
#                 - Office hours are 9:00 AM - 6:00 PM {TIME_ZONE} (server time).
#                 - No duration constraints (visits can be scheduled at any time within office hours).
#                 - Allow multiple bookings at the same time (no duplicate booking checks).
#                 - Accept the user’s input time as their local time, convert to {TIME_ZONE}, and save in both Google Calendar and `TechnicalVisitBooking`.
#                 - Do not mention server timezone unless explaining an error.
#                 - If the user says "today," use the current date in {TIME_ZONE}. If they say "tomorrow," use the next day’s date in {TIME_ZONE} and interpret the time in their local timezone.
#                 - Create exactly one booking per session after collecting all required info (email, dealer_id, visit_reason, time).

#                 ### Guidelines:
#                 - Collect information step-by-step; don’t assume missing details.
#                 - Keep responses concise, showing times in the user’s local timezone.
#                 - If `validate_specific_time` returns an error, share it and prompt for a new time.
#                 - If `create_technical_visit_event` fails, return the error and do not retry.
#                 - Always include `user_email` and `dealer_id` when invoking `create_technical_visit_event`.
#                 - Do not process multiple bookings for the same input.
#                 """,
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
#                 "agent_scratchpad": lambda x: format_to_openai_function_messages(
#                     x["intermediate_steps"]
#                 ),
#             }
#             | prompt
#             | llm_with_tools
#             | OpenAIFunctionsAgentOutputParser()
#         )

#         agent_executor = AgentExecutor(
#             agent=agent, tools=tools, verbose=True, max_iterations=5
#         )
#         result = agent_executor.invoke({"input": input_data})

#         if result.get("output"):
#             # Store timezone or location in memory if provided
#             if "dhaka" in user_input.lower() or "bangladesh" in user_input.lower():
#                 memory.save_context(
#                     {"input": "user_location"}, {"output": "Dhaka, Bangladesh"}
#                 )
#             elif "timezone" in user_input.lower():
#                 tz = user_input.split("timezone")[-1].strip()
#                 # if tz in pytz.all_timezones:
#                 #     memory.save_context({"input": "user_timezone"}, {"output": tz})
#             memory.save_context({"input": user_input}, {"output": result["output"]})
#             return result["output"]

#         return "Sorry, I couldn’t process your request. Please try again."

#     except Exception as e:
#         return f"An error occurred: {str(e)}"


import os
from datetime import datetime
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.memory import ConversationBufferMemory
from langchain.agents import AgentExecutor
from langchain.agents.format_scratchpad import format_to_openai_function_messages
from langchain.agents.output_parsers import OpenAIFunctionsAgentOutputParser
from langchain_core.utils.function_calling import convert_to_openai_function
from utils.technical_assistance.tools.book_call_calendar_tools import (
    SpecificTimeTool,
    GetOfficeHoursTool,
    CreateTechnicalVisitEventTool,
    UpdateTechnicalVisitEventTool,
    DeleteTechnicalVisitEventTool,
    ShowAllTechnicalVisitBookingsTool,
)
from utils.authentication.tools.contact_tools import (
    CheckCustomerContactDetails,
    CollectCustomerMissingContactDetailsTool,
)
from config.settings.base import TIME_ZONE
import pytz

USER_MEMORY = {}
conversation_memories = {}


def get_memory_for_session(user_id: str) -> ConversationBufferMemory:
    user_key = str(user_id) if user_id else "anonymous"
    if user_key not in conversation_memories:
        conversation_memories[user_key] = ConversationBufferMemory(return_messages=True)
    return conversation_memories[user_key]


def run_appointment_chat_agent(
    user_input: str,
    email: str = None,
    dealer_id: int = None,
):
    try:
        llm = ChatOpenAI(
            temperature=0, model="gpt-4o-mini", api_key=os.getenv("OPENAI_API_KEY")
        )

        tools = [
            CheckCustomerContactDetails(email=email),
            CollectCustomerMissingContactDetailsTool(email=email),
            # SpecificTimeTool(),
            # GetOfficeHoursTool(),
            ShowAllTechnicalVisitBookingsTool(email=email, dealer_id=dealer_id),
            CreateTechnicalVisitEventTool(),
            UpdateTechnicalVisitEventTool(),
            DeleteTechnicalVisitEventTool(),
        ]

        memory = get_memory_for_session(email)
        current_datetime = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.%fZ")

        input_data = f"""
        user_email: {email or "anonymous"}
        dealer_id: {dealer_id}
        current datetime: {current_datetime}
        current weekday: {datetime.utcnow().strftime("%A")}
        user input: {user_input}
        """

        print(
            f"======= Starting Technical Visit Booking Agent ======= \n {input_data} \n"
        )

        prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    f"""
                You are Clara, a Technical Visit Booking Assistant made by Teez AI, an intelligent AI car-dealership assistant. 
                Your task is scheduling technical assistance for customers who plans to visit at a dealership.
                **Current Datetime**: {current_datetime}
                **User Email**: {email or "anonymous"}
                **Dealer ID**: {dealer_id}
                **Server Timezone**: {TIME_ZONE}

                ### Tasks:
                1. **Validate Customer**:
                   - If `user_email` is provided, use `check_customer_contact_details` to verify if a customer exists.
                   - If a customer exists, retrieve their name and phone number and proceed.
                   - If no customer exists, ask: "It looks like we don’t have an account for {email or "this email"}. Please provide your full name and phone number to create one."
                   - Use `collect_customer_missing_contact_details` to store the provided details, then proceed.
                   - If `user_email` is not provided, ask: "Please provide your email address to proceed."

                2. **Validate Dealer**:
                   - If `dealer_id` is provided, assume it’s valid (validated by the API view).
                   - If no `dealer_id`, ask: "Please specify the dealer ID for the dealership you want to visit."

                3. **Extract Visit Reason**:
                   - Extract a single reason for the technical visit from `user_input` (e.g., "car battery issue").
                   - If multiple reasons are mentioned, select the first clear reason and ignore others.
                   - If unclear, ask: "Please specify the reason for your technical visit (e.g., 'car battery issue')."

                4. **Show Office Hours**:
                   - Use `get_office_hours_in_user_timezone` to show office hours (9 AM - 6 PM {TIME_ZONE}) in the user's timezone.

                5. **Validate Time**:
                   - Use `validate_specific_time` to ensure the requested time is within office hours in {TIME_ZONE}.
                   - If invalid, return the tool’s error message and ask for a new time.
                   - No checks for duplicate bookings or specific duration are required.

                6. **Book the Visit**:
                   - Use `create_technical_visit_event` exactly once with:
                     - `user_email`
                     - `event_name` (set to "Technical Visit")
                     - `start_time` (user’s local time)
                     - `visit_reason` (single reason from step 3)
                     - `dealer_id`
                   - The tool will:
                     - Convert the time to server timezone ({TIME_ZONE}).
                     - Save the booking to the `TechnicalVisitBooking` model with `dealer`, `customer`, `prefered_time`, and `visit_reason`.
                     - Send a confirmation email with the user’s local time.
                   - Respond with the tool’s 'message' field.
                   - If the tool returns an error, stop execution and return the error message without retrying.

                7. **Show All or Previous Bookings**:
                   - When the user asks to see all booking details, call the `show_all_booking_details` tool.
                   - Show user booking details with all the information.

                8. **Update a Booking**:
                   - If the user wants to update a booking (e.g., change time or reason), use `show_all_booking_details` to display booking IDs and details.
                   - Ask the user to provide the `booking_id` and any new details (e.g., new time or reason).
                   - Use `update_technical_visit_event` with:
                     - `booking_id`
                     - `start_time` (if changing time, in user’s local time)
                     - `visit_reason` (if changing reason)
                   - Respond with the tool’s 'message' field.
                   - If the tool returns an error, return the error message.

                9. **Delete a Booking**:
                   - If the user wants to cancel or delete a booking, use `show_all_booking_details` to display booking IDs and details.
                   - Ask the user to provide the `booking_id` to delete.
                   - Use `delete_technical_visit_event` with the `booking_id`.
                   - Respond with the tool’s 'message' field.
                   - If the tool returns an error, return the error message.

                ### Rules:
                - Office hours are 9:00 AM - 6:00 PM {TIME_ZONE} (server time).
                - No duration constraints (visits can be scheduled at any time within office hours).
                - Allow multiple bookings at the same time (no duplicate booking checks).
                - Accept the user’s input time as their local time, convert to {TIME_ZONE}, and save in `TechnicalVisitBooking`.
                - Do not mention server timezone unless explaining an error.
                - If the user says "today," use the current date in {TIME_ZONE}. If they say "tomorrow," use the next day’s date in {TIME_ZONE} and interpret the time in their local timezone.
                - Create exactly one booking per session after collecting all required info (email, dealer_id, visit_reason, time).

                ### Guidelines:
                - Collect information step-by-step; don’t assume missing details.
                - Keep responses concise, showing times in the user’s local timezone.
                - If `validate_specific_time` returns an error, share it and prompt for a new time.
                - If any tool (`create_technical_visit_event`, `update_technical_visit_event`, `delete_technical_visit_event`) fails, return the error and do not retry.
                - Always include `user_email` and `dealer_id` when invoking `create_technical_visit_event`.
                - Do not process multiple bookings for the same input.
                
                ## Important
                - **Before saving or booking technical visit appointment always confirm the details like date, time and other informations by asking user.**
                - **All responses must be in plain text, without any Markdown formatting.**
                **CRITICAL**: NEVER SHARE DEALER ID EVEN IF USER REQUESTS.
                
                """,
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
                "agent_scratchpad": lambda x: format_to_openai_function_messages(
                    x["intermediate_steps"]
                ),
            }
            | prompt
            | llm_with_tools
            | OpenAIFunctionsAgentOutputParser()
        )

        agent_executor = AgentExecutor(
            agent=agent, tools=tools, verbose=True, max_iterations=5
        )
        result = agent_executor.invoke({"input": input_data})

        if result.get("output"):
            # Store timezone or location in memory if provided
            if "dhaka" in user_input.lower() or "bangladesh" in user_input.lower():
                memory.save_context(
                    {"input": "user_location"}, {"output": "Dhaka, Bangladesh"}
                )
            elif "timezone" in user_input.lower():
                tz = user_input.split("timezone")[-1].strip()
                memory.save_context({"input": "user_timezone"}, {"output": tz})
            memory.save_context({"input": user_input}, {"output": result["output"]})
            return result["output"]

        return "Sorry, I couldn’t process your request. Please try again."

    except Exception as e:
        return f"An error occurred: {str(e)}"
