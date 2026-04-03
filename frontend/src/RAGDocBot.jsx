import { useState, useRef, useEffect, useCallback } from "react";
import axios from "axios";
import ReactMarkdown from "react-markdown";

const API_BASE_URL = "http://localhost:8000";

const SUPPORTED_TYPES = {
  "application/pdf": { label: "PDF", icon: "PDF", color: "#ef4444" },
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document": {
    label: "DOC",
    icon: "DOC",
    color: "#3b82f6",
  },
  "application/msword": { label: "DOC", icon: "DOC", color: "#3b82f6" },
  "application/vnd.openxmlformats-officedocument.presentationml.presentation": {
    label: "PPT",
    icon: "PPT",
    color: "#f97316",
  },
  "application/vnd.ms-powerpoint": {
    label: "PPT",
    icon: "PPT",
    color: "#f97316",
  },
  "text/plain": { label: "TXT", icon: "TXT", color: "#22c55e" },
  "image/jpeg": { label: "JPG", icon: "IMG", color: "#a855f7" },
  "image/png": { label: "PNG", icon: "IMG", color: "#a855f7" },
  "image/gif": { label: "GIF", icon: "IMG", color: "#a855f7" },
  "image/bmp": { label: "BMP", icon: "IMG", color: "#a855f7" },
};

const EXTENSION_TYPES = {
  pdf: { label: "PDF", icon: "PDF", color: "#ef4444" },
  docx: { label: "DOC", icon: "DOC", color: "#3b82f6" },
  doc: { label: "DOC", icon: "DOC", color: "#3b82f6" },
  pptx: { label: "PPT", icon: "PPT", color: "#f97316" },
  ppt: { label: "PPT", icon: "PPT", color: "#f97316" },
  txt: { label: "TXT", icon: "TXT", color: "#22c55e" },
  jpg: { label: "JPG", icon: "IMG", color: "#a855f7" },
  jpeg: { label: "JPG", icon: "IMG", color: "#a855f7" },
  png: { label: "PNG", icon: "IMG", color: "#a855f7" },
  gif: { label: "GIF", icon: "IMG", color: "#a855f7" },
  bmp: { label: "BMP", icon: "IMG", color: "#a855f7" },
};

const ACCEPT_STRING =
  ".pdf,.doc,.docx,.ppt,.pptx,.txt,.jpg,.jpeg,.png,.gif,.bmp";

const PARTICLES = Array.from({ length: 16 }, (_, i) => ({
  id: i,
  x: Math.random() * 100,
  y: Math.random() * 100,
  size: Math.random() * 3 + 1,
  dur: Math.random() * 8 + 6,
  delay: Math.random() * 5,
}));

function getExtension(name = "") {
  const parts = name.toLowerCase().split(".");
  return parts.length > 1 ? parts.pop() : "";
}

function getFileInfo(file) {
  if (file?.type && SUPPORTED_TYPES[file.type]) {
    return SUPPORTED_TYPES[file.type];
  }
  const ext = getExtension(file?.name);
  if (ext && EXTENSION_TYPES[ext]) {
    return EXTENSION_TYPES[ext];
  }
  return { label: "FILE", icon: "FILE", color: "#94a3b8" };
}

function isSupportedFile(file) {
  const ext = getExtension(file?.name);
  return Boolean(SUPPORTED_TYPES[file?.type] || EXTENSION_TYPES[ext]);
}

function formatTime() {
  return new Date().toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
  });
}

function formatAssistantResponse(rawText) {
  if (!rawText || typeof rawText !== "string") {
    return "";
  }

  let text = rawText.replace(/\r\n/g, "\n").trim();

  // Normalize spacing and bullet styles for cleaner markdown rendering.
  const normalizedLines = text.split("\n").map((line) => {
    const trimmed = line.trim();

    if (/^[•●◦▪]\s*/.test(trimmed)) {
      return `- ${trimmed.replace(/^[•●◦▪]\s*/, "")}`;
    }

    if (/^o\s+/.test(trimmed)) {
      return `- ${trimmed.replace(/^o\s+/, "")}`;
    }

    if (/^\d+\)\s+/.test(trimmed)) {
      return trimmed.replace(/^(\d+)\)\s+/, "$1. ");
    }

    return line.trimEnd();
  });

  text = normalizedLines.join("\n");
  text = text.replace(/\n{3,}/g, "\n\n");
  text = text.replace(/([^\n])\n(- |\d+\. )/g, "$1\n\n$2");

  return text;
}

