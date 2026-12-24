// Runs in the graphics page. Turns each <section class="frame"> into plain data
// in frame pixels: its size, background, text boxes and elements marked
// [data-safe]. The browser paints the page itself, so only what the checks
// need is extracted here.
() => {
  const canvas = document.createElement("canvas").getContext("2d", { willReadFrequently: true });

  // Any CSS colour as [r, g, b, a], 0..1.
  const rgba = (css) => {
    const plain = /^rgba?\(([\d.]+), ([\d.]+), ([\d.]+)(?:, ([\d.]+))?\)$/.exec(css);
    if (plain) return [plain[1] / 255, plain[2] / 255, plain[3] / 255, +(plain[4] ?? 1)];
    canvas.clearRect(0, 0, 1, 1);
    canvas.fillStyle = css;
    canvas.fillRect(0, 0, 1, 1);
    const [r, g, b, a] = canvas.getImageData(0, 0, 1, 1).data;
    return [r / 255, g / 255, b / 255, a / 255];
  };
  const over = (top, under) => top.slice(0, 3).map((c, i) => c * top[3] + under[i] * (1 - top[3])).concat(1);

  const frames = [...document.querySelectorAll("section.frame")].map((frame) => {
    const origin = frame.getBoundingClientRect();
    const box = (r) => ({ x: r.left - origin.left, y: r.top - origin.top, w: r.width, h: r.height });
    const opacity = (el) => {
      let value = 1;
      for (let e = el; e !== frame; e = e.parentElement) value *= getComputedStyle(e).opacity;
      return value;
    };
    const backdrop = (el) => {
      const layers = [];
      for (let e = el; e; e = e === frame ? null : e.parentElement) {
        const color = rgba(getComputedStyle(e).backgroundColor);
        if (color[3]) layers.unshift(color);
      }
      return layers.reduce((under, top) => over(top, under), [1, 1, 1, 1]);
    };
    const hasPicture = (el) => {
      for (let e = el; e; e = e.parentElement) {
        if (getComputedStyle(e).backgroundImage !== "none") return true;
        if (e === frame) break;
      }
      return false;
    };

    const texts = [];
    const safes = [];
    const walk = (el) => {
      const css = getComputedStyle(el);
      if (css.display === "none" || css.visibility === "hidden") return;
      if (el !== frame && "safe" in el.dataset)
        safes.push({ type: el.tagName.toLowerCase(), ...box(el.getBoundingClientRect()) });
      const color = rgba(css.color);
      const size = parseFloat(css.fontSize);
      for (const child of el.childNodes) {
        if (child.nodeType === Node.TEXT_NODE) {
          if (!child.data.trim()) continue;
          const range = document.createRange();
          range.selectNodeContents(child);
          // Rows come back as the font's full line box; keep a glyph-sized box so
          // tight leading does not read as overlapping lines.
          const rects = [...range.getClientRects()]
            .filter((r) => r.width && r.height)
            .map((r) => {
              const b = box(r);
              const h = Math.min(b.h, size * 0.72);
              return { ...b, y: b.y + (b.h - h) / 2, h };
            });
          if (!rects.length) continue;
          texts.push({
            text: child.data.trim().replace(/\s+/g, " "),
            size,
            color,
            opacity: opacity(el),
            backdrop: backdrop(el),
            bleed: !!el.closest("[data-bleed]"),
            overImage: !!el.closest("[data-over-image]") || hasPicture(el),
            rects,
          });
        } else if (child.nodeType === Node.ELEMENT_NODE) walk(child);
      }
    };
    walk(frame);

    const css = getComputedStyle(frame);
    return {
      id: frame.id,
      width: origin.width,
      height: origin.height,
      background: rgba(css.backgroundColor),
      backgroundImage: css.backgroundImage,
      texts,
      safes,
    };
  });

  return { frames, problems: [] };
}
