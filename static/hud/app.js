const conversationEl = document.getElementById("conversation");
const liveTranscriptEl = document.getElementById("live-transcript");
const modeChipEl = document.getElementById("mode-chip");
const chatForm = document.getElementById("chat-form");
const chatInput = document.getElementById("chat-input");
const micBtn = document.getElementById("mic-btn");
const alertBanner = document.getElementById("alert-banner");
const chatFiltersEl = document.getElementById("chat-filters");
const topicBarEl = document.getElementById("topic-bar");

const MODE_LABELS = {
  idle: "STANDBY",
  listening: "ESCUCHANDO",
  processing: "PROCESANDO",
  speaking: "HABLANDO",
};

let lastSeenExchange = "";
let historyData = { sessions: [], topics: [] };
let activeFilter = "all";
let activeTopic = null;
let shouldStickToBottom = true;

function setMode(mode) {
  document.body.className = `mode-${mode}`;
  modeChipEl.textContent = MODE_LABELS[mode] || "STANDBY";
  modeChipEl.className = `chip ${mode}`;
}

function scrollConversationToBottom() {
  if (!shouldStickToBottom) return;
  conversationEl.scrollTop = conversationEl.scrollHeight;
}

function isNearBottom() {
  const threshold = 80;
  return (
    conversationEl.scrollHeight - conversationEl.scrollTop - conversationEl.clientHeight
    < threshold
  );
}

conversationEl.addEventListener("scroll", () => {
  shouldStickToBottom = isNearBottom();
});

function createMessage(role, text) {
  const wrapper = document.createElement("div");
  wrapper.className = `message ${role === "user" ? "user-msg" : "jarvis-msg"}`;
  wrapper.innerHTML = `
    <span class="label">${role === "user" ? "USUARIO" : "JARVIS"}</span>
    <p></p>
  `;
  wrapper.querySelector("p").textContent = text;
  return wrapper;
}

function createBootMessage() {
  const wrapper = document.createElement("div");
  wrapper.className = "message jarvis-msg boot-msg";
  wrapper.innerHTML = `
    <span class="label">JARVIS</span>
    <p>Sistemas en linea. Interfaz HUD activa. A sus ordenes, senor.</p>
  `;
  return wrapper;
}

function filterSessions(sessions) {
  if (activeFilter === "today") {
    return sessions.filter((session) => session.date_label === "Hoy");
  }
  return sessions;
}

function filterExchanges(exchanges) {
  if (!activeTopic) return exchanges;
  return exchanges.filter((exchange) => exchange.topic === activeTopic);
}

function renderTopicBar() {
  topicBarEl.innerHTML = "";
  if (!historyData.topics.length) return;

  const allPill = document.createElement("button");
  allPill.type = "button";
  allPill.className = `topic-pill ${activeTopic ? "" : "active"}`;
  allPill.textContent = "Todos los temas";
  allPill.addEventListener("click", () => {
    activeTopic = null;
    renderConversation();
  });
  topicBarEl.appendChild(allPill);

  historyData.topics.forEach((topic) => {
    const pill = document.createElement("button");
    pill.type = "button";
    pill.className = `topic-pill ${activeTopic === topic.name ? "active" : ""}`;
    pill.textContent = `${topic.name} (${topic.count})`;
    pill.addEventListener("click", () => {
      activeTopic = activeTopic === topic.name ? null : topic.name;
      renderConversation();
    });
    topicBarEl.appendChild(pill);
  });
}

function renderConversation() {
  conversationEl.innerHTML = "";
  conversationEl.appendChild(createBootMessage());

  const sessions = filterSessions(historyData.sessions || []);

  if (!sessions.length) {
    const empty = document.createElement("div");
    empty.className = "exchange-tag";
    empty.textContent = "Sin historial para este filtro";
    conversationEl.appendChild(empty);
    return;
  }

  sessions.forEach((session) => {
    const exchanges = filterExchanges(session.exchanges || []);
    if (!exchanges.length) return;

    const group = document.createElement("div");
    group.className = "session-group";

    const header = document.createElement("div");
    header.className = "session-header";
    header.innerHTML = `
      <span class="session-date">${session.date_label}</span>
      <span class="session-meta">
        ${session.start_time} - ${session.end_time}
        · ${session.dominant_topic}
        · ${exchanges.length} interacciones
      </span>
    `;
    group.appendChild(header);

    const thread = document.createElement("div");
    thread.className = "session-thread";

    exchanges.forEach((exchange) => {
      const block = document.createElement("div");
      block.className = "exchange-block";
      block.dataset.topic = exchange.topic;

      const tag = document.createElement("div");
      tag.className = "exchange-tag";
      tag.textContent = `${exchange.topic} · ${exchange.time}`;
      block.appendChild(tag);
      block.appendChild(createMessage("user", exchange.user));
      block.appendChild(createMessage("jarvis", exchange.jarvis));
      thread.appendChild(block);
    });

    group.appendChild(thread);
    conversationEl.appendChild(group);
  });

  renderTopicBar();
  scrollConversationToBottom();
}

