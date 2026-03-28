
from typing import TypedDict, List, Optional, Any
from langgraph.graph import add_messages
from langchain_core.messages import BaseMessage

class AgentState(TypedDict):
    """The state of the agent."""
    messages: List[BaseMessage]
    question: str
    relevant_tables: List[str]
    sql_query: Optional[str]
    sql_result: Optional[List[dict]]
    error: Optional[str]
    chart_needed: bool
    chart_type: Optional[str]
    chart_path: Optional[str]
    final_answer: Optional[str]
