// Runs in the storyboard page. Turns each <section class="frame"> into plain
// data: boxes, shadows, borders, images and text, in frame pixels, grouped by
// the [data-motion] or [data-persist] element they move with.
() => {
  const problems = [];
  const canvas = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
  const lang = document.documentElement.lang || "en";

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

  const MOVING = "[data-motion], [data-persist]";
  // Properties neither renderer draws, and the value that leaves them unused.
  const PLAIN = {
    backgroundImage: "none", filter: "none", backdropFilter: "none", transform: "none", rotate: "none", scale: "none", translate: "none",
    clipPath: "none", maskImage: "none", mixBlendMode: "normal", textShadow: "none", textDecorationLine: "none", outlineStyle: "none", webkitTextStrokeWidth: "0px",
  };

  const tokens = {};
  const fonts = [];
  for (const sheet of document.styleSheets)
    for (const rule of sheet.cssRules) {
      if (rule instanceof CSSFontFaceRule) {
        const get = (name) => rule.style.getPropertyValue(name);
        const url = /url\(["']?([^"')]+)/.exec(get("src"))?.[1];
        fonts.push({
          family: get("font-family").replace(/["']/g, ""),
          weight: get("font-weight") || "400",
          style: get("font-style") || "normal",
          url: url && decodeURIComponent(new URL(url, sheet.href || location.href).pathname),
        });
      } else if (rule.selectorText === ":root")
        for (const name of rule.style)
          if (name.startsWith("--") && CSS.supports("color", rule.style.getPropertyValue(name).trim()))
            tokens[name.slice(2)] = rgba(rule.style.getPropertyValue(name));
    }

  let rasters = 0;
  const frames = [...document.querySelectorAll("section.frame")].map((frame) => {
    const origin = frame.getBoundingClientRect();
    const box = (r) => ({ x: r.left - origin.left, y: r.top - origin.top, w: r.width, h: r.height });
    const complain = (el, message) =>
      problems.push(`${frame.id}: <${el.tagName.toLowerCase()}${el.className ? "." + (el.className.baseVal ?? el.className) : ""}> ${message}`);
    const groups = [];

    const groupOf = (el) => {
      const root = el.closest(MOVING) ?? frame;
      // What does not move shares a group only while nothing that moves comes between, to keep the drawing order.
      let group = root === frame ? groups.slice(-1).find((g) => g.root === frame) : groups.find((g) => g.root === root);
      if (!group) {
        const { motion, cue, delay, tilt, depth, persist } = root.dataset;
        group = {
          root,
          name: root === frame ? "static" : root.dataset.name || persist || root.className.split(" ")[0] || root.tagName.toLowerCase(),
          motion: motion || "none",
          cue: cue || null,
          delay: +(delay || 0),
          tilt: +(tilt || 0),
          depth: depth || "mid",
          persist: persist || null,
          ...box(root.getBoundingClientRect()),
          items: [],
        };
        groups.push(group);
        if (root !== frame && root.parentElement.closest(MOVING)) complain(root, "moves inside another moving element; only one of them may have data-motion or data-persist");
      }
      return group;
    };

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

    const text = (node) => {
      const el = node.parentElement;
      const css = getComputedStyle(el);
      const size = parseFloat(css.fontSize);
      const perWord = !!el.closest("[data-caption]");
      canvas.font = `${css.fontStyle} ${css.fontWeight} ${size}px ${css.fontFamily}`;
      const { fontBoundingBoxAscent: ascent, fontBoundingBoxDescent: descent } = canvas.measureText("H");
      const transform = { uppercase: (s) => s.toLocaleUpperCase(lang), lowercase: (s) => s.toLocaleLowerCase(lang) }[css.textTransform] ?? ((s) => s);
      const runs = [];
      let run = null;
      let word = -1;
      let inWord = false;
      const range = document.createRange();
      [...node.data].reduce((offset, char) => {
        range.setStart(node, offset);
        range.setEnd(node, offset + char.length);
        const rect = range.getClientRects()[0];
        const blank = /\s/.test(char);
        if (!blank && !inWord) word++;
        inWord = !blank;
        if (!rect || !rect.width || (blank && perWord)) run = null;
        else {
          const { x, y, w } = box(rect);
          if (!run || Math.abs(run.top - y) > 2) {
            if (blank) return offset + char.length;
            runs.push((run = { text: "", word, top: y, x, baseline: y + ascent, at: [], w: 0 }));
          }
          // One letter can become two in capitals: ß is SS.
          const letters = [...(blank ? " " : transform(char))];
          run.text += letters.join("");
          letters.forEach((_, i) => run.at.push(x - run.x + (w * i) / letters.length));
          if (!blank) run.w = x + w - run.x;
        }
        return offset + char.length;
      }, 0);
      if (!runs.length) return;
      for (const r of runs) {
        r.text = r.text.trimEnd();
        r.at.length = [...r.text].length;
        delete r.top;
      }
      const color = rgba(css.color);
      groupOf(el).items.push({
        type: "text", family: css.fontFamily.split(",")[0].replace(/["']/g, "").trim(), weight: +css.fontWeight, style: css.fontStyle,
        size, ascent, descent, color, opacity: opacity(el), spacing: parseFloat(css.letterSpacing) || 0,
        caption: perWord, bleed: !!el.closest("[data-bleed]"), backdrop: backdrop(el), overImage: !!el.closest("[data-over-image]"), runs,
      });
    };

    const image = (el, css, radius) => {
      const src = decodeURIComponent(new URL(el.currentSrc || el.src).pathname);
      const r = box(el.getBoundingClientRect());
      const inset = parseFloat(css.borderTopWidth);
      Object.assign(r, { x: r.x + inset, y: r.y + inset, w: r.w - 2 * inset, h: r.h - 2 * inset });
      // The part of the picture that shows, as object-fit and object-position leave it.
      if (!["fill", "cover", "contain"].includes(css.objectFit)) complain(el, `uses object-fit: ${css.objectFit}; use cover, contain or fill`);
      if (!/^[\d.]+% [\d.]+%$/.test(css.objectPosition)) complain(el, "needs its object-position in percentages");
      const [px, py] = css.objectPosition.split(" ").map((v) => parseFloat(v) / 100);
      const crop = { x: 0, y: 0, w: 1, h: 1 };
      const ratio = el.naturalWidth / el.naturalHeight / (r.w / r.h);
      if (css.objectFit === "cover") {
        crop.w = Math.min(1, 1 / ratio);
        crop.h = Math.min(1, ratio);
        crop.x = (1 - crop.w) * px;
        crop.y = (1 - crop.h) * py;
      } else if (css.objectFit === "contain") {
        const w = r.w * Math.min(1, ratio), h = r.h * Math.min(1, 1 / ratio);
        Object.assign(r, { x: r.x + (r.w - w) * px, y: r.y + (r.h - h) * py, w, h });
      }
      const shots = (el.dataset.shots || "").split(";").filter((s) => s.trim()).map((s) => {
        const [cue, scale, x, y] = s.trim().split(/\s+/);
        return { cue, scale: +scale, x: +x / 100, y: +y / 100 };
      });
      groupOf(el).items.push({ type: "image", file: src, name: src.split("/").pop().split(".")[0], ...r, radius: Math.max(0, radius - inset), crop, shots, opacity: opacity(el), safe: "safe" in el.dataset });
    };

    const walk = (el) => {
      const css = getComputedStyle(el);
      if (css.display === "none" || css.visibility === "hidden") return;
      const drawn = el.tagName === "svg" || (el.tagName === "IMG" && !/\.(png|jpe?g|webp)$/i.test(new URL(el.src).pathname));
      if (drawn || "raster" in el.dataset) {
        el.dataset.rasterId = ++rasters;
        groupOf(el).items.push({ type: "image", raster: rasters, name: el.tagName === "IMG" ? el.src.split("/").pop().split(".")[0] : el.getAttribute("aria-label") || el.dataset.name || "drawing", ...box(el.getBoundingClientRect()), radius: 0, crop: { x: 0, y: 0, w: 1, h: 1 }, shots: [], opacity: 1, safe: "safe" in el.dataset });
        return;
      }
      if (el !== frame) {
        for (const [prop, plain] of Object.entries(PLAIN))
          if (css[prop] !== plain) complain(el, `uses ${prop}, which only survives with data-raster`);
        if (["VIDEO", "CANVAS", "IFRAME", "INPUT", "TEXTAREA", "SELECT"].includes(el.tagName)) complain(el, "cannot be rebuilt; use a picture of it");
        if (css.display === "list-item" && css.listStyleType !== "none") complain(el, "has a list marker; use a real element");
        if (css.overflow !== "visible" && el.children.length) complain(el, "does not clip its children; round or crop the picture itself, or use data-raster");
        if (css.opacity !== "1" && (el.children.length || rgba(css.backgroundColor)[3])) complain(el, "fades several things as one; use translucent colours or data-raster");
        for (const pseudo of ["::before", "::after"])
          if (!["none", "normal"].includes(getComputedStyle(el, pseudo).content)) complain(el, `has ${pseudo} content; use a real element or data-raster`);
        const r = box(el.getBoundingClientRect());
        const radius = Math.min(parseFloat(css.borderTopLeftRadius) * (css.borderTopLeftRadius.endsWith("%") ? r.w / 100 : 1) || 0, r.w / 2, r.h / 2);
        const alpha = opacity(el);
        if (css.boxShadow !== "none") {
          const match = /^(rgba?\([^)]+\)|color\([^)]+\)) (-?[\d.]+)px (-?[\d.]+)px ([\d.]+)px (-?[\d.]+)px$/.exec(css.boxShadow);
          if (match) {
            const [dx, dy, blur, spread] = match.slice(2).map(Number);
            groupOf(el).items.push({ type: "shadow", x: r.x + dx - spread, y: r.y + dy - spread, w: r.w + 2 * spread, h: r.h + 2 * spread, sigma: Math.max(1, blur / 2), color: rgba(match[1]), opacity: alpha });
          } else complain(el, "needs a single outer box-shadow, or data-raster");
        }
        const fill = rgba(css.backgroundColor);
        if (fill[3]) groupOf(el).items.push({ type: "box", ...r, radius, color: fill, opacity: alpha });
        if (el.tagName === "IMG") image(el, css, radius);
        const border = parseFloat(css.borderTopWidth);
        if (["Width", "Style", "Color"].some((part) => new Set(["Top", "Right", "Bottom", "Left"].map((side) => css[`border${side}${part}`])).size > 1)) complain(el, "has uneven borders; use a separate element");
        if (new Set(["TopLeft", "TopRight", "BottomRight", "BottomLeft"].map((corner) => css[`border${corner}Radius`])).size > 1) complain(el, "has uneven corners, which need data-raster");
        if (border) {
          if (css.borderTopStyle !== "solid") complain(el, `has a ${css.borderTopStyle} border, which needs data-raster`);
          groupOf(el).items.push({ type: "ring", ...r, radius, border, color: rgba(css.borderTopColor), opacity: alpha });
        }
        if (el.matches(MOVING)) groupOf(el);
      }
      for (const child of el.childNodes)
        if (child.nodeType === Node.TEXT_NODE) { if (child.data.trim()) text(child); }
        else if (child.nodeType === Node.ELEMENT_NODE) walk(child);
    };
    walk(frame);

    const { say = "", voice, seconds, transition } = frame.dataset;
    return {
      id: frame.id, say: say.trim(), voice: voice || null, seconds: +(seconds || 0), transition: transition || "rise",
      width: origin.width, height: origin.height, background: rgba(getComputedStyle(frame).backgroundColor),
      groups: groups.map(({ root, ...group }) => group),
    };
  });

  const root = getComputedStyle(document.documentElement);
  const safe = Object.fromEntries(["top", "right", "bottom", "left"].map((side) => [side, parseFloat(root.getPropertyValue(`--safe-${side}`))]));
  return { language: lang, frames, fonts, tokens, safe, problems };
}
