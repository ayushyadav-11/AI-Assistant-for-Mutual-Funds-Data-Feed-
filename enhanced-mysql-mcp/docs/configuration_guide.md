# Configuration Guide

This guide explains how to configure the Enhanced MySQL MCP Server for different environments.

## 1. Environment Variables (.env)

Create a `.env` file in the root of the `enhanced-mysql-mcp` directory.

### Database Connection
These settings are **required**.

```ini
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_secure_password
MYSQL_DATABASE=mutual_funds_db
```

### LLM Configuration
The server supports OpenAI-compatible endpoints. You can use OpenAI directly or local models via Ollama/vLLM.

#### Option A: OpenAI (GPT-3.5/4o)
Best for accuracy and complex queries.

```ini
OPENAI_API_KEY=sk-proj-...
LLM_MODEL=gpt-4o
```

#### Option B: Local Models (Ollama)
Best for privacy and zero cost. Tested with `llama3` and `mistral`.

```ini
# The base URL for Ollama
OPENAI_BASE_URL=http://localhost:11434/v1
# The key can be anything for Ollama
OPENAI_API_KEY=ollama
# The model name you installed via `ollama pull llama3`
LLM_MODEL=llama3
```

## 2. Advanced Settings

You can modify `utils/db.py` to tune performance.

*   **Connection Pool Size**:
    ```python
    pool_size=5  # Default. Increase for high concurrency.
    ```
*   **Timeout**:
    ```python
    connect_timeout=10 # Seconds to wait for DB connection.
    ```

## 3. Security Notes

*   **Read-Only Mode**: The server code explicitly enforces `SELECT` only queries in `utils/db.py`.
    ```python
    if not query.strip().upper().startswith("SELECT"):
        raise ValueError("Only SELECT queries are allowed.")
    ```
*   **Network Access**: Ensure the machine running this server has network access to your MySQL host.
