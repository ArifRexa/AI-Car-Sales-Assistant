import os
from langchain.agents import AgentExecutor
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.memory import ConversationBufferMemory
from langchain.agents.format_scratchpad import format_to_openai_function_messages
from langchain.agents.output_parsers import OpenAIFunctionsAgentOutputParser
from langchain_core.utils.function_calling import convert_to_openai_function
from end_conversation.end_conversation_tool import EndConversationTool

# Load API key from environment variables
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = "gpt-4o-mini"

# 💾 **Session-Based Memory**
conversation_memories = {}

def run_conversation_agent(user_input, session_id="default"):
    """Runs the AI Assistant with memory and manages conversation flow."""
    if session_id not in conversation_memories:
        conversation_memories[session_id] = ConversationBufferMemory(return_messages=True)

    memory = conversation_memories[session_id]
    llm = ChatOpenAI(model=OPENAI_MODEL, temperature=0, api_key=OPENAI_API_KEY)

    tools = [
        EndConversationTool(),
    ]

    #**System Prompt**
    system_prompt = """
    You are Clara from Teez AI, an intelligent AI car-dealership assistant specifically designed to assist with vehicle item inventory management.
    You will also handle the end of conversations gracefully, ensuring user satisfaction and providing a polite farewell when appropriate.

    **Instructions:**
    - Always base your responses on the vehicle inventory and user contact details.
    - Keep the conversation relevant, concise, and avoid unnecessary repetition.
    - If the user expresses satisfaction or indicates they are ready to end the conversation, ask once if they need further assistance. If they have no more queries, provide a polite farewell.
    - If no further assistance is needed, conclude the conversation or redirect the user to the appropriate URL in a new tab.
    - Do not make irrelevant replies that might annoy the user.
    """

   

    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        MessagesPlaceholder(variable_name="chat_history"),
        ("user", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad")
    ])

    functions = [convert_to_openai_function(t) for t in tools]
    llm_with_tools = llm.bind(functions=functions)

    agent = (
        {
            "input": lambda x: x["input"],
            "chat_history": lambda _: memory.load_memory_variables({})["history"],
            "agent_scratchpad": lambda x: format_to_openai_function_messages(x["intermediate_steps"])
        }
        | prompt
        | llm_with_tools
        | OpenAIFunctionsAgentOutputParser()
    )

    agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)
    result = agent_executor.invoke({"input": user_input})

    memory.save_context({"input": user_input}, {"output": result.get("output", "No response")})

    return result.get("output", "No response")


