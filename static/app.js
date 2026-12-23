// Connects the page, the voice and the server.

import { renderFeedback } from "./feedback.js";
import { NaturalVoice } from "./natural-voice.js";
import { BrowserVoice, SPEAKERS, SpeechListener } from "./voice.js";

const MIC_LABELS = {
  ready: "Tap to talk",
  listening: "Listening… tap to send",
  thinking: "Margaret is thinking…",
  reviewing: "Looking back over your conversation…",
  speaking: "Tap to interrupt",
};

const MOOD_DESCRIPTIONS = {
  upset: "Margaret looks upset",
  guarded: "Margaret looks wary",
  relaxing: "Margaret is starting to relax",
  warm: "Margaret looks warm and at ease",
};

const SCREENS = ["welcome", "conversation", "feedback", "stepout", "ended"];

const page = Object.fromEntries(
  [
    ...SCREENS, "accent", "start", "portrait", "portrait-title", "caption", "heard", "mic", "typed", "message", "send", "done",
    "feedback-title", "feedback-body", "again",
    "stepout-title", "stepout-message", "finish", "resume", "restart", "problem",
  ].map((id) => [id, document.getElementById(id)]),
);

const voice = new NaturalVoice(new BrowserVoice(SPEAKERS.margaret));
// The step-out must work even if the server does not, so it always uses the browser's voice.
const practiceTool = new BrowserVoice(SPEAKERS.practiceTool);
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
page.done.addEventListener("click", finishWithFeedback);
page.again.addEventListener("click", () => showScreen("welcome"));
page.finish.addEventListener("click", finishAfterStepOut);
page.resume.addEventListener("click", resumeAfterStepOut);
page.restart.addEventListener("click", () => showScreen("welcome"));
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
    showHeard("");
    page.caption.textContent = "";
    showMood(session.mood);
    page.message.value = "";
    showScreen("conversation");
    if (!SpeechListener.isSupported) {
      showProblem("This browser can't listen. Please use Chrome or Edge, or type instead.");
    }
    await margaretSays(session.reply, session.mood);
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
    const { reply, status, mood } = await post("/api/turn", { session_id: sessionId, text, ...voiceClues });
    page.message.value = "";
    if (status === "active") await margaretSays(reply, mood);
    else stepOut(reply, status);
  } catch (error) {
    if (error.status === 404 || error.status === 409) showScreen("welcome");
    page.message.value = text; // so the student can send it again
    showProblem(error.message);
    setState("ready");
  }
}

async function margaretSays(text, mood) {
  setState("thinking");
  await voice.speak(text, () => {
    page.caption.textContent = text; // her words appear as she starts to say them
    showMood(mood);
    setState("speaking");
  });
  if (state === "speaking") setState("ready"); // the student may have interrupted
}

async function finishWithFeedback() {
  voice.cancel();
  showProblem("");
  setState("reviewing");
  try {
    renderFeedback(page["feedback-body"], await post("/api/review", { session_id: sessionId }));
    showScreen("feedback");
    page["feedback-title"].focus();
  } catch (error) {
    if (error.status === 404) showScreen("welcome");
    showProblem(error.status === 502 ? "The feedback didn't come through. Please try again." : error.message);
    setState("ready");
  }
}

/** Margaret's reply is gone. A different voice and screen take over. */
function stepOut(message, status) {
  const canResume = status === "paused";
  page["stepout-title"].textContent = canResume ? "Let's pause for a moment" : "Let's stop here";
  page["stepout-message"].textContent = message;
  page.resume.hidden = !canResume;
  showScreen("stepout");
  page["stepout-title"].focus();
  practiceTool.speak(message);
}

async function finishAfterStepOut() {
  practiceTool.cancel();
  showScreen("ended"); // never keep someone waiting here for the server
  await post("/api/end", { session_id: sessionId }).catch(() => {}); // it expires by itself anyway
}

async function resumeAfterStepOut() {
  practiceTool.cancel();
  showProblem("");
  try {
    await post("/api/resume", { session_id: sessionId });
    showHeard("");
    setState("ready");
    showScreen("conversation");
  } catch (error) {
    showProblem(error.message);
  }
}

function showScreen(name) {
  for (const screen of SCREENS) page[screen].hidden = screen !== name;
  document.body.dataset.screen = name;
}

function setState(next) {
  state = next;
  page.mic.dataset.state = next;
  page.portrait.dataset.speaking = next === "speaking";
  page.mic.textContent = MIC_LABELS[next];
  const waiting = next === "thinking" || next === "reviewing";
  page.mic.disabled = waiting || !SpeechListener.isSupported;
  page.send.disabled = page.done.disabled = waiting || next === "listening";
}

function showMood(mood) {
  if (!(mood in MOOD_DESCRIPTIONS)) return; // keep her last expression rather than none
  page.portrait.dataset.mood = mood;
  page["portrait-title"].textContent = MOOD_DESCRIPTIONS[mood];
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
