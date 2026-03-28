"""
State definition for the LangGraph workflow.
"""

from typing import TypedDict, List, Optional, Any
from langchain_core.messages import BaseMessage

class AgentState(TypedDict):
    """The state of the database agent."""
    messages: List[BaseMessage]
    question: str
    relevant_tables: List[str]
    sql_query: Optional[str]
    sql_result: Optional[List[dict]]
    error: Optional[str]
    chart_needed: bool
    chart_type: Optional[str]
    chart_details: Optional[dict]  # Store full chart configuration (type, x_axis, y_axis, title)
    chart_path: Optional[str]
    final_answer: Optional[str]
    suggested_queries: List[dict]  # List of {query: str, title: str, type: str}
    validation_results: dict       # Mapping of query -> valid (bool)
    retry_count: int               # Track number of retries
