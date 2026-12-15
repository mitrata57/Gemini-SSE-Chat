
import { useState, useRef, useEffect } from "react";
import "../App.css";
import { logoutUser } from "../utils/auth";

function Chat({ token, onLogout }) {
  const [prompt, setPrompt] = useState("");
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [isLoggingOut, setIsLoggingOut] = useState(false);

  const messagesEndRef = useRef(null);
  const [conversationId, setConversationId] = useState(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: "smooth"
    });
  }, [messages]);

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

      if (!currentConversationId) {
        const conversationResponse = await fetch(
          "http://localhost:5000/conversations",
          {
            method: "POST",
            headers: {
              "Authorization": `Bearer ${token}`
            }
          }
        );

        if (!conversationResponse.ok) {
          throw new Error("Could not create conversation");
        }

        const conversationData = await conversationResponse.json();

        currentConversationId = conversationData.conversation_id;

        setConversationId(currentConversationId);
      }

      const response = await fetch("http://localhost:5000/ask", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${token}`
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

        if (value) {
          console.log(
            "Received at:",
            new Date().toLocaleTimeString(),
            "Bytes:",
            value.length
          );
        }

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

  const startNewChat = () => {
    setMessages([]);
    setPrompt("");
    setConversationId(null);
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

        <aside className="sidebar">
          <button
            className="new-chat-button"
            onClick={startNewChat}
            disabled={isLoading || isLoggingOut}
          >
            + New Chat
          </button>

          <h3>Recent Conversations</h3>

          <p className="empty-conversations">
            Your conversations will appear here.
          </p>
        </aside>

        <main className="chat-container">

          <div className="messages">
            {messages.length === 0 && (
              <p className="welcome">
                Hello! Ask me anything.
              </p>
            )}

            {messages.map((message, index) => (
              <div
                key={index}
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
