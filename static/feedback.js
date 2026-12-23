// Turns a finished visit into page content. Text is always added as text, never as HTML.

import { MOOD_WORDS, createFace } from "./portrait.js";

/**
 * Fills `container` with how Margaret felt, the feedback, reply times and cost.
 * `moments` starts with her greeting, then lists each exchange, as { said, reply, mood }.
 */
export function renderFeedback(container, review, moments) {
  const feedback = review.feedback
    ? review.feedback.map(areaSection)
    : [element("p", "That was too short to give fair feedback. Try talking with Margaret for a little longer.")];
  const journey = moments.length > 1 ? [moodJourney(moments)] : [];
  container.replaceChildren(...journey, ...feedback, element("p", figures(review), "figures"));
}

/** Her face as the student came in, and after each thing they said. Choosing one shows the words. */
function moodJourney(moments) {
  const section = element("section", "", "journey");
  const faces = element("div", "", "faces");
  const detail = element("div", "", "moment");
  detail.setAttribute("aria-live", "polite");

  const buttons = moments.map((moment, index) => {
    const button = element("button", "", "face");
    button.setAttribute("aria-label", `Moment ${index + 1}. Margaret looked ${MOOD_WORDS[moment.mood]}.`);
    button.append(createFace(moment.mood));
    button.addEventListener("click", () => choose(index));
    return button;
  });

  function choose(chosen) {
    buttons.forEach((button, index) => button.setAttribute("aria-pressed", index === chosen));
    const { said, reply, mood } = moments[chosen];
    detail.replaceChildren(
      ...(said ? [labelled("You", said)] : [element("p", "As you came in", "note")]),
      labelled("Margaret", reply),
      element("p", `She looked ${MOOD_WORDS[mood]}.`, "note"),
    );
  }

  faces.append(...buttons);
  section.append(
    element("h2", "How Margaret felt"),
    element("p", "Choose a face to see what was said.", "note"),
    faces,
    detail,
  );
  choose(firstChange(moments));
  return section;
}

/** The first moment her mood changed, which is usually the one worth looking at. */
function firstChange(moments) {
  const index = moments.findIndex(({ mood }, i) => i > 0 && mood !== moments[i - 1].mood);
  return Math.max(index, 0);
}

function areaSection({ area, quote, strength, improve }) {
  const section = element("section", "", "area");
  const notes = element("div");
  if (quote) notes.append(element("blockquote", `“${quote}”`));
  if (strength) notes.append(labelled("Did well", strength));
  if (improve) notes.append(labelled("Try next time", improve));
  section.append(element("h2", area[0].toUpperCase() + area.slice(1)), notes);
  return section;
}

function labelled(label, text) {
  const paragraph = element("p");
  paragraph.append(element("strong", `${label}: `), text);
  return paragraph;
}

function figures({ reply_times_ms: times, cost_usd: cost }) {
  const parts = [];
  if (times.length) {
    const average = times.reduce((sum, time) => sum + time, 0) / times.length;
    parts.push(`Average reply time: ${seconds(average)}. Slowest: ${seconds(Math.max(...times))}.`);
  }
  if (cost !== null) parts.push(`AI cost at paid prices: $${cost.toFixed(4)}.`);
  return parts.join(" ");
}

function seconds(milliseconds) {
  return `${(milliseconds / 1000).toFixed(1)} s`;
}

function element(tag, text = "", className = "") {
  const node = document.createElement(tag);
  node.textContent = text;
  node.className = className;
  return node;
}
