const conversationEl = document.getElementById("conversation");
const liveTranscriptEl = document.getElementById("live-transcript");
const modeChipEl = document.getElementById("mode-chip");
const chatForm = document.getElementById("chat-form");
const chatInput = document.getElementById("chat-input");
const alertBanner = document.getElementById("alert-banner");

const MODE_LABELS = {
  idle: "STANDBY",
  listening: "ESCUCHANDO",
  processing: "PROCESANDO",
  speaking: "HABLANDO",
};

let lastSeenExchange = "";

function setMode(mode) {
  document.body.className = `mode-${mode}`;
  modeChipEl.textContent = MODE_LABELS[mode] || "STANDBY";
  modeChipEl.className = `chip ${mode}`;
}

function addMessage(role, text) {
  const wrapper = document.createElement("div");
  wrapper.className = `message ${role === "user" ? "user-msg" : "jarvis-msg"}`;
  wrapper.innerHTML = `
    <span class="label">${role === "user" ? "USUARIO" : "JARVIS"}</span>
    <p></p>
  `;
  wrapper.querySelector("p").textContent = text;
  conversationEl.appendChild(wrapper);
  conversationEl.scrollTop = conversationEl.scrollHeight;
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
      addMessage("user", hud.last_user);
      addMessage("jarvis", hud.last_response);
    }
  }
}

async function loadHistory() {
  const response = await fetch("/api/history");
  const data = await response.json();
  conversationEl.innerHTML = `
    <div class="message jarvis-msg boot-msg">
      <span class="label">JARVIS</span>
      <p>Sistemas en linea. Interfaz HUD activa. A sus ordenes, senor.</p>
    </div>
  `;
  data.items.forEach((item) => {
    addMessage("user", item.user);
    addMessage("jarvis", item.jarvis);
  });
}

function connectEvents() {
  const source = new EventSource("/api/events");
  source.onmessage = (event) => {
    const hud = JSON.parse(event.data);
    applyHudState(hud);
  };
}

chatForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = chatInput.value.trim();
  if (!message) return;

  chatInput.value = "";
  setMode("processing");
  liveTranscriptEl.textContent = `Transcripcion: ${message}`;

  const response = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message }),
  });
  await response.json();
  liveTranscriptEl.textContent = "";
});

loadHistory();
fetchStatus();
connectEvents();
setInterval(fetchStatus, 10000);