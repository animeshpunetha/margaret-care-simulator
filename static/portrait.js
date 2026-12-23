// Margaret's face: her mood, what she is doing, and small copies of it for the feedback.

export const MOOD_WORDS = {
  upset: "upset",
  guarded: "wary",
  relaxing: "a little more relaxed",
  warm: "warm and at ease",
};

const HEAD_AREA = "240 40 160 156";
const SVG = "http://www.w3.org/2000/svg";

const portrait = document.getElementById("portrait");
const title = document.getElementById("portrait-title");

export function showMood(mood) {
  if (!(mood in MOOD_WORDS)) return; // keep her last expression rather than none
  portrait.dataset.mood = mood;
  title.textContent = `Margaret looks ${MOOD_WORDS[mood]}`;
}

/** `activity` is ready, listening, thinking or speaking. */
export function showActivity(activity) {
  portrait.dataset.activity = activity;
}

/** A small picture of her face in the given mood. */
export function createFace(mood) {
  const face = document.createElementNS(SVG, "svg");
  face.setAttribute("viewBox", HEAD_AREA);
  face.setAttribute("aria-hidden", "true");
  face.classList.add("margaret");
  face.dataset.mood = mood;
  face.append(portrait.querySelector(".head").cloneNode(true));
  return face;
}
