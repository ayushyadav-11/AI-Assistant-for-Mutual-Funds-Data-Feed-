"use client";

import * as LucideIcons from "lucide-react";
const { SendHorizontal, Mic, Square, Plus, AudioLines } = LucideIcons;
import { cn } from "@/lib/utils";
import { useRef, useEffect, useState } from "react";

export function MessageInput({ input, setInput, onSubmit, isLoading, onStop }) {
    const textareaRef = useRef(null);
    const [isListening, setIsListening] = useState(false);
    const [isTranscribing, setIsTranscribing] = useState(false);
    const mediaRecorderRef = useRef(null);
    const chunksRef = useRef([]);

    // Auto-resize textarea
    useEffect(() => {
        if (textareaRef.current) {
            textareaRef.current.style.height = "inherit";
            const scrollHeight = textareaRef.current.scrollHeight;
            textareaRef.current.style.height = `${Math.min(scrollHeight, 200)}px`;
        }
    }, [input]);

    const handleMicClick = async () => {
        // STOP RECORDING
        if (isListening) {
            mediaRecorderRef.current?.stop();
            setIsListening(false);
            return;
        }

        // START RECORDING
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            const mediaRecorder = new MediaRecorder(stream);
            mediaRecorderRef.current = mediaRecorder;
            chunksRef.current = [];

            mediaRecorder.ondataavailable = (e) => {
                if (e.data.size > 0) {
                    chunksRef.current.push(e.data);
                }
            };

            mediaRecorder.onstop = async () => {
                setIsTranscribing(true);
                const audioBlob = new Blob(chunksRef.current, { type: 'audio/webm' });
                const formData = new FormData();
                formData.append('file', audioBlob, 'recording.webm');

                try {
                    // Use configurable API URL, fallback to localhost
                    const apiBase = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
                    const response = await fetch(`${apiBase}/transcribe`, {
                        method: 'POST',
                        body: formData,
                    });

                    if (!response.ok) {
                        const errorData = await response.json();
                        throw new Error(errorData.detail || 'Transcription failed');
                    }

                    const data = await response.json();
                    if (data.text) {
                        setInput((prev) => (prev ? prev + " " + data.text : data.text));
                    }
                } catch (error) {
                    console.error("Transcription error:", error);
                    alert(`Transcription failed: ${error.message}`);
                } finally {
                    setIsTranscribing(false);
                    // Stop all tracks to release mic
                    stream.getTracks().forEach(track => track.stop());
                }
            };

            mediaRecorder.start();
            setIsListening(true);

        } catch (err) {
            console.error("Mic access error:", err);
            alert("Could not access microphone. Please allow permissions.");
        }
    };

    const handleKeyDown = (e) => {
        if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            onSubmit(e);
        }
    };

    return (
        <div className="w-full max-w-3xl mx-auto px-4 pb-6 pt-2 shrink-0 z-20">
            <div className={cn(
                "relative flex items-end w-full p-2 rounded-[32px] border transition-all duration-300 ease-out",
                "bg-background/80 backdrop-blur-xl shadow-lg hover:shadow-xl",
                "border-border/50 hover:border-[#F79646]/50",
                "focus-within:ring-2 focus-within:ring-[#365F91]/20 focus-within:border-[#365F91] focus-within:bg-background"
            )}>

                {/* Textarea - Added padding-left to compensate for removed button */}
                <textarea
                    ref={textareaRef}
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    onKeyDown={handleKeyDown}
                    placeholder={isListening ? "Listening..." : isTranscribing ? "Transcribing..." : "Ask anything"}
                    rows={1}
                    className="w-full py-2.5 pl-4 max-h-[200px] bg-transparent border-none focus:ring-0 resize-none text-base text-foreground placeholder:text-muted-foreground overflow-y-auto scrollbar-thin scrollbar-thumb-gray-300 outline-none"
                    disabled={isLoading}
                    style={{ minHeight: '44px' }}
                />

                {/* Right Actions */}
                <div className="flex items-center gap-1 mr-1 mb-1 shrink-0">
                    {isLoading ? (
                        <button
                            onClick={onStop}
                            className="p-2 rounded-full bg-destructive text-destructive-foreground hover:bg-destructive/90 transition-all flex items-center justify-center h-9 w-9 animate-pulse"
                            title="Stop generation"
                        >
                            <Square className="h-4 w-4 fill-current" />
                        </button>
                    ) : input.trim() ? (
                        <button
                            onClick={onSubmit}
                            className="p-2 rounded-full bg-[#365F91] text-white hover:bg-[#F79646] hover:scale-105 hover:shadow-[0_0_10px_rgba(247,150,70,0.5)] transition-all flex items-center justify-center h-9 w-9 shadow-md duration-300"
                        >
                            <SendHorizontal className="h-4 w-4" />
                        </button>
                    ) : (
                        <button
                            onClick={handleMicClick}
                            className={cn(
                                "p-2 transition-all duration-300 rounded-full h-10 w-10 flex items-center justify-center",
                                isListening
                                    ? "text-red-500 bg-red-100 animate-pulse ring-2 ring-red-400/50 scale-110"
                                    : "text-muted-foreground hover:text-[#365F91] hover:bg-accent"
                            )}
                            title="Speak your query"
                        >
                            <Mic className={cn("h-5 w-5", isListening && "fill-current")} />
                        </button>
                    )}
                </div>
            </div>

            <style jsx>{`
                textarea:focus {
                    outline: none;
                    box-shadow: none;
                }
            `}</style>
        </div>
    );
}
