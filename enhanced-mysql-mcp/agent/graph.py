
from langgraph.graph import StateGraph, END
from .state import AgentState
from .nodes import (
    analyze_intent,
    get_relevant_tables,
    generate_sql,
    execute_sql,
    check_chart_needed,
    generate_chart_node,
    synthesize_answer
)

def create_graph():
    workflow = StateGraph(AgentState)
    
    # Add nodes
    workflow.add_node("analyze_intent", analyze_intent)
    workflow.add_node("get_relevant_tables", get_relevant_tables)
    workflow.add_node("generate_sql", generate_sql)
    workflow.add_node("execute_sql", execute_sql)
    workflow.add_node("check_chart_needed", check_chart_needed)
    workflow.add_node("generate_chart", generate_chart_node)
    workflow.add_node("synthesize_answer", synthesize_answer)
    
    # Set entry point
    workflow.set_entry_point("analyze_intent")
    
    # Define edges
    workflow.add_edge("analyze_intent", "get_relevant_tables")
    workflow.add_edge("get_relevant_tables", "generate_sql")
    workflow.add_edge("generate_sql", "execute_sql")
    
    # Conditional edge after execution
    def check_execution_status(state):
        if state.get("error"):
            return "generate_sql" # Retry (could add counter to prevent infinite loop)
        return "check_chart_needed"
        
    workflow.add_conditional_edges(
        "execute_sql",
        check_execution_status,
        {
            "generate_sql": "generate_sql",
            "check_chart_needed": "check_chart_needed"
        }
    )
    
    workflow.add_edge("check_chart_needed", "generate_chart")
    workflow.add_edge("generate_chart", "synthesize_answer")
    workflow.add_edge("synthesize_answer", END)
    
    return workflow.compile()
