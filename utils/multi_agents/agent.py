# # Here, all the individual agent will be combined together with supervisor agent.

# from typing import Dict, List, TypedDict, Annotated
# from langchain_openai import ChatOpenAI
# from langgraph.graph import StateGraph, END
# from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, AnyMessage
# import json
# import operator
# from utils.inventory.agent.vehicle_agent import run_vehicle_inventory_agent_executor
# from langgraph.checkpoint.memory import MemorySaver


# # Global instance of MemorySaver
# memory_saver = MemorySaver()
# session_store = {}


# # Define our state with memory
# class AgentState(TypedDict):
#     messages: Annotated[list[AnyMessage], operator.add]
#     agent_type: str
#     session_id: str
#     agent_response: str
#     last_agent_used: str  # Track the last agent that was used
#     context_history: List[Dict[str, str]]  # Structured conversation history


# # Route function to decide which agent to use
# def route_to_agent(state: AgentState) -> AgentState:
#     last_message = state["messages"][-1].content
#     llm = ChatOpenAI(model="gpt-3.5-turbo", temperature=0)

#     # Initialize context_history if not present
#     if "context_history" not in state:
#         state["context_history"] = []

#     # Initialize last_agent_used if not present
#     if "last_agent_used" not in state:
#         state["last_agent_used"] = ""

#     # Build comprehensive context from conversation history
#     context_messages = state["messages"][:-1]  # Exclude the last message

#     # Process full conversation history into a more structured format, to pass to the prompt
#     # full_history = []
#     # for i, msg in enumerate(state["messages"]):
#     #     if isinstance(msg, HumanMessage):
#     #         msg_type = "User"
#     #     elif isinstance(msg, AIMessage):
#     #         msg_type = "AI"
#     #     else:
#     #         msg_type = msg.__class__.__name__

#     #     full_history.append(f"{msg_type}: {msg.content}")

#     # Include the structured context history
#     context_history_str = "\n".join(
#         [
#             f"Turn {i + 1} - {item['role']}: {item['content']}"
#             + (f" (handled by {item['agent']})" if "agent" in item else "")
#             for i, item in enumerate(state.get("context_history", []))  # [-10:]
#         ]
#     )
#     print("State", state)
#     print("Context History Formated", context_history_str)

#     system_prompt = """
#     You are a sophisticated routing agent that decides which specialized agent should handle a user query.
#     Your task is to analyze the entire conversation context and route to the appropriate agent.

#     IMPORTANT: Pay special attention to conversation flow and context. When the user message is ambiguous or lacks
#     specific topic indicators, ALWAYS check the conversation history and last used agent to maintain context consistency.

#     VEHICLE ITEM AGENT (vehicle_item_agent) handles:
#     - Vehicle parts, accessories, and components (e.g., brakes, tires, seats, electronics)
#     - Item inventory checks and availability
#     - Item prices and specifications
#     - Ordering parts or accessories
#     - Payment for parts or accessories
#     - Contact details related to parts/accessories


#     VEHICLE AGENT (vehicle_agent) handles:
#     - Vehicle or Any Car Details
#     - Complete vehicles/cars (not individual parts)
#     - Available car models and inventory
#     - Vehicle features and specifications
#     - Booking or scheduling test drives
#     - FAQ about vehicle and policies


#     **Trigger a perfect agent by analyzing user query, If the user message is ambiguous or not understandable to call any agent, Check the last conversation history and call a best fit agent**

#     **Respond with only: "vehicle_item_agent" or "vehicle_agent"**
#     """

#     # history_str = "\n".join(full_history)
#     # print(history_str)

#     # ===== COMPLETE CONVERSATION HISTORY =====
#     # {history_str}

#     # Structure the prompt to emphasize context continuity
#     full_prompt = f"""

#     ===== STRUCTURED CONTEXT HISTORY =====
#     {context_history_str}

#     ===== CONTEXT SUMMARY =====
#     Last agent used: {state.get("last_agent_used", "None")}
#     Current user query: "{last_message}"

#     ASSESSMENT INSTRUCTIONS:
#     1. First, determine if the current query contains clear indicators about whether it relates to a complete vehicle or to a vehicle part oritem
#     2. If the message is ambiguous or lacks clear indicators, examine the conversation history and maintain consistency with the last used agent
#     3. Always prioritize conversation continuity and context when making routing decisions

#     Based on ALL of this information, which agent should handle this query?
#     """

#     response = llm.invoke(
#         [SystemMessage(content=system_prompt), HumanMessage(content=full_prompt)]
#     )

#     # Normalize agent type
#     agent_type = response.content.strip().lower()
#     if "item" in agent_type:
#         agent_type = "vehicle_item_agent"
#     # elif "faq" in agent_type:
#     #     agent_type = "faq_agent"
#     else:
#         agent_type = "vehicle_agent"

#     print(f"Routed to agent: {agent_type}")
#     print(f"Last agent used: {state.get('last_agent_used', 'None')}")

#     # Add current message to context history
#     state["context_history"].append(
#         {
#             "role": "user",
#             "content": last_message,
#         }
#     )

