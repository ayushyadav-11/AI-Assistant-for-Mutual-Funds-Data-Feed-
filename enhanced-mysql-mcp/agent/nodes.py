
import os
import json
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate
from .state import AgentState
from ..utils import db, charts

# Initialize LLM
# Users can configure this to point to local Ollama/vLLM or OpenAI
llm = ChatOpenAI(
    model=os.getenv("LLM_MODEL", "gpt-3.5-turbo"),
    api_key=os.getenv("OPENAI_API_KEY", "dummy"),
    base_url=os.getenv("OPENAI_BASE_URL", None),
    temperature=0
)

def analyze_intent(state: AgentState):
    """Determine if the user wants to query data or just ask a question."""
    # For now, we assume all separate tool calls are data queries.
    return {"question": state["messages"][-1].content if state["messages"] else ""}

def get_relevant_tables(state: AgentState):
    """Identify which tables are relevant to the user's question."""
    tables_summary = db.get_all_tables_summary()
    
    # Simple prompt to select tables
    prompt = f"""
    You are a database expert. Here are the tables in the database:
    {json.dumps(tables_summary, indent=2)}
    
    The user asked: "{state['question']}"
    
    Return a JSON list of strictly the table names that are relevant to answering this question.
    """
    response = llm.invoke([HumanMessage(content=prompt)])
    
    try:
        # formatting cleanup
        content = response.content.replace("```json", "").replace("```", "").strip()
        relevant_tables = json.loads(content)
        if not isinstance(relevant_tables, list):
             relevant_tables = [t['TABLE_NAME'] for t in tables_summary][:3] # Fallback
    except:
        relevant_tables = [t['TABLE_NAME'] for t in tables_summary][:5] # Fallback
        
    return {"relevant_tables": relevant_tables}

def generate_sql(state: AgentState):
    """Generates SQL based on the question and schema."""
    schemas = []
    for table in state["relevant_tables"]:
        schemas.extend(db.get_table_schema(table))
        
    prompt = f"""
    You are a MySQL expert. 
    User Question: "{state['question']}"
    
    Relevant Schemas:
    {json.dumps(schemas, indent=2)}
    
    Previous Error (if any): {state.get('error', 'None')}
    
    generate a valid MySQL SELECT query to answer the question.
    Only return the SQL query, no markdown, no explanation.
    """
    
    response = llm.invoke([HumanMessage(content=prompt)])
    sql = response.content.replace("```sql", "").replace("```", "").strip()
    return {"sql_query": sql, "error": None}

def execute_sql(state: AgentState):
    """Executes the SQL query."""
    try:
        df = db.execute_query_df(state["sql_query"])
        return {"sql_result": df.to_dict(orient='records'), "error": None}
    except Exception as e:
        return {"error": str(e)}

def check_chart_needed(state: AgentState):
    """Decides if a chart should be generated."""
    result = state["sql_result"]
    if not result or len(result) <= 1:
        return {"chart_needed": False}
        
    prompt = f"""
    User Question: "{state['question']}"
    Data Result (first 5 rows):
    {json.dumps(result[:5], indent=2)}
    
    Should this data be visualized as a chart?
    If yes, return JSON: {{"needed": true, "type": "bar|line|pie|scatter", "x": "column_name", "y": "column_name", "title": "Chart Title"}}
    If no, return JSON: {{"needed": false}}
    """
    
    response = llm.invoke([HumanMessage(content=prompt)])
    try:
        content = response.content.replace("```json", "").replace("```", "").strip()
        decision = json.loads(content)
        if decision.get("needed"):
            return {
                "chart_needed": True,
                "chart_type": decision.get("type"),
                "chart_details": decision
            }
    except:
        pass
        
    return {"chart_needed": False}

def generate_chart_node(state: AgentState):
    """Generates the chart file."""
    if not state.get("chart_needed"):
        return {}
        
    df = pd.DataFrame(state["sql_result"])
    details = state["chart_details"]
    
    try:
        path = charts.generate_chart(
            df, 
            details["type"], 
            details["x"], 
            details.get("y"), 
            title=details.get("title", "Chart")
        )
        return {"chart_path": path}
    except Exception as e:
        return {"error": f"Chart error: {e}"}

def synthesize_answer(state: AgentState):
    """Formulates the final answer."""
    import pandas as pd # Ensure pandas is available if needed
    
    result = state["sql_result"]
    chart = state.get("chart_path")
    
    if state.get("error"):
         return {"final_answer": f"I encountered an error: {state['error']}"}
         
    # Convert result to string summary for LLM
    result_str = str(result[:20]) # Limit context
    
    prompt = f"""
    Question: {state['question']}
    Data Results: {result_str}
    Chart Created: {chart if chart else 'No'}
    
    Provide a concise natural language answer to the user's question based on the data.
    If a chart was created, mention it.
    """
    
    response = llm.invoke([HumanMessage(content=prompt)])
    return {"final_answer": response.content}
