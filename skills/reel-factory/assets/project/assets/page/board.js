// Captions repeat the voiceover, so they are filled from data-say.
for (const el of document.querySelectorAll("[data-caption]")) el.textContent = el.closest(".frame").dataset.say;

const root = document.documentElement.classList;
root.add("show-safe");
addEventListener("keydown", (event) => event.key === "s" && root.toggle("show-safe"));