#     return {**state, "agent_type": agent_type}


# # Function to call vehicle item agent
# def call_vehicle_item_agent(state: AgentState) -> AgentState:
#     last_message = state["messages"][-1].content
#     session_id = state["session_id"]

#     response = run_vehicle_item_inventory_agent_executor(last_message, session_id)

#     if not response:
#         state["agent_response"] = "No response from vehicle item agent."
#     else:
#         state["agent_response"] = response

#     # Update context history with agent response
#     state["context_history"].append(
#         {"role": "assistant", "content": response, "agent": "vehicle_item_agent"}
#     )

#     # Update last agent used
#     state["last_agent_used"] = "vehicle_item_agent"

#     # Update memory with message objects
#     # state["memory"].append(HumanMessage(content=last_message))
#     # state["memory"].append(AIMessage(content=response))

#     return state


# # Function to call vehicle agent
# def call_vehicle_agent(state: AgentState) -> AgentState:
#     last_message = state["messages"][-1].content
#     session_id = state["session_id"]

#     response = run_vehicle_inventory_agent_executor(last_message, session_id)

#     if not response:
#         state["agent_response"] = "No response from vehicle agent."
#     else:
#         state["agent_response"] = response

#     # Update context history with agent response
#     state["context_history"].append(
#         {"role": "assistant", "content": response, "agent": "vehicle_agent"}
#     )

#     # Update last agent used
#     state["last_agent_used"] = "vehicle_agent"

#     # Update memory with message objects
#     # state["memory"].append(HumanMessage(content=last_message))
#     # state["memory"].append(AIMessage(content=response))

#     return state


# # Function to call faq agent
# # def call_faq_agent(state: AgentState) -> AgentState:
# #     last_message = state["messages"][-1].content
# #     session_id = state["session_id"]

# #     response = run_faq_agent_executor(user_input=last_message, user_id=session_id)
# #     # run_faq_agent_executor(
# #     #     user_input=user_input, dealer_folder_name="dealer_1", user_id=user.id
# #     # )

# #     if not response:
# #         state["agent_response"] = "No response from vehicle agent."
# #     else:
# #         state["agent_response"] = response

# #     # Update context history with agent response
# #     state["context_history"].append(
# #         {"role": "assistant", "content": response, "agent": "vehicle_agent"}
# #     )

# #     # Update last agent used
# #     state["last_agent_used"] = "vehicle_agent"

# #     # Update memory with message objects
# #     # state["memory"].append(HumanMessage(content=last_message))
# #     # state["memory"].append(AIMessage(content=response))

# #     return state


# # Create the graph
# def create_supervisor_graph():
#     workflow = StateGraph(AgentState)

#     workflow.add_node("route", route_to_agent)
#     workflow.add_node("vehicle_item_agent", call_vehicle_item_agent)
#     workflow.add_node("vehicle_agent", call_vehicle_agent)
#     # workflow.add_node("faq_agent", call_faq_agent)

#     workflow.add_conditional_edges(
#         "route",
#         {
#             "vehicle_item_agent": lambda x: x["agent_type"] == "vehicle_item_agent",
#             "vehicle_agent": lambda x: x["agent_type"] == "vehicle_agent",
#             # "faq_agent": lambda x: x["agent_type"] == "faq_agent",
#         },
#     )

#     workflow.add_edge("vehicle_item_agent", END)
#     workflow.add_edge("vehicle_agent", END)
#     # workflow.add_edge("faq_agent", END)

#     workflow.set_entry_point("route")

#     return workflow.compile(checkpointer=memory_saver)


# # Function to run the supervisor with memory
# def run_supervisor(user_query, session_id="test-session"):
#     # Retrieve existing state from session store or create new one
#     if session_id in session_store:
#         state = session_store[session_id]
#         state["messages"].append(HumanMessage(content=user_query))
#     else:
#         state = {
#             "messages": [HumanMessage(content=user_query)],
#             "session_id": session_id,
#             "agent_response": "",
#             # "memory": [],
#             "last_agent_used": "",
#             "context_history": [],
#         }
#         # Add initial user message to context history
#         state["context_history"].append({"role": "user", "content": user_query})

#     try:
#         executor = create_supervisor_graph()

#         # Execute the supervisor
#         for step in executor.stream(
#             state, config={"configurable": {"thread_id": session_id}}
#         ):
#             if "route" in step:
#                 agent_type = step["route"].get("agent_type")
#                 break

#         print("Agent Type", agent_type)

#         if agent_type == "vehicle_agent":
#             state = call_vehicle_agent(state)
#         elif agent_type == "vehicle_item_agent":
#             state = call_vehicle_item_agent(state)
#         # elif agent_type == "faq_agent":
#         #     state = call_faq_agent(state)
#         else:
#             state["agent_response"] = "Unknown agent type."

#         # Store the updated state
#         session_store[session_id] = state

#         return state.get("agent_response", "No agent response found.")

#     except Exception as e:
#         return f"Error: {e}"
