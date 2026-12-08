const form = document.querySelector("#chat-form");
const input = document.querySelector("#chat-input");
const sendButton = document.querySelector("#send-button");
const messagesContainer = document.querySelector("#chat-messages");
const suggestions = document.querySelector("#suggestions");
const conversation = [];

function addMessage(role, text, { typing = false } = {}) {
  const message = document.createElement("div");
  message.className = `message ${role === "user" ? "user-message" : "assistant-message"}`;

  if (role === "assistant") {
    const avatar = document.createElement("div");
    avatar.className = "message-avatar";
    avatar.textContent = "s.";
    message.append(avatar);
  }

  const content = document.createElement("div");
  content.className = "message-content";
  const paragraph = document.createElement("p");
  paragraph.textContent = text;
  if (typing) {
    paragraph.className = "typing-dots";
    paragraph.setAttribute("aria-label", "Assistant is thinking");
  }
  content.append(paragraph);
  if (!typing) {
    const time = document.createElement("span");
    time.className = "message-time";
    time.textContent = "JUST NOW";
    content.append(time);
  }
  message.append(content);
  messagesContainer.append(message);
  messagesContainer.scrollTop = messagesContainer.scrollHeight;
  return message;
}

async function submitMessage(text) {
  const messageText = text.trim();
  if (!messageText || sendButton.disabled) return;

  addMessage("user", messageText);
  conversation.push({ role: "user", content: messageText });
  input.value = "";
  input.style.height = "auto";
  suggestions.hidden = true;
  sendButton.disabled = true;
  input.disabled = true;
  const pending = addMessage("assistant", "···", { typing: true });

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ messages: conversation.slice(-20) }),
    });
    const result = await response.json();
    if (!response.ok) {
      throw new Error(result.detail || "Something went wrong. Please try again.");
    }
    pending.remove();
    conversation.push({ role: "assistant", content: result.reply });
    if (conversation.length > 20) conversation.splice(0, conversation.length - 20);
    addMessage("assistant", result.reply);
  } catch (error) {
    pending.remove();
    addMessage("assistant", error.message || "I couldn't connect just now. Please try again.");
  } finally {
    sendButton.disabled = false;
    input.disabled = false;
    input.focus();
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  submitMessage(input.value);
});

input.addEventListener("input", () => {
  input.style.height = "auto";
  input.style.height = `${Math.min(input.scrollHeight, 92)}px`;
});

input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});

suggestions.addEventListener("click", (event) => {
  const button = event.target.closest("button[data-prompt]");
  if (button) submitMessage(button.dataset.prompt);
});
