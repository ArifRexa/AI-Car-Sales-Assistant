##-------------------------------Currently Working---------------------##
# This code is working well with the context history .
##--------------------------------------------------------------------##
from typing import Dict, List, TypedDict, Annotated
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, AnyMessage
import json
import operator

# from utils.inventory.agent.vehicle_agent import run_vehicle_inventory_agent_executor
# from utils.inventory.agent.vehicle_item_agent import (
#     run_vehicle_item_inventory_agent_executor,
# )

from utils.inventory.agent.end_conversation_agent import run_conversation_agent
from langgraph.checkpoint.memory import MemorySaver

from utils.inventory.agent.vehicle_agent import run_vehicle_inventory_agent_executor
from utils.vehicle_trade_in.agents.trade_in_agent import run_trade_in_agent
from utils.talk_to_human.agents.talk_to_human_agent import run_talk_to_human_agent
from utils.technical_assistance.agents.appointment_chat_agent import (
    run_appointment_chat_agent,
)


# Global instance of MemorySaver
memory_saver = MemorySaver()
session_store = {}


# Define our state with memory
class AgentState(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]
    agent_type: str
    session_id: str
    agent_response: str
    last_agent_used: str  # Track the last agent that was used
    context_history: List[Dict[str, str]]  # Structured conversation history
    tool_used: str  # ✅ NEW FIELD
    dealer_info: Dict[str, str]  # NEW: Store dealer information
    faq_content: List[str]  # NEW: Store FAQ content


