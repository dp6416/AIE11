"""Stage 3: the agent loop, built from scratch with LangGraph.

YOUR CODE GOES HERE. `should_continue` and `build_agent_graph` raise NotImplementedError.

This is the Session 4 notebook, Task 2 and Task 5 — the ReAct loop as an explicit graph.
`AgentState`, the system prompt, and the model name are given. The two things you write are
the router (the one real decision in any agent) and the graph that wires it together.
"""
import re
from typing import Annotated, Literal, TypedDict

from langchain_core.messages import BaseMessage
from langchain_core.runnables import Runnable
from langchain_core.tools import BaseTool
from langgraph.graph.message import add_messages

from .index import CHAT_MODEL
from .tools import WELLNESS_SEARCH_TOOL_NAME

SYSTEM_PROMPT = (
    "You are a supportive wellness assistant with a health & wellness knowledge base.\n"
    "- For questions about health, fitness, nutrition, sleep, or stress, ALWAYS call the "
    "search_wellness_knowledge tool first and answer from what it returns.\n"
    "- If the knowledge base does not cover the question, the system may run a web search for you. "
    "Its results appear as tavily_search tool results. Use them, name the sites, and don't say you lack access to them.\n"
    "- If neither the knowledge base nor the web search covers it, say so honestly rather than guessing.\n\n"
    # For current "
    #"information it can't contain (recent research, today's conditions), use the web search tool "
    #"if one is available.\n"
    "- For anything else, just answer directly.\n"
    "- Be encouraging, and remind users to consult a professional for medical concerns."
)


class AgentState(TypedDict):
    """The agent's whole memory: a list of messages, appended to as it loops."""

    messages: Annotated[list[BaseMessage], add_messages]
    web_calls: int

MISS_THRESHOLD = 0.45
MAX_WEB_CALLS = 1


def should_continue(state: AgentState) -> Literal["tools", "end"]:
    """Route to the tools node if the model requested a tool; otherwise finish.

    Returns:
        "tools" if the last message has tool calls, "end" otherwise.

    This function is the decision `create_agent` made for you in Session 3. Look at the last
    message in `state["messages"]` and check its `.tool_calls`.
    """
    last_message = state["messages"][-1] #get the last message from the state
    if getattr(last_message, "tool_calls", None): #check if the last message has tool calls
        return "tools" #if it does, return "tools" 
    else:
        return "end"   

def top_guide_score(state: AgentState) -> float | None:
    pattern = r"\[source chunk_id=(\d+) score=(-?\d+(?:\.\d+)?)\]"
    scores = []
    for msg in reversed(state["messages"]):
        if not isinstance(msg, ToolMessage):
            break    
        if msg.name == WELLNESS_SEARCH_TOOL_NAME:
            for match in re.finditer(pattern, str(msg.content)):
                scores.append(float(match.group(2)))
    return max(scores) if scores else None

def route_after_tools(state: AgentState) -> Literal["web", "agent"]:
    score = top_guide_score(state)
    if score is None:
        return "agent"
    if score < MISS_THRESHOLD and state.get("web_calls", 0) < MAX_WEB_CALLS:
        return "web"
    return "agent"

def web_node(state: AgentState): #messages has add_messages in Agent_State, so the new AIMessage is appended to the end of the list.
    question = next(m.content for m in state["messages"] if isinstance(m, HumanMessage))
    call = {"name": "tavily_search", "args": {"query": question}, "id": "web_fallback"}
    note = AIMessage(content="", tool_calls=[call])
    return {"messages": [note], "web_calls": state.get("web_calls", 0) + 1}

from langchain_openai import ChatOpenAI
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
import os
from langgraph.prebuilt import ToolNode







def build_agent_graph(tools: list[BaseTool]) -> Runnable:
    """Wire the ReAct loop and compile it.

    Args:
        tools: the tools the agent may call. `service.build_agent` passes the wellness search
            tool from tools.make_search_tool(), plus the optional web search tool when a
            `TAVILY_API_KEY` is set. You don't special-case them — bind and route the whole list.

    Returns:
        A compiled LangGraph you can `.invoke({"messages": [...]})`.

    The recipe, straight from Session 4 Task 2 (steps 1-4) — note it binds a *list* of tools,
    exactly like the notebook's `rag_tools`:
      1. Build the model and bind the tools:
             llm = ChatOpenAI(model=CHAT_MODEL, temperature=0)
             llm_with_tools = llm.bind_tools(tools)
      2. Define the agent node — a function that prepends SystemMessage(SYSTEM_PROMPT) to
         state["messages"], calls llm_with_tools, and returns {"messages": [response]}.
      3. Make the tools node with `ToolNode(tools)`.
      4. Build a StateGraph(AgentState): add "agent" and "tools" nodes, edge START->agent,
         a conditional edge from "agent" using should_continue ({"tools": "tools", "end": END}),
         and an edge "tools"->"agent" (the loop). `.compile()` and return it.

    Hint: define the agent node as a closure *inside* this function so it can see
    `llm_with_tools`. That mirrors the notebook, where the node read a module-level binding.

    Guardrail worth knowing: a compiled graph takes a `recursion_limit` at invoke time, so a
    confused loop stops instead of running forever. Bounding it cleanly is a Step 4 option.
    """

    llm = ChatOpenAI(
        model=CHAT_MODEL,
        #temperature=1,
        api_key=os.environ.get("OPENAI_API_KEY"),
        base_url=os.environ.get("LLM_API_BASE"),
        )
    #llm_with_tools = llm.bind_tools(tools) - replacing it with 
    guide_tools = [t for t in tools if t.name== WELLNESS_SEARCH_TOOL_NAME]
    web_tools = [t for t in tools if t.name != WELLNESS_SEARCH_TOOL_NAME] #here this just means tavily
    llm_with_tools = llm.bind_tools(guide_tools)
    #print("Model bound to tools:", [t.name for t in tools])

    

    def agent_node(state: AgentState):
        """ Call the model with the running conversation; return its reply """
        messages = [SystemMessage(content=SYSTEM_PROMPT)] + state["messages"] #get messages
        response = llm_with_tools.invoke(messages) #stores it in response as a trail
        return {"messages": [response]}

#print("agent_node defined")

    

    
    from langgraph.graph import StateGraph, START, END
    
    tool_node = ToolNode(guide_tools)

    workflow = StateGraph(AgentState)
    #Add nodes
    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", tool_node)
    workflow.add_node("web", web_node)
    workflow.add_node("web_tools", ToolNode(web_tools)) #ToolNode runs whatever tool calls are in the last message, and only if it holds that tool:
    #Add edge
    workflow.add_edge(START, "agent")    
    workflow.add_edge("web", "web_tools") #
    workflow.add_edge("web_tools", "agent")
    #Add conditonal edge 
    workflow.add_conditional_edges(
        "agent", 
        should_continue, 
        {"tools":"tools", "end":END}
    )
    workflow.add_conditional_edges("tools", route_after_tools, {"web": "web", "agent": "agent"}) #

    #compile the graph
    return workflow.compile()
    