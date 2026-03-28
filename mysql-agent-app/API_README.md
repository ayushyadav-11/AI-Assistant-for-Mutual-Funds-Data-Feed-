# MySQL Agent Chatbot API

REST API for the LangGraph MySQL Agent, enabling chatbot integration.

## Quick Start

### 1. Start the API Server

**Windows:**
```bash
start_api.bat
```

**Linux/Mac:**
```bash
python -m uvicorn api:app --host 0.0.0.0 --port 8000 --reload
```

### 2. Access the API

- **API Base URL:** `http://localhost:8000`
- **Interactive Docs:** `http://localhost:8000/docs`
- **Health Check:** `http://localhost:8000/health`

## API Endpoints

### POST /query

Send a natural language question to query the database.

**Request:**
```json
{
  "question": "What are the top 5 AMCs by AUM?"
}
```

**Response:**
```json
{
  "question": "What are the top 5 AMCs by AUM?",
  "answer": "Here are the top 5 AMCs by AUM...",
  "sql_query": "SELECT ...",
  "chart_path": "C:\\path\\to\\chart.png",
  "error": null
}
```

### GET /health

Check API health status.

**Response:**
```json
{
  "status": "healthy",
  "mcp_connected": true,
  "workflow_ready": true
}
```

### GET /charts/{filename}

Retrieve generated chart files.

**Example:** `http://localhost:8000/charts/chart_20251231_133515.png`

## Example Usage

### cURL
```bash
curl -X POST "http://localhost:8000/query" \
  -H "Content-Type: application/json" \
  -d '{"question": "Show me top 10 schemes by NAV"}'
```

### Python
```python
import requests

response = requests.post(
    "http://localhost:8000/query",
    json={"question": "What are the fund managers of SBI Mutual Fund?"}
)

data = response.json()
print(data["answer"])
```

### JavaScript (Fetch)
```javascript
fetch('http://localhost:8000/query', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({
    question: 'Top 5 AMCs by AUM'
  })
})
.then(res => res.json())
.then(data => console.log(data.answer));
```

## CORS Configuration

The API is configured with permissive CORS for development. For production:

1. Edit `api.py`
2. Update `allow_origins` in the CORS middleware:
```python
allow_origins=["https://yourdomain.com"],
```

## Environment Variables

Create a `.env` file in the `mysql-agent-app` directory:

```env
MCP_SERVER_PATH=../enhanced-mysql-mcp/server.py
UPSTAGE_API_KEY=your_api_key_here
```

## Troubleshooting

### API won't start
- Ensure all dependencies are installed: `pip install -r requirements.txt`
- Check that port 8000 is not in use
- Verify the MCP server path is correct

### "Service not initialized" error
- Check that the MCP server is accessible
- Verify database credentials in the MCP server's `.env` file
- Review server logs for connection errors

## Integration Examples

### React Frontend
```jsx
const ChatBot = () => {
  const [question, setQuestion] = useState('');
  const [answer, setAnswer] = useState('');

  const handleSubmit = async () => {
    const res = await fetch('http://localhost:8000/query', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({question})
    });
    const data = await res.json();
    setAnswer(data.answer);
  };

  return (
    <div>
      <input value={question} onChange={e => setQuestion(e.target.value)} />
      <button onClick={handleSubmit}>Ask</button>
      <p>{answer}</p>
    </div>
  );
};
```

## Production Deployment

For production deployment:

1. **Use a production ASGI server:**
   ```bash
   gunicorn api:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
   ```

2. **Set up reverse proxy (nginx):**
   ```nginx
   location /api {
       proxy_pass http://localhost:8000;
       proxy_set_header Host $host;
   }
   ```

3. **Enable HTTPS** with SSL certificates
4. **Configure proper CORS** origins
5. **Set up monitoring** and logging
