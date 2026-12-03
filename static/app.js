const form = document.getElementById("chat-form");
const input = document.getElementById("chat-input");
const submitBtn = document.getElementById("chat-submit");
const messagesEl = document.getElementById("chat-messages");
const chips = document.querySelectorAll(".chip");
const jumpToChatBtn = document.getElementById("jump-to-chat");

const history = [];
let isSending = false;

function appendMessage(text, variant) {
  const wrapper = document.createElement("div");
  wrapper.className = `message message-${variant}`;
  const p = document.createElement("p");
  p.textContent = text;
  wrapper.appendChild(p);
  messagesEl.appendChild(wrapper);
  messagesEl.scrollTop = messagesEl.scrollHeight;
  return wrapper;
}

function setLoadingState(loading) {
  isSending = loading;
  input.disabled = loading;
  submitBtn.disabled = loading;
  submitBtn.textContent = loading ? "..." : "Send";
  chips.forEach((chip) => {
    chip.disabled = loading;
  });
}

async function sendMessage(rawText) {
  const text = rawText.trim();
  if (!text || isSending) return;

  appendMessage(text, "user");
  input.value = "";
  setLoadingState(true);

  const thinkingEl = appendMessage("Thinking...", "assistant");

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message: text,
        history: history.slice(-8),
      }),
    });

    const data = await response.json().catch(() => ({}));
    thinkingEl.remove();

    if (!response.ok) {
      const detail = data.detail || "Unable to get a response right now.";
      appendMessage(detail, "error");
      return;
    }

    const reply = data.reply || "No response received.";
    appendMessage(reply, "assistant");

    history.push({ role: "user", content: text });
    history.push({ role: "assistant", content: reply });
  } catch {
    thinkingEl.remove();
    appendMessage("Network error while contacting the assistant. Please try again.", "error");
  } finally {
    setLoadingState(false);
    input.focus();
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  sendMessage(input.value);
});

chips.forEach((chip) => {
  chip.addEventListener("click", () => {
    const prompt = chip.getAttribute("data-prompt") || "";
    sendMessage(prompt);
  });
});

if (jumpToChatBtn) {
  jumpToChatBtn.addEventListener("click", () => {
    const assistant = document.getElementById("assistant");
    if (assistant) {
      assistant.scrollIntoView({ behavior: "smooth", block: "start" });
    }
    setTimeout(() => input.focus(), 250);
  });
}
