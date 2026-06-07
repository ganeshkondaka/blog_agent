# ============================================================================
# graph/graph.py - LangGraph StateGraph definition
#
# Supports two workflows via conditional routing:
#   - action='generate': researcher_node → writer_node → publisher_node
#   - action='publish':  publisher_node only (skip research/write)
#
# Each node receives AgentState, updates it, and passes to next node.
# ============================================================================

from langgraph.graph import StateGraph, END, START
from graph.state import AgentState
from graph.nodes import researcher_node, writer_node, publisher_node


def route_action(state: AgentState):
    """
    Conditional router: Determine which node to start with based on action.
    
    - action='generate': Start with researcher to search and write
    - action='publish': Start directly with publisher (blog already written)
    """
    action = state.get("action", "generate")
    
    if action == "publish":
        return "publisher"  # Skip research & writing, go straight to publish
    else:
        return "researcher"  # Full flow: research → write → publish


def build_graph():
    """
    Build the LangGraph StateGraph for the blog agent workflow.
    
    Supports two modes via conditional routing:
    1. GENERATE (action='generate'):
       START → researcher_node → writer_node → publisher_node → END
    2. PUBLISH (action='publish'):
       START → publisher_node → END
    
    Returns: Compiled graph ready for invoke()
    """
    
    # Create the state graph
    workflow = StateGraph(AgentState)
    
    # Add nodes
    workflow.add_node("researcher", researcher_node)
    workflow.add_node("writer", writer_node)
    workflow.add_node("publisher", publisher_node)
    
    # Add conditional edges from START based on action
    # This allows the graph to route to different starting points
    workflow.add_conditional_edges(START, route_action)
    
    # Add edges: researcher → writer → publisher → END
    workflow.add_edge("researcher", "writer")
    workflow.add_edge("writer", "publisher")
    workflow.add_edge("publisher", END)
    
    # Compile the graph
    compiled_graph = workflow.compile()
    
    return compiled_graph


# Compile and export the graph
compiled_graph = build_graph()
