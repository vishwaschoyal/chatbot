const chatBox = document.getElementById("chat-box");
const input = document.getElementById("user-input");
const sendBtn = document.getElementById("send-btn");
const conversationList = document.getElementById("conversation-list");
const newChatBtn = document.getElementById("new-chat-btn");

let currentChatId = null;
let currentChatName = "";

// Load sidebar chats
async function loadChatsSidebar() {
    try {
        const res = await fetch("/get_chats");
        const chats = await res.json();
        conversationList.innerHTML = "";
        chats.forEach(chat => {
            const li = document.createElement("li");
            li.textContent = chat.chat_name || "Unnamed Chat";
            li.dataset.chatId = chat.chat_id;
            li.onclick = () => loadChat(chat.chat_id, chat.chat_name);
            conversationList.appendChild(li);
        });
    } catch (e) {
        console.error("Failed to load chats:", e);
    }
}

// Load chat by ID
async function loadChat(chatId, chatName) {
    try {
        const res = await fetch("/load_chat", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({ chat_id: chatId })
        });
        const data = await res.json();
        currentChatId = data.chat_id;
        currentChatName = chatName || "Unnamed Chat";
        renderHistory(data.history);
    } catch (e) {
        console.error("loadChat error:", e);
    }
}

// Render chat messages
function renderHistory(history) {
    chatBox.innerHTML = "";
    for (const msg of history) {
        const div = document.createElement("div");
        div.classList.add("message", msg.role === "user" ? "user-msg" : "bot-msg");
        if (msg.role === "user") {
            div.innerHTML = `<b>You:</b><br>${escapeHtml(msg.content)}`;
        } else {
            div.innerHTML = `<b>Bot:</b><br>${marked.parse(msg.content)}`;
        }
        chatBox.appendChild(div);
    }
    chatBox.scrollTop = chatBox.scrollHeight;
}

// Escape HTML for user messages
function escapeHtml(unsafe) {
    return unsafe
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
}

// Send user message
async function sendMessage() {
    const message = input.value.trim();
    if (!message) return;
    input.value = "";

    if (!currentChatId) {
        currentChatName = prompt("Enter a name for this chat:") || "Unnamed Chat";
    }

    chatBox.innerHTML += `<div class="message user-msg"><b>You:</b><br>${escapeHtml(message)}</div>`;
    chatBox.scrollTop = chatBox.scrollHeight;

    try {
        const res = await fetch("/chat", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({ message, chat_id: currentChatId, chat_name: currentChatName })
        });
        const data = await res.json();
        currentChatId = data.chat_id;
        renderHistory(data.history);
        loadChatsSidebar();
    } catch (e) {
        console.error("sendMessage error:", e);
        chatBox.innerHTML += `<div class="message bot-msg" style="color:red;"><b>Error:</b> Could not connect to server.</div>`;
        chatBox.scrollTop = chatBox.scrollHeight;
    }
}

// New chat
newChatBtn.onclick = () => {
    currentChatId = null;
    currentChatName = "";
    chatBox.innerHTML = "";
};

sendBtn.onclick = sendMessage;
input.addEventListener("keypress", e => { if (e.key === "Enter") sendMessage(); });

// Initial sidebar load
loadChatsSidebar();
