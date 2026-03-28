"use client";

import { motion, AnimatePresence } from "framer-motion";
import { cn } from "@/lib/utils";
import * as LucideIcons from "lucide-react";
const { Bot, User, Sparkles, Copy, Check, Download, ArrowRight, ArrowDown, FileSpreadsheet } = LucideIcons;
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism';
import { useEffect, useRef, useState } from "react";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export function MessageList({ messages, isLoading, setInput, bottomRef, onScrollChange }) {
    const scrollContainerRef = useRef(null);

    // Auto-scroll logic is now handled by parent or via the passed bottomRef
    // We still trigger it here on messages change for convenience if ref is passed
    useEffect(() => {
        if (bottomRef?.current) {
            bottomRef.current.scrollIntoView({ behavior: "smooth" });
        }
    }, [messages, isLoading, bottomRef]);

    const handleScroll = (e) => {
        const { scrollTop, scrollHeight, clientHeight } = e.target;
        const isBottom = scrollHeight - scrollTop - clientHeight < 200;
        if (onScrollChange) {
            onScrollChange(!isBottom);
        }
    };

    return (
        <div className="relative flex-1 h-full min-h-0">
            <div
                ref={scrollContainerRef}
                onScroll={handleScroll}
                className="absolute inset-0 overflow-y-auto p-4 pb-40 space-y-6 scrollbar-thin scrollbar-thumb-muted scrollbar-track-transparent scroll-smooth"
            >
                {messages.length === 0 ? (
                    <div className="h-full flex flex-col items-center justify-center text-center p-8 space-y-4 opacity-0 animate-[fadeIn_0.5s_ease-in_forwards]" style={{ animationFillMode: 'forwards', opacity: 1 }}>
                        <div className="bg-secondary/50 p-4 rounded-full mb-4 ring-1 ring-border shadow-sm">
                            <Sparkles className="h-8 w-8 text-primary" suppressHydrationWarning />
                        </div>
                        <h2 className="text-2xl font-bold tracking-tight">How can I help you today?</h2>
                        <p className="text-muted-foreground max-w-md">
                            Ask me questions about your database! I can query data, generate charts, and provide insights.
                        </p>
                    </div>
                ) : (
                    <>
                        {messages.map((message, index) => (
                            <motion.div
                                key={index}
                                initial={{ opacity: 0, y: 10 }}
                                animate={{ opacity: 1, y: 0 }}
                                transition={{ duration: 0.3 }}
                                className={cn(
                                    "flex gap-4 max-w-5xl mx-auto w-full",
                                    message.role === "user" ? "justify-end" : "justify-start"
                                )}
                            >
                                {/* AI Avatar */}
                                {message.role !== "user" && (
                                    <>
                                        {message.isLoading ? (
                                            <div className="relative w-10 h-10 shrink-0 flex items-center justify-center">
                                                {/* Glow Layer (Blur) */}
                                                <div
                                                    className="absolute inset-[-4px] rounded-full animate-spin bg-[conic-gradient(from_0deg,#365F91,#F79646,#365F91)] blur-md opacity-60"
                                                    style={{ animationDuration: '3s' }}
                                                ></div>

                                                {/* Sharp Ring Layer */}
                                                <div
                                                    className="absolute inset-[-1px] rounded-full animate-spin bg-[conic-gradient(from_0deg,#365F91,#F79646,#365F91)]"
                                                    style={{ animationDuration: '3s' }}
                                                ></div>

                                                {/* Avatar Container (Mask) */}
                                                <div className="absolute inset-[2px] rounded-full bg-white flex items-center justify-center overflow-hidden z-10 shadow-sm">
                                                    <img
                                                        src="/Picture1.png"
                                                        alt="Sura Agent"
                                                        className="h-full w-full object-contain p-1"
                                                    />
                                                </div>
                                            </div>
                                        ) : (
                                            <div
                                                className={cn(
                                                    "w-10 h-10 rounded-full flex items-center justify-center shrink-0 border shadow-sm overflow-hidden",
                                                    "bg-white text-primary-foreground border-border"
                                                )}
                                            >
                                                <img
                                                    src="/Picture1.png"
                                                    alt="Sura Agent"
                                                    className="h-full w-full object-contain"
                                                />
                                            </div>
                                        )}
                                    </>
                                )}

                                {/* Bubble */}
                                <div
                                    className={cn(
                                        "flex flex-col gap-1 min-w-0 max-w-[85%]",
                                        message.role === "user" ? "items-end" : "items-start"
                                    )}
                                >
                                    <div className="font-semibold text-xs text-muted-foreground mb-1">
                                        {message.role === "user" ? "You" : "Sura Agent"}
                                    </div>
                                    <div
                                        className={cn(
                                            "text-sm leading-relaxed",
                                            message.role === "user"
                                                ? "rounded-2xl px-5 py-3.5 shadow-sm overflow-hidden bg-secondary text-secondary-foreground dark:bg-[#2f2f2f] dark:text-white rounded-tr-none"
                                                : "w-full text-foreground"
                                        )}
                                    >
                                        {message.role === "user" ? (
                                            <p className="whitespace-pre-wrap">{message.content}</p>
                                        ) : (
                                            <>
                                                {/* Loading Placeholder: Show only when loading AND content is effectively empty */}
                                                {message.isLoading && (
                                                    (!message.content ||
                                                        message.content === "" ||
                                                        (Array.isArray(message.content) && message.content.length === 1 && message.content[0].type === 'text' && message.content[0].content === "")
                                                    )
                                                ) && (
                                                        <div className="flex items-center gap-2 text-muted-foreground/80 animate-pulsate text-sm py-1">
                                                            <Sparkles className="w-4 h-4 text-blue-500" />
                                                            <span className="bg-gradient-to-r from-blue-600 to-orange-500 bg-clip-text text-transparent font-medium">
                                                                Generating response...
                                                            </span>
                                                        </div>
                                                    )}
                                                <StructuredContent content={message.content} setInput={setInput} />
                                            </>
                                        )}
                                    </div>
                                </div>

                                {/* User Avatar */}
                                {message.role === "user" && (
                                    <div
                                        className={cn(
                                            "w-8 h-8 rounded-full flex items-center justify-center shrink-0 border shadow-sm",
                                            "bg-secondary text-secondary-foreground border-border"
                                        )}
                                    >
                                        <User className="h-5 w-5" suppressHydrationWarning />
                                    </div>
                                )}
                            </motion.div>
                        ))}
                    </>
                )}

                {isLoading && (
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        className="flex gap-4 max-w-5xl mx-auto w-full justify-start"
                    >
                        <div className="relative w-10 h-10 shrink-0">
                            {/* Spinning Loading Ring */}
                            <div className="absolute inset-[-4px] rounded-full animate-spin bg-[conic-gradient(from_0deg,#365F91,#F79646,#365F91)]" style={{ animationDuration: '2s' }}></div>

                            {/* White background to mask inner part of ring (optional, or just sit on top) */}
                            {/* Actually, better to make the avatar sit on top of the spinner with a small margin */}

                            <div className="absolute inset-[2px] rounded-full bg-white flex items-center justify-center overflow-hidden border border-border/20 z-10">
                                <img
                                    src="/Picture1.png"
                                    alt="Sura Agent"
                                    className="h-full w-full object-contain p-0.5"
                                />
                            </div>
                        </div>
                        <div className="flex flex-col gap-1">
                            <div className="font-semibold text-xs text-muted-foreground mb-1">Sura Agent</div>
                            <div className="bg-card text-card-foreground border border-border/50 rounded-2xl rounded-tl-none px-4 py-3 shadow-sm h-10 flex items-center gap-1">
                                <span className="w-1.5 h-1.5 bg-primary/60 rounded-full animate-bounce [animation-delay:-0.3s]"></span>
                                <span className="w-1.5 h-1.5 bg-primary/60 rounded-full animate-bounce [animation-delay:-0.15s]"></span>
                                <span className="w-1.5 h-1.5 bg-primary/60 rounded-full animate-bounce"></span>
                            </div>
                        </div>
                    </motion.div>
                )}

                {/* Spacer and ref for auto-scrolling */}
                <div ref={bottomRef} className="h-4" />
            </div>
        </div>
    );
}