# Route function to decide which agent to use
def route_to_agent(state: AgentState) -> AgentState:
    last_message = state["messages"][-1].content
    llm = ChatOpenAI(model="gpt-4.1", temperature=0)

    # Initialize context_history if not present
    if "context_history" not in state:
        state["context_history"] = []

    # Build comprehensive context
    context_messages = state["messages"][:-1]
    history_entries = state.get("context_history", [])
    recent_entries = history_entries[-20:] if len(history_entries) > 20 else history_entries
    context_history_str = "\n".join(
        [
            f"Turn {i + 1} - {item['role']}: {item['content']}"
            + (f" (handled by {item['agent']})" if "agent" in item else "")
            for i, item in enumerate(recent_entries)
        ]
    )

    # Include dealer information
    dealer_info = state.get("dealer_info", {})
    dealer_context = f"Dealer: {dealer_info.get('business_name', 'Unknown')} (ID: {dealer_info.get('id', 'Unknown')})"

    # Include FAQ content
    faq_context = "\n".join(state.get("faq_content", [])) or "No FAQ content available."

    # Initialize last_agent_used if not present
    if "last_agent_used" not in state:
        state["last_agent_used"] = ""

    # Include the structured context history - FIX: Avoid using enumerate directly as a subscriptable
    # Limit to the last 20 entries
    history_entries = state.get("context_history", [])
    recent_entries = (
        history_entries[-20:] if len(history_entries) > 20 else history_entries
    )

    # Include the structured context history
    # context_history_str = "\n".join(
    #     [
    #         f"Turn {i + 1} - {item['role']}: {item['content']}"
    #         + (f" (handled by {item['agent']})" if "agent" in item else "")
    #         for i, item in enumerate(state.get("context_history", []))[-20:]
    #     ]
    # )
    context_history_str = "\n".join(
        [
            f"Turn {i + 1} - {item['role']}: {item['content']}"
            + (f" (handled by {item['agent']})" if "agent" in item else "")
            for i, item in enumerate(recent_entries)
        ]
    )

    # print("State", state)
    # print("Context History Formated", context_history_str)

    system_prompt = """
        You are a sophisticated routing agent that decides which specialized agent should handle a user query.
        Analyze the context, including dealer information and FAQ content, and respond with only: "vehicle_agent", "talk_to_human", "end_conversation_agent", "trade_in_agent", "technical_visit_agent".

        DEALER INFORMATION:
        {dealer_context}

        FAQ CONTENT:
        {faq_context}

        VEHICLE AGENT (vehicle_agent) handles: 
         - Gets triggered when asked for any car related information such as models, brand, engine type, fuel type, edition year and also about car parts or accessories or items like brake, tyre, etc or FAQ type questions.
         - Complete vehicles/cars
         - Vehicle items or parts or accessories
         - Available car models and inventory
         - Vehicle features and specifications
         - Booking or scheduling test drives
         - Vehicle-related questions and FAQs
         - FAQ types questions

        TRADE-IN AGENT (trade_in_agent) handles:
        - If user specifically asks for trade-in available options/vehicles, then look for available vehicles in trade-in database.
        - Gets triggered **only** when user wants to trade-in (exchage) his/her vehicle with another one
        - Car exchange or trade-in queries
        - Trade-in evaluations and price suggestions
        - Finding trade-in matches in inventory

        TALK_TO_HUMAN_AGENT (talk_to_human) handles:
        - **Only triggered when user explicitly asks for conversation or talk with a human assistant or a call schedule booking or a call appointment**
        - **Don't call the 'talk_to_human' agent if until user refers to talk with human or want call appointment booking or details .**
        - Book the call/talk to human apppointment assistance. 
        - Ask details step by step.
        - Save the extracted information details.

        END_CONVERSATION_AGENT (end_conversation) handles:
         -Only triggered when user want to conclude or end the conversation for now.
         -Always base your responses on the vehicle inventory and user contact details.
         -Keep the conversation relevant, concise, and avoid unnecessary repetition.
         -If the user expresses satisfaction or indicates they are ready to end the conversation, ask once if they need further assistance. 
         -If they have no more queries, provide a polite farewell.
         -Do not make irrelevant replies that might annoy the user.
         
        TECHNICAL_VISIT_AGENT (technical_visit_agent) handles:
        - Only triggered when user want to book **technical visit appointment** or **technical assistant appointment** or **physical meeting appointment**
        - **Don't call the 'technical_visit_agent' agent, until user ask to book an technical visit appointment.**
        - User can book technical visit appointment based the agent 'technical_visit_agent', to meet the dealr physically.
         
        **## Important**
        ** Don't call the 'talk_to_human' agent if until user ask to talk with human. **
        ** Only triggered 'end_conversation_agent' agent when user want to conclude or end the conversation for now**
        ** If user asked for appointment bookings, check the context and perform. If it is not clear ask for specific appointment type like test drives or talk to human bookins(call) or it is a technical visit appointment.**

        **Respond with only these agents: "vehicle_agent", "talk_to_human" , "end_conversation_agent", "trade_in_agent", "technical_visit_agent

        **For an user input text, if you are not sure which agent should handle it, then route to the proper agent to handle the user input based on the previous context.**
        * Choose between the agents based on users input. Switch agents correctly when needed based on the context. *
        **All responses must be in plain text, without any Markdown formatting.**
        **CRITICAL**: NEVER SHARE DEALER ID EVEN IF USER REQUESTS.
        """

    full_prompt = f"""
        ===== STRUCTURED CONTEXT HISTORY =====
        {context_history_str}

        ===== DEALER INFORMATION =====
        {dealer_context}

        ===== FAQ CONTENT =====
        {faq_context}

        ===== CONTEXT SUMMARY =====
        Last agent used: {state.get("last_agent_used", "None")}
        Current user query: "{last_message}"

        ASSESSMENT INSTRUCTIONS:
        1. If the query asks about the dealer's identity (e.g., "which dealer are you"), route to vehicle_agent.
        2. If the query matches FAQ content, route to vehicle_agent.
        3. Determine if the query is about vehicle parts, complete vehicles, trade-in, human assistance, technical visit, or ending the conversation.
        4. If unclear, analyze the conversation history and maintain continuity with the last agent used.
        5. Ensure routing aligns with agent responsibilities:
           - vehicle_agent: Dealer identity, FAQs, vehicle parts, models, test drives, general vehicle details.
           - trade_in_agent: Trade-in valuation, dealership location, trade-in offers.
           - talk_to_human: Explicit requests for human assistance or call scheduling.
           - technical_visit_agent: Explicit requests for technical visit appointments.
           - end_conversation: Indications of ending the conversation.
        6. Prioritize consistency and avoid switching agents unnecessarily unless the query clearly requires a different expertise.

            Based on ALL this information, which agent should handle this query? 
        """

    response = llm.invoke(
        [SystemMessage(content=system_prompt), HumanMessage(content=full_prompt)]
    )

    # Normalize agent type
    agent_type = response.content.strip().lower()

    # if "item" in agent_type:
    #     agent_type = "vehicle_item_agent"
    if "trade" in agent_type:
        agent_type = "trade_in_agent"
    elif "end" in agent_type:
        agent_type = "end_conversation_agent"
    elif "talk_to_human" in agent_type:
        agent_type = "talk_to_human"
    elif "technical" in agent_type:
        agent_type = "technical_visit_agent"
    else:
        agent_type = "vehicle_agent"

    print(f"Routed to agent: {agent_type}")
    print(f"Last agent used: {state.get('last_agent_used', 'None')}")

    # Add current message to context history
    state["context_history"].append(
        {
            "role": "user",
            "content": last_message,
        }
    )

    return {**state, "agent_type": agent_type}