function createWelcomeMessage() {
  return {
    id: Date.now(),
    role: "assistant",
    content:
      "Hello! I am your Document Intelligence assistant.\n\nUpload your files and I will use the same RAG backend workflow (upload, process, retrieve, and answer) to help you.",
    time: formatTime(),
    sources: [],
  };
}

function FileChip({ file, onRemove }) {
  const info = getFileInfo(file);
  return (
    <div
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: 6,
        background: "rgba(255,255,255,0.06)",
        border: `1px solid ${info.color}40`,
        borderRadius: 20,
        padding: "4px 10px 4px 8px",
        fontSize: 12,
        color: "#e2e8f0",
        backdropFilter: "blur(8px)",
        maxWidth: 220,
      }}
    >
      <span style={{ fontSize: 11, letterSpacing: "0.04em" }}>{info.icon}</span>
      <span
        style={{
          overflow: "hidden",
          textOverflow: "ellipsis",
          whiteSpace: "nowrap",
          color: info.color,
          fontWeight: 500,
          maxWidth: 120,
        }}
      >
        {file.name}
      </span>
      <span
        style={{
          background: `${info.color}30`,
          color: info.color,
          borderRadius: 6,
          padding: "1px 5px",
          fontSize: 10,
          fontWeight: 700,
        }}
      >
        {info.label}
      </span>
      <button
        onClick={() => onRemove(file.name)}
        style={{
          background: "none",
          border: "none",
          cursor: "pointer",
          color: "#64748b",
          padding: 0,
          fontSize: 14,
          lineHeight: 1,
          marginLeft: 2,
          transition: "color 0.2s",
        }}
        onMouseEnter={(e) => {
          e.target.style.color = "#ef4444";
        }}
        onMouseLeave={(e) => {
          e.target.style.color = "#64748b";
        }}
      >
        x
      </button>
    </div>
  );
}

function TypingDots() {
  return (
    <div
      style={{
        display: "flex",
        gap: 5,
        padding: "4px 0",
        alignItems: "center",
      }}
    >
      {[0, 1, 2].map((i) => (
        <div
          key={i}
          style={{
            width: 7,
            height: 7,
            borderRadius: "50%",
            background: "linear-gradient(135deg, #818cf8, #a78bfa)",
            animation: `bounce 1.2s ${i * 0.2}s ease-in-out infinite`,
          }}
        />
      ))}
    </div>
  );
}

function ProcessingBadge({ files }) {
  const hasImages = files.some((f) => f.type?.startsWith("image/"));
  return (
    <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginBottom: 8 }}>
      {files.map((f) => {
        const info = getFileInfo(f);
        return (
          <div
            key={f.name}
            style={{
              display: "flex",
              alignItems: "center",
              gap: 5,
              background: `${info.color}18`,
              border: `1px solid ${info.color}50`,
              borderRadius: 12,
              padding: "3px 10px",
              fontSize: 11,
              color: info.color,
            }}
          >
            <span>{info.icon}</span>
            {f.name.length > 20 ? `${f.name.slice(0, 18)}...` : f.name}
          </div>
        );
      })}
      {hasImages && (
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 5,
            background: "#f59e0b18",
            border: "1px solid #f59e0b50",
            borderRadius: 12,
            padding: "3px 10px",
            fontSize: 11,
            color: "#f59e0b",
          }}
        >
          OCR + BLIP enabled
        </div>
      )}
    </div>
  );
}