// Component to render structured content blocks
function StructuredContent({ content, setInput }) {
    // Handle both array of blocks (structured) and string (fallback)
    if (typeof content === 'string') {
        return (
            <div className="prose dark:prose-invert prose-sm max-w-none break-words leading-7">
                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                    {content}
                </ReactMarkdown>
            </div>
        );
    }

    if (!Array.isArray(content)) {
        return <p>Invalid content format</p>;
    }

    // Extract follow-up questions from the last text block
    let followUpQuestions = [];
    const processedContent = content.map((block, index) => {
        if (block.type === 'text' && index === content.length - 1) {
            // Only check the last text block for follow-up questions
            const followUpMatch = block.content.match(/\*\*You might also want to ask:\*\*([\s\S]*?)$/);
            if (followUpMatch) {
                // Extract questions
                const questionsText = followUpMatch[1];
                const questionMatches = questionsText.match(/^[\s]*-\s*(.+)$/gm);
                if (questionMatches) {
                    followUpQuestions = questionMatches.map(q => q.replace(/^[\s]*-\s*/, '').trim());
                }
                // Return block with questions removed
                return {
                    ...block,
                    content: block.content.substring(0, followUpMatch.index).trim()
                };
            }
        }
        return block;
    });

    return (
        <div className="space-y-4 w-full">
            {processedContent.map((block, index) => (
                <ContentBlock key={index} block={block} setInput={setInput} />
            ))}
            {/* Follow-up Questions at the end */}
            {followUpQuestions.length > 0 && (
                <FollowUpQuestions questions={followUpQuestions} />
            )}
        </div>
    );
}