# Function to select the appropriate tool for each agent
def select_tool_for_agent(agent_type: str, state: AgentState) -> str:
    # if agent_type == "vehicle_item_agent":
    #     return "inventory_check_tool"
    if agent_type == "vehicle_agent":
        return "vehicle_tool"
    elif agent_type == "trade_in_agent":
        return "trade_in_tool"
    elif agent_type == "talk_to_human":
        return "talk_to_human_tool"
    elif agent_type == "end_conversation_agent":
        return "conversation_tool"
    elif agent_type == "technical_visit_agent":
        return "technical_visit_agent"
    else:
        return "default_tool"


# Function to call vehicle agent
def call_vehicle_agent(state: AgentState, email, dealer_id) -> AgentState:
    last_message = state["messages"][-1].content
    session_id = state["session_id"]
    dealer_info = state.get("dealer_info", {})  # Get dealer_info from state
    faq_content = state.get("faq_content", [])  # Get faq_content from state

    # Pass dealer_info and faq_content to the vehicle agent executor
    response = run_vehicle_inventory_agent_executor(
        user_input=last_message,
        email=email,
        dealer_id=dealer_id,
        dealer_info=dealer_info,
        faq_content=faq_content
    )
    state["agent_response"] = response or "No response from vehicle agent."

    state["context_history"].append(
        {"role": "assistant", "content": response, "agent": "vehicle_agent"}
    )

    state["last_agent_used"] = "vehicle_agent"
    return state


# Function to call trade_in_agent
def call_trade_in_agent(state: AgentState, email, dealer_id) -> AgentState:
    last_message = state["messages"][-1].content
    session_id = state["session_id"]
    response = run_trade_in_agent(last_message, email, dealer_id)
    state["agent_response"] = response or "No response from  trade-in agent."
    state["context_history"].append(
        {"role": "assistant", "content": response, "agent": "trade_in_agent"}
    )
    state["last_agent_used"] = "trade_in_agent"
    return state


# Function to call talk_to_human agent
def call_talk_to_human(state: AgentState, email, dealer_id) -> AgentState:
    last_message = state["messages"][-1].content
    session_id = state["session_id"]

    response = run_talk_to_human_agent(last_message, email, dealer_id)

    if not response:
        state["agent_response"] = "No response from Talk_to_Human agent"
    else:
        state["agent_response"] = response

    state["context_history"].append(
        {"role": "assistant", "content": response, "agent": "talk_to_human"}
    )
    state["last_agent_used"] = "talk_to_human"
    return state


# Function to call end_conversation_agent
def call_end_conversation_agent(state: AgentState, email, dealer_id) -> AgentState:
    last_message = state["messages"][-1].content
    session_id = state["session_id"]

    response = run_conversation_agent(
        user_input=last_message, email=email, dealer_id=dealer_id
    )
    state["agent_response"] = response
    state["context_history"].append(
        {"role": "assistant", "content": response, "agent": "end_conversation_agent"}
    )
    state["last_agent_used"] = "end_conversation_agent"
    return state


# Function to call technical visit or assistant booking.
def call_technical_visit_agent(state: AgentState, email, dealer_id) -> AgentState:
    last_message = state["messages"][-1].content
    session_id = state["session_id"]

    response = run_appointment_chat_agent(
        user_input=last_message, email=email, dealer_id=dealer_id
    )
    state["agent_response"] = response
    state["context_history"].append(
        {"role": "assistant", "content": response, "agent": "technical_visit_agent"}
    )
    state["last_agent_used"] = "technical_visit_agent"
    return state


