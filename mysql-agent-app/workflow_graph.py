"""
LangGraph workflow definition.
"""

from langgraph.graph import StateGraph, END
from workflow_state import AgentState
import workflow_nodes as nodes

def try_draw_graph(graph):
    try:
        # draw_mermaid_png uses an external API and doesn't require local Graphviz binaries
        png = graph.get_graph().draw_mermaid_png()
        with open("langgraph.png", "wb") as f:
            f.write(png)
        print("Graph saved to langgraph.png")
    except Exception as e:
        print(f"PNG generation failed: {e}")
        try:
            # Fallback to saving Mermaid syntax
            mmd = graph.get_graph().draw_mermaid()
            with open("langgraph.mmd", "w") as f:
                f.write(mmd)
            print("Saved graph syntax to langgraph.mmd")
        except Exception as e2:
            print(f"Graph visualization skipped completely: {e2}")


def create_graph(mcp_client):
    """Create the LangGraph workflow."""
    workflow = StateGraph(AgentState)
    
    # Define async node wrappers to handle mcp_client injection
    async def analyze_intent_node(state):
        return nodes.analyze_intent(state, mcp_client)
        
    async def get_relevant_tables_node(state):
        return await nodes.get_relevant_tables(state, mcp_client)
        
    async def generate_sql_node(state):
        return await nodes.generate_sql(state, mcp_client)
        
    async def execute_sql_node(state):
        return await nodes.execute_sql(state, mcp_client)
        
    async def check_chart_needed_node(state):
        return await nodes.check_chart_needed(state, mcp_client)
        
    async def generate_chart_node(state):
        return await nodes.generate_chart_node(state, mcp_client)
        
    async def synthesize_answer_node(state):
        return await nodes.synthesize_answer(state, mcp_client)

    async def generate_followup_llm_node(state):
        return await nodes.generate_followup_llm(state, mcp_client)

    async def validate_queries_node(state):
        return await nodes.validate_queries_node(state, mcp_client)

    # Add nodes
    workflow.add_node("analyze_intent", analyze_intent_node)
    workflow.add_node("get_relevant_tables", get_relevant_tables_node)
    workflow.add_node("generate_sql", generate_sql_node)
    workflow.add_node("execute_sql", execute_sql_node)
    workflow.add_node("check_chart_needed", check_chart_needed_node)
    workflow.add_node("generate_chart", generate_chart_node)
    workflow.add_node("synthesize_answer", synthesize_answer_node)
    workflow.add_node("generate_followup_llm", generate_followup_llm_node)
    workflow.add_node("validate_queries", validate_queries_node)
    
    # Set entry point
    workflow.set_entry_point("analyze_intent")
    
    # Define edges
    workflow.add_edge("analyze_intent", "get_relevant_tables")
    workflow.add_edge("get_relevant_tables", "generate_sql")
    workflow.add_edge("generate_sql", "execute_sql")
    
    # Conditional edge after execution (Parallel Fan-Out)
    def check_execution_status(state):
        error = state.get("error")
        retries = state.get("retry_count", 0)
        
        print(f"DEBUG: check_execution_status - Error: {error}, Retries: {retries}", flush=True)
        
        if error and retries < 3:
            return "generate_sql"  # Retry
            
        # If no error, Fan-Out to THREE parallel branches:
        # 1. Chart Check/Generation
        # 2. Key Answer Synthesis (Text)
        # 3. Follow-up Suggestions
        return ["check_chart_needed", "generate_followup_llm", "synthesize_answer"]
        
    workflow.add_conditional_edges(
        "execute_sql",
        check_execution_status,
        {
            "generate_sql": "generate_sql",
            "check_chart_needed": "check_chart_needed",
            "generate_followup_llm": "generate_followup_llm",
            "synthesize_answer": "synthesize_answer"
        }
    )
    
    # Branch 1: Chart Generation
    workflow.add_conditional_edges(
        "check_chart_needed",
        lambda x: "generate_chart" if x.get("chart_needed") else "end",
        {
            "generate_chart": "generate_chart",
            "end": END
        }
    )
    workflow.add_edge("generate_chart", END)

    # Branch 2: Answer Synthesis (Now Parallel)
    workflow.add_edge("synthesize_answer", END)

    # Branch 3: Follow-up Suggestions
    workflow.add_edge("generate_followup_llm", "validate_queries")
    workflow.add_edge("validate_queries", END)
    
    result = workflow.compile()
    try_draw_graph(result)
    return result


