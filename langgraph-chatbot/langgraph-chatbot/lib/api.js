// FastAPI MySQL Agent Client
// Connects to the FastAPI backend for database queries


const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
// const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://192.168.1.13:8000';

// Session storage for conversation memory
let currentSessionId = null;

export async function createThread() {
    console.log("API: Creating new session...");

    // For FastAPI, we don't need to explicitly create threads
    // Sessions are auto-created on first query
    currentSessionId = null; // Reset session for new chat

    return {
        thread_id: `session_${Date.now()}`,
        created_at: new Date().toISOString()
    };
}

export async function sendMessage(threadId, message) {
    console.log(`API: Sending message: ${message}`);

    try {
        const response = await fetch(`${API_BASE_URL}/query/structured`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                question: message,
                session_id: currentSessionId
            })
        });

        if (!response.ok) {
            throw new Error(`API error: ${response.status}`);
        }

        const data = await response.json();

        // Store session ID for follow-up queries
        currentSessionId = data.session_id;

        // Convert structured response to message format
        return {
            event: 'messages/complete',
            data: {
                role: 'assistant',
                content: data.blocks, // Pass structured blocks
                sql_query: data.sql_query,
                session_id: data.session_id
            }
        };

    } catch (error) {
        console.error('API Error:', error);
        return {
            event: 'messages/complete',
            data: {
                role: 'assistant',
                content: [{
                    type: 'error',
                    content: `Failed to connect to API: ${error.message}. Make sure the FastAPI server is running on ${API_BASE_URL}`
                }]
            }
        };
    }
}

// Helper to get current session ID
export function getCurrentSessionId() {
    return currentSessionId;
}

// Helper to clear session (for new chat)
export function clearSession() {
    currentSessionId = null;
}

// Get conversation history list
export async function getThreads() {
    console.log("API: Fetching conversation history...");

    try {
        const response = await fetch(`${API_BASE_URL}/history?limit=250`);

        if (!response.ok) {
            throw new Error(`API error: ${response.status}`);
        }

        const data = await response.json();
        console.log("API: History response:", data);

        // Convert to frontend format
        return (data.sessions || []).map(session => ({
            id: session.session_id,  // Standardize ID property name
            title: session.title,
            updated_at: session.updated_at,
            message_count: session.message_count
        }));

    } catch (error) {
        console.error('Error fetching history:', error);
        return [];
    }
}

// Get specific conversation thread
export async function getThreadState(threadId) {
    console.log(`API: Getting conversation for ${threadId}...`);

    try {
        const response = await fetch(`${API_BASE_URL}/history/${threadId}`);

        if (!response.ok) {
            if (response.status === 404) {
                return { values: { messages: [] } };
            }
            throw new Error(`API error: ${response.status}`);
        }

        const session = await response.json();

        // Set current session for continuation
        currentSessionId = session.session_id;

        // Convert to frontend format
        return {
            values: {
                messages: session.messages || []
            }
        };

    } catch (error) {
        console.error('Error fetching thread state:', error);
        return { values: { messages: [] } };
    }
}

// Delete a conversation thread
export async function deleteThread(threadId) {
    console.log(`API: Deleting conversation ${threadId}...`);

    try {
        const response = await fetch(`${API_BASE_URL}/history/${threadId}`, {
            method: 'DELETE'
        });

        if (!response.ok) {
            throw new Error(`API error: ${response.status}`);
        }

        return true;
    } catch (error) {
        console.error('Error deleting thread:', error);
        return false;
    }
}
// Stop ongoing generation
export async function stopGeneration(sessionId) {
    if (!sessionId) return false;
    console.log(`API: Stopping generation for ${sessionId}...`);

    try {
        const response = await fetch(`${API_BASE_URL}/chat/stop/${sessionId}`, {
            method: 'POST'
        });
        return response.ok;
    } catch (error) {
        console.error('Error stopping generation:', error);
        return false;
    }
}

// SSE Streaming Function
export async function sendMessageStream(threadId, message, onChunk) {
    console.log(`API: Sending message (Stream): ${message} (Thread: ${threadId})`);

    // Ensure session ID is synchronized
    if (threadId) {
        currentSessionId = threadId;
    }

    try {
        const response = await fetch(`${API_BASE_URL}/query/stream_sse`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                question: message,
                session_id: currentSessionId
            })
        });

        if (!response.ok) {
            throw new Error(`API error: ${response.status}`);
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';

        while (true) {
            const { done, value } = await reader.read();
            if (done) break;

            const chunk = decoder.decode(value, { stream: true });
            buffer += chunk;

            const lines = buffer.split('\n\n');
            // Keep the last partial line in the buffer
            buffer = lines.pop();

            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    const jsonStr = line.slice(6); // Remove 'data: ' prefix
                    try {
                        const data = JSON.parse(jsonStr);

                        // Handle session update if present
                        if (data.session_id) {
                            currentSessionId = data.session_id;
                        }

                        onChunk(data);
                    } catch (e) {
                        console.error('Error parsing SSE JSON:', e);
                    }
                }
            }
        }

    } catch (error) {
        console.error('API Stream Error:', error);
        onChunk({ type: 'error', content: error.message });
    }
}
