// Turns the server's review into page content. Text is always added as text, never as HTML.

/** Fills `container` with feedback, reply times and cost. */
export function renderFeedback(container, review) {
  const body = review.feedback
    ? review.feedback.map(areaSection)
    : [element("p", "That was too short to give fair feedback. Try talking with Margaret for a little longer.")];
  container.replaceChildren(...body, element("p", figures(review), "figures"));
}

function areaSection({ area, quote, strength, improve }) {
  const section = element("section", "", "area");
  section.append(element("h2", area[0].toUpperCase() + area.slice(1)));
  if (quote) section.append(element("blockquote", `You said: “${quote}”`));
  if (strength) section.append(labelled("Did well", strength));
  if (improve) section.append(labelled("Try next time", improve));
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