# Create the graph
def create_supervisor_graph():
    workflow = StateGraph(AgentState)

    workflow.add_node("route", route_to_agent)
    # workflow.add_node("vehicle_item_agent", call_vehicle_item_agent)
    workflow.add_node("vehicle_agent", call_vehicle_agent)
    workflow.add_node("trade_in_agent", call_trade_in_agent)
    workflow.add_node("end_conversation_agent", call_end_conversation_agent)
    workflow.add_node("talk_to_human", call_talk_to_human)
    workflow.add_node("technical_visit_agent", call_technical_visit_agent)

    workflow.add_conditional_edges(
        "route",
        {
            # "vehicle_item_agent": lambda x: x["agent_type"] == "vehicle_item_agent",
            "vehicle_agent": lambda x: x["agent_type"] == "vehicle_agent",
            "trade_in_agent": lambda x: x["agent_type"] == "trade_in_agent",
            "end_conversation_agent": lambda x: x["agent_type"]
            == "end_conversation_agent",
            "talk_to_human_agent": lambda x: x["agent_type"] == "talk_to_human",
            "technical_visit_agent": lambda x: x["agent_type"]
            == "technical_visit_agent",
        },
    )

    # workflow.add_edge("vehicle_item_agent", END)
    workflow.add_edge("vehicle_agent", END)
    workflow.add_edge("trade_in_agent", END)
    workflow.add_edge("talk_to_human", END)
    workflow.add_edge("end_conversation_agent", END)
    workflow.add_edge("technical_visit_agent", END)
    workflow.set_entry_point("route")

    return workflow.compile(checkpointer=memory_saver)


# Function to run the supervisor with memory
def run_supervisor(user_input, email, dealer_id, dealer_info, faq_content):
    print("ami to ekhanei")
    session_id = f"{dealer_id}_{email}"
    if session_id in session_store:
        print("ami ekhane")
        state = session_store[session_id]
        state["messages"].append(HumanMessage(content=user_input))

    else:
        state = {
            "messages": [HumanMessage(content=user_input)],
            "session_id": session_id,
            "agent_response": "",
            "last_agent_used": "",
            "context_history": [{"role": "user", "content": user_input}],
            # "memory": memory,  # ✅ Attach memory
            "tool_used": "",  # ✅ INIT
            "dealer_info": dealer_info,  # NEW: Store dealer info
            "faq_content": faq_content,  # NEW: Store FAQ content
        }

        # Add initial user message to context history
        state["context_history"].append({"role": "user", "content": user_input})

    print(session_id)

    try:
        executor = create_supervisor_graph()

        for step in executor.stream(
            state, config={"configurable": {"thread_id": session_id}}
        ):
            if "route" in step:
                agent_type = step["route"].get("agent_type")
                break
        print("Agent Type", agent_type)

        # ✅ Track tool used
        tool = select_tool_for_agent(agent_type, state)
        print(f"Selected Tool: {tool}")
        state["tool_used"] = tool

        # ✅ Optionally log tool in history
        state["context_history"].append(
            {
                "role": "system",
                "content": f"Agent: {agent_type} → Tool: {tool}",
                "agent": "supervisor",
            }
        )
        state["context_history"] = state["context_history"][-10:]

        # Agent execution as before
        if agent_type == "vehicle_agent":
            state = call_vehicle_agent(state, email, dealer_id)
        # elif agent_type == "vehicle_item_agent":
        #     state = call_vehicle_item_agent(state)
        elif agent_type == "trade_in_agent":
            state = call_trade_in_agent(state, email, dealer_id)
        elif agent_type == "talk_to_human":
            state = call_talk_to_human(state, email, dealer_id)
        elif agent_type == "end_conversation_agent":
            state = call_end_conversation_agent(state, email, dealer_id)
        elif agent_type == "technical_visit_agent":
            state = call_technical_visit_agent(state, email, dealer_id)

        session_store[session_id] = state
        return f"{state.get('agent_response')}"

    except Exception as e:
        print(e)
        return f"Error: {e}"
