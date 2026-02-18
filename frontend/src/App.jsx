import React, { useState, useRef, useEffect } from "react";
import axios from "axios";
import "./App.css";

const API_BASE_URL = "http://localhost:8000";

function App() {
  const [file, setFile] = useState(null);
  const [uploadedFiles, setUploadedFiles] = useState([]);
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState("");
  const [isUploading, setIsUploading] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [isQuerying, setIsQuerying] = useState(false);
  const [error, setError] = useState(null);
  const [showContext, setShowContext] = useState(false);
  const [currentContext, setCurrentContext] = useState([]);

  const chatEndRef = useRef(null);
  const fileInputRef = useRef(null);

  const scrollToBottom = () => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleFileChange = (e) => {
    const selectedFile = e.target.files[0];
    if (selectedFile) {
      const fileExt = selectedFile.name.split(".").pop().toLowerCase();
      if (
        ![
          "txt",
          "pdf",
          "docx",
          "pptx",
          "jpg",
          "jpeg",
          "png",
          "gif",
          "bmp",
        ].includes(fileExt)
      ) {
        setError(
          "Only TXT, PDF, DOCX, PPTX, and image files (JPG, PNG, GIF, BMP) are supported"
        );
        setFile(null);
        return;
      }
      setFile(selectedFile);
      setError(null);
    }
  };

  const handleUpload = async () => {
    if (!file) {
      setError("Please select a file first");
      return;
    }

    setIsUploading(true);
    setError(null);

    const formData = new FormData();
    formData.append("file", file);

    try {
      const uploadResponse = await axios.post(
        `${API_BASE_URL}/upload`,
        formData,
        {
          headers: { "Content-Type": "multipart/form-data" },
        }
      );

      if (uploadResponse.data.success) {
        setUploadedFiles([...uploadedFiles, uploadResponse.data.filename]);

        // Automatically process the file
        setIsProcessing(true);
        const processResponse = await axios.post(
          `${API_BASE_URL}/process`,
          null,
          {
            params: { filename: uploadResponse.data.filename },
          }
        );

        if (processResponse.data.success) {
          setMessages([
            ...messages,
            {
              type: "system",
              text: `Document "${uploadResponse.data.filename}" uploaded and processed successfully. ${processResponse.data.num_chunks} chunks created and stored.`,
            },
          ]);
          setFile(null);
          if (fileInputRef.current) {
            fileInputRef.current.value = "";
          }
        }
      }
    } catch (err) {
      setError(err.response?.data?.detail || "Error uploading/processing file");
    } finally {
      setIsUploading(false);
      setIsProcessing(false);
    }
  };

  const handleSendMessage = async (e) => {
    e.preventDefault();

    if (!inputMessage.trim()) return;

    const userMessage = inputMessage.trim();
    setInputMessage("");

    // Add user message to chat
    setMessages([...messages, { type: "user", text: userMessage }]);

    setIsQuerying(true);
    setError(null);

    try {
      const response = await axios.post(`${API_BASE_URL}/query`, {
        query: userMessage,
        top_k: 5,
      });

      if (response.data.success) {
        setMessages((prev) => [
          ...prev,
          {
            type: "assistant",
            text: response.data.answer,
            context: response.data.context_chunks,
            numChunks: response.data.num_chunks,
          },
        ]);
        setCurrentContext(response.data.context_chunks);
      }
    } catch (err) {
      setError(err.response?.data?.detail || "Error querying documents");
      setMessages((prev) => [
        ...prev,
        {
          type: "error",
          text: "Sorry, I encountered an error processing your question.",
        },
      ]);
    } finally {
      setIsQuerying(false);
    }
  };

  const formatContext = (chunks) => {
    return chunks.map((chunk, idx) => (
      <div key={idx} className="context-chunk">
        <div className="context-header">
          <strong>Source {idx + 1}:</strong> {chunk.metadata?.file_name}
          {chunk.metadata?.page_number &&
            ` (Page ${chunk.metadata.page_number})`}
          <span className="context-score">
            Score: {(chunk.score * 100).toFixed(1)}%
          </span>
        </div>
        <div className="context-text">{chunk.metadata?.text}</div>
      </div>
    ));
  };

  return (
    <div className="App">
      <header className="app-header">
        <h1>RAG Document Chat</h1>
        <p>Upload documents and ask questions</p>
      </header>

      <div className="main-container">
        {/* Upload Section */}
        <div className="upload-section">
          <h2>Upload Document</h2>
          <div className="upload-controls">
            <input
              ref={fileInputRef}
              type="file"
              accept=".txt,.pdf,.docx,.pptx,.jpg,.jpeg,.png,.gif,.bmp"
              onChange={handleFileChange}
              disabled={isUploading || isProcessing}
            />
            <button
              onClick={handleUpload}
              disabled={!file || isUploading || isProcessing}
              className="upload-btn"
            >
              {isUploading
                ? "Uploading..."
                : isProcessing
                ? "Processing..."
                : "Upload & Process"}
            </button>
          </div>

          {file && (
            <div className="file-info">
              Selected: {file.name} ({(file.size / 1024).toFixed(2)} KB)
            </div>
          )}

          {uploadedFiles.length > 0 && (
            <div className="uploaded-files">
              <h3>Uploaded Documents:</h3>
              <ul>
                {uploadedFiles.map((filename, idx) => (
                  <li key={idx}>{filename}</li>
                ))}
              </ul>
            </div>
          )}
        </div>

        {/* Chat Section */}
        <div className="chat-section">
          <div className="chat-messages">
            {messages.length === 0 && (
              <div className="empty-state">
                <p>Upload a document and start asking questions!</p>
              </div>
            )}

            {messages.map((msg, idx) => (
              <div key={idx} className={`message ${msg.type}`}>
                <div className="message-content">{msg.text}</div>
                {msg.context && msg.context.length > 0 && (
                  <button
                    className="show-context-btn"
                    onClick={() => {
                      setCurrentContext(msg.context);
                      setShowContext(true);
                    }}
                  >
                    View {msg.numChunks} Source(s)
                  </button>
                )}
              </div>
            ))}

            {isQuerying && (
              <div className="message assistant">
                <div className="message-content typing">Thinking...</div>
              </div>
            )}

            <div ref={chatEndRef} />
          </div>

          <form onSubmit={handleSendMessage} className="chat-input-form">
            <input
              type="text"
              value={inputMessage}
              onChange={(e) => setInputMessage(e.target.value)}
              placeholder="Ask a question about your documents..."
              disabled={isQuerying}
              className="chat-input"
            />
            <button
              type="submit"
              disabled={!inputMessage.trim() || isQuerying}
              className="send-btn"
            >
              Send
            </button>
          </form>
        </div>

        {/* Context Panel */}
        {showContext && currentContext.length > 0 && (
          <div className="context-panel">
            <div className="context-header-bar">
              <h3>Retrieved Context</h3>
              <button
                onClick={() => setShowContext(false)}
                className="close-btn"
              >
                ✕
              </button>
            </div>
            <div className="context-content">
              {formatContext(currentContext)}
            </div>
          </div>
        )}
      </div>

      {error && (
        <div className="error-banner">
          {error}
          <button onClick={() => setError(null)} className="error-close">
            ✕
          </button>
        </div>
      )}
    </div>
  );
}

export default App;
