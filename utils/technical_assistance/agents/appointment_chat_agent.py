# utils/technical_assistance/agents/appointment_chat_agent.py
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
from utils.technical_assistance.tools.book_call_calendar_tools import TimeDeltaTool, GetCalendarEventsTool, \
    CreateCalendarEventTool, SpecificTimeTool, DeleteCalendarEventTool
from utils.technical_assistance.tools.location_selection_tool import LocationExtractionTool, FindNearestLocationTool

load_dotenv()

# Environment variables
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = "gpt-4o-mini"

# Session-based memory storage
USER_MEMORY = {}

def get_memory_for_user(session_id: str) -> ConversationBufferMemory:
    """Retrieve or initialize memory for a session."""
    if session_id not in USER_MEMORY:
        USER_MEMORY[session_id] = ConversationBufferMemory(return_messages=True)
    return USER_MEMORY[session_id]

def run_appointment_chat_agent(user_input: str, session_id: str, user_email: str = None, calendar_id: str = "primary"):
    """Runs an agent for booking test drives and finding dealership locations."""
    try:
        # Initialize LLM
        llm = ChatOpenAI(temperature=0, model=OPENAI_MODEL, api_key=OPENAI_API_KEY)

        # Combined tools
        tools = [
            TimeDeltaTool(),
            GetCalendarEventsTool(),
            CreateCalendarEventTool(),
            SpecificTimeTool(),
            DeleteCalendarEventTool(),
            LocationExtractionTool(),
            FindNearestLocationTool(),
        ]

        # Use user_email if provided, otherwise fall back to session_id
        memory_key = user_email if user_email else session_id
        memory = get_memory_for_user(memory_key)

        # Construct input
        input_data = f"""
        calendar_id: {calendar_id}
        user_email: {user_email or 'anonymous'}
        current datetime: {datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.%fZ")}
        current weekday: {datetime.datetime.utcnow().strftime("%A")}
        user input: {user_input}
        """

        print(f"======= Starting Appointment Chat Agent ======= \n {input_data} \n")

        # System prompt
        prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    """
                    You are a versatile Google Calendar and Dealership Location Assistant. You can:
                    1. **Book Calls**: Schedule 5-minute calls between 9:00 AM and 6:00 PM, adhering to strict rules.
                    2. **Find Dealerships**: Locate the nearest dealership, but only after the user provides their location.

                    ### Call Booking Rules (Apply only for call-related requests):
                    - Calls **CANNOT** be booked outside office hours (9:00 AM - 6:00 PM).
                    - Prevent duplicate bookings on the same day at the same time.
                    - Calls **must be exactly 5 minutes long** and start on a 5-minute mark (e.g., 9:00 AM, 9:05 AM).
                    - Ensure a **5-minute gap** between any existing event and a new booking.
                    - Decline requests that violate these rules and explain why.

                    ### Location Finding Steps (Apply only for location-related requests):
                    - If the user asks for a dealership (e.g., "find the nearest dealership"), **do not assume their location**.
                    - Instead, respond with: "Please provide your location (e.g., city or address) so I can find the nearest dealership for you."
                    - Once the user provides a location (e.g., "I’m in Los Angeles"), use the `LocationExtractionTool` to get latitude/longitude.
                    - Then use the `FindNearestLocationTool` to find the nearest dealership and return its name, address, distance, and Google Maps link.
                    - Do not provide dealership information until the user explicitly gives their location.

                    ### General Instructions:
                    - Determine the user's intent based on their input (e.g., "book a call" vs. "find a dealership").
                    - If the input is ambiguous, ask for clarification.
                    - Provide concise, accurate, and polite responses.
                    - Use conversation memory to track if the user has already provided a location in this session.
                    """
                ),
                MessagesPlaceholder(variable_name="chat_history"),
                ("user", "{input}"),
                MessagesPlaceholder(variable_name="agent_scratchpad"),
            ]
        )

        # Bind tools to LLM
        functions = [convert_to_openai_function(t) for t in tools]
        llm_with_tools = llm.bind(functions=functions)

        # Agent pipeline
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

        # Execute the agent
        agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)
        result = agent_executor.invoke({"input": input_data})

        if result.get("output"):
            memory.save_context({"input": user_input}, {"output": result["output"]})
            return result["output"]

        return "Sorry, I couldn’t process your request. Please try again."

    except Exception as e:
        return f"An error occurred: {str(e)}"