// Captions repeat the voiceover, so they are filled from data-say.
for (const el of document.querySelectorAll("[data-caption]")) {
  const say = el.closest(".frame").dataset.say;
  if (say) el.textContent = say;
}

const root = document.documentElement.classList;
root.add("show-safe");
addEventListener("keydown", (event) => event.key === "s" && root.toggle("show-safe"));
