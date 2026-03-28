"""
FastAPI REST API for LangGraph MySQL Agent Chatbot
Exposes the LangGraph workflow as a REST API for chatbot integration.
"""

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import asyncio
import os
import shutil
import tempfile
from dotenv import load_dotenv

try:
    from google.cloud import speech
except ImportError:
    speech = None

# Import agent components
from mcp_client import MCPClient, MCPClientPool

# Resolve absolute path to MCP server script
from pathlib import Path

# Assuming structure:
# root/
#   mysql-agent-app/
#   enhanced-mysql-mcp/server.py
current_dir = Path(__file__).parent
default_mcp_path = current_dir.parent / "enhanced-mysql-mcp" / "server.py"

mcp_server_path = os.getenv("MCP_SERVER_PATH", str(default_mcp_path.resolve()))
mcp_client = MCPClient(mcp_server_path)

from workflow_graph import create_graph
from conversation_memory import ConversationMemory
from conversation_history import ConversationHistory
from content_filter import ContentFilter, create_rejection_message
from response_formatter import (
    StructuredResponse, 
    ContentBlock, 
    create_structured_response
)

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI(
    title="MySQL Agent Chatbot API",
    description="REST API for natural language database queries using LangGraph with conversation memory and history",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static Files for Charts
from fastapi.staticfiles import StaticFiles
os.makedirs("charts", exist_ok=True)
app.mount("/charts", StaticFiles(directory="charts"), name="charts")

# Request/Response Models
class QueryRequest(BaseModel):
    question: str
    session_id: Optional[str] = None  # Optional session ID for conversation continuity
    
    class Config:
        json_schema_extra = {
            "example": {
                "question": "What are the top 5 AMCs by AUM?",
                "session_id": "optional-session-id-here"
            }
        }

class QueryResponse(BaseModel):
    question: str
    answer: str
    sql_query: Optional[str] = None
    chart_path: Optional[str] = None
    error: Optional[str] = None
    session_id: str  # Always return session_id for follow-up queries
    
# Global MCP client, conversation memory, history, and content filter (initialized on startup)
mcp_client = None
workflow = None
content_filter = None
conversation_memory = ConversationMemory(max_turns=250, session_timeout_minutes=60)
conversation_history = ConversationHistory(storage_dir="conversation_history")

# Store active tasks for cancellation
active_tasks: Dict[str, asyncio.Task] = {}

def hydrate_memory_from_db(session_id: str):
    """
    Restores conversation memory from DB history if memory is empty.
    This ensures context is available even after server restart.
    """
    if not session_id or conversation_memory.get_history(session_id):
        return

    try:
        db_session = conversation_history.get_session(session_id)
        if db_session and db_session.get("messages"):
            print(f"DEBUG: Hydrating memory for session {session_id} from DB persistence...", flush=True)
            msgs = db_session["messages"]
            # Pair up messages: User -> Assistant
            i = 0
            while i < len(msgs) - 1:
                if msgs[i]["role"] == "user" and msgs[i+1]["role"] == "assistant":
                    user_msg = msgs[i]
                    asst_msg = msgs[i+1]
                    
                    conversation_memory.add_turn(
                        session_id=session_id,
                        question=user_msg["content"],
                        answer=asst_msg["content"],
                        sql_query=asst_msg.get("sql_query"),
                        suggested_queries=asst_msg.get("suggested_queries")
                    )
                    i += 2
                else:
                    i += 1
            print(f"DEBUG: Hydration complete. Memory now has {len(conversation_memory.get_history(session_id))} turns.", flush=True)
    except Exception as e:
        print(f"WARN: Failed to hydrate memory from DB: {e}", flush=True)

@app.on_event("startup")
async def startup_event():
    """Initialize MCP client pool and content filter on startup"""
    global mcp_pool, content_filter
    
    try:
        # Get server path from environment or use default
        server_path = os.getenv(
            "MCP_SERVER_PATH",
            os.path.join(os.path.dirname(__file__), "..", "enhanced-mysql-mcp", "server.py")
        )
        
        # Initialize MCP Client Pool (5 concurrent connections)
        mcp_pool = MCPClientPool(server_path, pool_size=5)
        await mcp_pool.initialize()
        
        # Initialize content filter (requires a temporary workflow or direct LLM)
        from workflow_nodes import llm  # Import LLM from workflow_nodes
        content_filter = ContentFilter(llm)
        
        print("✅ API Server initialized successfully")
        print(f"📊 MCP server path: {server_path}")
        print("🔄 Connection Pool: 5 concurrent clients")
        print("🛡️  Content filter enabled")
        
    except Exception as e:
        print(f"❌ Failed to initialize API: {e}")
        import traceback
        traceback.print_exc()
        raise

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    global mcp_pool
    print("🔌 API server shutting down")
    if mcp_pool:
        await mcp_pool.close()

@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "name": "MySQL Agent Chatbot API",
        "version": "1.0.0",
        "status": "running",
        "mode": "concurrent_pool",
        "endpoints": {
            "query": "/query",
            "health": "/health",
            "docs": "/docs"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    pool_status = mcp_pool._initialized if mcp_pool else False
    return {
        "status": "healthy",
        "mcp_pool_ready": pool_status,
        "active_clients": len(mcp_pool.all_clients) if mcp_pool else 0
    }

@app.post("/query", response_model=QueryResponse)
async def query_database(request: QueryRequest):
    """
    Process a natural language question and return database results.
    Supports conversation memory for follow-up queries.
    """
    if not mcp_pool:
        raise HTTPException(
            status_code=503,
            detail="Service not initialized. Please check server logs."
        )
    
    try:
        # Get or create session
        session_id = request.session_id or conversation_memory.create_session()
        
        # Hydrate from DB if needed
        hydrate_memory_from_db(session_id)
        
        # Get conversation history for context
        conversation_context = conversation_memory.get_context_string(session_id)
        
        # Enhance question with context if available
        enhanced_question = request.question
        if conversation_context:
            enhanced_question = f"Previous conversation:\n{conversation_context}\n\nCurrent question: {request.question}"
        
        # Acquire a client from the pool
        async with mcp_pool.acquire() as client:
            # Create a fresh workflow instance bound to this client
            workflow = create_graph(client)
            
            # Run the workflow
            result = await workflow.ainvoke({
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
            })
            
            # Extract response data
            answer = result.get("final_answer", "No answer generated")
            sql_query = result.get("sql_query")
            
            # Store this turn in conversation memory
            conversation_memory.add_turn(
                session_id=session_id,
                question=request.question,  # Store original question
                answer=answer,
                sql_query=sql_query
            )
            
            response = QueryResponse(
                question=request.question,
                answer=answer,
                sql_query=sql_query,
                chart_path=result.get("chart_path"),
                error=result.get("error"),
                session_id=session_id
            )
            
            return response
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Error processing query: {str(e)}"
        )

@app.post("/query/structured", response_model=StructuredResponse)
async def query_database_structured(request: QueryRequest):
    """
    Process a natural language question and return structured response.
    Returns content blocks (text, table, chart) for easy frontend rendering.
    """
    if not mcp_pool or not content_filter:
        raise HTTPException(
            status_code=503,
            detail="Service not initialized. Please check server logs."
        )
    
    try:
        print(f"DEBUG: Received structured query request: {request.question} (Session: {request.session_id})", flush=True)
        
        # CONTENT FILTERING
        print("DEBUG: Checking content filter...", flush=True)
        filter_result = await content_filter.check_query(request.question)
        if not filter_result["allowed"]:
            rejection_message = create_rejection_message(
                category=filter_result["category"],
                reason=filter_result.get("reason", "")
            )
            session_id = request.session_id or conversation_memory.create_session()
            hydrate_memory_from_db(session_id)
            return StructuredResponse(
                question=request.question,
                blocks=[{"type": "text", "content": rejection_message}],
                session_id=session_id,
                sql_query=None
            )
        
        # Session setup
        session_id = request.session_id or conversation_memory.create_session()
        hydrate_memory_from_db(session_id)
        conversation_context = conversation_memory.get_context_string(session_id)
        
        enhanced_question = request.question
        if conversation_context:
            enhanced_question = f"Previous conversation:\n{conversation_context}\n\nCurrent question: {request.question}"
        
        print("DEBUG: Acquiring MCP client from pool...")
        # Acquire client and run workflow
        async with mcp_pool.acquire() as client:
            print(f"DEBUG: Client acquired. Creating workflow instance...")
            workflow = create_graph(client)
            
            print("DEBUG: Invoking workflow...")
            result = await workflow.ainvoke({
                "question": enhanced_question,
                "relevant_tables": [],
                "schemas": {},
                "sample_data": {},
                "sql_query": "",
                "sql_result": [],
                "chart_needed": False,
                "chart_path": None,
                "final_answer": "",
                "error": None,
                "suggested_queries": [],
                "validation_results": {},
                "retry_count": 0
            })
            
            # Extract response data
            answer = result.get("final_answer", "No answer generated")
            sql_query = result.get("sql_query")
            sql_result = result.get("sql_result", [])
            chart_path = result.get("chart_path")
            error = result.get("error")
            suggested_queries = result.get("suggested_queries", [])
            
            # Persist to memory and DB
            conversation_memory.add_turn(
                session_id=session_id,
                question=request.question,
                answer=answer,
                sql_query=sql_query,
                suggested_queries=suggested_queries
            )
            
            conversation_history.save_session(
                session_id=session_id,
                question=request.question,
                answer=answer,
                sql_query=sql_query,
                sql_result=sql_result,
                chart_path=chart_path,
                suggested_queries=suggested_queries
            )
            
            # Create response
            structured_response = create_structured_response(
                question=request.question,
                answer=answer,
                sql_result=sql_result,
                chart_path=chart_path,
                error=error,
                session_id=session_id,
                include_table=True,
                table_row_limit=15,
                suggested_queries=suggested_queries
            )
            structured_response.sql_query = sql_query
            
            return structured_response
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Error processing query: {str(e)}"
        )

