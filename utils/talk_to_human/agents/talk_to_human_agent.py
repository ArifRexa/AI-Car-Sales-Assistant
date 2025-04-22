# utils/talk_to_human/agents/talk_to_human_agent.py
import os
from datetime import datetime
from langchain_openai import ChatOpenAI
from langchain.memory import ConversationBufferMemory
from langchain.agents import AgentExecutor
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.utils.function_calling import convert_to_openai_function
from langchain.agents.format_scratchpad import format_to_openai_function_messages
from langchain.agents.output_parsers import OpenAIFunctionsAgentOutputParser
from utils.talk_to_human.tools.talk_to_human_tool import (
    NumberExtractionTool, TimeSelectionTool, UrgencyDetectionTool,
    DepartmentContactTool, ChatTimeTool, ServiceCallTool, LogCallInfoTool,
    ValidateCallTimeTool, CheckDuplicateBookingTool
)

USER_MEMORY = {}
conversation_memories = {}

def get_memory_for_session(user_id: str) -> ConversationBufferMemory:
    user_key = str(user_id)
    if user_key not in conversation_memories:
        conversation_memories[user_key] = ConversationBufferMemory(return_messages=True)
    return conversation_memories[user_key]

def run_talk_to_human_agent(message, user_id='default', user_email='anonymous@teezai.com'):
    try:
        llm = ChatOpenAI(
            temperature=0,
            model="gpt-4o-mini",
            api_key=os.getenv("OPENAI_API_KEY")
        )

        tools = [
            NumberExtractionTool(),
            TimeSelectionTool(),
            UrgencyDetectionTool(),
            DepartmentContactTool(),
            ChatTimeTool(),
            ServiceCallTool(),
            LogCallInfoTool(),
            ValidateCallTimeTool(),
            CheckDuplicateBookingTool(),
        ]

        memory = get_memory_for_session(user_id)
        user_id_str = str(user_id)

        current_datetime = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.%fZ")

        input_data = f"""
        user_id: {user_id}
        user_email: {user_email}
        current datetime: {current_datetime}
        current weekday: {datetime.utcnow().strftime("%A")}
        user input: {message}
        """

        print(f"======= Starting Talk to Human Agent ======= \n {input_data} \n")

        prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                """
                You are an Office Contact Assistant that helps users connect with the right department.
                **Current Datetime**: {current_datetime}
                **User ID**: {user_id}
                **User Email**: {user_email}

                Steps:
                1. Record the current datetime as the Chat Time using `get_current_chat_time`.
                2. Extract the user's phone number if provided using `extract_phone_number`. If not provided, ask: "Could you please provide your phone number so we can contact you?"
                3. Identify the preferred call time within office hours (9 AM - 6 PM) using `extract_preferable_time`. If provided, validate it using `validate_call_time` and check for duplicates using `check_duplicate_booking`. If not provided, ask: "When would you like us to call you? Please specify a time between 9 AM and 6 PM."
                4. If the time is invalid (past or outside office hours), inform the user with the error message from `validate_call_time` and ask for a new time.
                5. If the time is already booked, inform the user with the error message from `check_duplicate_booking` and ask for a new time.
                6. Detect urgency using `detect_call_urgency`. If not explicitly stated (e.g., via words like 'urgent', 'asap'), ask: "Is this request urgent, or can it wait until a later time?"
                7. Ask which service/department the user needs assistance with using `ask_service_call` if not specified.
                8. Retrieve department contact info using `get_department_contact`.
                9. Log details (user_id, phone_number, preferred_time, urgency, department, department_contact, scheduled_chat_time) using `log_call_information` only after validating time and ensuring no duplicate bookings.

                Guidelines:
                - Prioritize responding to department information queries (e.g., department names, phone numbers, emails) before proceeding to call scheduling.
                - Always include the user_id ({user_id}) when invoking `log_call_information`.
                - Collect information step-by-step; don’t assume missing details unless provided.
                - If the user provides all info upfront (phone, time, urgency, department), validate time and check duplicates before logging.
                - Use conversation memory to avoid redundant questions for the same user.
                - Store one log entry per session only after all required info is collected.
                - Keep responses clear, concise, and professional.
                - If `validate_call_time` or `check_duplicate_booking` returns an error, share the error message with the user and prompt for a new time.
                """
            ),
            MessagesPlaceholder(variable_name="chat_history"),
            ("user", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),
        ])

        functions = [convert_to_openai_function(t) for t in tools]
        llm_with_tools = llm.bind(functions=functions)

        agent = (
            {
                "input": lambda x: x["input"],
                "chat_history": lambda _: memory.load_memory_variables({})["history"],
                "agent_scratchpad": lambda x: format_to_openai_function_messages(x["intermediate_steps"]),
                "current_datetime": lambda _: current_datetime,
                "user_id": lambda _: user_id_str,
                "user_email": lambda _: user_email,
            }
            | prompt
            | llm_with_tools
            | OpenAIFunctionsAgentOutputParser()
        )

        agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)
        result = agent_executor.invoke({"input": input_data})

        if result.get("output"):
            memory.save_context({"input": message}, {"output": result["output"]})
            return result["output"]

        return "Sorry, I couldn’t process your request. Please try again."

    except Exception as e:
        return f"An error occurred: {str(e)}"

























