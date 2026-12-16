
function Sidebar({
  conversations,
  onSelectConversation,
  onNewChat
}) {
  return (
    <aside className="sidebar">
      <button
        className="new-chat-button"
        onClick={onNewChat}
      >
        + New Chat
      </button>

      <h3>Recent Conversations</h3>

      {conversations.length === 0 ? (
        <p className="empty-conversations">
          No conversations yet.
        </p>
      ) : (
        conversations.map((conversation) => (
          <button
            key={conversation.id}
            className="conversation-item"
            onClick={() => onSelectConversation(conversation.id)}
          >
            {conversation.title}
          </button>
        ))
      )}
    </aside>
  );
}

export default Sidebar;