@app.get("/session/{session_id}")
async def get_session_info(session_id: str):
    """
    Get conversation history for a session.
    
    Args:
        session_id: The session ID
        
    Returns:
        Session information including conversation history
    """
    session_info = conversation_memory.get_session_info(session_id)
    
    if not session_info:
        raise HTTPException(
            status_code=404,
            detail=f"Session {session_id} not found or expired"
        )
    
    return session_info

@app.delete("/session/{session_id}")
async def clear_session(session_id: str):
    """
    Clear conversation history for a session.
    
    Args:
        session_id: The session ID to clear
        
    Returns:
        Success message
    """
    conversation_memory.clear_session(session_id)
    return {"message": f"Session {session_id} cleared successfully"}

@app.get("/charts/{filename}")
async def get_chart(filename: str):
    """
    Serve generated chart files.
    
    Args:
        filename: Name of the chart file
        
    Returns:
        File response with the chart
    """
    from fastapi.responses import FileResponse
    
    chart_path = os.path.join("charts", filename)
    
    if not os.path.exists(chart_path):
        raise HTTPException(status_code=404, detail="Chart not found")
    
    return FileResponse(chart_path)

# ============ History Management Endpoints ============

@app.get("/history")
async def list_conversation_history(limit: int = 50):
    """
    List all conversation sessions.
    
    Args:
        limit: Maximum number of sessions to return (default: 50)
        
    Returns:
        List of conversation sessions with metadata
    """
    try:
        sessions = conversation_history.list_sessions(limit=limit)
        return {"sessions": sessions, "count": len(sessions)}
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving history: {str(e)}"
        )

