import React, { memo, useCallback, useEffect, useRef, useState } from "react";
import {
  Bot,
  Send,
  Trash2,
  AlertTriangle,
  RotateCcw,
} from "lucide-react";
import { api } from "../services/api";

const CHAT_STORAGE_KEY = "recipebot_chat_messages_v1";
const MAX_CHAT_INPUT_LEN = 1500;

const INITIAL_MESSAGE = {
  id: "welcome",
  role: "assistant",
  content:
    "Namaste! I'm your RecipeBot Cooking Chatbot. Ask me for step-by-step recipes, ingredient substitutions, cooking times, or quick meal ideas in English, Kannada, Hindi, or Tamil.",
};

const STARTER_QUESTIONS = [
  "What can I cook with potatoes and onions?",
  "How do I prepare crispy masala dosa?",
  "What can replace paneer in curry?",
  "Explain how to cook rice step by step.",
  "Suggest a healthy quick breakfast.",
  "How do I make paneer butter masala?",
];

/** Safely render inline **bold** segments without HTML injection. */
function renderFormattedText(text) {
  if (!text) return null;
  const parts = String(text).split(/(\*\*[^*\n]+\*\*)/g);
  return parts.map((part, idx) => {
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      return <strong key={idx}>{part.slice(2, -2)}</strong>;
    }
    return <React.Fragment key={idx}>{part}</React.Fragment>;
  });
}

const StarterChips = memo(function StarterChips({ onSelect, disabled }) {
  return (
    <div className="starter-chips" aria-label="Suggested cooking questions">
      {STARTER_QUESTIONS.map((q) => (
        <button
          key={q}
          type="button"
          className="starter-chip"
          disabled={disabled}
          onClick={() => onSelect(q)}
        >
          {q}
        </button>
      ))}
    </div>
  );
});

const ChatMessageItem = memo(function ChatMessageItem({ msg, onRetry }) {
  return (
    <div
      className={`chat-bubble ${msg.role} ${msg.isError ? "chat-error" : ""}`}
    >
      <div className="chat-role">
        {msg.role === "assistant" ? "Cooking Chatbot" : "You"}
      </div>
      <div className="chat-text">{renderFormattedText(msg.content)}</div>
      {msg.isError && msg.retryText && (
        <button
          type="button"
          className="chat-retry-btn"
          onClick={() => onRetry(msg.retryText, msg.id)}
        >
          <RotateCcw size={13} /> Retry
        </button>
      )}
    </div>
  );
});

const TypingIndicator = memo(function TypingIndicator() {
  return (
    <div className="chat-bubble assistant chat-typing" aria-label="Chatbot is typing">
      <div className="chat-role">Cooking Chatbot</div>
      <div className="typing-dots">
        <span />
        <span />
        <span />
      </div>
    </div>
  );
});

/**
 * Isolated input state prevents typing keystrokes from re-rendering the message history.
 */
const ChatInputBar = memo(function ChatInputBar({ onSend, disabled }) {
  const [text, setText] = useState("");

  const handleSubmit = useCallback(
    (e) => {
      e.preventDefault();
      const trimmed = text.trim();
      if (!trimmed || disabled) return;
      onSend(trimmed);
      setText("");
    },
    [text, disabled, onSend]
  );

  return (
    <form className="chat-input-bar" onSubmit={handleSubmit}>
      <input
        type="text"
        value={text}
        maxLength={MAX_CHAT_INPUT_LEN}
        onChange={(e) => setText(e.target.value)}
        placeholder="Ask about recipes, spices, substitutions..."
        aria-label="Ask Cooking Chatbot"
      />
      <button
        type="submit"
        className="chat-send-btn"
        disabled={disabled || !text.trim()}
        aria-label="Send message"
      >
        <Send size={17} />
      </button>
    </form>
  );
});

function loadInitialMessages() {
  try {
    const raw = sessionStorage.getItem(CHAT_STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw);
      if (Array.isArray(parsed) && parsed.length > 0) return parsed;
    }
  } catch {
    // Ignore storage parse issues
  }
  return [INITIAL_MESSAGE];
}

