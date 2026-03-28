"""
Conversation memory manager for the chatbot API.
Stores conversation history per session to enable follow-up queries.
"""

from typing import Dict, List, Optional
from datetime import datetime, timedelta
from collections import deque
import uuid

class ConversationTurn:
    """Represents a single conversation turn."""
    def __init__(self, question: str, answer: str, sql_query: Optional[str] = None, suggested_queries: Optional[List[Dict]] = None, chart_path: Optional[str] = None):
        self.question = question
        self.answer = answer
        self.sql_query = sql_query
        self.suggested_queries = suggested_queries
        self.chart_path = chart_path
        self.timestamp = datetime.now()
    
    def to_dict(self):
        return {
            "question": self.question,
            "answer": self.answer,
            "sql_query": self.sql_query,
            "suggested_queries": self.suggested_queries,
            "chart_path": self.chart_path,
            "timestamp": self.timestamp.isoformat()
        }

class ConversationMemory:
    """Manages conversation history for multiple sessions."""
    
    def __init__(self, max_turns: int = 10, session_timeout_minutes: int = 60):
        self.max_turns = max_turns
        self.session_timeout = timedelta(minutes=session_timeout_minutes)
        self.sessions: Dict[str, deque] = {}
        self.last_activity: Dict[str, datetime] = {}
    
    def create_session(self) -> str:
        """Create a new session and return its ID."""
        session_id = str(uuid.uuid4())
        self.sessions[session_id] = deque(maxlen=self.max_turns)
        self.last_activity[session_id] = datetime.now()
        return session_id
    
    def add_turn(self, session_id: str, question: str, answer: str, sql_query: Optional[str] = None, suggested_queries: Optional[List[Dict]] = None, chart_path: Optional[str] = None):
        """Add a conversation turn to the session history."""
        if session_id not in self.sessions:
            self.sessions[session_id] = deque(maxlen=self.max_turns)
        
        turn = ConversationTurn(question, answer, sql_query, suggested_queries, chart_path)
        self.sessions[session_id].append(turn)
        self.last_activity[session_id] = datetime.now()
    
    def get_history(self, session_id: str) -> List[ConversationTurn]:
        """Get conversation history for a session."""
        self._cleanup_expired_sessions()
        
        if session_id not in self.sessions:
            return []
        
        return list(self.sessions[session_id])
    
    def get_context_string(self, session_id: str) -> str:
        """Get formatted conversation history as a string for context."""
        history = self.get_history(session_id)
        
        if not history:
            return ""
        
        # OPTIMIZATION: Only include last 3 turns to save tokens
        recent_history = list(history)[-3:]
        
        context_parts = ["Previous conversation:"]
        for i, turn in enumerate(recent_history, 1):
            context_parts.append(f"\nTurn {i}:")
            context_parts.append(f"User: {turn.question}")
            # Truncate long answers to save tokens
            answer = turn.answer[:200] + "..." if len(turn.answer) > 200 else turn.answer
            context_parts.append(f"Assistant: {answer}")
            if turn.sql_query:
                # Truncate long SQL to save tokens
                sql = turn.sql_query[:200] + "..." if len(turn.sql_query) > 200 else turn.sql_query
                context_parts.append(f"SQL: {sql}")
        
        return "\n".join(context_parts)

    
    def clear_session(self, session_id: str):
        """Clear conversation history for a session."""
        if session_id in self.sessions:
            del self.sessions[session_id]
        if session_id in self.last_activity:
            del self.last_activity[session_id]
    
    def _cleanup_expired_sessions(self):
        """Remove sessions that have been inactive for too long."""
        now = datetime.now()
        expired_sessions = [
            sid for sid, last_time in self.last_activity.items()
            if now - last_time > self.session_timeout
        ]
        
        for sid in expired_sessions:
            self.clear_session(sid)
    
    def get_session_info(self, session_id: str) -> Optional[Dict]:
        """Get information about a session."""
        if session_id not in self.sessions:
            return None
        
        return {
            "session_id": session_id,
            "turn_count": len(self.sessions[session_id]),
            "last_activity": self.last_activity[session_id].isoformat(),
            "history": [turn.to_dict() for turn in self.sessions[session_id]]
        }