@app.get("/history/{session_id}")
async def get_conversation_session(session_id: str):
    """
    Get full conversation history for a specific session.
    
    Args:
        session_id: The session ID to retrieve
        
    Returns:
        Complete conversation session with all messages
    """
    try:
        session = conversation_history.get_session(session_id)
        
        if not session:
            raise HTTPException(
                status_code=404,
                detail=f"Session {session_id} not found"
            )
        
        return session
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving session: {str(e)}"
        )

@app.delete("/history/{session_id}")
async def delete_conversation_session(session_id: str):
    """
    Delete a specific conversation session.
    
    Args:
        session_id: The session ID to delete
        
    Returns:
        Success message
    """
    try:
        success = conversation_history.delete_session(session_id)
        
        if not success:
            raise HTTPException(
                status_code=404,
                detail=f"Session {session_id} not found"
            )
        
        # Also clear from memory if present
        conversation_memory.clear_session(session_id)
        
        return {"message": f"Session {session_id} deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error deleting session: {str(e)}"
        )

@app.delete("/history")
async def clear_all_history():
    """
    Delete all conversation sessions.
    
    Returns:
        Success message
    """
    try:
        conversation_history.clear_all_sessions()
        return {"message": "All conversation history cleared successfully"}
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error clearing history: {str(e)}"
        )