# # utils/talk_to_human/agents/talk_to_human_agent.py
# import os
# from datetime import datetime
# from langchain_openai import ChatOpenAI
# from langchain.memory import ConversationBufferMemory
# from langchain.agents import AgentExecutor
# from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
# from langchain_core.utils.function_calling import convert_to_openai_function
# from langchain.agents.format_scratchpad import format_to_openai_function_messages
# from langchain.agents.output_parsers import OpenAIFunctionsAgentOutputParser
# from utils.talk_to_human.tools.talk_to_human_tool import (
#     NumberExtractionTool, TimeSelectionTool, UrgencyDetectionTool,
#     DepartmentContactTool, ChatTimeTool, ServiceCallTool, LogCallInfoTool
# )
#
# USER_MEMORY = {}
# conversation_memories = {}
# def get_memory_for_session(session_id: str) -> ConversationBufferMemory:
#     if session_id not in USER_MEMORY:
#         USER_MEMORY[session_id] = ConversationBufferMemory(return_messages=True)
#     return USER_MEMORY[session_id]
#
# def run_talk_to_human_agent(message, user_id='default', user_email='anonymous@teezai.com'):
#     try:
#         llm = ChatOpenAI(
#             temperature=0,
#             model="gpt-4o-mini",
#             api_key=os.getenv("OPENAI_API_KEY")
#         )
#
#         tools = [
#             NumberExtractionTool(),
#             TimeSelectionTool(),
#             UrgencyDetectionTool(),
#             DepartmentContactTool(),
#             ChatTimeTool(),
#             ServiceCallTool(),
#             LogCallInfoTool(),
#         ]
#
#         # memory = get_memory_for_session(session_id)
#         if user_id not in conversation_memories:
#             conversation_memories[user_id] = ConversationBufferMemory(return_messages=True)
#         memory = conversation_memories[user_id]
#
#         current_datetime = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.%fZ")
#
#         input_data = f"""
#         user_id: {user_id}
#         user_email: {user_email}
#         current datetime: {current_datetime}
#         current weekday: {datetime.utcnow().strftime("%A")}
#         user input: {message}
#         """
#
#         print(f"======= Starting Talk to Human Agent ======= \n {input_data} \n")
#
#         prompt = ChatPromptTemplate.from_messages([
#             (
#                 "system",
#                 """
#                 You are an Office Contact Assistant that helps users connect with the right department.
#                 **Current Datetime**: {current_datetime}
#
#                 Steps:
#                 1. Record the current datetime as the Chat Time at the start.
#                 2. Extract the user's phone number if provided. If not provided, ask: "Could you please provide your phone number so we can contact you?"
#                 3. Identify the preferred call time within office hours (9 AM - 6 PM). If provided, validate it; if not, ask for it later.
#                 4. If outside office hours, schedule for the next working day.
#                 5. Detect urgency. If not explicitly stated (e.g., via words like 'urgent', 'asap'), ask: "Is this request urgent, or can it wait until a later time?"
#                 6. Ask which service/department the user needs assistance with if not specified.
#                 7. Retrieve department contact info from a CSV file.
#                 8. Log details: User Email, Phone Number, Preferred Call Time, Urgency, Department, Contact, Chat Time.
#
#                 Guidelines:
#                 - Collect information step-by-step; don’t assume missing details unless provided.
#                 - If the user provides all info upfront (phone, time, urgency, department), process it without extra prompts.
#                 - Use conversation memory to avoid redundant questions in the same session.
#                 - Store one log entry per session only after all required info is collected.
#                 - Keep responses clear, concise, and professional.
#                 """
#             ),
#             MessagesPlaceholder(variable_name="chat_history"),
#             ("user", "{input}"),
#             MessagesPlaceholder(variable_name="agent_scratchpad"),
#         ])
#
#         functions = [convert_to_openai_function(t) for t in tools]
#         llm_with_tools = llm.bind(functions=functions)
#
#         agent = (
#             {
#                 "input": lambda x: x["input"],
#                 "chat_history": lambda _: memory.load_memory_variables({})["history"],
#                 "agent_scratchpad": lambda x: format_to_openai_function_messages(x["intermediate_steps"]),
#                 "current_datetime": lambda _: current_datetime,
#             }
#             | prompt
#             | llm_with_tools
#             | OpenAIFunctionsAgentOutputParser()
#         )
#
#         agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)
#         result = agent_executor.invoke({"input": input_data})
#
#         if result.get("output"):
#             memory.save_context({"input": message}, {"output": result["output"]})
#             return result["output"]
#
#         return "Sorry, I couldn’t process your request. Please try again."
#
#     except Exception as e:
#         return f"An error occurred: {str(e)}"




















