// Component to render individual content blocks
function ContentBlock({ block, setInput }) {
    switch (block.type) {
        case 'text':
            return (
                <div className="prose dark:prose-invert prose-sm max-w-none break-words leading-7 text-foreground">
                    <ReactMarkdown
                        remarkPlugins={[remarkGfm]}
                        components={{
                            p: ({ node, ...props }) => <p className="mb-2 last:mb-0" {...props} />,
                            ul: ({ node, ...props }) => <ul className="list-disc list-inside space-y-1 my-2" {...props} />,
                            ol: ({ node, ...props }) => <ol className="list-decimal list-inside space-y-1 my-2" {...props} />,
                            li: ({ node, ...props }) => <li className="text-foreground" {...props} />,
                        }}
                    >
                        {block.content}
                    </ReactMarkdown>
                </div>
            );

        case 'table':
            return <TableBlock data={block.content} />;

        case 'chart':
            return <ChartBlock data={block.content} />;

        case 'suggestions':
            return <SuggestionBlock data={block.content} setInput={setInput} />;

        case 'error':
            return (
                <div className="bg-red-50 dark:bg-red-950/30 border-2 border-red-300 dark:border-red-800 rounded-xl p-5 text-red-800 dark:text-red-200 shadow-lg">
                    <div className="flex items-start gap-3">
                        <span className="text-2xl">⚠️</span>
                        <div>
                            <p className="font-bold text-base mb-1">Error</p>
                            <p className="text-sm leading-relaxed">{block.content}</p>
                        </div>
                    </div>
                </div>
            );

        default:
            return <p className="text-muted-foreground">Unknown content type: {block.type}</p>;
    }
}

// Follow-up Questions component
function FollowUpQuestions({ questions }) {
    return (
        <div className="mt-4 p-4 bg-blue-50 dark:bg-blue-950/20 rounded-xl border border-blue-200 dark:border-blue-800/30 shadow-sm">
            <div className="flex items-center gap-2 mb-3">
                <Sparkles className="h-4 w-4 text-blue-600 dark:text-blue-400" suppressHydrationWarning />
                <h4 className="text-sm font-semibold text-gray-900 dark:text-gray-100">You might also want to ask:</h4>
            </div>
            <ul className="space-y-2">
                {questions.map((question, idx) => (
                    <li
                        key={idx}
                        className="flex items-start gap-2 text-sm text-gray-700 dark:text-gray-300 hover:text-blue-600 dark:hover:text-blue-400 transition-colors cursor-pointer group"
                    >
                        <span className="text-blue-600 dark:text-blue-400 mt-0.5 group-hover:scale-110 transition-transform">•</span>
                        <span className="flex-1">{question}</span>
                    </li>
                ))}
            </ul>
        </div>
    );
}