@app.post("/chat/stop/{session_id}")
async def stop_generation(session_id: str):
    """
    Stop ongoing generation for a session.
    
    Args:
        session_id: The session ID to stop
        
    Returns:
        Success message
    """
    if session_id in active_tasks:
        task = active_tasks[session_id]
        task.cancel()
        del active_tasks[session_id]
        return {"message": f"Generation for session {session_id} stopped successfully"}
    
    return {"message": "No active generation found for this session"}

@app.post("/transcribe")
async def transcribe_audio(file: UploadFile = File(...)):
    """
    Transcribe uploaded audio file using Google Cloud Speech-to-Text.
    Expects audio/webm (Opus) from the browser.
    """
    if not speech:
         raise HTTPException(
            status_code=500, 
            detail="Google Cloud Speech library not installed. Please run 'pip install google-cloud-speech'."
        )

    # Instantiate client (looks for GOOGLE_APPLICATION_CREDENTIALS env var automatically)
    try:
        client = speech.SpeechClient()
    except Exception as e:
         raise HTTPException(
            status_code=500, 
            detail=f"Failed to initialize Google Cloud Speech client. Check GOOGLE_APPLICATION_CREDENTIALS. Error: {str(e)}"
        )
    
    # Save temporary file
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as tmp:
            shutil.copyfileobj(file.file, tmp)
            tmp_path = tmp.name
        
        try:
            with open(tmp_path, "rb") as audio_file:
                content = audio_file.read()

            audio = speech.RecognitionAudio(content=content)
            
            # Configure for WebM Opus (standard from browser MediaRecorder)
            config = speech.RecognitionConfig(
                encoding=speech.RecognitionConfig.AudioEncoding.WEBM_OPUS,
                sample_rate_hertz=48000, # Default for WebM Opus
                language_code="en-US",
                enable_automatic_punctuation=True,
            )

            # Detects speech in the audio file
            response = client.recognize(config=config, audio=audio)

            # Concatenate results
            transcript = ""
            for result in response.results:
                transcript += result.alternatives[0].transcript + " "

            return {"text": transcript.strip()}
            
        except Exception as e:
            print(f"Transcription error: {e}")
            raise HTTPException(status_code=500, detail=f"Google Cloud Transcription failed: {str(e)}")
        finally:
            # Clean up temp file
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
                
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"File handling error: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
from fastapi.responses import StreamingResponse
import json

