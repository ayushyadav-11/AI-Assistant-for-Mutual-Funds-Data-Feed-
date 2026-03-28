from conversation_history import ConversationHistory
import uuid
import json

def test_persistence():
    print("Testing ConversationHistory (MySQL)...")
    try:
        history = ConversationHistory()
        
        # 1. Create Data
        session_id = f"test_{uuid.uuid4()}"
        question = "What is the NAV of Scheme A?"
        answer = "The NAV is 50.0"
        sql = "SELECT nav FROM schemes WHERE name='Scheme A'"
        
        print(f"Saving session {session_id}...")
        history.save_session(
            session_id=session_id,
            question=question,
            answer=answer,
            sql_query=sql
        )
        
        # 2. Retrieve Data
        print("Retrieving session...")
        session = history.get_session(session_id)
        
        if not session:
            print("❌ FAILURE: Session not found in DB.")
            return
            
        print(f"✅ Session found: {session['title']}")
        messages = session['messages']
        print(f"Message count: {len(messages)}")
        
        if len(messages) == 2:
             print("✅ Correct message count (User + Assistant)")
             print(f"User: {messages[0]['content']}")
             print(f"Assistant: {messages[1]['content']}")
             
             if messages[1].get('sql_query') == sql:
                 print("✅ SQL Query persisted correctly")
             else:
                 print("❌ FAILURE: SQL Query missing/mismatch")
        else:
             print(f"❌ FAILURE: Expected 2 messages, got {len(messages)}")
             
        # 3. Clean up
        print("Deleting test session...")
        history.delete_session(session_id)
        print("✅ Cleanup complete.")
        
    except Exception as e:
        print(f"❌ ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_persistence()