// Table rendering component
function TableBlock({ data }) {
    const { columns, rows } = data;

    const handleExport = () => {
        if (!rows || rows.length === 0) return;

        // Create CSV content
        const headers = columns.join(',');
        const csvRows = rows.map(row =>
            columns.map(col => {
                const val = row[col];
                // Handle strings with commas by quoting
                const str = val === null || val === undefined ? '' : String(val);
                return str.includes(',') ? `"${str}"` : str;
            }).join(',')
        );
        const csvContent = [headers, ...csvRows].join('\n');

        // Create download link
        const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.setAttribute('href', url);
        link.setAttribute('download', 'table_data.csv');
        link.style.visibility = 'hidden';
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    };

    const getColumnUnit = (colName) => {
        const lowerCol = colName.toLowerCase();
        if (lowerCol.includes('nav') || lowerCol.includes('aum') || lowerCol.includes('price') || lowerCol.includes('amount') || lowerCol.includes('value')) return ' (₹)';
        if (lowerCol.includes('return') || lowerCol.includes('growth') || lowerCol.includes('yield') || lowerCol.includes('percent')) return ' (%)';
        return '';
    };

    const formatCellValue = (val, colName) => {
        if (val === null || val === undefined) return <span className="text-muted-foreground italic">N/A</span>;

        let numVal = val;
        // Robust string-to-number conversion
        if (typeof val === 'string' && !isNaN(val) && val.trim() !== '') {
            numVal = Number(val);
        }

        // Return original if not a valid number
        if (typeof numVal !== 'number') return String(val);

        const lowerCol = colName.toLowerCase();
        const unit = getColumnUnit(colName);

        if (unit.includes('₹')) return `₹${numVal.toLocaleString('en-IN')}`;
        if (unit.includes('%')) return `${numVal.toLocaleString('en-IN')}%`;

        // Exclude Year, Codes, and IDs from formatting
        if (lowerCol.includes('year') ||
            lowerCol.includes('code') ||
            lowerCol === 'id' ||
            lowerCol.endsWith('_id')) {
            return String(numVal);
        }

        return numVal.toLocaleString('en-IN');
    };

    return (
        <div className="my-6 w-full rounded-2xl border border-border/40 overflow-hidden bg-card shadow-sm">
            <div className="overflow-x-auto">
                <table className="min-w-full text-left text-sm">
                    <thead>
                        <tr className="border-b border-border/40 bg-gradient-to-r from-[#365F91]/50 to-[#F79646]/50">
                            {columns.map((col, idx) => (
                                <th
                                    key={idx}
                                    className="px-6 py-4 font-semibold text-foreground"
                                >
                                    {col}{getColumnUnit(col)}
                                </th>
                            ))}
                        </tr>
                    </thead>
                    <tbody className="divide-y divide-border/20">
                        {rows.map((row, rowIdx) => (
                            <tr
                                key={rowIdx}
                                className="hover:bg-muted/30 transition-colors"
                            >
                                {columns.map((col, colIdx) => (
                                    <td
                                        key={colIdx}
                                        className="px-6 py-3.5 text-foreground/90 whitespace-nowrap"
                                    >
                                        {formatCellValue(row[col], col)}
                                    </td>
                                ))}
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>

            {/* Footer with Actions */}
            <div className="bg-muted/20 px-4 py-3 border-t border-border/40 flex items-center justify-between">
                <p className="text-xs text-muted-foreground font-medium">
                    {rows.length} {rows.length === 1 ? 'result' : 'results'} found
                </p>
                <button
                    onClick={handleExport}
                    className="flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-medium text-foreground hover:bg-muted transition-colors border border-transparent hover:border-border"
                    title="Download as CSV"
                >
                    <FileSpreadsheet className="h-4 w-4" />
                    <span>Export Table</span>
                </button>
            </div>
        </div>
    );
}

// Chart rendering component
function ChartBlock({ data }) {
    const { html_url, png_url, png_filename } = data;
    const [isExpanded, setIsExpanded] = useState(false);

    return (
        <div className="my-6 w-full space-y-4">
            {/* Chart Title */}
            <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-foreground">📊 Interactive Visualization</h3>
                <button
                    onClick={() => setIsExpanded(!isExpanded)}
                    className="text-xs text-primary hover:text-primary/80 transition-colors"
                >
                    {isExpanded ? 'Collapse' : 'Expand'}
                </button>
            </div>

            {/* Interactive HTML Chart - Full Size, No Scrollbars */}
            <div className="rounded-xl border-2 border-border/50 shadow-2xl overflow-hidden bg-white dark:bg-card">
                <iframe
                    src={`${API_BASE_URL}${html_url}`}
                    className={cn(
                        "w-full border-none",
                        isExpanded ? "h-[900px]" : "h-[700px]"
                    )}
                    title="Interactive Chart"
                    scrolling="no"
                    style={{
                        colorScheme: 'normal',
                        overflow: 'hidden'
                    }}
                />
            </div>

            {/* Download PNG Button */}
            <div className="flex justify-center gap-3">
                <a
                    href={`${API_BASE_URL}${png_url}`}
                    download={png_filename}
                    className="inline-flex items-center gap-2 px-5 py-2.5 bg-gradient-to-r from-primary to-primary/80 text-primary-foreground rounded-lg hover:shadow-lg hover:scale-105 transition-all duration-200 font-medium text-sm"
                >
                    <Download className="h-4 w-4" suppressHydrationWarning />
                    Download High-Res PNG
                </a>
                <a
                    href={`${API_BASE_URL}${html_url}`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-2 px-5 py-2.5 bg-secondary text-secondary-foreground rounded-lg hover:bg-secondary/80 transition-all duration-200 font-medium text-sm border border-border"
                >
                    Open in New Tab
                </a>
            </div>
        </div>
    );
}

function CodeBlock({ language, value }) {
    const [copied, setCopied] = useState(false);

    const handleCopy = () => {
        navigator.clipboard.writeText(value);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
    };

    return (
        <div className="relative group rounded-lg overflow-hidden my-4 border border-border">
            <div className="flex items-center justify-between px-4 py-2 bg-muted/50 border-b border-border text-xs text-muted-foreground">
                <span className="font-mono">{language}</span>
                <button
                    onClick={handleCopy}
                    className="flex items-center gap-1 hover:text-foreground transition-colors"
                    title="Copy code"
                >
                    {copied ? <Check className="h-3 w-3 text-green-500" suppressHydrationWarning /> : <Copy className="h-3 w-3" suppressHydrationWarning />}
                    <span>{copied ? "Copied!" : "Copy"}</span>
                </button>
            </div>
            <SyntaxHighlighter
                language={language}
                style={vscDarkPlus}
                customStyle={{ margin: 0, border: 'none', background: 'var(--background)', fontSize: '0.9em' }}
                showLineNumbers={true}
            >
                {value}
            </SyntaxHighlighter>
        </div>
    );
}

// Suggestion Block Component
function SuggestionBlock({ data, setInput }) {
    if (!data || data.length === 0) return null;

    return (
        <div className="flex flex-wrap gap-2 my-2 animate-[fadeIn_0.3s_ease-in]">
            {data.map((suggestion, idx) => (
                <button
                    key={idx}
                    onClick={() => setInput(suggestion.question || suggestion.query)}
                    className="group flex items-center gap-2 rounded-full border border-border bg-background px-4 py-2 text-sm font-medium shadow-sm transition-all duration-300 ease-out hover:scale-105 hover:text-[#365F91] hover:border-[#F79646] hover:shadow-[0_0_15px_rgba(247,150,70,0.5),0_0_5px_rgba(54,95,145,0.5)] active:scale-95 text-left"
                    title={suggestion.question || suggestion.query}
                >
                    <span>{suggestion.title}</span>
                    <ArrowRight className="h-3 w-3 opacity-50 group-hover:opacity-100 group-hover:translate-x-0.5 transition-all" />
                </button>
            ))}
        </div>
    );
}
