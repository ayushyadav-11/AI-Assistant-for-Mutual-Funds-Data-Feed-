"use client";

import * as LucideIcons from "lucide-react";
const { MessageSquare, Plus, PanelLeftClose, Sun, Moon, Trash2 } = LucideIcons;
import { cn } from "@/lib/utils";
import { useTheme } from "next-themes";
import { useEffect, useState } from "react";

export function Sidebar({
    isOpen,
    onToggle,
    onNewChat,
    history = [],
    activeChatId,
    onSelectChat,
    onDeleteChat
}) {
    const { theme, setTheme } = useTheme();
    const [mounted, setMounted] = useState(false);
    const [searchQuery, setSearchQuery] = useState("");

    // Avoid hydration mismatch
    useEffect(() => {
        setMounted(true);
    }, []);

    if (!isOpen) {
        return null;
    }

    // Filter history based on search query
    const filteredHistory = history.filter(chat =>
        (chat.title || "New Conversation").toLowerCase().includes(searchQuery.toLowerCase())
    );

    return (
        <div className={cn(
            "fixed inset-y-0 left-0 z-50 flex w-[260px] flex-col",
            "bg-secondary/50 dark:bg-black/40 backdrop-blur-xl border-r border-border",
            "transition-all duration-300 ease-in-out",
            "shadow-xl"
        )}>
            {/* Branding Header */}
            <div className="flex items-center gap-3 px-4 pt-6 pb-2">
                <div className="relative h-12 w-12 shrink-0 overflow-hidden rounded-lg">
                    <img
                        src="/Picture1.png"
                        alt="Neo Brain"
                        className="h-full w-full object-contain"
                    />
                </div>
                <h1 className="text-xl font-bold tracking-tight">
                    <span style={{ color: '#365F91' }}>Neo</span>
                    <span style={{ color: '#F79646' }}>Brain</span>
                </h1>
            </div>

            {/* Header with New Chat and Toggle */}
            <div className="flex flex-col gap-3 p-3.5 pt-2">
                <div className="flex items-center justify-between">
                    <button
                        onClick={onNewChat}
                        className={cn(
                            "group flex-1 flex items-center gap-2 rounded-full border border-border bg-background px-3 py-2 text-sm font-medium shadow-sm",
                            "transition-all duration-300 ease-out",
                            "hover:scale-105 hover:text-[#365F91] hover:border-[#F79646]",
                            "hover:shadow-[0_0_15px_rgba(247,150,70,0.5),0_0_5px_rgba(54,95,145,0.5)]",
                            "active:scale-95"
                        )}
                    >
                        <Plus className="h-4 w-4 transition-transform duration-500 ease-in-out group-hover:rotate-180" suppressHydrationWarning />
                        <span>New Chat</span>
                    </button>

                    <button
                        onClick={onToggle}
                        className="ml-2 rounded-lg p-2 text-muted-foreground hover:bg-accent hover:text-accent-foreground transition-colors"
                        title="Close Sidebar"
                    >
                        <PanelLeftClose className="h-5 w-5" suppressHydrationWarning />
                    </button>
                </div>

                {/* Search Input */}
                <div className="relative group">
                    <LucideIcons.Search className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground transition-colors group-focus-within:text-[#365F91]" />
                    <input
                        type="text"
                        placeholder="Search chats..."
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                        className={cn(
                            "w-full rounded-full border border-border bg-background/50 py-2 pl-10 pr-4 text-sm",
                            "placeholder:text-muted-foreground transition-all duration-300 ease-in-out",
                            "focus:outline-none focus:ring-2 focus:ring-[#365F91]/20 focus:border-[#365F91] focus:bg-background",
                            "hover:border-[#F79646]/50 hover:bg-background/80"
                        )}
                    />
                </div>
            </div>

            {/* Chat History List */}
            <div className="flex-1 overflow-y-auto px-3 py-2 scrollbar-thin scrollbar-thumb-muted scrollbar-track-transparent">
                <div className="mb-2 px-2 text-xs font-semibold text-muted-foreground uppercase tracking-wider">
                    {searchQuery ? 'Search Results' : 'Previous Chats'}
                </div>

                <div className="space-y-1">
                    {filteredHistory.length === 0 ? (
                        <div className="text-sm text-muted-foreground px-2 py-4 text-center italic">
                            {searchQuery ? "No matching chats found" : "No previous chats"}
                        </div>
                    ) : (
                        filteredHistory.map((chat) => (
                            <div
                                key={chat.id}
                                className={cn(
                                    "group flex w-full items-center gap-2 rounded-lg px-2 py-2 text-sm text-foreground transition-colors hover:bg-accent hover:text-accent-foreground",
                                    activeChatId === chat.id && "bg-accent/80 text-accent-foreground font-medium"
                                )}
                            >
                                <button
                                    onClick={() => onSelectChat(chat.id)}
                                    className="flex-1 flex items-center gap-2 overflow-hidden text-left"
                                >
                                    <MessageSquare className="h-4 w-4 shrink-0 text-muted-foreground" suppressHydrationWarning />
                                    <span className="truncate">
                                        {chat.title || "New Conversation"}
                                    </span>
                                </button>

                                <button
                                    onClick={(e) => {
                                        e.stopPropagation();
                                        if (onDeleteChat) onDeleteChat(chat.id);
                                    }}
                                    className="opacity-0 group-hover:opacity-100 p-1 rounded-md hover:bg-destructive/10 hover:text-destructive transition-all"
                                    title="Delete chat"
                                >
                                    <Trash2 className="h-4 w-4" suppressHydrationWarning />
                                </button>
                            </div>
                        ))
                    )}
                </div>
            </div>

            {/* Footer with Theme Toggle */}
            <div className="border-t border-border p-3.5">
                {mounted && (
                    <button
                        onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
                        className="flex w-full items-center gap-2 rounded-lg px-2 py-2 text-sm font-medium text-foreground hover:bg-accent hover:text-accent-foreground transition-colors"
                    >
                        {theme === "dark" ? (
                            <>
                                <Sun className="h-4 w-4" />
                                <span suppressHydrationWarning>Light Mode</span>
                            </>
                        ) : (
                            <>
                                <Moon className="h-4 w-4" />
                                <span suppressHydrationWarning>Dark Mode</span>
                            </>
                        )}
                    </button>
                )}
            </div>
        </div>
    );
}