export const ChatPage = memo(function ChatPage({
  aiConfigured,
  selectedIngredients,
  profile,
  onToast,
}) {
  const [messages, setMessages] = useState(loadInitialMessages);
  const [chatLoading, setChatLoading] = useState(false);

  const messagesRef = useRef(messages);
  messagesRef.current = messages;
  const chatEndRef = useRef(null);
  const abortRef = useRef(null);

  useEffect(() => {
    try {
      sessionStorage.setItem(CHAT_STORAGE_KEY, JSON.stringify(messages.slice(-40)));
    } catch {
      // Ignore quota errors
    }
  }, [messages]);

  useEffect(() => {
    const prefersReduced =
      typeof window !== "undefined" &&
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    chatEndRef.current?.scrollIntoView({
      behavior: prefersReduced ? "auto" : "smooth",
      block: "end",
    });
  }, [messages.length, chatLoading]);

  useEffect(() => {
    return () => {
      abortRef.current?.abort();
    };
  }, []);

  const handleSendChat = useCallback(
    async (rawText, retryErrorId = null) => {
      const text = (rawText || "").trim().slice(0, MAX_CHAT_INPUT_LEN);
      if (!text || chatLoading) return;

      // Never forward failed error bubbles or empty strings in LLM history
      const snapshotHistory = messagesRef.current
        .filter((m) => !m.isError && m.content && m.content.trim())
        .slice(-10)
        .map((m) => ({
          role: m.role,
          content: m.content.trim().slice(0, 15000),
        }));

      if (retryErrorId) {
        // Remove the failed error bubble cleanly without duplicating the preceding user message
        setMessages((prev) => prev.filter((m) => m.id !== retryErrorId));
      } else {
        const userMsg = {
          id: `u-${Date.now()}`,
          role: "user",
          content: text,
        };
        setMessages((prev) => [...prev, userMsg]);
      }

      setChatLoading(true);

      abortRef.current?.abort();
      const controller = new AbortController();
      abortRef.current = controller;

      try {
        const res = await api.chat(
          {
            message: text,
            history: snapshotHistory,
            dietary_preference: profile?.dietary_preference || "all",
            allergies: profile?.allergies || [],
            available_ingredients: selectedIngredients,
          },
          controller.signal
        );
        setMessages((prev) => [
          ...prev,
          {
            id: `a-${Date.now()}`,
            role: "assistant",
            content: res.reply,
          },
        ]);
      } catch (err) {
        if (err?.name === "AbortError") return;
        const friendly =
          err.message || "Unable to reach Cooking Chatbot right now. Please try again.";
        setMessages((prev) => [
          ...prev,
          {
            id: `e-${Date.now()}`,
            role: "assistant",
            content: friendly,
            isError: true,
            retryText: text,
          },
        ]);
        onToast?.(friendly, "error");
      } finally {
        if (abortRef.current === controller) {
          setChatLoading(false);
        }
      }
    },
    [chatLoading, profile?.dietary_preference, profile?.allergies, selectedIngredients, onToast]
  );

  const handleClearChat = useCallback(() => {
    abortRef.current?.abort();
    setChatLoading(false);
    try {
      sessionStorage.removeItem(CHAT_STORAGE_KEY);
    } catch {
      // Ignore storage errors
    }
    setMessages([INITIAL_MESSAGE]);
  }, []);

  return (
    <div className="page-stack chat-page-wrap">
      <section className="chat-header-card">
        <div className="chat-header-left">
          <div className="chat-avatar-badge">
            <Bot size={20} />
          </div>
          <div>
            <h1>Cooking Chatbot</h1>
            <p className="muted-text">
              {selectedIngredients.length > 0
                ? `Using ${selectedIngredients.length} selected kitchen ingredients`
                : "Powered by Gemini • Supports English, Kannada, Hindi & Tamil"}
            </p>
          </div>
        </div>

        <button
          type="button"
          className="btn-secondary-sm"
          onClick={handleClearChat}
          title="Clear conversation"
          aria-label="Clear chat history"
        >
          <Trash2 size={15} />
          <span>Clear</span>
        </button>
      </section>

      {!aiConfigured && (
        <div className="warning-banner">
          <AlertTriangle size={18} />
          <div>
            <strong>Gemini API Key Not Configured</strong>
            <p>
              Add a valid Google AI Studio key in <code>backend/.env</code> and restart Flask to
              enable live responses.
            </p>
          </div>
        </div>
      )}

      <section className="chat-shell" aria-label="Cooking conversation">
        <StarterChips onSelect={handleSendChat} disabled={chatLoading} />

        <div className="chat-messages">
          {messages.map((msg) => (
            <ChatMessageItem key={msg.id} msg={msg} onRetry={handleSendChat} />
          ))}
          {chatLoading && <TypingIndicator />}
          <div ref={chatEndRef} />
        </div>

        <ChatInputBar onSend={handleSendChat} disabled={chatLoading} />
      </section>
    </div>
  );
});

export default ChatPage;