function Message({ msg }) {
  const isUser = msg.role === "user";
  const isAssistant = msg.role === "assistant";
  const isSystem = msg.role === "system";
  const isError = msg.role === "error";

  return (
    <div
      style={{
        display: "flex",
        justifyContent: isUser ? "flex-end" : "flex-start",
        gap: 10,
        marginBottom: 20,
        animation: "fadeSlideIn 0.35s ease-out",
      }}
    >
      {!isUser && (
        <div
          style={{
            width: 34,
            height: 34,
            borderRadius: "50%",
            flexShrink: 0,
            background: isError
              ? "linear-gradient(135deg, #b91c1c, #dc2626)"
              : "linear-gradient(135deg, #4f46e5, #7c3aed)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            fontSize: 12,
            boxShadow: "0 0 12px #4f46e540",
            color: "#f8fafc",
            fontWeight: 700,
          }}
        >
          AI
        </div>
      )}

      <div style={{ maxWidth: "72%", minWidth: 60 }}>
        {msg.files && msg.files.length > 0 && (
          <ProcessingBadge files={msg.files} />
        )}

        <div
          style={{
            background: isUser
              ? "linear-gradient(135deg, #4f46e5dd, #7c3aedcc)"
              : isSystem
                ? "rgba(34,197,94,0.12)"
                : isError
                  ? "rgba(239,68,68,0.12)"
                  : "rgba(255,255,255,0.05)",
            border: isUser
              ? "1px solid #6366f150"
              : isSystem
                ? "1px solid rgba(34,197,94,0.45)"
                : isError
                  ? "1px solid rgba(239,68,68,0.45)"
                  : "1px solid rgba(255,255,255,0.08)",
            borderRadius: isUser ? "18px 18px 4px 18px" : "18px 18px 18px 4px",
            padding: "12px 16px",
            color: isUser
              ? "#e2e8f0"
              : isSystem
                ? "#86efac"
                : isError
                  ? "#fca5a5"
                  : "#e2e8f0",
            fontSize: 14.5,
            lineHeight: 1.65,
            backdropFilter: "blur(12px)",
            boxShadow: isUser
              ? "0 4px 20px #4f46e520"
              : "0 2px 12px rgba(0,0,0,0.2)",
            whiteSpace: isAssistant ? "normal" : "pre-wrap",
            wordBreak: "break-word",
          }}
        >
          {msg.typing ? (
            <TypingDots />
          ) : isAssistant ? (
            <div className="msg-markdown">
              <ReactMarkdown>{msg.content}</ReactMarkdown>
            </div>
          ) : (
            msg.content
          )}
        </div>

        {msg.sources && msg.sources.length > 0 && (
          <div
            style={{ marginTop: 8, display: "flex", flexWrap: "wrap", gap: 5 }}
          >
            {msg.sources.map((s, i) => (
              <div
                key={`${s}-${i}`}
                style={{
                  background: "rgba(99,102,241,0.12)",
                  border: "1px solid #6366f130",
                  borderRadius: 10,
                  padding: "2px 9px",
                  fontSize: 11,
                  color: "#818cf8",
                  display: "flex",
                  alignItems: "center",
                  gap: 4,
                }}
              >
                src: {s}
              </div>
            ))}
          </div>
        )}

        <div
          style={{
            fontSize: 11,
            color: "#475569",
            marginTop: 5,
            textAlign: isUser ? "right" : "left",
          }}
        >
          {msg.time}
        </div>
      </div>

      {isUser && (
        <div
          style={{
            width: 34,
            height: 34,
            borderRadius: "50%",
            flexShrink: 0,
            background: "linear-gradient(135deg, #334155, #1e293b)",
            border: "1px solid rgba(255,255,255,0.1)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            fontSize: 13,
            color: "#94a3b8",
            fontWeight: 700,
          }}
        >
          U
        </div>
      )}
    </div>
  );
}

