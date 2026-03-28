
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
