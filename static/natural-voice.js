// A lifelike voice made by our own server. If it is not available, the backup voice speaks.

const SENTENCES = /.+?[.!?\u2026]+["'\u201d\u2019]?(?=\s|$)|.+$/gs;
const TIMEOUT_MS = 15_000;

/** Has the same `speak` and `cancel` as BrowserVoice, so either can be used. */
export class NaturalVoice {
  constructor(backup) {
    this.backup = backup;
    this.isSetUp = true;
    this.speech = null; // what is being said now
  }

  /** Calls `onStart` as she begins. Resolves when she finishes or is cancelled. */
  async speak(text, onStart = () => {}) {
    const speech = { cancelled: false, stopClip: () => {} };
    this.speech = speech;

    // One sentence at a time: she starts sooner, and the next one is made while she talks.
    const sentences = text.match(SENTENCES).map((sentence) => sentence.trim());
    let nextClip = this.fetchClip(sentences[0]);
    for (const [index, _] of sentences.entries()) {
      const clip = await nextClip;
      if (speech.cancelled) return;
      const announce = index === 0 ? onStart : undefined;
      if (!clip) {
        await this.backup.speak(sentences.slice(index).join(" "), announce);
        return;
      }
      if (index + 1 < sentences.length) nextClip = this.fetchClip(sentences[index + 1]);
      announce?.();
      await playClip(clip, speech);
      if (speech.cancelled) return;
    }
  }

  cancel() {
    if (this.speech) {
      this.speech.cancelled = true;
      this.speech.stopClip();
    }
    this.backup.cancel();
  }

  /** Resolves to the audio, or null if it could not be made. */
  async fetchClip(text) {
    if (!this.isSetUp) return null;
    try {
      const response = await fetch("/api/speech", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
        signal: AbortSignal.timeout(TIMEOUT_MS),
      });
      if (response.status === 503) this.isSetUp = false; // no point asking again
      return response.ok ? await response.blob() : null;
    } catch {
      return null;
    }
  }
}

function playClip(clip, speech) {
  return new Promise((resolve) => {
    const url = URL.createObjectURL(clip);
    const audio = new Audio(url);
    const finish = () => {
      audio.pause();
      URL.revokeObjectURL(url);
      resolve();
    };
    speech.stopClip = finish;
    audio.onended = finish;
    audio.onerror = finish;
    audio.play().catch(finish);
  });
}