function DropZone({ onFiles, disabled }) {
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef(null);

  const handleDrop = useCallback(
    (e) => {
      e.preventDefault();
      setDragging(false);
      const files = Array.from(e.dataTransfer.files).filter((f) =>
        isSupportedFile(f),
      );
      if (files.length) {
        onFiles(files);
      }
    },
    [onFiles],
  );

  return (
    <div
      onDragOver={(e) => {
        e.preventDefault();
        if (!disabled) {
          setDragging(true);
        }
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={disabled ? undefined : handleDrop}
      onClick={() => {
        if (!disabled) {
          inputRef.current?.click();
        }
      }}
      style={{
        border: `2px dashed ${dragging ? "#6366f1" : "rgba(99,102,241,0.25)"}`,
        borderRadius: 16,
        padding: "28px 20px",
        textAlign: "center",
        cursor: disabled ? "not-allowed" : "pointer",
        transition: "all 0.25s",
        background: dragging
          ? "rgba(99,102,241,0.08)"
          : "rgba(255,255,255,0.02)",
        backdropFilter: "blur(8px)",
        opacity: disabled ? 0.7 : 1,
      }}
    >
      <input
        ref={inputRef}
        type="file"
        multiple
        accept={ACCEPT_STRING}
        style={{ display: "none" }}
        disabled={disabled}
        onChange={(e) => {
          const files = Array.from(e.target.files || []).filter((f) =>
            isSupportedFile(f),
          );
          if (files.length) {
            onFiles(files);
          }
          e.target.value = "";
        }}
      />

      <div style={{ fontSize: 22, marginBottom: 8, color: "#818cf8" }}>
        UPLOAD
      </div>
      <div style={{ color: "#94a3b8", fontSize: 13, lineHeight: 1.6 }}>
        <span style={{ color: "#818cf8", fontWeight: 600 }}>
          Click or drop files
        </span>
        <br />
        <span style={{ fontSize: 11, color: "#475569" }}>
          PDF . DOC . PPT . TXT . JPG . PNG
        </span>
      </div>
    </div>
  );
}

export default function RAGDocBot() {
  const [files, setFiles] = useState([]);
  const [messages, setMessages] = useState([createWelcomeMessage()]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [processing, setProcessing] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [error, setError] = useState("");

  const endRef = useRef(null);
  const textareaRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const addFiles = useCallback(
    async (newFiles) => {
      const existingNames = new Set(files.map((f) => f.name));
      const candidateFiles = newFiles.filter(
        (f) => isSupportedFile(f) && !existingNames.has(f.name),
      );

      if (!candidateFiles.length) {
        return;
      }

      setProcessing(true);
      setError("");

      for (const file of candidateFiles) {
        try {
          const formData = new FormData();
          formData.append("file", file);

          const uploadResponse = await axios.post(
            `${API_BASE_URL}/upload`,
            formData,
            {
              headers: { "Content-Type": "multipart/form-data" },
            },
          );

          if (!uploadResponse.data.success) {
            throw new Error("Upload failed");
          }

          const processResponse = await axios.post(
            `${API_BASE_URL}/process`,
            null,
            {
              params: { filename: uploadResponse.data.filename },
            },
          );

          if (!processResponse.data.success) {
            throw new Error("Processing failed");
          }

          const entry = {
            name: uploadResponse.data.filename,
            type: file.type,
            fileType: uploadResponse.data.file_type,
            characters: processResponse.data.num_characters || 0,
            chunks: processResponse.data.num_chunks || 0,
          };

          setFiles((prev) => [...prev, entry]);
          setMessages((prev) => [
            ...prev,
            {
              id: Date.now() + Math.random(),
              role: "system",
              content: `"${uploadResponse.data.filename}" is indexed and ready for questions.`,
              time: formatTime(),
              sources: [],
            },
          ]);
        } catch (err) {
          const detail =
            err?.response?.data?.detail ||
            "Error uploading or processing file.";
          setError(detail);
          setMessages((prev) => [
            ...prev,
            {
              id: Date.now() + Math.random(),
              role: "error",
              content: detail,
              time: formatTime(),
              sources: [],
            },
          ]);
        }
      }

      setProcessing(false);
    },
    [files],
  );

  const removeFile = useCallback((name) => {
    setFiles((prev) => prev.filter((f) => f.name !== name));
  }, []);

  const sendMessage = async () => {
    const text = input.trim();
    if (!text || loading) {
      return;
    }

    if (files.length === 0) {
      setMessages((prev) => [
        ...prev,
        {
          id: Date.now(),
          role: "assistant",
          content:
            "Please upload and process at least one document before asking a question.",
          time: formatTime(),
          sources: [],
        },
      ]);
      setInput("");
      return;
    }

    const userMsg = {
      id: Date.now(),
      role: "user",
      content: text,
      files: [...files],
      time: formatTime(),
      sources: [],
    };

    const typingMsg = {
      id: Date.now() + 1,
      role: "assistant",
      typing: true,
      content: "",
      time: formatTime(),
      sources: [],
    };

    const chatHistory = messages
      .filter((m) => m.role === "user" || m.role === "assistant")
      .map((m) => ({ role: m.role, content: m.content }));

    setMessages((prev) => [...prev, userMsg, typingMsg]);
    setInput("");
    setLoading(true);
    setError("");

    try {
      const response = await axios.post(`${API_BASE_URL}/query`, {
        query: text,
        top_k: 5,
        chat_history: chatHistory,
      });

      const sources = Array.from(
        new Set(
          (response.data.context_chunks || [])
            .map((chunk) => chunk?.metadata?.file_name)
            .filter(Boolean),
        ),
      );

      setMessages((prev) =>
        prev.map((m) =>
          m.id === typingMsg.id
            ? {
                ...m,
                typing: false,
                content: formatAssistantResponse(
                  response.data.answer || "No response generated.",
                ),
                sources,
                time: formatTime(),
              }
            : m,
        ),
      );
    } catch (err) {
      const detail =
        err?.response?.data?.detail || "Connection error. Please try again.";
      setError(detail);
      setMessages((prev) =>
        prev.map((m) =>
          m.id === typingMsg.id
            ? {
                ...m,
                typing: false,
                content: detail,
                role: "error",
                time: formatTime(),
              }
            : m,
        ),
      );
    }

    setLoading(false);
  };

  const handleKey = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const clearChat = () => {
    setMessages([
      {
        id: Date.now(),
        role: "assistant",
        content: "Chat cleared. Ready for a new session.",
        time: formatTime(),
        sources: [],
      },
    ]);
  };

  const totalChunks = files.reduce((acc, file) => acc + (file.chunks || 0), 0);

  return (
    <>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600&family=Space+Mono:wght@400;700&display=swap');
        html, body, #root {
          height: 100%;
          overflow: hidden;
        }
        * { box-sizing: border-box; margin: 0; padding: 0; }
        .rag-root {
          font-family: 'Outfit', sans-serif;
          background: #080b14;
          color: #e2e8f0;
          height: 100vh;
          display: flex;
          overflow: hidden;
          position: relative;
        }
        .particle {
          position: absolute;
          border-radius: 50%;
          background: radial-gradient(circle, #4f46e560, transparent);
          animation: drift linear infinite;
          pointer-events: none;
        }
        @keyframes drift {
          0% { transform: translateY(0) scale(1); opacity: 0; }
          20% { opacity: 0.6; }
          80% { opacity: 0.3; }
          100% { transform: translateY(-80px) scale(0.6); opacity: 0; }
        }
        @keyframes bounce {
          0%, 60%, 100% { transform: translateY(0); }
          30% { transform: translateY(-6px); }
        }
        @keyframes fadeSlideIn {
          from { opacity: 0; transform: translateY(10px); }
          to { opacity: 1; transform: translateY(0); }
        }
        @keyframes pulseRing {
          0% { box-shadow: 0 0 0 0 rgba(99,102,241,0.4); }
          70% { box-shadow: 0 0 0 8px rgba(99,102,241,0); }
          100% { box-shadow: 0 0 0 0 rgba(99,102,241,0); }
        }
        .sidebar {
          width: 300px;
          height: 100vh;
          overflow-y: auto;
          flex-shrink: 0;
          background: rgba(255,255,255,0.025);
          border-right: 1px solid rgba(255,255,255,0.06);
          display: flex;
          flex-direction: column;
          backdrop-filter: blur(20px);
          transition: transform 0.3s ease;
          position: relative;
          z-index: 10;
        }
        .sidebar.closed { transform: translateX(-300px); position: absolute; }
        .main-area {
          flex: 1;
          height: 100vh;
          overflow: hidden;
          display: flex;
          flex-direction: column;
          min-width: 0;
          position: relative;
        }
        .chat-area {
          flex: 1;
          overflow-y: auto;
          padding: 24px 28px;
          scroll-behavior: smooth;
        }
        .chat-area::-webkit-scrollbar { width: 4px; }
        .chat-area::-webkit-scrollbar-track { background: transparent; }
        .chat-area::-webkit-scrollbar-thumb { background: rgba(99,102,241,0.3); border-radius: 4px; }
        .input-area {
          padding: 16px 24px 20px;
          background: rgba(255,255,255,0.02);
          border-top: 1px solid rgba(255,255,255,0.06);
          backdrop-filter: blur(20px);
        }
        .send-btn {
          background: linear-gradient(135deg, #4f46e5, #7c3aed);
          border: none;
          cursor: pointer;
          width: 44px;
          height: 44px;
          border-radius: 12px;
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 18px;
          transition: all 0.2s;
          flex-shrink: 0;
          box-shadow: 0 4px 15px rgba(79,70,229,0.4);
          color: #f8fafc;
        }
        .send-btn:hover:not(:disabled) {
          transform: scale(1.05);
          box-shadow: 0 6px 20px rgba(99,102,241,0.5);
        }
        .send-btn:disabled { opacity: 0.4; cursor: not-allowed; }
        textarea {
          flex: 1;
          background: rgba(255,255,255,0.05);
          border: 1px solid rgba(255,255,255,0.1);
          border-radius: 14px;
          padding: 12px 16px;
          color: #e2e8f0;
          font-family: 'Outfit', sans-serif;
          font-size: 14px;
          resize: none;
          outline: none;
          transition: border-color 0.2s;
          line-height: 1.5;
        }
        textarea:focus { border-color: rgba(99,102,241,0.5); }
        textarea::placeholder { color: #475569; }
        .pill-btn {
          background: rgba(99,102,241,0.1);
          border: 1px solid rgba(99,102,241,0.25);
          border-radius: 20px;
          padding: 6px 14px;
          font-size: 12px;
          color: #818cf8;
          cursor: pointer;
          transition: all 0.2s;
          font-family: 'Outfit', sans-serif;
          white-space: nowrap;
        }
        .pill-btn:hover {
          background: rgba(99,102,241,0.18);
          border-color: rgba(99,102,241,0.5);
        }
        .stat-badge {
          display: flex;
          align-items: center;
          gap: 8px;
          padding: 10px 14px;
          background: rgba(255,255,255,0.03);
          border: 1px solid rgba(255,255,255,0.06);
          border-radius: 12px;
          font-size: 12px;
          color: #64748b;
        }
        .status-dot {
          width: 9px;
          height: 9px;
          border-radius: 50%;
          display: inline-block;
        }
        .msg-markdown p {
          margin: 0 0 12px;
          line-height: 1.72;
        }
        .msg-markdown p:last-child {
          margin-bottom: 0;
        }
        .msg-markdown ul,
        .msg-markdown ol {
          margin: 8px 0 14px;
          padding-left: 18px;
        }
        .msg-markdown li {
          margin: 0 0 7px;
          line-height: 1.7;
        }
        .msg-markdown li:last-child {
          margin-bottom: 0;
        }
        .msg-markdown li > p {
          margin: 0;
        }
        .msg-markdown strong {
          color: #e9efff;
        }
        .msg-markdown code {
          background: rgba(129, 140, 248, 0.16);
          color: #c7d2fe;
          border-radius: 6px;
          padding: 1px 6px;
        }
        @media (max-width: 920px) {
          html, body, #root {
            overflow: auto;
          }
          .sidebar {
            width: 100%;
            position: absolute;
            inset: 0 auto 0 0;
            max-width: 320px;
            z-index: 20;
          }
          .sidebar.closed {
            transform: translateX(-100%);
          }
          .chat-area {
            padding: 16px;
          }
          .input-area {
            padding: 12px;
          }
        }
      `}</style>

      <div className="rag-root">
        {PARTICLES.map((p) => (
          <div
            key={p.id}
            className="particle"
            style={{
              left: `${p.x}%`,
              top: `${p.y}%`,
              width: p.size * 2,
              height: p.size * 2,
              animationDuration: `${p.dur}s`,
              animationDelay: `${p.delay}s`,
            }}
          />
        ))}

        <div className={`sidebar ${sidebarOpen ? "" : "closed"}`}>
          <div
            style={{
              padding: "20px 16px",
              borderBottom: "1px solid rgba(255,255,255,0.06)",
            }}
          >
            <div
              style={{
                display: "flex",
                alignItems: "center",
                gap: 10,
                marginBottom: 4,
              }}
            >
              <div
                style={{
                  width: 36,
                  height: 36,
                  borderRadius: 10,
                  background: "linear-gradient(135deg, #4f46e5, #7c3aed)",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  fontSize: 12,
                  fontWeight: 700,
                  animation: "pulseRing 3s ease infinite",
                }}
              >
                AI
              </div>
              <div>
                <div
                  style={{
                    fontSize: 15,
                    fontWeight: 600,
                    letterSpacing: "0.01em",
                  }}
                >
                  DocIntel
                </div>
                <div
                  style={{
                    fontSize: 11,
                    color: "#4f46e5",
                    fontFamily: "'Space Mono', monospace",
                  }}
                >
                  RAG workflow
                </div>
              </div>
            </div>
          </div>

          <div
            style={{
              padding: "16px",
              flex: 1,
              overflow: "auto",
              display: "flex",
              flexDirection: "column",
              gap: 16,
            }}
          >
            <DropZone onFiles={addFiles} disabled={processing || loading} />

            {files.length > 0 && (
              <div>
                <div
                  style={{
                    fontSize: 11,
                    fontWeight: 600,
                    color: "#475569",
                    letterSpacing: "0.08em",
                    textTransform: "uppercase",
                    marginBottom: 8,
                  }}
                >
                  Indexed documents
                </div>
                <div
                  style={{ display: "flex", flexDirection: "column", gap: 6 }}
                >
                  {files.map((f) => (
                    <FileChip key={f.name} file={f} onRemove={removeFile} />
                  ))}
                </div>
              </div>
            )}

            <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
              <div
                style={{
                  fontSize: 11,
                  fontWeight: 600,
                  color: "#475569",
                  letterSpacing: "0.08em",
                  textTransform: "uppercase",
                  marginBottom: 2,
                }}
              >
                Pipeline status
              </div>

              {[
                {
                  label: "RAG retrieval",
                  active: files.length > 0,
                },
                {
                  label: "OCR (Tesseract)",
                  active: files.some((f) => f.type?.startsWith("image/")),
                },
                {
                  label: "Vision (BLIP)",
                  active: files.some((f) => f.type?.startsWith("image/")),
                },
                {
                  label: "Embeddings",
                  active: totalChunks > 0,
                },
              ].map((item) => (
                <div key={item.label} className="stat-badge">
                  <span
                    className="status-dot"
                    style={{ background: item.active ? "#22c55e" : "#334155" }}
                  />
                  <span style={{ flex: 1 }}>{item.label}</span>
                  <span
                    style={{
                      fontSize: 10,
                      fontFamily: "'Space Mono', monospace",
                      color: item.active ? "#22c55e" : "#334155",
                      background: item.active ? "#22c55e15" : "#33415510",
                      padding: "2px 7px",
                      borderRadius: 6,
                    }}
                  >
                    {item.active ? "active" : "standby"}
                  </span>
                </div>
              ))}
            </div>

            <div>
              <div
                style={{
                  fontSize: 11,
                  fontWeight: 600,
                  color: "#475569",
                  letterSpacing: "0.08em",
                  textTransform: "uppercase",
                  marginBottom: 8,
                }}
              >
                Quick prompts
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                {[
                  "Summarize the main points",
                  "What are the key findings?",
                  "List important dates",
                  "Explain this in bullet format",
                ].map((q) => (
                  <button
                    key={q}
                    className="pill-btn"
                    style={{ textAlign: "left", borderRadius: 10 }}
                    onClick={() => {
                      setInput(q);
                      textareaRef.current?.focus();
                    }}
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          </div>

          <div
            style={{
              padding: "12px 16px",
              borderTop: "1px solid rgba(255,255,255,0.06)",
              display: "flex",
              gap: 8,
            }}
          >
            <button
              onClick={clearChat}
              style={{
                flex: 1,
                background: "rgba(239,68,68,0.08)",
                border: "1px solid rgba(239,68,68,0.2)",
                borderRadius: 10,
                padding: "8px",
                color: "#f87171",
                fontSize: 12,
                cursor: "pointer",
                fontFamily: "'Outfit', sans-serif",
                transition: "all 0.2s",
              }}
            >
              Clear chat
            </button>
          </div>
        </div>

        <div className="main-area">
          <div
            style={{
              padding: "14px 24px",
              borderBottom: "1px solid rgba(255,255,255,0.06)",
              display: "flex",
              alignItems: "center",
              gap: 12,
              background: "rgba(255,255,255,0.02)",
              backdropFilter: "blur(20px)",
              flexShrink: 0,
            }}
          >
            <button
              onClick={() => setSidebarOpen((v) => !v)}
              style={{
                background: "rgba(255,255,255,0.05)",
                border: "1px solid rgba(255,255,255,0.08)",
                borderRadius: 8,
                width: 32,
                height: 32,
                cursor: "pointer",
                color: "#64748b",
                fontSize: 16,
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                transition: "all 0.2s",
              }}
            >
              =
            </button>

            <div style={{ flex: 1 }}>
              <div style={{ fontSize: 14, fontWeight: 500 }}>
                Document Intelligence Chat
              </div>
              <div
                style={{
                  fontSize: 11,
                  color: "#475569",
                  fontFamily: "'Space Mono', monospace",
                }}
              >
                {files.length > 0
                  ? `${files.length} document${files.length > 1 ? "s" : ""} indexed - ready`
                  : "No documents indexed yet"}
              </div>
            </div>

            {(loading || processing) && (
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: 6,
                  background: "rgba(99,102,241,0.1)",
                  border: "1px solid rgba(99,102,241,0.25)",
                  borderRadius: 20,
                  padding: "4px 12px",
                  fontSize: 11,
                  color: "#818cf8",
                }}
              >
                <div
                  style={{
                    width: 6,
                    height: 6,
                    borderRadius: "50%",
                    background: "#818cf8",
                    animation: "bounce 1s ease infinite",
                  }}
                />
                {processing ? "Processing" : "Retrieving"}
              </div>
            )}
          </div>

          <div className="chat-area">
            {messages.map((msg) => (
              <Message key={msg.id} msg={msg} />
            ))}
            <div ref={endRef} />
          </div>

          <div className="input-area">
            {files.length > 0 && (
              <div
                style={{
                  display: "flex",
                  gap: 6,
                  flexWrap: "wrap",
                  marginBottom: 10,
                  padding: "8px 12px",
                  background: "rgba(99,102,241,0.05)",
                  border: "1px solid rgba(99,102,241,0.15)",
                  borderRadius: 12,
                }}
              >
                <span
                  style={{
                    fontSize: 11,
                    color: "#475569",
                    alignSelf: "center",
                  }}
                >
                  Context:
                </span>
                {files.map((f) => {
                  const info = getFileInfo(f);
                  return (
                    <span
                      key={f.name}
                      style={{
                        fontSize: 11,
                        color: info.color,
                        background: `${info.color}15`,
                        borderRadius: 6,
                        padding: "2px 7px",
                      }}
                    >
                      {f.name.length > 16
                        ? `${f.name.slice(0, 14)}...`
                        : f.name}
                    </span>
                  );
                })}
              </div>
            )}

            <div style={{ display: "flex", gap: 10, alignItems: "flex-end" }}>
              <textarea
                ref={textareaRef}
                rows={2}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKey}
                placeholder={
                  files.length > 0
                    ? "Ask anything about your documents..."
                    : "Upload documents first, then ask questions..."
                }
                disabled={loading || processing}
              />
              <button
                className="send-btn"
                onClick={sendMessage}
                disabled={!input.trim() || loading || processing}
              >
                {loading ? "..." : ">"}
              </button>
            </div>

            <div
              style={{
                fontSize: 11,
                color: "#334155",
                marginTop: 7,
                textAlign: "center",
              }}
            >
              Enter to send - Shift+Enter for new line
            </div>
          </div>
        </div>
      </div>

      {error && (
        <div
          style={{
            position: "fixed",
            right: 16,
            bottom: 16,
            maxWidth: 420,
            background: "rgba(239,68,68,0.15)",
            border: "1px solid rgba(239,68,68,0.45)",
            color: "#fecaca",
            fontSize: 12,
            borderRadius: 10,
            padding: "10px 12px",
            zIndex: 50,
          }}
        >
          {error}
        </div>
      )}
    </>
  );
}
