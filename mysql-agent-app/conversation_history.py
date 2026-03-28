"""
Conversation history storage for persistent session management.
Stores conversation sessions with messages for retrieval and continuation.
"""

import mysql.connector
import os
import json
from datetime import datetime
from typing import List, Dict, Optional
from dotenv import load_dotenv

load_dotenv()

class ConversationHistory:
    """Manages persistent storage of conversation sessions using MySQL."""
    
    def __init__(self, storage_dir: str = None):
        # storage_dir is kept for backward compatibility signature but not used
        self.host = os.getenv("DB_HOST", "localhost")
        self.user = os.getenv("DB_USER", "root")
        self.password = os.getenv("DB_PASSWORD", "")
        self.database = os.getenv("DB_NAME", "mutual_fund_db")
        
    def _get_connection(self):
        """Get a database connection."""
        return mysql.connector.connect(
            host=self.host,
            user=self.user,
            password=self.password,
            database=self.database
        )
    
    def save_session(self, session_id: str, question: str, answer: str, 
                    sql_query: Optional[str] = None, sql_result: Optional[List[Dict]] = None,
                    chart_path: Optional[str] = None, suggested_queries: Optional[List[Dict]] = None):
        """Save or update a conversation session."""
        conn = None
        cursor = None
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # 1. Update/Create Session
            title = question[:50] + "..." if len(question) > 50 else question
            
            # Check if session exists
            cursor.execute("SELECT session_id FROM conversation_sessions WHERE session_id = %s", (session_id,))
            if cursor.fetchone():
                # Update timestamp
                cursor.execute("""
                    UPDATE conversation_sessions 
                    SET updated_at = NOW() 
                    WHERE session_id = %s
                """, (session_id,))
            else:
                # Insert new session
                cursor.execute("""
                    INSERT INTO conversation_sessions (session_id, title, created_at, updated_at)
                    VALUES (%s, %s, NOW(), NOW())
                """, (session_id, title))
            
            # 2. Insert User Message
            cursor.execute("""
                INSERT INTO conversation_messages (session_id, role, content, timestamp)
                VALUES (%s, 'user', %s, NOW())
            """, (session_id, question))
            
            # 3. Process Assistant Data
            # Extract chart filename
            chart_filename = None
            if chart_path:
                chart_filename = os.path.basename(chart_path)
            
            # Clean SQL result for JSON storage
            cleaned_sql_result = None
            if sql_result:
                import math
                cleaned_sql_result = []
                for row in sql_result:
                    cleaned_row = {}
                    for key, value in row.items():
                        if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
                            cleaned_row[key] = None
                        else:
                            cleaned_row[key] = value
                    cleaned_sql_result.append(cleaned_row)
            
            # Serialize JSON fields
            sql_result_json = json.dumps(cleaned_sql_result, default=str) if cleaned_sql_result is not None else None
            suggested_queries_json = json.dumps(suggested_queries) if suggested_queries else None
            
            # 4. Insert Assistant Message
            cursor.execute("""
                INSERT INTO conversation_messages 
                (session_id, role, content, sql_query, sql_result, chart_path, suggested_queries, timestamp)
                VALUES (%s, 'assistant', %s, %s, %s, %s, %s, NOW())
            """, (session_id, answer, sql_query, sql_result_json, chart_filename, suggested_queries_json))
            
            conn.commit()
            
        except mysql.connector.Error as err:
            print(f"Error saving session: {err}")
        finally:
            if cursor: cursor.close()
            if conn: conn.close()
    
    def get_session(self, session_id: str) -> Optional[Dict]:
        """Retrieve a conversation session."""
        conn = None
        cursor = None
        try:
            conn = self._get_connection()
            cursor = conn.cursor(dictionary=True)
            
            # Get session details
            cursor.execute("""
                SELECT session_id, title, created_at, updated_at 
                FROM conversation_sessions 
                WHERE session_id = %s
            """, (session_id,))
            session = cursor.fetchone()
            
            if not session:
                return None
                
            # Get messages
            cursor.execute("""
                SELECT role, content, sql_query, sql_result, chart_path, suggested_queries, timestamp
                FROM conversation_messages
                WHERE session_id = %s
                ORDER BY id ASC
            """, (session_id,))
            messages = cursor.fetchall()
            
            # Format messages to match original structure
            formatted_messages = []
            for msg in messages:
                # Restore chart names
                chart_html = None
                chart_png = None
                if msg['chart_path']:
                    base_name = os.path.splitext(msg['chart_path'])[0]
                    chart_html = f"{base_name}.html"
                    chart_png = f"{base_name}.png"
                
                # Parse JSON fields
                sql_result = None
                if msg['sql_result']:
                    try:
                        sql_result = json.loads(msg['sql_result'])
                    except:
                        pass
                
                suggested_queries = None
                if msg['suggested_queries']:
                    try:
                        suggested_queries = json.loads(msg['suggested_queries'])
                    except:
                        pass

                formatted_msg = {
                    "role": msg['role'],
                    "content": msg['content'],
                    "timestamp": msg['timestamp'].isoformat()
                }
                
                # Add assistant specific fields
                if msg['role'] == 'assistant':
                    formatted_msg.update({
                        "sql_query": msg['sql_query'],
                        "sql_result": sql_result,
                        "chart_html": chart_html,
                        "chart_png": chart_png,
                        "suggested_queries": suggested_queries
                    })
                
                formatted_messages.append(formatted_msg)
            
            # Build full object
            return {
                "session_id": session['session_id'],
                "title": session['title'],
                "created_at": session['created_at'].isoformat(),
                "updated_at": session['updated_at'].isoformat(),
                "messages": formatted_messages
            }
            
        except mysql.connector.Error as err:
            print(f"Error retrieving session: {err}")
            return None
        finally:
            if cursor: cursor.close()
            if conn: conn.close()
    
    def list_sessions(self, limit: int = 50) -> List[Dict]:
        """List all conversation sessions, sorted by most recent."""
        conn = None
        cursor = None
        try:
            conn = self._get_connection()
            cursor = conn.cursor(dictionary=True)
            
            # Get sessions with message count
            cursor.execute("""
                SELECT s.session_id, s.title, s.created_at, s.updated_at, COUNT(m.id) as message_count
                FROM conversation_sessions s
                LEFT JOIN conversation_messages m ON s.session_id = m.session_id
                GROUP BY s.session_id
                ORDER BY s.updated_at DESC
                LIMIT %s
            """, (limit,))
            
            sessions = cursor.fetchall()
            
            # Format dates
            for s in sessions:
                if s['created_at']: s['created_at'] = s['created_at'].isoformat()
                if s['updated_at']: s['updated_at'] = s['updated_at'].isoformat()
            
            return sessions
            
        except mysql.connector.Error as err:
            print(f"Error listing sessions: {err}")
            return []
        finally:
            if cursor: cursor.close()
            if conn: conn.close()
    
    def delete_session(self, session_id: str) -> bool:
        """Delete a conversation session."""
        conn = None
        cursor = None
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute("DELETE FROM conversation_sessions WHERE session_id = %s", (session_id,))
            conn.commit()
            
            return cursor.rowcount > 0
            
        except mysql.connector.Error as err:
            print(f"Error deleting session: {err}")
            return False
        finally:
            if cursor: cursor.close()
            if conn: conn.close()
    
    def clear_all_sessions(self):
        """Delete all conversation sessions."""
        conn = None
        cursor = None
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute("TRUNCATE TABLE conversation_messages") # Truncate child first if cascade fails or optimized
            cursor.execute("DELETE FROM conversation_sessions") # Or just delete parent
            # Actually with foreign key cascade, delete from parent is enough, but TRUNCATE is faster for cleanup
            # SAFE WAY:
            cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
            cursor.execute("TRUNCATE TABLE conversation_messages")
            cursor.execute("TRUNCATE TABLE conversation_sessions")
            cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
            
            conn.commit()
            
        except mysql.connector.Error as err:
            print(f"Error clearing sessions: {err}")
        finally:
             if cursor: cursor.close()
             if conn: conn.close()