async function loadHistory() {
  const response = await fetch("/api/history");
  historyData = await response.json();
  renderConversation();
}

function appendLiveExchange(user, jarvis) {
  const sessions = historyData.sessions || [];
  let session = sessions[sessions.length - 1];

  if (!session) {
    session = {
      id: 1,
      date_label: "Hoy",
      start_time: new Date().toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit" }),
      end_time: new Date().toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit" }),
      dominant_topic: "Conversacion",
      exchanges: [],
    };
    sessions.push(session);
  }

  const exchange = {
    user,
    jarvis,
    topic: "Conversacion",
    time: new Date().toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit" }),
  };
  session.exchanges.push(exchange);
  session.end_time = exchange.time;
  historyData.sessions = sessions;
  renderConversation();
}

async function fetchStatus() {
  const response = await fetch("/api/status");
  const data = await response.json();

  document.getElementById("clock-time").textContent = data.time;
  document.getElementById("clock-date").textContent = data.date;
  document.getElementById("weather-text").textContent = data.weather;
  document.getElementById("sys-battery").textContent = data.battery;
  document.getElementById("sys-facts").textContent = data.facts_count;

  const ollamaEl = document.getElementById("sys-ollama");
  ollamaEl.textContent = data.ollama_ok ? "ONLINE" : "OFFLINE";
  ollamaEl.className = data.ollama_ok ? "ok" : "bad";

  const netEl = document.getElementById("sys-net");
  netEl.textContent = data.internet_ok ? "ONLINE" : "OFFLINE";
  netEl.className = data.internet_ok ? "ok" : "bad";

  const remindersList = document.getElementById("reminders-list");
  remindersList.innerHTML = "";
  if (!data.reminders.length) {
    remindersList.innerHTML = '<li class="empty">Sin recordatorios</li>';
  } else {
    data.reminders.forEach((item) => {
      const li = document.createElement("li");
      li.textContent = `${item.remind_at} · ${item.text}`;
      remindersList.appendChild(li);
    });
  }

  applyHudState(data.hud);
}

function applyHudState(hud) {
  if (!hud) return;

  setMode(hud.mode || "idle");

  if (hud.transcript) {
    liveTranscriptEl.textContent = `Transcripcion: ${hud.transcript}`;
  } else {
    liveTranscriptEl.textContent = "";
  }

  if (hud.alert) {
    alertBanner.textContent = hud.alert;
    alertBanner.classList.remove("hidden");
  } else {
    alertBanner.classList.add("hidden");
  }

  if (hud.last_user && hud.last_response) {
    const key = `${hud.last_user}|||${hud.last_response}`;
    if (key !== lastSeenExchange) {
      lastSeenExchange = key;
      loadHistory();
    }
  }
}

function connectEvents() {
  const source = new EventSource("/api/events");
  source.onmessage = (event) => {
    const hud = JSON.parse(event.data);
    applyHudState(hud);
  };
}

async function sendMessage(message) {
  const text = message.trim();
  if (!text) return;

  setMode("processing");
  liveTranscriptEl.textContent = `Transcripcion: ${text}`;

  await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message: text }),
  });

  liveTranscriptEl.textContent = "";
  await loadHistory();
}

chatForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = chatInput.value.trim();
  if (!message) return;
  chatInput.value = "";
  await sendMessage(message);
});

chatFiltersEl.addEventListener("click", (event) => {
  const button = event.target.closest(".filter-chip");
  if (!button) return;

  activeFilter = button.dataset.filter;
  chatFiltersEl.querySelectorAll(".filter-chip").forEach((chip) => {
    chip.classList.toggle("active", chip === button);
  });
  renderConversation();
});

function setupBrowserMic() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    micBtn.title = "Microfono del navegador no disponible. Usa python jarvis.py --hud";
    return;
  }

  const recognition = new SpeechRecognition();
  recognition.lang = "es-ES";
  recognition.interimResults = true;
  recognition.continuous = false;

  let listening = false;

  micBtn.addEventListener("click", () => {
    if (listening) {
      recognition.stop();
      return;
    }
    recognition.start();
  });

  recognition.onstart = () => {
    listening = true;
    micBtn.classList.add("active");
    setMode("listening");
    liveTranscriptEl.textContent = "Escuchando...";
  };

  recognition.onresult = (event) => {
    const transcript = Array.from(event.results)
      .map((result) => result[0].transcript)
      .join("");
    chatInput.value = transcript;
    liveTranscriptEl.textContent = `Transcripcion: ${transcript}`;
  };

  recognition.onend = async () => {
    listening = false;
    micBtn.classList.remove("active");
    const message = chatInput.value.trim();
    if (message) {
      chatInput.value = "";
      await sendMessage(message);
    } else {
      setMode("idle");
      liveTranscriptEl.textContent = "";
    }
  };

  recognition.onerror = () => {
    listening = false;
    micBtn.classList.remove("active");
    setMode("idle");
    liveTranscriptEl.textContent = "No pude escuchar desde el navegador.";
  };
}

setupBrowserMic();
loadHistory();
fetchStatus();
connectEvents();
setInterval(fetchStatus, 10000);