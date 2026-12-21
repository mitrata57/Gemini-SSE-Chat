
import { useState, useRef, useEffect, useCallback } from "react";
import "../App.css";
import { logoutUser } from "../utils/auth";
import Sidebar from "./Sidebar";

function Chat({ token, onLogout }) {
  const [prompt, setPrompt] = useState("");
  const [messages, setMessages] = useState([]);
  const [conversations, setConversations] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [isLoggingOut, setIsLoggingOut] = useState(false);
  const [conversationId, setConversationId] = useState(null);
  const [rateLimitError, setRateLimitError] = useState("");

  const messagesEndRef = useRef(null);

  // Fetch conversations from the backend
  const fetchConversations = useCallback(async () => {
    try {
      const response = await fetch(
        "http://localhost:5000/conversations",
        {
          headers: {
            Authorization: `Bearer ${token}`
          }
        }
      );

      if (!response.ok) {
        throw new Error("Could not fetch conversations");
      }

      const data = await response.json();
      setConversations(data);

    } catch (error) {
      console.error("Fetch conversations error:", error);
    }
  }, [token]);

  // Fetch conversations when Chat loads
  useEffect(() => {
    fetchConversations();
  }, [fetchConversations]);

  // Scroll to the latest message
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: "smooth"
    });
  }, [messages]);

  // Load messages when a conversation is selected
  const loadConversation = async (id) => {
    if (isLoading) return;

    setRateLimitError("");

    try {
      const response = await fetch(
        `http://localhost:5000/conversations/${id}/messages`,
        {
          headers: {
            Authorization: `Bearer ${token}`
          }
        }
      );

      if (response.status === 429) {
        setRateLimitError(
          "Too many requests. Please wait a moment before trying again."
        );
        return;
      }

      if (!response.ok) {
        throw new Error("Could not load conversation");
      }

      const data = await response.json();

      const loadedMessages = data.messages.map((message) => ({
        id: message.id,
        role: message.role,
        text: message.content
      }));

      setMessages(loadedMessages);
      setConversationId(id);
      setPrompt("");

    } catch (error) {
      console.error("Load conversation error:", error);
      alert("Could not load conversation.");
    }
  };

  // Logout
  const handleLogout = async () => {
    setIsLoggingOut(true);

    try {
      await logoutUser();
      onLogout();
    } catch (error) {
      console.error("Logout error:", error);
      alert("Logout failed. Please try again.");
    } finally {
      setIsLoggingOut(false);
    }
  };

  // Send a message
  const sendMessage = async (e) => {
    e.preventDefault();

    if (!prompt.trim()) return;

    const userPrompt = prompt;

    setIsLoading(true);

    setMessages((prev) => [
      ...prev,
      { role: "user", text: userPrompt },
      { role: "assistant", text: "" }
    ]);

    setPrompt("");

    try {
      let currentConversationId = conversationId;

      // Create a conversation if this is a new chat
      if (!currentConversationId) {
        const conversationResponse = await fetch(
          "http://localhost:5000/conversations",
          {
            method: "POST",
            headers: {
              Authorization: `Bearer ${token}`
            }
          }
        );

        if (!conversationResponse.ok) {
          throw new Error("Could not create conversation");
        }

        const conversationData = await conversationResponse.json();

        currentConversationId = conversationData.conversation_id;

        setConversationId(currentConversationId);

        // Refresh the sidebar after creating a conversation
        await fetchConversations();
      }

      // Send prompt to Gemini
      const response = await fetch("http://localhost:5000/ask", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({
          prompt: userPrompt,
          conversation_id: currentConversationId
        })
      });

      if (!response.ok) {
        throw new Error("Backend request failed");
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();

      let buffer = "";

      const appendText = (text) => {
        setMessages((prev) => {
          const updated = [...prev];
          const lastIndex = updated.length - 1;

          updated[lastIndex] = {
            ...updated[lastIndex],
            text: updated[lastIndex].text + text
          };

          return updated;
        });
      };

      const processEvent = (event) => {
        const text = event
          .split(/\r?\n/)
          .filter((line) => line.startsWith("data:"))
          .map((line) => line.slice(5).replace(/^ /, ""))
          .join("\n");

        if (text) {
          appendText(text);
        }
      };

      while (true) {
        const { done, value } = await reader.read();

        buffer += decoder.decode(value || new Uint8Array(), {
          stream: !done
        });

        let boundary;

        while ((boundary = buffer.indexOf("\n\n")) !== -1) {
          const event = buffer.slice(0, boundary);
          buffer = buffer.slice(boundary + 2);

          processEvent(event);
        }

        if (done) break;
      }

      if (buffer.trim()) {
        processEvent(buffer);
      }
      await fetchConversations();
    } catch (error) {
      console.error("Error:", error);

      setMessages((prev) => {
        const updated = [...prev];
        const lastIndex = updated.length - 1;

        updated[lastIndex] = {
          ...updated[lastIndex],
          text: "Something went wrong. Please try again."
        };

        return updated;
      });

    } finally {
      setIsLoading(false);
    }
  };

  // Start a new chat
  const startNewChat = () => {
    setMessages([]);
    setPrompt("");
    setConversationId(null);
    setRateLimitError("");
  };

  return (
    <div className="app">
      <header>
        <h1>All Rounder</h1>

        <button
          onClick={handleLogout}
          disabled={isLoading || isLoggingOut}
        >
          {isLoggingOut ? "Logging out..." : "Logout"}
        </button>
      </header>

      <div className="main-layout">
        <Sidebar
          conversations={conversations}
          onSelectConversation={loadConversation}
          onNewChat={startNewChat}
        />

        <main className="chat-container">

          {rateLimitError && (
            <div className="rate-limit-notice" role="alert">
              <span className="rate-limit-icon">!</span>
              <span>{rateLimitError}</span>
            </div>
          )}

          <div className="messages">
            {messages.length === 0 && (
              <p className="welcome">
                Hello! Ask me anything.
              </p>
            )}

            {messages.map((message, index) => (
              <div
                key={message.id ?? index}
                className={`message ${message.role}`}
              >
                <strong>
                  {message.role === "user" ? "You" : "AI"}
                </strong>

                <p>
                  {message.text ||
                    (message.role === "assistant" && isLoading
                      ? "Thinking..."
                      : "")}
                </p>
              </div>
            ))}

            <div ref={messagesEndRef} />
          </div>

          <form className="input-area" onSubmit={sendMessage}>
            <input
              type="text"
              placeholder="Ask something..."
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              disabled={isLoading || isLoggingOut}
            />

            <button
              type="submit"
              disabled={isLoading || isLoggingOut || !prompt.trim()}
            >
              {isLoading ? "Generating..." : "Send"}
            </button>
          </form>
        </main>
      </div>
    </div>
  );
}

export default Chat;