@app.post("/query/stream_sse")
async def query_database_stream_sse(request: QueryRequest):
    """
    Stream the response using Server-Sent Events (SSE).
    Returns real-time tokens and structured events for SQL/Charts.
    """
    if not mcp_pool or not content_filter:
        raise HTTPException(
            status_code=503,
            detail="Service not initialized."
        )

    async def event_generator():
        try:
            # Get or create session
            session_id = request.session_id or conversation_memory.create_session()
            hydrate_memory_from_db(session_id)
            
            # Get conversation history
            conversation_context = conversation_memory.get_context_string(session_id)
            enhanced_question = request.question
            if conversation_context:
                enhanced_question = f"Previous conversation:\n{conversation_context}\n\nCurrent question: {request.question}"

            # Check content filter
            filter_result = await content_filter.check_query(request.question)
            if not filter_result["allowed"]:
                 rejection_msg = create_rejection_message(filter_result["category"], filter_result.get("reason",""))
                 # Stream the rejection as tokens
                 yield f"data: {json.dumps({'type': 'token', 'content': rejection_msg})}\n\n"
                 yield f"data: {json.dumps({'type': 'done', 'session_id': session_id})}\n\n"
                 return

            async with mcp_pool.acquire() as client:
                workflow = create_graph(client)
                
                # Accumulators for history
                answer_streamed = False
                full_answer = ""
                final_sql = None
                final_sql_result = None # Track table data
                final_chart = None
                final_suggestions = []

                # Stream events from the graph
                async for event in workflow.astream_events({
                    "question": enhanced_question,
                    "relevant_tables": [],
                    "schemas": {},
                    "sample_data": {},
                    "sql_query": "",
                    "sql_result": [],
                    "chart_needed": False,
                    "final_answer": "",
                    "error": None
                }, version="v1"):
                    
                    kind = event["event"]
                    name = event["name"]
                    
                    # 1. Stream Tokens from Answer Synthesis
                    if kind == "on_chat_model_stream" and "synthesize_answer" in event.get("tags", []):
                        content = event["data"]["chunk"].content
                        if content:
                            answer_streamed = True
                            full_answer += content
                            yield f"data: {json.dumps({'type': 'token', 'content': content})}\n\n"
                    
                    # 1b. Handle STATIC Fallback (if answer wasn't streamed via LLM)
                    elif kind == "on_chain_end" and name == "synthesize_answer":
                         output = event["data"].get("output", {})
                         if output and "final_answer" in output and not answer_streamed:
                             # This catches cases where synthesize_answer returns directly (e.g. explanation/error)
                             fallback_text = output['final_answer']
                             full_answer += fallback_text
                             yield f"data: {json.dumps({'type': 'token', 'content': fallback_text})}\n\n"
                             answer_streamed = True
                            
                    # 2. Capture SQL Generation
                    elif kind == "on_chain_end" and name == "generate_sql":
                        output = event["data"].get("output", {})
                        if output and "sql_query" in output:
                            final_sql = output['sql_query']
                            yield f"data: {json.dumps({'type': 'sql', 'query': final_sql})}\n\n"

                    # 3. Capture SQL Execution Results (Table)
                    elif kind == "on_chain_end" and name == "execute_sql":
                         output = event["data"].get("output", {})
                         if output and "sql_result" in output:
                             final_sql_result = output["sql_result"] # capture for history
                             # Send first 5 rows as preview (User requested fewer records)
                             rows = output["sql_result"]
                             if rows:
                                 cols = list(rows[0].keys())
                                 yield f"data: {json.dumps({'type': 'table', 'columns': cols, 'rows': rows})}\n\n"

                    # 4. Capture Chart Generation
                    elif kind == "on_chain_end" and name == "generate_chart":
                        output = event["data"].get("output", {})
                        if output and "chart_path" in output and output["chart_path"]:
                             # Convert absolute path to standard filename for frontend
                             html_path = output["chart_path"]
                             filename = os.path.basename(html_path)
                             png_filename = filename.replace('.html', '.png')
                             final_chart = filename # Store for history
                             yield f"data: {json.dumps({'type': 'chart', 'html': filename, 'png': png_filename})}\n\n"

                    # 5. Capture Suggestions
                    elif kind == "on_chain_end" and name == "validate_queries":
                        output = event["data"].get("output", {})
                        if output and "suggested_queries" in output:
                            final_suggestions = output['suggested_queries']
                            yield f"data: {json.dumps({'type': 'suggestions', 'items': final_suggestions})}\n\n"

                # End of stream - SAVE HISTORY
                print(f"DEBUG: Saving history for session {session_id}", flush=True)
                conversation_memory.add_turn(
                    session_id=session_id,
                    question=request.question,
                    answer=full_answer,
                    sql_query=final_sql,
                    chart_path=final_chart,
                    suggested_queries=final_suggestions
                )
                
                # Persist to DB/Disk
                conversation_history.save_session(
                    session_id=session_id, 
                    question=request.question,
                    answer=full_answer,
                    sql_query=final_sql,
                    sql_result=final_sql_result, # PASS RESULT
                    chart_path=final_chart,
                    suggested_queries=final_suggestions
                )

                yield f"data: {json.dumps({'type': 'done', 'session_id': session_id})}\n\n"
                
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'content': str(e)})}\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'content': str(e)})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
