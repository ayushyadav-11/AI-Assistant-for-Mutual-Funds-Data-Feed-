import asyncio
import json
import os
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from contextlib import asynccontextmanager, AsyncExitStack
import anyio # For robust cancellation

class MCPClient:
    def __init__(self, server_script_path: str):
        """
        Initialize MCP client.
        
        Args:
            server_script_path: Path to the MCP server script (e.g., 'enhanced-mysql-mcp/server.py')
        """
        # Set PYTHONUNBUFFERED=1 to prevent buffering hangs
        env = dict(os.environ) if os.environ else {}
        env["PYTHONUNBUFFERED"] = "1"
        
        self.server_params = StdioServerParameters(
            command=sys.executable,
            args=["-u", server_script_path],
            env=env
        )
        self.session = None
        self.exit_stack = AsyncExitStack()
        
    async def start(self):
        """Start the persistent MCP connection."""
        try:
            read, write = await self.exit_stack.enter_async_context(stdio_client(self.server_params))
            self.session = await self.exit_stack.enter_async_context(ClientSession(read, write))
            await self.session.initialize()
            print("DEBUG: MCPClient started and initialized.", flush=True)
        except Exception as e:
            print(f"ERROR: Failed to start MCPClient: {e}", flush=True)
            raise e

    async def stop(self):
        """Stop the MCP connection."""
        print("DEBUG: Stopping MCPClient...", flush=True)
        await self.exit_stack.aclose()
        self.session = None

    @asynccontextmanager
    async def connect(self):
        """
        Legacy/Single-use Context manager.
        WARNING: This starts/stops a new process every time if used directly.
        For pooling, use start() and stop() instead.
        """
        if self.session:
            # Already started (pooled), just yield self
            yield self
        else:
            # One-off connection
            async with stdio_client(self.server_params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    self.session = session
                    yield self
                    self.session = None
                
    async def call_tool(self, tool_name: str, arguments: dict = None):
        """
        Call an MCP tool.
        
        Args:
            tool_name: Name of the tool
            arguments: Dictionary of arguments
            
        Returns:
            Tool result
        """
        if not self.session:
            raise RuntimeError("Not connected. Client must be started or used within context.")
            
        try:
            # Enforce 60 second timeout on all tool calls using anyio (safe for server context)
            print(f"DEBUG: mcp_client.call_tool invoking '{tool_name}' with 60s timeout", flush=True)
            with anyio.fail_after(60.0):
                result = await self.session.call_tool(tool_name, arguments or {})
            print(f"DEBUG: mcp_client.call_tool '{tool_name}' returned", flush=True)
            
        except TimeoutError:
            print(f"ERROR: mcp_client.call_tool '{tool_name}' TIMED OUT after 60s", flush=True)
            raise TimeoutError(f"Tool execution '{tool_name}' timed out. The database connection might be unresponsive.")
        except Exception as e:
            print(f"DEBUG: mcp_client.call_tool '{tool_name}' failed: {e}", flush=True)
            raise e
        
        # Parse JSON response
        if result.content and len(result.content) > 0:
            text_content = result.content[0].text
            try:
                return json.loads(text_content)
            except:
                return text_content
        return None
    
    # Convenience methods for each tool
    
    async def list_tables(self):
        """List all tables in the database."""
        return await self.call_tool("list_tables")
    
    async def describe_table(self, table_name: str):
        """Get detailed information about a specific table."""
        return await self.call_tool("describe_table", {"table_name": table_name})
    
    async def get_table_data(self, table_name: str, limit: int = 1000):
        """Get sample data from a table."""
        return await self.call_tool("get_table_data", {"table_name": table_name, "limit": limit})
    
    async def query_database(self, query: str):
        """Execute a SELECT query."""
        return await self.call_tool("query_database", {"query": query})
    
    async def analyze_schema(self):
        """Get comprehensive database schema analysis."""
        return await self.call_tool("analyze_schema")

class MCPClientPool:
    """
    Manages a pool of MCPClient instances for concurrent execution.
    """
    def __init__(self, server_script_path: str, pool_size: int = 5):
        self.server_script_path = server_script_path
        self.pool_size = pool_size
        self.available_clients = asyncio.Queue()
        self.all_clients = []
        self._initialized = False

    async def initialize(self):
        """Start all clients in the pool."""
        if self._initialized:
            return

        print(f"DEBUG: Initializing MCPClientPool with {self.pool_size} clients...", flush=True)
        for i in range(self.pool_size):
            client = MCPClient(self.server_script_path)
            await client.start()
            self.all_clients.append(client)
            await self.available_clients.put(client)
        
        self._initialized = True
        print("DEBUG: MCPClientPool initialization complete.", flush=True)

    async def close(self):
        """Stop all clients in the pool."""
        print("DEBUG: Closing MCPClientPool...", flush=True)
        for client in self.all_clients:
            await client.stop()
        self.all_clients.clear()
        self._initialized = False

    @asynccontextmanager
    async def acquire(self):
        """
        Acquire a client from the pool.
        Yields an MCPClient instance.
        """
        if not self._initialized:
            await self.initialize()

        client = await self.available_clients.get()
        try:
            yield client
        finally:
            await self.available_clients.put(client)
