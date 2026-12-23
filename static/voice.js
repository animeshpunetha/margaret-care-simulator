// Ears and mouth. This file knows about browser speech and nothing about Margaret.

const SILENCE_BEFORE_SENDING_MS = 2500;

const MIN_WORDS_FOR_PACE = 8;
const MAX_PACE = 1000;

const LISTENING_PROBLEMS = {
  "not-allowed": "The microphone is blocked. Allow it from the icon beside the address bar, or type instead.",
  "audio-capture": "No microphone was found. Connect one, or type instead.",
  "network": "Speech recognition needs an internet connection. You can type instead.",
};

/** Turns speech into text. Give `onInterim` the words so far and `onDone` the final text
 * and the speaking speed in words per minute, or null if there was too little to judge. */
export class SpeechListener {
  static get isSupported() {
    return Boolean(window.SpeechRecognition || window.webkitSpeechRecognition);
  }

  constructor({ onInterim, onDone, onProblem }) {
    this.onInterim = onInterim;
    this.onDone = onDone;
    this.onProblem = onProblem;
    this.recognition = null;
  }

  start(language) {
    const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    const recognition = new Recognition();
    recognition.lang = language;
    recognition.continuous = true;
    recognition.interimResults = true;

    let text = "";
    let problem = null;
    let silenceTimer;
    let startedAt = null;
    let lastHeardAt = null;

    recognition.onspeechstart = () => {
      startedAt ??= performance.now();
    };
    recognition.onresult = (event) => {
      lastHeardAt = performance.now();
      startedAt ??= lastHeardAt;
      text = Array.from(event.results, (result) => result[0].transcript.trim()).join(" ").trim();
      this.onInterim(text);
      clearTimeout(silenceTimer);
      silenceTimer = setTimeout(() => recognition.stop(), SILENCE_BEFORE_SENDING_MS);
    };
    recognition.onerror = (event) => {
      problem = LISTENING_PROBLEMS[event.error] ?? null;
    };
    recognition.onend = () => {
      clearTimeout(silenceTimer);
      this.recognition = null;
      if (text) this.onDone(text, wordsPerMinute(text, lastHeardAt - startedAt));
      else this.onProblem(problem ?? "I didn't hear anything. Tap the button and try again.");
    };

    this.recognition = recognition;
    recognition.start();
  }

  stop() {
    this.recognition?.stop();
  }
}

function wordsPerMinute(text, durationMs) {
  const words = text.split(/\s+/).length;
  if (words < MIN_WORDS_FOR_PACE || durationMs <= 0) return null;
  return Math.min(Math.round(words / (durationMs / 60_000)), MAX_PACE);
}

const FEMALE_VOICE = /female|natasha|catherine|sonia|libby|hazel|susan|karen|zira/i;

/** Who is speaking. The practice tool must never be mistaken for Margaret. */
export const SPEAKERS = {
  margaret: { suits: (voice) => FEMALE_VOICE.test(voice.name), rate: 0.88 },
  practiceTool: { suits: (voice) => !FEMALE_VOICE.test(voice.name), rate: 1 },
};

/** Reads text aloud with the browser's built-in voices. */
export class BrowserVoice {
  constructor(speaker) {
    this.speaker = speaker;
    this.synth = window.speechSynthesis;
    this.synth?.getVoices(); // asks the browser to load its voices early
  }

  /** Calls `onStart` as she begins. Resolves when she finishes, is cancelled, or cannot speak. */
  speak(text, onStart = () => {}) {
    onStart();
    if (!this.synth) return Promise.resolve();
    return new Promise((resolve) => {
      // Kept on `this` because Chrome can drop an utterance that nothing refers to.
      this.utterance = new SpeechSynthesisUtterance(text);
      this.utterance.voice = chooseVoice(this.synth.getVoices(), this.speaker);
      this.utterance.rate = this.speaker.rate;
      this.utterance.onend = resolve;
      this.utterance.onerror = resolve;
      this.synth.speak(this.utterance);
    });
  }

  cancel() {
    this.synth?.cancel();
  }
}

/** Picks the English voice that best suits the speaker. */
function chooseVoice(voices, speaker) {
  const english = voices.filter((voice) => voice.lang.startsWith("en"));
  const best = (a, b) => (score(b, speaker) > score(a, speaker) ? b : a);
  return english.length ? english.reduce(best) : null;
}

/** Each check outweighs all the checks below it. */
function score(voice, speaker) {
  return (
    16 * speaker.suits(voice) +
    8 * voice.name.includes("Natural") + // Microsoft Edge's lifelike voices
    4 * voice.name.startsWith("Google") + // Chrome's online voices
    2 * voice.lang.startsWith("en-AU") +
    1 * voice.lang.startsWith("en-GB")
  );
}
