import os
import sys
from datetime import datetime
from langchain_openai import ChatOpenAI
from langchain.memory import ConversationBufferMemory
from langchain.agents import AgentExecutor
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.utils.function_calling import convert_to_openai_function
from langchain.agents.format_scratchpad import format_to_openai_function_messages
from langchain.agents.output_parsers import OpenAIFunctionsAgentOutputParser

# from utils.inventory.tools.talk_to_human_tool import (
#     NumberExtractionTool,
#     TimeSelectionTool,
#     UrgencyDetectionTool,
#     DepartmentContactTool,
#     ChatTimeTool,
#     ServiceCallTool,
#     LogCallInfoTool
# )

from utils.inventory.tools.talk_to_human_tool import *

# Store conversation memory per session
conversation_memories = {}

# OpenAI Configuration
OPENAI_MODEL = "gpt-4o-mini"
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')

# Get current datetime
current_datetime = datetime.now()

def run_agent_executor(user_input, session_id="default"):
    """Runs the Office Contact Assistant with session-based memory."""

    # 🔄 Retrieve or initialize memory for the session
    if session_id not in conversation_memories:
        conversation_memories[session_id] = ConversationBufferMemory(return_messages=True)
    memory = conversation_memories[session_id]

    # **Initialize LLM with OpenAI API**
    llm = ChatOpenAI(model=OPENAI_MODEL, temperature=0.0, api_key=OPENAI_API_KEY)

    # **Tools for handling user requests**
    tools = [
        NumberExtractionTool(),
        TimeSelectionTool(),
        UrgencyDetectionTool(),
        DepartmentContactTool(),
        ChatTimeTool(),
        ServiceCallTool(),
        LogCallInfoTool()
    ]
    
    system_prompt = f"""

        You are an Office Contact Assistant that helps users connect with the right department.  
    **Current Datetime**: {current_datetime}  

    Steps:  
    - Record `current_datetime` as the Event Time or Chat Time at the beginning of the conversation.  
    - Extract the user's phone number if provided.  
    - Identify the user's preferred call time while ensuring it falls within office hours (9 AM - 6 PM).  
    - If the preferred time is outside office hours, schedule the call for the next working day.  
    - Determine the urgency of the call request. If the user asks for an immediate or soonest call, mark it as urgent.  
    - Ask which service the user needs assistance with.  
    - If the request includes additional keywords, find the closest matching service and fetch its details.  
    - If no match is found, apologize and proceed with the next question.  
    - Log the conversation details, including:  
    - **Phone Number**  
    - **Preferred Call Time**  
    - **Urgency Level**  
    - **Department Name**  
    - **Department Contact Number**  
    - **Chat Time**  
    
    **Guidelines:**  
    - Do not ask for all details at once; collect information step by step. 
    - If user give all information in advance then just process it, dont ask user repeatedly. 
    - Avoid redundant questions, especially regarding the preferred call time.  
    - Store only **one row** of information per conversation session.  
    - Keep responses **clear, concise, and professional**.  

    

    """

    # **Create Prompt Template**
    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        MessagesPlaceholder(variable_name="chat_history"),
        ("user", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad")
    ])

    # **Format tools for OpenAI function calling**
    functions = [convert_to_openai_function(t) for t in tools]
    llm_with_tools = llm.bind(functions=functions)

    # **Agent Pipeline**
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

    # **Agent Executor**
    #agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)
    agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=False)

    # 🔄 Run Agent and Store Memory
    result = agent_executor.invoke({"input": user_input})
    memory.save_context({"input": user_input}, {"output": result.get("output", "No response")})

    print("Memory size (bytes):", sys.getsizeof(memory.chat_memory.messages))
    print(f"[{session_id}] Chat memory turns: {len(memory.chat_memory.messages)}")

    return result.get("output", "No response")



