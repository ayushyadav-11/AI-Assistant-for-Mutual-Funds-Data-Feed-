"""
Structured response formatter for the chatbot API.
Converts SQL results and answers into frontend-friendly structured format.
"""

from typing import List, Dict, Any, Optional, Literal
from pydantic import BaseModel

ContentType = Literal["text", "table", "chart", "error", "suggestions"]

class ContentBlock(BaseModel):
    """Represents a single content block in the response."""
    type: ContentType
    content: Any
    metadata: Optional[Dict[str, Any]] = None

class StructuredResponse(BaseModel):
    """Structured response format for frontend consumption."""
    question: str
    blocks: List[ContentBlock]
    sql_query: Optional[str] = None
    session_id: str
    suggested_queries: Optional[List[Dict[str, Any]]] = None # New field

def format_table_data(sql_result: List[Dict], limit: int = 1000) -> ContentBlock:
    """
    Format SQL results as a structured table.
    
    Args:
        sql_result: List of dictionaries from SQL query
        limit: Maximum number of rows to return
        
    Returns:
        ContentBlock with type='table'
    """
    if not sql_result:
        return ContentBlock(
            type="text",
            content="No results found."
        )
    
    # Extract column names from first row
    columns = list(sql_result[0].keys()) if sql_result else []
    
    # Limit rows if needed
    rows = sql_result[:limit]
    
    return ContentBlock(
        type="table",
        content={
            "columns": columns,
            "rows": rows,
            "total_rows": len(sql_result)
        },
        metadata={
            "truncated": len(sql_result) > limit,
            "displayed_rows": len(rows)
        }
    )

def format_chart_data(chart_path: str, chart_type: str = "bar") -> ContentBlock:
    """
    Format chart information for frontend display.
    Supports both interactive HTML and static PNG formats.
    
    Args:
        chart_path: Absolute path to the chart file (HTML or PNG)
        chart_type: Type of chart (bar, line, pie, etc.)
        
    Returns:
        ContentBlock with type='chart'
    """
    import os
    
    # Extract filename and base name
    filename = os.path.basename(chart_path)
    base_name = os.path.splitext(filename)[0]
    
    # Construct URLs for both formats
    html_filename = f"{base_name}.html"
    png_filename = f"{base_name}.png"
    
    html_url = f"/charts/{html_filename}"
    png_url = f"/charts/{png_filename}"
    
    html_url = f"/charts/{html_filename}"
    png_url = f"/charts/{png_filename}"
    
    return ContentBlock(
        type="chart",
        content={
            "html_url": html_url,
            "png_url": png_url,
            "html_filename": html_filename,
            "png_filename": png_filename,
            "alt_text": f"Chart visualization"
        },
        metadata={
            "chart_type": chart_type,
            "full_path": chart_path,
            "interactive": True
        }
    )

def format_text_content(text: str) -> ContentBlock:
    """
    Format plain text content.
    
    Args:
        text: Text content
        
    Returns:
        ContentBlock with type='text'
    """
    return ContentBlock(
        type="text",
        content=text
    )

def format_error(error_message: str) -> ContentBlock:
    """
    Format error message.
    
    Args:
        error_message: Error description
        
    Returns:
        ContentBlock with type='error'
    """
    return ContentBlock(
        type="error",
        content=error_message,
        metadata={"severity": "error"}
    )

def format_suggestions(suggestions: List[Dict[str, Any]]) -> ContentBlock:
    """
    Format suggested queries as a content block.
    
    Args:
        suggestions: List of {title, query} dicts
        
    Returns:
        ContentBlock with type='suggestions'
    """
    return ContentBlock(
        type="suggestions",
        content=suggestions
    )

def create_structured_response(
    question: str,
    answer: str,
    sql_result: Optional[List[Dict]] = None,
    chart_path: Optional[str] = None,
    error: Optional[str] = None,
    session_id: str = "",
    include_table: bool = True,
    table_row_limit: int = 1000,  # Default limit if not specified
    suggested_queries: Optional[List[Dict[str, Any]]] = None 
) -> StructuredResponse:
    """
    Create a structured response with multiple content blocks.
    
    Args:
        question: User's question
        answer: Text answer from LLM
        sql_result: SQL query results
        chart_path: Path to generated chart
        error: Error message if any
        session_id: Session ID
        include_table: Whether to include table data in response
        suggested_queries: List of suggested queries
        
    Returns:
        StructuredResponse with appropriate content blocks
    """
    blocks = []
    
    # Add error block if present
    if error:
        blocks.append(format_error(error))
    
    # Add text answer
    if answer:
        blocks.append(format_text_content(answer))
    
    # Add table data if available and requested
    if include_table and sql_result and len(sql_result) > 0:
        blocks.append(format_table_data(sql_result, limit=table_row_limit))
    
    # Add chart if available
    if chart_path:
        blocks.append(format_chart_data(chart_path))
        
    # Add suggestions if available
    if suggested_queries:
        blocks.append(format_suggestions(suggested_queries))
    
    return StructuredResponse(
        question=question,
        blocks=blocks,
        sql_query=None,  # Will be set by caller if needed
        session_id=session_id
    )
