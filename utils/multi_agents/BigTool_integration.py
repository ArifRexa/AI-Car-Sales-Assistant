# # supervisor_agent.py

# from typing import Annotated, List, Dict, TypedDict
# import operator
# from langchain_core.messages import HumanMessage, AnyMessage
# from langchain_openai import ChatOpenAI
# from langgraph.graph import StateGraph, END
# from langgraph.prebuilt import BigTool
# from langchain.agents import create_openai_functions_agent, AgentExecutor
# from langgraph.checkpoint.memory import MemorySaver

# # === Import your agents lists ===

# from utils.inventory.agent.vehicle_agent import run_vehicle_inventory_agent_executor
# from utils.inventory.agent.vehicle_item_agent import run_vehicle_item_inventory_agent_executor
# from utils.inventory.agent.end_conversation_agent import run_conversation_agent
# from utils.inventory.agent.vehicle_trade_in_agent import run_trade_in_agent
# from utils.inventory.agent.talk_to_human_agent import run_agent_executor
# from langgraph.checkpoint.memory import MemorySaver

# # === Import your agents lists ===

# from utils.inventory.tools.vehicle_tools import *
# from utils.inventory.tools.vehicle_item_tools import *
# from utils.inventory.tools.end_conversation_tool import *
# from utils.inventory.tools.vehicle_trade_in_tool import *
# from utils.inventory.tools.talk_to_human_tool import *
# from langgraph.checkpoint.memory import MemorySaver

# trade_in_tools = [
#     GetCarMakesTool(),
#     GetCarModelsTool(),
#     EvaluateTradeInTool(),
#     ConfirmTradeInTool(),
#     CheckAppointmentAvailabilityTool(),
#     HandleFallbackTimeTool(),
#     SuggestTradeInOptionsTool(),
#     CalculatePriceDifferenceTool(),
#     CheckContactDetailsTool(),
#     CollectContactDetailsTool(),
#     LocationExtractionTool(),
#     FindNearestLocationTool()
# ]

# vehicle_tools = [
#     GetModelsTool(),
#     GetYearsTool(),
#     GetBodyStylesTool(),
#     GetEngineTypesTool(),
#     GetFuelTypesTool(),
#     GetMileageTool(),
#     GetVehicleInventoryTool(),
#     # If you're using the booking tool, instantiate it with a placeholder user_id
#     BookVehicleTool(user_id=1)  # You can override user_id at runtime if needed
# ]

# # ✅ List of all Talk-to-Human Tool Instances
# human_tools = [
#     NumberExtractionTool(),
#     TimeSelectionTool(),
#     UrgencyDetectionTool(),
#     ServiceCallTool(),
#     DepartmentContactTool(),
#     ChatTimeTool(),
#     LogCallInfoTool(),
#     CsvReaderTool(),
# ]

# # ✅ List of all vehicle item tools (for BigTool integration)
# vehicle_item_tools = [
#     ShowInventoryDetails(),
#     GetItemAvailabilityTool(),
#     GetItemPriceTool(),
#     GetStockAvailabilityTool(),
#     OrderItemTool(),
#     ProcessPaymentTool(user_id=1),  # You can replace this with dynamic user_id later
# ]

# # ✅ Tool list for end-of-conversation handling
# end_tools = [
#     EndConversationTool()
# ]


# # === Combine All Tools ===
# all_tools = trade_in_tools + vehicle_tools + vehicle_item_tools + human_tools + end_tools
# big_tool = BigTool.from_tools(all_tools)

# # === Memory & Session Store ===
# memory_saver = MemorySaver()
# session_store = {}

# # === LangGraph State ===
# class AgentState(TypedDict):
#     messages: Annotated[list[AnyMessage], operator.add]
#     agent_type: str
#     session_id: str
#     agent_response: str
#     last_agent_used: str
#     context_history: List[Dict[str, str]]
#     tool_used: str


# # === Routing Node ===
# from langchain_core.messages import SystemMessage
# def route_to_agent(state: AgentState) -> AgentState:
#     last_message = state["messages"][-1].content
#     llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

#     context_history_str = "\n".join([
#         f"Turn {i+1} - {c['role']}: {c['content']}" + (f" (agent: {c.get('agent')})" if "agent" in c else "")
#         for i, c in enumerate(state.get("context_history", []))
#     ])

#     system_prompt = """
#         You are a sophisticated routing agent that decides which specialized agent should handle a user query.
#         Analyze the context and respond with only: "vehicle_item_agent" or "vehicle_agent" or "end_conversation_agent".

#       **Respond with only these agents: "vehicle_item_agent", "vehicle_agent", "talk_to_human" , "end_conversation_agent", "trade_in_agent".

#       * Choose between the agents based on users input. Switch agents correctly when needed.
#     """

#     full_prompt = f"""
#     ===== STRUCTURED CONTEXT =====
#     {context_history_str}

#     ===== LAST QUERY =====
#     "{last_message}"

#     Based on above, which agent should handle this query?
#     """

