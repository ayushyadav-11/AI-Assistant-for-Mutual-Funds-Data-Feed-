"use client";

import { useState, useEffect, useRef } from "react";
import { Sidebar } from "./components/Sidebar";
import { MessageInput } from "./components/MessageInput";
import { MessageList } from "./components/MessageList";
import { PanelLeftOpen, ArrowDown } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { cn } from "@/lib/utils";
import * as api from "@/lib/api";

export default function Home({ initialChatId }) {
  const [isSidebarOpen, setIsSidebarOpen] = useState(true);
  const [activeThreadId, setActiveThreadId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [history, setHistory] = useState([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [isAppLoading, setIsAppLoading] = useState(true);
  const [showScrollBtn, setShowScrollBtn] = useState(false);
  const bottomRef = useRef(null);

  const scrollToBottom = () => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  // Load initial history
  useEffect(() => {
    async function init() {
      try {
        const threads = await api.getThreads();
        setHistory(threads.map(t => ({ id: t.id, title: t.title })));

        // If initialChatId is provided, load it
        if (initialChatId) {
          await handleSelectChat(initialChatId);
        }
      } catch (error) {
        console.error("Failed to load history", error);
      } finally {
        setIsAppLoading(false);
      }
    }
    init();
  }, [initialChatId]);

  // Handle New Chat
  const handleNewChat = async () => {
    setIsLoading(true);
    try {
      const thread = await api.createThread();
      const newChat = { id: thread.thread_id, title: "New Conversation" };

      setActiveThreadId(thread.thread_id);
      setMessages([]); // Clear messages for new chat
      // Don't add to history yet - it will be added when first message is sent

      // Clear the session in API client
      api.clearSession();

    } catch (e) {
      console.error(e);
    } finally {
      setIsLoading(false);
    }
  };

  // Handle Select Chat
  const handleSelectChat = async (threadId) => {
    if (activeThreadId === threadId) return;

    setIsLoading(true);
    setActiveThreadId(threadId);
    try {
      const state = await api.getThreadState(threadId);
      // Map API messages format to UI format
      const uiMessages = (state.values.messages || []).map(m => {
        // For assistant messages, reconstruct structured blocks if data exists
        if (m.role === 'assistant' && (m.sql_result || m.chart_html || m.chart_png)) {
          const blocks = [];

          // Add text block
          if (m.content) {
            blocks.push({ type: 'text', content: m.content });
          }

          // Add table block if sql_result exists
          if (m.sql_result && Array.isArray(m.sql_result) && m.sql_result.length > 0) {
            // Extract columns from first row
            const columns = Object.keys(m.sql_result[0]);
            blocks.push({
              type: 'table',
              content: {
                columns: columns,
                rows: m.sql_result
              }
            });
          }

          // Add chart block
          if (m.chart_html && m.chart_png) {
            blocks.push({
              type: 'chart',
              content: {
                html_url: `/charts/${m.chart_html}`,
                png_url: `/charts/${m.chart_png}`,
                html_filename: m.chart_html,
                png_filename: m.chart_png
              }
            });
          }

          // Add suggestions block
          if (m.suggested_queries && m.suggested_queries.length > 0) {
            blocks.push({
              type: 'suggestions',
              content: m.suggested_queries
            });
          }

          return { role: m.role, content: blocks };
        }

        // Return as-is for user messages or assistant messages without structured data
        return { role: m.role, content: m.content };
      });
      setMessages(uiMessages);
    } catch (e) {
      console.error(e);
    } finally {
      setIsLoading(false);
    }
  };

  // Handle Send Message
  const handleSendMessage = async (e) => {
    if (e) e.preventDefault();
    if (!input.trim() || isLoading) return;

    const userMessage = input.trim();
    setInput(""); // Clear input immediately

    // Optimistic UI update
    const newMessages = [...messages, { role: "user", content: userMessage }];
    setMessages(newMessages);
    setIsLoading(true);

    try {
      // If no active thread (first message scenario without clicking new chat), create one
      let currentThreadId = activeThreadId;

      if (!currentThreadId) {
        const thread = await api.createThread();
        currentThreadId = thread.thread_id;
        setActiveThreadId(currentThreadId);
      }

      // Initialize an empty assistant message for streaming
      // CRITICAL: Initialize with an empty TEXT block so Text is always at Index 0.
      const assistantMessageId = Date.now();
      setMessages(prev => [
        ...prev,
        {
          role: "assistant",
          content: [{ type: 'text', content: '' }],
          id: assistantMessageId,
          isLoading: true
        }
      ]);
      // Stop the global loading spinner
      setIsLoading(false);

      // Stream the response
      await api.sendMessageStream(currentThreadId, userMessage, (chunk) => {
        setMessages(prev => {
          const newMessages = [...prev];
          const lastMsgIndex = newMessages.length - 1;
          const lastMsg = { ...newMessages[lastMsgIndex] }; // Shallow copy

          if (lastMsg.role !== 'assistant' || lastMsg.id !== assistantMessageId) return prev;

          // Shallow copy content array
          if (Array.isArray(lastMsg.content)) {
            lastMsg.content = [...lastMsg.content];
          } else {
            // Fallback if content was string (shouldn't happen with new init, but good for safety)
            lastMsg.content = [{ type: 'text', content: lastMsg.content || "" }];
          }

          // Handle different chunk types
          if (chunk.type === 'token') {
            // Always append to the FIRST block (Index 0), which we reserved for Text.
            if (lastMsg.content.length > 0 && lastMsg.content[0].type === 'text') {
              const textBlock = { ...lastMsg.content[0] };
              textBlock.content += chunk.content;
              lastMsg.content[0] = textBlock;
            } else {
              // Should not happen with correct init, but if Table pushed first?
              // If Table is at 0, we Unshift Text to 0.
              lastMsg.content.unshift({ type: 'text', content: chunk.content });
            }
          }
          /* 
          else if (chunk.type === 'sql') {
               // ... hidden ...
          } 
          */
          else if (chunk.type === 'table') {
            // Push Table to end (After text)
            // Check if table already exists? Assuming one table per response for now or just push
            // We'll push, but the SORT below will fix the position.
            lastMsg.content.push({
              type: 'table',
              content: { columns: chunk.columns, rows: chunk.rows }
            });
          }
          else if (chunk.type === 'chart') {
            // Push Chart to end
            lastMsg.content.push({
              type: 'chart',
              content: {
                html_url: `/charts/${chunk.html}`,
                png_url: `/charts/${chunk.png}`,
                html_filename: chunk.html
              }
            });
          }
          else if (chunk.type === 'suggestions') {
            // Push Suggestions to end
            lastMsg.content.push({ type: 'suggestions', content: chunk.items });
          }
          else if (chunk.type === 'done') {
            lastMsg.isLoading = false;
          }
          else if (chunk.type === 'error') {
            // Graceful Error Handling
            let errorMsg = chunk.content;
            if (errorMsg.includes("Only SELECT/SHOW/DESCRIBE queries are allowed")) {
              errorMsg = "⚠️ Action blocked: This query was flagged as unsafe because it attempts to modify data. I can only execute read-only queries (SELECT) to analyze your data.";
            }

            // Append error to text block
            if (lastMsg.content.length > 0 && lastMsg.content[0].type === 'text') {
              lastMsg.content[0].content += "\n\n" + errorMsg;
            } else {
              lastMsg.content.push({ type: 'text', content: errorMsg });
            }
            lastMsg.isLoading = false;
          }

          // CRITICAL: Force strict order: Text -> Table -> Chart -> Suggestions
          // We sort the array based on defined priority
          const ORDER_MAP = { 'text': 0, 'code': 1, 'table': 2, 'chart': 3, 'suggestions': 4 };
          lastMsg.content.sort((a, b) => {
            const p1 = ORDER_MAP[a.type] !== undefined ? ORDER_MAP[a.type] : 99;
            const p2 = ORDER_MAP[b.type] !== undefined ? ORDER_MAP[b.type] : 99;
            return p1 - p2;
          });

          newMessages[lastMsgIndex] = lastMsg;
          return newMessages;
        });
      });

      // Refresh history list to show new chat title if created
      const threads = await api.getThreads();
      setHistory(threads.map(t => ({ id: t.id, title: t.title })));

    } catch (error) {
      console.error("Failed to send message", error);
      setMessages(prev => [...prev, { role: "assistant", content: "Sorry, I encountered an error. Please try again." }]);
    } finally {
      setIsLoading(false);
    }
  };

  // Handle Delete Chat
  const handleDeleteChat = async (threadId) => {
    if (!confirm("Are you sure you want to delete this chat?")) return;

    // Optimistic UI Update
    setHistory(prev => prev.filter(chat => chat.id !== threadId));

    // If deleting active chat, clear state
    if (activeThreadId === threadId) {
      setActiveThreadId(null);
      setMessages([]);
      api.clearSession();
    }

    try {
      await api.deleteThread(threadId);
    } catch (error) {
      console.error("Failed to delete thread:", error);
      // Revert by reloading history
      const threads = await api.getThreads();
      setHistory(threads.map(t => ({ id: t.id, title: t.title })));
    }
  };

  const handleStopGeneration = async () => {
    if (!activeThreadId) return;

    // Optimistic update
    setIsLoading(false);

    await api.stopGeneration(activeThreadId);
  };

  return (
    <div className="flex h-screen overflow-hidden bg-background font-sans text-foreground">
      {/* Sidebar */}
      <Sidebar
        isOpen={isSidebarOpen}
        onToggle={() => setIsSidebarOpen(!isSidebarOpen)}
        onNewChat={handleNewChat}
        history={history}
        activeChatId={activeThreadId}
        onSelectChat={handleSelectChat}
        onDeleteChat={handleDeleteChat}
      />

      {/* Main Content Area */}
      <main
        className={cn(
          "flex-1 flex flex-col h-full transition-all duration-300 ease-in-out relative",
          isSidebarOpen ? "md:pl-[260px]" : "pl-0"
        )}
      >
        {/* Top Navigation / Toggle (Visible when sidebar is closed) */}
        {!isSidebarOpen && (
          <div className="absolute top-4 left-4 z-40">
            <button
              onClick={() => setIsSidebarOpen(true)}
              className="p-2 rounded-lg text-muted-foreground hover:bg-accent hover:text-accent-foreground transition-colors"
            >
              <PanelLeftOpen className="h-6 w-6" />
            </button>
          </div>
        )}

        {/* Chat Interface */}
        <div className="flex-1 flex flex-col h-full w-full max-w-full relative">
          {/* Header (Optional, mostly clean in ChatGPT) */}
          <div className="absolute top-0 right-0 p-4 z-20">
            {/* Could put User Profile or extra settings here */}
          </div>

          {/* Message List */}
          <div className="h-full w-full">
            <MessageList
              messages={messages}
              isLoading={isLoading}
              setInput={setInput}
              bottomRef={bottomRef}
              onScrollChange={(shouldShow) => setShowScrollBtn(shouldShow)}
            />
          </div>

          {/* Input Area - Fixed Overlay */}
          <div className="absolute bottom-0 w-full z-20 flex flex-col items-center pointer-events-none">
            {/* Scroll Button - Positioned relative to input */}
            <AnimatePresence>
              {showScrollBtn && (
                <motion.button
                  initial={{ opacity: 0, scale: 0.5, y: 10 }}
                  animate={{ opacity: 1, scale: 1, y: 0 }}
                  exit={{ opacity: 0, scale: 0.5, y: 10 }}
                  onClick={scrollToBottom}
                  className="pointer-events-auto mb-4 p-3 rounded-full shadow-xl border z-50 transition-all duration-300 ease-out bg-background/80 backdrop-blur-xl border-border/50 hover:border-[#F79646]/50 text-foreground hover:text-[#365F91] hover:scale-110 hover:shadow-[0_0_15px_rgba(54,95,145,0.3)]"
                >
                  <ArrowDown className="h-5 w-5" />
                </motion.button>
              )}
            </AnimatePresence>

            <div className="w-full pointer-events-auto">
              <MessageInput
                input={input}
                setInput={setInput}
                onSubmit={handleSendMessage}
                isLoading={isLoading}
                onStop={handleStopGeneration}
              />
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
