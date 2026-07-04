"use client";

import { useState, useRef, useEffect, FormEvent } from "react";
import ChatMessage, { type Message } from "@/components/ChatMessage";
import TypingIndicator from "@/components/TypingIndicator";
import AssistIcon from "@/components/AssistIcon";
import { useTheme } from "@/components/ThemeProvider";

const EXAMPLES = [
  "What do I do if a resident is locked out at 2am?",
  "How should I handle a noise complaint?",
  "What are my responsibilities during a medical emergency?",
  "Who do I contact for an after-hours facilities issue?",
];

function SunIcon() {
  return (
    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <circle cx="12" cy="12" r="5" strokeWidth="2" />
      <path strokeLinecap="round" strokeWidth="2"
        d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42" />
    </svg>
  );
}

function MoonIcon() {
  return (
    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2"
        d="M21 12.79A9 9 0 1111.21 3a7 7 0 009.79 9.79z" />
    </svg>
  );
}

function SendIcon() {
  return (
    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
        d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
    </svg>
  );
}

export default function Home() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);
  const { theme, toggle } = useTheme();

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  async function send(question: string) {
    if (!question.trim() || loading) return;

    const userMsg: Message = { role: "user", content: question };
    const next = [...messages, userMsg];
    setMessages(next);
    setInput("");
    setLoading(true);

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: question, history: messages }),
      });

      const data = await res.json();
      const assistantMsg: Message = {
        role: "assistant",
        content: res.ok
          ? data.answer
          : `Error: ${data.error ?? "Something went wrong."}`,
        sources: res.ok ? (data.sources ?? []) : [],
      };
      setMessages([...next, assistantMsg]);
    } catch {
      setMessages([
        ...next,
        { role: "assistant", content: "Network error — make sure the backend is running." },
      ]);
    } finally {
      setLoading(false);
    }
  }

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    send(input);
  }

  return (
    <div className="flex flex-col h-screen bg-slate-50 dark:bg-[#0a0f1a] transition-colors duration-300">
      {/* Header */}
      <header className="bg-[#1e293b] text-white px-6 py-4 shadow-lg shrink-0">
        <div className="max-w-3xl mx-auto flex items-center gap-3">
          <AssistIcon size={40} className="shrink-0" />
          <div className="flex-1">
            <h1 className="text-lg font-bold leading-tight tracking-tight">Assist²</h1>
            <p className="text-slate-400 text-xs font-medium">UMD Resident Assistant Guide</p>
          </div>
          <button
            onClick={toggle}
            aria-label="Toggle dark mode"
            className="p-2 rounded-full text-slate-400 hover:text-white hover:bg-slate-700 transition-all duration-200"
          >
            {theme === "dark" ? <SunIcon /> : <MoonIcon />}
          </button>
        </div>
      </header>

      {/* Message area */}
      <main className="flex-1 overflow-y-auto px-4 py-6">
        <div className="max-w-3xl mx-auto flex flex-col gap-4">
          {messages.length === 0 && (
            <div className="flex flex-col items-center gap-6 mt-10 text-center animate-fade-in">
              <AssistIcon size={64} />
              <div>
                <h2 className="text-2xl font-bold text-slate-800 dark:text-slate-100 tracking-tight">
                  Hello, RA!
                </h2>
                <p className="text-slate-500 dark:text-slate-400 mt-1 text-sm max-w-sm font-medium">
                  Ask me anything about your duties. I only answer from the official RA Duty Manual.
                </p>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 w-full max-w-lg mt-2">
                {EXAMPLES.map((ex) => (
                  <button
                    key={ex}
                    onClick={() => send(ex)}
                    className="hover-lift text-left text-sm bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-4 py-3 text-slate-600 dark:text-slate-300 hover:border-indigo-400 hover:text-indigo-600 dark:hover:border-indigo-500 dark:hover:text-indigo-400 transition-colors duration-200 shadow-sm font-medium"
                  >
                    {ex}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((msg, i) => (
            <ChatMessage key={i} msg={msg} />
          ))}

          {loading && <TypingIndicator />}

          <div ref={bottomRef} />
        </div>
      </main>

      {/* Input bar */}
      <footer className="bg-white dark:bg-slate-900 border-t border-slate-200 dark:border-slate-700 px-4 py-4 shrink-0 transition-colors duration-300">
        <form onSubmit={handleSubmit} className="max-w-3xl mx-auto flex gap-3">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about your RA duties…"
            disabled={loading}
            className="flex-1 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 text-slate-900 dark:text-slate-100 placeholder-slate-400 dark:placeholder-slate-500 px-4 py-3 text-sm outline-none focus:border-indigo-400 focus:ring-2 focus:ring-indigo-100 dark:focus:ring-indigo-900 disabled:bg-slate-50 dark:disabled:bg-slate-900 transition-all duration-200 font-medium"
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="bg-indigo-500 text-white px-5 py-3 rounded-xl text-sm font-semibold hover:bg-indigo-600 disabled:opacity-40 disabled:cursor-not-allowed transition-all duration-200 hover:shadow-md hover:shadow-indigo-200 dark:hover:shadow-indigo-900 active:scale-95 flex items-center gap-2"
          >
            <SendIcon />
            Send
          </button>
        </form>
        <p className="text-center text-xs text-slate-400 dark:text-slate-600 mt-2 font-medium">
          Answers sourced from the RA Duty Manual · University of Maryland
        </p>
      </footer>
    </div>
  );
}