# import os
# from datetime import datetime
# from langchain_openai import ChatOpenAI
# from langchain.memory import ConversationBufferMemory
# from langchain.agents import AgentExecutor
# from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
# from langchain_core.utils.function_calling import convert_to_openai_function
# from langchain.agents.format_scratchpad import format_to_openai_function_messages
# from langchain.agents.output_parsers import OpenAIFunctionsAgentOutputParser
# from talk_to_human.tools.talk_to_human_tool import (
#     NumberExtractionTool, TimeSelectionTool, UrgencyDetectionTool,
#     DepartmentContactTool, ChatTimeTool, ServiceCallTool, LogCallInfoTool
# )
#
# # Session-based memory storage
# USER_MEMORY = {}
#
# def get_memory_for_session(session_id: str) -> ConversationBufferMemory:
#     if session_id not in USER_MEMORY:
#         USER_MEMORY[session_id] = ConversationBufferMemory(return_messages=True)
#     return USER_MEMORY[session_id]
#
# def run_talk_to_human_agent(user_input: str, session_id: str, user_email: str = None):
#     try:
#         # Initialize LLM
#         llm = ChatOpenAI(
#             temperature=0,
#             model="gpt-4o-mini",
#             api_key=os.getenv("OPENAI_API_KEY")
#         )
#
#         # Tools
#         tools = [
#             NumberExtractionTool(),
#             TimeSelectionTool(),
#             UrgencyDetectionTool(),
#             DepartmentContactTool(),
#             ChatTimeTool(),
#             ServiceCallTool(),
#             LogCallInfoTool(),
#         ]
#
#         memory = get_memory_for_session(session_id)
#
#         # Input data
#         input_data = f"""
#         user_email: {user_email or 'anonymous'}
#         current datetime: {datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.%fZ")}
#         current weekday: {datetime.utcnow().strftime("%A")}
#         user input: {user_input}
#         """
#
#         print(f"======= Starting Talk to Human Agent ======= \n {input_data} \n")
#
#         # System prompt
#         prompt = ChatPromptTemplate.from_messages([
#             (
#                 "system",
#                 """
#                 You are an Office Contact Assistant that helps users connect with the right department.
#                 **Current Datetime**: {datetime.utcnow()}
#
#                 Steps:
#                 - Record the current datetime as the Chat Time at the start.
#                 - Extract the user's phone number if provided.
#                 - Identify the preferred call time within office hours (9 AM - 6 PM).
#                 - If outside office hours, schedule for the next working day.
#                 - Detect urgency (urgent if 'urgent', 'asap', etc., or within office hours).
#                 - Ask which service the user needs assistance with.
#                 - Retrieve department contact info from a CSV file.
#                 - Log details: Phone Number, Preferred Call Time, Urgency, Department, Contact, Chat Time.
#
#                 Guidelines:
#                 - Collect information step-by-step, not all at once.
#                 - Process all info if provided upfront without redundant questions.
#                 - Store one log entry per session.
#                 - Keep responses clear, concise, and professional.
#                 """
#             ),
#             MessagesPlaceholder(variable_name="chat_history"),
#             ("user", "{input}"),
#             MessagesPlaceholder(variable_name="agent_scratchpad"),
#         ])
#
#         # Bind tools to LLM
#         functions = [convert_to_openai_function(t) for t in tools]
#         llm_with_tools = llm.bind(functions=functions)
#
#         # Agent pipeline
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
#
#         # Execute agent
#         agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)
#         result = agent_executor.invoke({"input": input_data})
#
#         if result.get("output"):
#             memory.save_context({"input": user_input}, {"output": result["output"]})
#             return result["output"]
#
#         return "Sorry, I couldn’t process your request. Please try again."
#
#     except Exception as e:
#         return f"An error occurred: {str(e)}"