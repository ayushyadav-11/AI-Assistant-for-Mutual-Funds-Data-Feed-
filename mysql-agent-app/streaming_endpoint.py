"""
Streaming endpoint for real-time progress updates using Server-Sent Events (SSE).
"""

import asyncio
import json
from typing import AsyncGenerator

async def stream_query_events(question: str, session_id: str) -> AsyncGenerator[str, None]:
    """
    Stream query execution events as Server-Sent Events.
    
    Event format:
    data: {"type": "status", "message": "...", "progress": 0-100}
    
    Event types:
    - status: Progress update with message
    - sql_generated: SQL query was generated
    - sql_executing: SQL is being executed
    - data: Query results available
    - chart_generating: Chart is being created
    - complete: Everything is done
    - error: An error occurred
    """
    
    def emit_event(event_type: str, data: dict):
        """Helper to format SSE event"""
        event_data = {"type": event_type, **data}
        return f"data: {json.dumps(event_data)}\\n\\n"
    
    try:
        # Emit initial status
        yield emit_event("status", {
            "message": "Starting query processing...",
            "progress": 5
        })
        
        # Content filtering
        yield emit_event("status", {
            "message": "Checking query safety...",
            "progress": 10
        })
        
        filter_result = await content_filter.check_query(question)
        
        if not filter_result["allowed"]:
            rejection_message = create_rejection_message(
                category=filter_result["category"],
                reason=filter_result.get("reason", "")
            )
            yield emit_event("error", {
                "error": rejection_message,
                "progress": 0
            })
            return
        
        # Get conversation context
        yield emit_event("status", {
            "message": "Loading conversation context...",
            "progress": 15
        })
        
        conversation_context = conversation_memory.get_context_string(session_id)
        enhanced_question = question
        if conversation_context:
            enhanced_question = f"{conversation_context}\\n\\nCurrent question: {question}"
        
        # Run workflow with progress updates
        yield emit_event("status", {
            "message": "Analyzing query and selecting tables...",
            "progress": 20
        })
        
        async with mcp_client.connect():
            # Initialize state
            state = {
                "question": enhanced_question,
                "relevant_tables": [],
                "schemas": {},
                "sample_data": {},
                "sql_query": "",
                "sql_result": [],
                "chart_needed": False,
                "chart_path": None,
                "final_answer": "",
                "error": None
            }
            
            # Stream workflow execution
            yield emit_event("status", {
                "message": "Generating SQL query...",
                "progress": 30
            })
            
            # Execute workflow (we'll need to modify this to get intermediate states)
            result = await workflow.ainvoke(state)
            
            # Emit SQL if generated
            if result.get("sql_query"):
                yield emit_event("sql_generated", {
                    "sql": result["sql_query"],
                    "progress": 40
                })
            
            # Emit execution status
            yield emit_event("status", {
                "message": "Executing SQL query...",
                "progress": 50
            })
            
            # Wait a bit for SQL execution (simulated - actual execution happens in workflow)
            await asyncio.sleep(0.5)
            
            # Emit data if available
            if result.get("sql_result"):
                yield emit_event("data", {
                    "rows": result["sql_result"][:100],  # Send first 100 rows
                    "total_rows": len(result["sql_result"]),
                    "progress": 70
                })
            
            # Check for chart
            if result.get("chart_needed"):
                yield emit_event("status", {
                    "message": "Generating chart...",
                    "progress": 80
                })
            
            # Emit final answer
            answer = result.get("final_answer", "No answer generated")
            sql_query = result.get("sql_query")
            sql_result = result.get("sql_result", [])
            chart_path = result.get("chart_path")
            error = result.get("error")
            
            # Store in memory and history
            conversation_memory.add_turn(
                session_id=session_id,
                question=question,
                answer=answer,
                sql_query=sql_query
            )
            
            conversation_history.save_session(
                session_id=session_id,
                question=question,
                answer=answer,
                sql_query=sql_query,
                sql_result=sql_result,
                chart_path=chart_path
            )
            
            # Emit completion
            yield emit_event("complete", {
                "answer": answer,
                "sql_query": sql_query,
                "chart_path": chart_path,
                "session_id": session_id,
                "progress": 100
            })
            
    except Exception as e:
        import traceback
        traceback.print_exc()
        yield emit_event("error", {
            "error": f"Error processing query: {str(e)}",
            "progress": 0
        })


@app.get("/query/stream")
async def stream_query(question: str, session_id: Optional[str] = None):
    """
    Stream query execution with real-time progress updates using SSE.
    
    Args:
        question: The user's natural language question
        session_id: Optional session ID for conversation continuity
        
    Returns:
        StreamingResponse with Server-Sent Events
    """
    if not workflow or not mcp_client or not content_filter:
        raise HTTPException(
            status_code=503,
            detail="Service not initialized. Please check server logs."
        )
    
    # Get or create session
    if not session_id:
        session_id = conversation_memory.create_session()
    
    return StreamingResponse(
        stream_query_events(question, session_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"  # Disable nginx buffering
        }
    )