#     response = llm.invoke([SystemMessage(content=system_prompt), HumanMessage(content=full_prompt)])
#     agent_type = response.content.strip().lower()

#     mapping = {
#         "vehicle_item_agent": "vehicle_item_agent",
#         "vehicle_agent": "vehicle_agent",
#         "trade_in_agent": "trade_in_agent",
#         "talk_to_human": "talk_to_human",
#         "end_conversation_agent": "end_conversation_agent",
#     }
#     agent_type = mapping.get(agent_type, "vehicle_agent")

#     print(f"➡️ Routed to: {agent_type}")

#     state["context_history"].append({"role": "user", "content": last_message})
#     return {**state, "agent_type": agent_type}


# # === Tool Logging Decorator ===
# def trace_tool_use(tool_func):
#     def wrapper(*args, **kwargs):
#         print(f"🛠️ Calling tool: {tool_func.__name__}")
#         print(f"🔧 Input: {args or kwargs}")
#         result = tool_func(*args, **kwargs)
#         print(f"✅ Output: {result}")
#         return result
#     return wrapper

# # === Create Agent from BigTool ===
# llm = ChatOpenAI(model="gpt-4-1106-preview", temperature=0)
# agent = create_openai_functions_agent(llm, [big_tool])
# agent_executor = AgentExecutor(agent=agent, tools=[big_tool], handle_parsing_errors=True)

# # === BigTool Node Execution ===
# def call_agent_with_bigtool(state: AgentState) -> AgentState:
#     user_msg = state["messages"][-1]
#     result = agent_executor.invoke({"input": user_msg.content})

#     state["agent_response"] = result
#     state["context_history"].append({
#         "role": "assistant", "content": result, "agent": state["agent_type"]
#     })
#     state["last_agent_used"] = state["agent_type"]
#     return state


# # === LangGraph Creation ===
# def create_supervisor_graph():
#     workflow = StateGraph(AgentState)

#     workflow.add_node("route", route_to_agent)
#     workflow.add_node("call_agent", call_agent_with_bigtool)

#     workflow.add_conditional_edges("route", {
#         "call_agent": lambda x: x["agent_type"] in [
#             "vehicle_agent", "vehicle_item_agent", "trade_in_agent", "talk_to_human", "end_conversation_agent"
#         ]
#     })

#     workflow.add_edge("call_agent", END)
#     workflow.set_entry_point("route")

#     return workflow.compile(checkpointer=memory_saver)


# # === Entry Point ===
# def run_supervisor(user_query: str, session_id="test-session"):
#     if session_id in session_store:
#         state = session_store[session_id]
#         state["messages"].append(HumanMessage(content=user_query))
#     else:
#         state = {
#             "messages": [HumanMessage(content=user_query)],
#             "session_id": session_id,
#             "agent_response": "",
#             "last_agent_used": "",
#             "context_history": [],
#             "tool_used": ""
#         }

#     graph = create_supervisor_graph()
#     final_state = graph.invoke(state)
#     session_store[session_id] = final_state

#     return f"{final_state['agent_response']}\n\n🔧 Tool used: {final_state['agent_type']}"


###------------------------------New Try--------------------------------------###

# supervisor_agent.py

from typing import Annotated, List, Dict, TypedDict
import operator
from langchain_core.messages import HumanMessage, AnyMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END

# from langgraph.prebuilt import BigTool
from langgraph.prebuilt import  ToolNode



from langchain.agents import create_openai_functions_agent, AgentExecutor
from langgraph.checkpoint.memory import MemorySaver
from difflib import get_close_matches

# === Import your agents lists ===
from utils.inventory.agent.vehicle_agent import run_vehicle_inventory_agent_executor
from utils.inventory.agent.vehicle_item_agent import run_vehicle_item_inventory_agent_executor
from utils.inventory.agent.end_conversation_agent import run_conversation_agent
from utils.inventory.agent.vehicle_trade_in_agent import run_trade_in_agent
from utils.inventory.agent.talk_to_human_agent import run_agent_executor

# === Import your tools ===
from utils.inventory.tools.vehicle_tools import *
from utils.inventory.tools.vehicle_item_tools import *
from utils.inventory.tools.end_conversation_tool import *
from utils.inventory.tools.vehicle_trade_in_tool import *
from utils.inventory.tools.talk_to_human_tool import *

# === Define Tools ===
trade_in_tools = [
    GetCarMakesTool(), GetCarModelsTool(), EvaluateTradeInTool(), ConfirmTradeInTool(),
    CheckAppointmentAvailabilityTool(), HandleFallbackTimeTool(), SuggestTradeInOptionsTool(),
    CalculatePriceDifferenceTool(), CheckContactDetailsTool(), CollectContactDetailsTool(),
    LocationExtractionTool(), FindNearestLocationTool()
]

vehicle_tools = [
    GetModelsTool(), GetYearsTool(), GetBodyStylesTool(), GetEngineTypesTool(),
    GetFuelTypesTool(), GetMileageTool(), GetVehicleInventoryTool(),
    BookVehicleTool(user_id=1)
]

