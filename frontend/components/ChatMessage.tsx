"use client";

import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

export type Source = {
  heading: string;
  pages: string;
  excerpt: string;
};

export type Message = {
  role: "user" | "assistant";
  content: string;
  sources?: Source[];
};

export default function ChatMessage({ msg }: { msg: Message }) {
  const isUser = msg.role === "user";
  const [sourcesOpen, setSourcesOpen] = useState(false);
  const hasSources = !isUser && msg.sources && msg.sources.length > 0;

  return (
    <div className={`flex animate-slide-up ${isUser ? "justify-end" : "justify-start"}`}>
      {!isUser && (
        <div className="w-8 h-8 rounded-full bg-indigo-500 flex items-center justify-center text-white text-[10px] font-bold shrink-0 mr-2 mt-1 select-none">
          A²
        </div>
      )}

      <div className="max-w-[75%] flex flex-col gap-1">
        <div
          className={`rounded-2xl px-4 py-3 text-sm leading-relaxed transition-shadow duration-200 ${
            isUser
              ? "bg-indigo-500 text-white rounded-br-sm hover:shadow-md hover:shadow-indigo-200 dark:hover:shadow-indigo-900"
              : "bg-white dark:bg-slate-800 text-slate-800 dark:text-slate-100 border border-slate-200 dark:border-slate-700 rounded-bl-sm shadow-sm hover:shadow-md"
          }`}
        >
          {isUser ? (
            msg.content
          ) : (
            <div className="prose-sm">
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                components={{
                  p: ({ children }) => <p className="mb-2 last:mb-0">{children}</p>,
                  ul: ({ children }) => (
                    <ul className="list-disc list-outside pl-4 mb-2 space-y-1">{children}</ul>
                  ),
                  ol: ({ children }) => (
                    <ol className="list-decimal list-outside pl-4 mb-2 space-y-1">{children}</ol>
                  ),
                  li: ({ children }) => <li className="leading-relaxed">{children}</li>,
                  strong: ({ children }) => <strong className="font-semibold">{children}</strong>,
                  em: ({ children }) => <em className="italic">{children}</em>,
                  code: ({ children }) => (
                    <code className="bg-slate-100 dark:bg-slate-700 px-1 py-0.5 rounded text-xs font-mono">
                      {children}
                    </code>
                  ),
                  pre: ({ children }) => (
                    <pre className="bg-slate-100 dark:bg-slate-700 rounded-lg p-3 overflow-x-auto text-xs font-mono mb-2">
                      {children}
                    </pre>
                  ),
                  h1: ({ children }) => <h1 className="text-base font-bold mb-2 mt-1">{children}</h1>,
                  h2: ({ children }) => <h2 className="text-sm font-bold mb-1 mt-1">{children}</h2>,
                  h3: ({ children }) => <h3 className="text-sm font-semibold mb-1 mt-1">{children}</h3>,
                  blockquote: ({ children }) => (
                    <blockquote className="border-l-2 border-indigo-400 pl-3 italic text-slate-500 dark:text-slate-400 mb-2">
                      {children}
                    </blockquote>
                  ),
                  hr: () => <hr className="border-slate-200 dark:border-slate-700 my-2" />,
                }}
              >
                {msg.content}
              </ReactMarkdown>
            </div>
          )}
        </div>

        {hasSources && (
          <div className="ml-1">
            <button
              onClick={() => setSourcesOpen((o) => !o)}
              className="flex items-center gap-1 text-xs text-slate-400 hover:text-indigo-500 transition-colors duration-150"
            >
              <svg
                className={`w-3 h-3 transition-transform duration-200 ${sourcesOpen ? "rotate-90" : ""}`}
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
              </svg>
              {sourcesOpen ? "Hide" : "Show"} {msg.sources!.length} source
              {msg.sources!.length !== 1 ? "s" : ""}
            </button>

            {sourcesOpen && (
              <div className="mt-2 flex flex-col gap-2 animate-fade-in">
                {msg.sources!.map((src, i) => (
                  <div
                    key={i}
                    className="bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2 shadow-sm hover:border-indigo-300 dark:hover:border-indigo-600 transition-colors duration-150"
                  >
                    <div className="flex items-start gap-2">
                      <span className="text-xs font-bold text-indigo-500 shrink-0 mt-0.5">
                        [{i + 1}]
                      </span>
                      <div className="min-w-0">
                        <p className="text-xs font-semibold text-slate-700 dark:text-slate-200 truncate">
                          {src.heading || "RA Duty Manual"}
                        </p>
                        {src.pages && (
                          <p className="text-xs text-slate-400 dark:text-slate-500">Page {src.pages}</p>
                        )}
                        {src.excerpt && (
                          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 leading-relaxed line-clamp-3">
                            {src.excerpt}
                          </p>
                        )}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {isUser && (
        <div className="w-8 h-8 rounded-full bg-slate-200 dark:bg-slate-600 flex items-center justify-center text-slate-600 dark:text-slate-200 text-xs font-bold shrink-0 ml-2 mt-1 select-none">
          YOU
        </div>
      )}
    </div>
  );
}
