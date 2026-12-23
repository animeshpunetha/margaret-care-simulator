// Connects the page, the voice and the server.

import { BrowserVoice, SpeechListener } from "./voice.js";

const MIC_LABELS = {
  ready: "Tap to talk",
  listening: "Listening… tap to send",
  thinking: "Margaret is thinking…",
  speaking: "Tap to interrupt",
};

const page = Object.fromEntries(
  ["welcome", "accent", "start", "conversation", "caption", "heard", "mic", "typed", "message", "send", "problem"]
    .map((id) => [id, document.getElementById(id)]),
);

const voice = new BrowserVoice();
const listener = new SpeechListener({
  onInterim: (text) => showHeard(text),
  onDone: (text, wordsPerMinute) => sendToMargaret(text, { interrupted, words_per_minute: wordsPerMinute }),
  onProblem: (message) => {
    showProblem(message);
    setState("ready");
  },
});

let sessionId = null;
let state = "ready";
let interrupted = false; // did the student start talking while she was?

page.start.addEventListener("click", startSession);
page.mic.addEventListener("click", pressMic);
page.typed.addEventListener("submit", (event) => {
  event.preventDefault();
  const text = page.message.value.trim();
  if (!text) return;
  voice.cancel();
  sendToMargaret(text);
});

async function startSession() {
  showProblem("");
  page.start.disabled = true;
  try {
    const session = await post("/api/session");
    sessionId = session.session_id;
    page.welcome.hidden = true;
    page.conversation.hidden = false;
    if (!SpeechListener.isSupported) {
      showProblem("This browser can't listen. Please use Chrome, or type instead.");
    }
    await margaretSays(session.reply);
  } catch (error) {
    showProblem(error.message);
  } finally {
    page.start.disabled = false;
  }
}

function pressMic() {
  if (state === "listening") {
    listener.stop();
    return;
  }
  interrupted = state === "speaking";
  voice.cancel(); // never listen while she is talking, or the mic would hear her
  showProblem("");
  showHeard("");
  setState("listening");
  listener.start(page.accent.value);
}

async function sendToMargaret(text, voiceClues = {}) {
  showProblem("");
  showHeard(text);
  setState("thinking");
  try {
    const { reply } = await post("/api/turn", { session_id: sessionId, text, ...voiceClues });
    page.message.value = "";
    await margaretSays(reply);
  } catch (error) {
    if (error.status === 404) returnToWelcome();
    page.message.value = text; // so the student can send it again
    showProblem(error.message);
    setState("ready");
  }
}

async function margaretSays(text) {
  page.caption.textContent = text;
  setState("speaking");
  await voice.speak(text);
  if (state === "speaking") setState("ready"); // the student may have interrupted
}

function returnToWelcome() {
  page.conversation.hidden = true;
  page.welcome.hidden = false;
}

function setState(next) {
  state = next;
  page.mic.dataset.state = next;
  page.mic.textContent = MIC_LABELS[next];
  page.mic.disabled = next === "thinking" || !SpeechListener.isSupported;
  page.send.disabled = next === "thinking" || next === "listening";
}

function showHeard(text) {
  page.heard.textContent = text && `You: ${text}`;
}

function showProblem(message) {
  page.problem.textContent = message;
}

async function post(url, body = {}) {
  let response;
  try {
    response = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  } catch {
    throw new Error("Can't reach the server. Is it still running?");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(data.message ?? "Something went wrong. Please try again.");
    error.status = response.status;
    throw error;
  }
  return data;
}
