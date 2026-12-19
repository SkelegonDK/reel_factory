// Colours come from tokens.css, so a value is written in one place.
const style = getComputedStyle(document.documentElement);

for (const el of document.querySelectorAll("[data-token]")) {
  const name = `--${el.dataset.token}`;
  const swatch = Object.assign(document.createElement("i"), { style: `background: var(${name})` });
  const label = Object.assign(document.createElement("b"), { textContent: el.dataset.token });
  const value = Object.assign(document.createElement("code"), { textContent: style.getPropertyValue(name) });
  el.prepend(swatch, label, value);
}

const luminance = (color) => {
  const [r, g, b] = color.match(/[\d.]+/g).map((c) => (c / 255 <= 0.04045 ? c / 3294.6 : ((c / 255 + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};

for (const el of document.querySelectorAll("[data-pair]")) {
  const [text, surface] = el.dataset.pair.split(" ");
  Object.assign(el.style, { color: `var(--${text})`, background: `var(--${surface})` });
  const { color, backgroundColor } = getComputedStyle(el);
  const [light, dark] = [luminance(color), luminance(backgroundColor)].sort((a, b) => b - a);
  const ratio = (light + 0.05) / (dark + 0.05);
  el.append(Object.assign(document.createElement("code"), { textContent: `${text} on ${surface}, ${ratio.toFixed(1)}:1` }));
}

// The single-file page keeps the result, so this runs once.
document.currentScript.remove();