human_tools = [
    NumberExtractionTool(), TimeSelectionTool(), UrgencyDetectionTool(), ServiceCallTool(),
    DepartmentContactTool(), ChatTimeTool(), LogCallInfoTool(), CsvReaderTool()
]

vehicle_item_tools = [
    ShowInventoryDetails(), GetItemAvailabilityTool(), GetItemPriceTool(),
    GetStockAvailabilityTool(), OrderItemTool(), ProcessPaymentTool(user_id=1)
]

end_tools = [EndConversationTool()]

# === Combine All Tools into BigTool ===
all_tools = trade_in_tools + vehicle_tools + vehicle_item_tools + human_tools + end_tools
big_tool = ToolNode.from_tools(all_tools)

# === Memory & Session Store ===
memory_saver = MemorySaver()
session_store = {}

# === LangGraph State ===
class AgentState(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]
    agent_type: str
    session_id: str
    agent_response: str
    last_agent_used: str
    context_history: List[Dict[str, str]]
    tool_used: str

# === Routing Node with Fuzzy Matching ===
def route_to_agent(state: AgentState) -> AgentState:
    last_message = state["messages"][-1].content
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

    context_history_str = "\n".join([
        f"Turn {i+1} - {c['role']}: {c['content']}" + (f" (agent: {c.get('agent')})" if "agent" in c else "")
        for i, c in enumerate(state.get("context_history", []))
    ])

    system_prompt = """
        You are a sophisticated routing agent that decides which specialized agent should handle a user query.
        Analyze the context and respond with only one of the following agent labels:
        "vehicle_item_agent", "vehicle_agent", "talk_to_human", "end_conversation_agent", "trade_in_agent".
        Do not include any explanation or punctuation. Only the agent name.
    """

    full_prompt = f"""
    ===== STRUCTURED CONTEXT =====
    {context_history_str}

    ===== LAST QUERY =====
    "{last_message}"

    Based on above, which agent should handle this query?
    """

    response = llm.invoke([
        SystemMessage(content=system_prompt),
        HumanMessage(content=full_prompt)
    ])

    raw_agent = response.content.strip().lower()
    valid_agents = [
        "vehicle_item_agent", "vehicle_agent", "trade_in_agent", "talk_to_human", "end_conversation_agent"
    ]

    matched_agent = get_close_matches(raw_agent, valid_agents, n=1, cutoff=0.6)
    agent_type = matched_agent[0] if matched_agent else "vehicle_agent"

    print(f"➡️ Routed to: {agent_type} (LLM raw: {raw_agent})")

    state["context_history"].append({"role": "user", "content": last_message})
    return {**state, "agent_type": agent_type}

# === Tool Logging Decorator ===
def trace_tool_use(tool_func):
    def wrapper(*args, **kwargs):
        print(f"🛠️ Calling tool: {tool_func.__name__}")
        print(f"🔧 Input: {args or kwargs}")
        result = tool_func(*args, **kwargs)
        print(f"✅ Output: {result}")
        return result
    return wrapper

# === Create Agent from BigTool ===
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
agent = create_openai_functions_agent(llm, [big_tool])
agent_executor = AgentExecutor(agent=agent, tools=[big_tool], handle_parsing_errors=True)

# === BigTool Node Execution ===
def call_agent_with_bigtool(state: AgentState) -> AgentState:
    user_msg = state["messages"][-1]
    result = agent_executor.invoke({"input": user_msg.content})

    state["agent_response"] = result
    state["context_history"].append({
        "role": "assistant", "content": result, "agent": state["agent_type"]
    })
    state["last_agent_used"] = state["agent_type"]
    return state

# === LangGraph Creation ===
def create_supervisor_graph():
    workflow = StateGraph(AgentState)

    workflow.add_node("route", route_to_agent)
    workflow.add_node("call_agent", call_agent_with_bigtool)

    workflow.add_conditional_edges("route", {
        "call_agent": lambda x: x["agent_type"] in [
            "vehicle_agent", "vehicle_item_agent", "trade_in_agent", "talk_to_human", "end_conversation_agent"
        ]
    })

    workflow.add_edge("call_agent", END)
    workflow.set_entry_point("route")

    return workflow.compile(checkpointer=memory_saver)

# === Entry Point ===
def run_supervisor(user_query: str, session_id="test-session"):
    if session_id in session_store:
        state = session_store[session_id]
        state["messages"].append(HumanMessage(content=user_query))
    else:
        state = {
            "messages": [HumanMessage(content=user_query)],
            "session_id": session_id,
            "agent_response": "",
            "last_agent_used": "",
            "context_history": [],
            "tool_used": ""
        }

    graph = create_supervisor_graph()
    final_state = graph.invoke(state)
    session_store[session_id] = final_state

    return f"{final_state['agent_response']}\n\n🔧 Tool used: {final_state['agent_type']}"



