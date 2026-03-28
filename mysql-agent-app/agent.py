"""
MySQL Database Agent - Main Entry Point

This agent uses LangGraph to orchestrate database queries via MCP tools.
It can answer natural language questions about your MySQL database.
"""

import asyncio
import os
from pathlib import Path
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage

from mcp_client import MCPClient
from workflow_graph import create_graph

# Load environment variables
load_dotenv()

async def ask_question(question: str):
    """
    Ask a question to the database agent.
    
    Args:
        question: Natural language question about the database
    """
    # Path to MCP server
    server_path = str(Path(__file__).parent.parent / "enhanced-mysql-mcp" / "server.py")
    
    # Connect to MCP server
    client = MCPClient(server_path)
    
    async with client.connect():
        print(f"🤖 Agent connected to MCP server")
        print(f"❓ Question: {question}\n")
        
        # Create workflow
        app = create_graph(client)
        
        # Run workflow
        initial_state = {
            "messages": [HumanMessage(content=question)],
            "question": question
        }
        
        result = await app.ainvoke(initial_state)
        
        # Display results
        print("=" * 60)
        print("📊 RESULTS")
        print("=" * 60)
        print(f"\n✅ Answer: {result.get('final_answer', 'No answer generated')}")
        
        if result.get('sql_query'):
            print(f"\n🔍 SQL Query:\n{result['sql_query']}")
        
        if result.get('chart_path'):
            print(f"\n📈 Chart: {result['chart_path']}")
            
        if result.get('error'):
            print(f"\n❌ Error: {result['error']}")
        
        print("\n" + "=" * 60)

async def interactive_mode():
    """Run the agent in interactive mode."""
    print("=" * 60)
    print("MySQL Database Agent - Interactive Mode")
    print("=" * 60)
    print("Ask questions about your database in natural language.")
    print("Type 'exit' or 'quit' to stop.\n")
    
    while True:
        question = input("Your question: ").strip()
        
        if question.lower() in ['exit', 'quit', 'q']:
            print("Goodbye!")
            break
            
        if not question:
            continue
            
        try:
            await ask_question(question)
        except Exception as e:
            print(f"❌ Error Type: {type(e).__name__}")
            print(f"❌ Error Message: {e}")
            import traceback
            traceback.print_exc()
            
            # Unpack ExceptionGroup/TaskGroup if present
            if hasattr(e, 'exceptions'):
                print("\n🔍 Underlying Exceptions:")
                for i, exc in enumerate(e.exceptions):
                    print(f"  [{i}] {type(exc).__name__}: {exc}")
        
        print()

def main():
    """Main entry point."""
    import sys
    
    if len(sys.argv) > 1:
        # Single question mode
        question = " ".join(sys.argv[1:])
        try:
            asyncio.run(ask_question(question))
        except Exception as e:
            print(f"❌ Error Type: {type(e).__name__}")
            print(f"❌ Error Message: {e}")
            import traceback
            traceback.print_exc()
             # Unpack ExceptionGroup/TaskGroup if present
            if hasattr(e, 'exceptions'):
                print("\n🔍 Underlying Exceptions:")
                for i, exc in enumerate(e.exceptions):
                    print(f"  [{i}] {type(exc).__name__}: {exc}")
    else:
        # Interactive mode
        asyncio.run(interactive_mode())

if __name__ == "__main__":
    main()
