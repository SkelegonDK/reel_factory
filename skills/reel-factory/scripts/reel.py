# /// script
# requires-python = ">=3.11"
# dependencies = ["playwright>=1.50", "fonttools>=4.55", "brotli>=1.1"]
# ///
"""Turn a storyboard.html into a rendered reel, or graphics.html into still images.

  uv run reel.py doctor                            what this machine can render with
  uv run reel.py new <name> --platform <id> ...    create a reel folder in the current directory
  uv run reel.py new <name> --format <id> ...      create a still graphics folder
  uv run reel.py pages <dir>                       write the HTML pages as single files
  uv run reel.py storyboard <dir>                  measure and check the five frames
  uv run reel.py graphics <dir>                    measure and check the still graphics
  uv run reel.py voices [--language da]            list ElevenLabs voices
  uv run reel.py voice <dir> --voice-id <id>       record the voiceover
  uv run reel.py build <dir>                       build source/: the Blender file or Remotion project
  uv run reel.py still <dir> [--at 1.5 ...]        render test frames
  uv run reel.py render <dir> [--master]           render and verify videos or stills in exports/
"""

import argparse
import base64
import html
import json
import math
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from functools import cache
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
ASSETS = SKILL / "assets"
PLATFORMS = json.loads((SKILL / "scripts/platforms.json").read_text())
GRAPHICS = json.loads((SKILL / "scripts/graphics.json").read_text())
SIDES = ["top", "right", "bottom", "left"]
ORIGIN = "http://reel.local"
ELEVENLABS = "https://api.elevenlabs.io"

LEAD, TAIL, HOLD = 0.35, 0.45, 1.8  # seconds before a line, after it, and after the last one
EXIT = 8  # frames a beat's content takes to leave before the next beat


def run(*command, **kwargs):
    return subprocess.run([str(c) for c in command], check=True, **kwargs)


def ffmpeg(*args, **kwargs):
    run("ffmpeg", "-v", "error", "-y", *args, **kwargs)


def find(name, env, *places):
    candidates = [os.environ.get(env), shutil.which(name), *places]
    return next((str(c) for c in candidates if c and Path(c).exists()), None)


@cache
def blender():
    """Blender 5.3 or newer, the series build.py is tested with."""
    home = Path.home() / "Applications/Blender.app/Contents/MacOS/Blender"
    windows = sorted(Path("C:/Program Files/Blender Foundation").glob("*/blender.exe"), reverse=True)
    path = find("blender", "BLENDER", "/Applications/Blender.app/Contents/MacOS/Blender", home, *windows)
    if path:
        version = re.search(r"Blender (\d+)\.(\d+)", run(path, "--version", capture_output=True, text=True).stdout)
        if version and (int(version[1]), int(version[2])) >= (5, 3):
            return path
        print(f"{path} is older than Blender 5.3, so it is not used. Get the latest from https://www.blender.org/download/")


def chrome():
    names = ["google-chrome-stable", "chromium", "chromium-browser", "chrome"]
    mac, windows = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "C:/Program Files/Google/Chrome/Application/chrome.exe"
    return find("google-chrome", "CHROME", mac, windows, *map(shutil.which, names))


def config(project):
    return json.loads((project / "reel.json").read_text())


def graphics_config(project):
    return json.loads((project / "graphics.json").read_text())


# --- Platforms ---------------------------------------------------------------------


def frame_spec(ids):
    """One frame that satisfies every chosen platform: the largest margin per side."""
    sizes = {tuple(PLATFORMS[i]["size"]) for i in ids}
    if len(sizes) > 1:
        sys.exit(f"{', '.join(ids)} need different frame sizes {sorted(sizes)}; make one project per size.")
    safe = [max(PLATFORMS[i]["safe"][side] for i in ids) for side in range(4)]
    rails = [PLATFORMS[i]["rail"] for i in ids if "rail" in PLATFORMS[i]]
    return sizes.pop(), dict(zip(SIDES, safe)), rails


def graphic_spec(ids):
    """The size and safe margins of each still graphic format."""
    if not ids:
        sys.exit("error: select at least one graphic format.")
    if len(set(ids)) != len(ids):
        sys.exit(f"duplicate --format in {ids}; each format appears once.")
    return {i: GRAPHICS[i] for i in ids}


# --- Commands: doctor, new ------------------------------------------------------------


def doctor(_):
    tools = {
        "blender": (blender(), "the Blender renderer: https://www.blender.org/download/"),
        "chrome": (chrome(), "required: measures the storyboard"),
        "ffmpeg": (shutil.which("ffmpeg"), "required: audio and encoding"),
        "ffprobe": (shutil.which("ffprobe"), "required: verifies the result"),
        "bun": (shutil.which("bun"), "only for the Remotion renderer"),
    }
    for name, (path, purpose) in tools.items():
        print(f"{'ok' if path else 'MISSING':8}{name:9}{path or purpose}")
    print(f"{'ok' if os.environ.get('ELEVENLABS_API_KEY') else 'unset':8}ELEVENLABS_API_KEY (only for a voiceover without an MCP server)")
    print("engine:", "blender" if blender() else "remotion")


def scaffold(project, page, values):
    shutil.copytree(ASSETS / "project", project, dirs_exist_ok=True)
    for folder in ["brand/fonts", "media", "audio"]:
        (project / "assets" / folder).mkdir(parents=True, exist_ok=True)
    if page == "graphics":
        (project / "assets/pages/storyboard.html").unlink()
        shutil.copyfile(ASSETS / "graphics/brief.md", project / "brief.md")
        shutil.copyfile(ASSETS / "graphics/graphics.html", project / "assets/pages/graphics.html")
    for name in ["assets/pages/brand-guidelines.html", f"assets/pages/{page}.html", "brief.md"]:
        file = project / name
        fields = values.copy()
        if file.suffix == ".html":
            for key in ("title", "language"):
                fields[key] = html.escape(fields[key])
        file.write_text(re.sub(r"\{\{(\w+)\}\}", lambda m: str(fields[m[1]]), file.read_text()))


def new(args):
    project = args.project
    if project.exists() and any(project.iterdir()):
        sys.exit(f"{project} is not empty.")
    if args.format:
        return new_graphics(args)
    (width, height), safe, _ = frame_spec(args.platform)
    title = args.title or project.name
    values = {
        "title": title, "language": args.language, "platforms": ", ".join(args.platform), "seconds": args.seconds,
        "width": width, "height": height, "zoom": f"{min(540 / width, 640 / height):.2f}",
        "headline": round(88 * min(width, height) / 1080), "gap": round(32 * min(width, height) / 1080), **safe,
    }
    scaffold(project, "storyboard", values)
    settings = {
        "title": title, "platforms": args.platform, "seconds": args.seconds, "fps": 30,
        "beats_approved": False,
        "engine": "blender" if blender() else "remotion",
        "voice": None, "music": None, "grain": 0.03,
    }
    (project / "reel.json").write_text(json.dumps(settings, indent=2) + "\n")
    print(f"{project}: {width}x{height}, safe zone {safe}, engine {settings['engine']}")


def new_graphics(args):
    project = args.project
    formats = list(dict.fromkeys(args.format))
    specs = graphic_spec(formats)
    title = args.title or project.name
    styles, frames = [], []
    for name in formats:
        spec = specs[name]
        width, height = spec["size"]
        top, right, bottom, left = spec["safe"]
        zoom = f"{min(540 / width, 400 / height, 1):.2f}"
        headline = round(88 * min(width, height) / 1080)
        styles.append(
            f"      /* {spec['label']}: {width}x{height} */\n"
            f"      #{name} {{ --w: {width}px; --h: {height}px; --zoom: {zoom}; --headline: {headline}px; "
            f"--safe-top: {top}px; --safe-right: {right}px; --safe-bottom: {bottom}px; --safe-left: {left}px; }}"
        )
        frames.append(
            f'    <section class="frame" id="{name}" style="background: var(--surface)">\n'
            f'      <div class="copy"><p class="headline">FILLME</p></div>\n'
            f"    </section>"
        )
    values = {
        "title": title, "language": args.language, "formats": ", ".join(specs[n]["label"] for n in formats),
        "styles": "\n".join(styles), "frames": "\n".join(frames),
    }
    scaffold(project, "graphics", values)
    (project / "graphics.json").write_text(json.dumps({"title": title, "formats": formats, "language": args.language}, indent=2) + "\n")
    print(f"{project}: " + ", ".join(f"{n} {specs[n]['size'][0]}x{specs[n]['size'][1]}" for n in formats))


# --- Storyboard: measure and check -------------------------------------------------------


def local_file(project, folder, link):
    """The file a page in `folder` links to, if it is inside the project."""
    file = folder / urllib.parse.unquote(link)
    return file if file.resolve().is_relative_to(project) and file.is_file() else None


def serve(project):
    """Serve the project to the page; nothing else may load, so renders never depend on the network."""

    def handle(route):
        file = local_file(project, project, urllib.parse.urlparse(route.request.url).path.lstrip("/"))
        if file and route.request.url.startswith(ORIGIN):
            route.fulfill(body=file.read_bytes(), content_type=mimetypes.guess_type(file.name)[0] or "application/octet-stream")
        else:
            route.abort()

    return handle


def pages(args):
    """Write the brand guidelines and the storyboard as single files, which open correctly in any viewer."""
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=chrome())
        page = browser.new_page()
        page.route("**/*", serve(args.project))
        for source in sorted((args.project / "assets/pages").glob("*.html")):
            if "FILLME" in source.read_text():
                print(f"not written yet: {source} still contains FILLME")
                continue
            page.goto(f"{ORIGIN}/assets/pages/{source.name}")
            note = f"<!-- Written by reel.py. Edit assets/pages/{source.name} instead. -->"
            target = args.project / source.name
            target.write_text(single_file(page.content(), source.parent, args.project).replace("<html", f"{note}\n<html", 1))
            print(target)
        browser.close()


def single_file(text, folder, project):
    """Put the styles, scripts, fonts and pictures a page links to inside it, but nothing from outside the project."""

    def embed(text, pattern, folder):
        def data(match):
            if match[2].startswith(("data:", "#")):
                return match[0]
            file = local_file(project, folder, html.unescape(match[2]))
            if not file:
                return match[0]
            kind = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
            return f"{match[1]}data:{kind};base64,{base64.b64encode(file.read_bytes()).decode()}{match[3]}"

        return re.sub(pattern, data, text)

    def css(text, folder):
        return embed(text, r"""(url\(["']?)([^"')]+)(["']?\))""", folder)

    def style(match):
        file = local_file(project, folder, html.unescape(match[1]))
        if not file:
            return match[0]
        return f"<style>\n{css(file.read_text(), file.parent)}</style>"

    def script(match):
        file = local_file(project, folder, html.unescape(match[1]))
        return f"<script>\n{file.read_text()}</script>" if file else match[0]

    text = re.sub(r'<style\b[^>]*>.*?</style>| style="[^"]*"', lambda m: css(m[0], folder), text, flags=re.S)
    text = re.sub(r'<link rel="stylesheet" href="([^"]+)">', style, text)
    text = re.sub(r'<script src="([^"]+)"></script>', script, text)
    return embed(text, r'(<img[^>]*? src=")([^"]+)(")', folder)


def open_board(page, project, name):
    """Wait for local assets before measuring either kind of board."""
    failed = []
    page.route("**/*", serve(project))
    page.on("requestfailed", lambda request: failed.append(f"cannot load {request.url.removeprefix(ORIGIN + '/')}"))
    page.on("pageerror", lambda error: failed.append(f"script error: {error}"))
    page.goto(f"{ORIGIN}/assets/pages/{name}.html")
    broken = page.evaluate("""async () => {
        document.documentElement.classList.remove("show-safe");
        document.documentElement.classList.add("measure");
        const images = [...document.images].map(async image => {
            try { await image.decode(); }
            catch { return image.currentSrc || image.src; }
        });
        await document.fonts.ready;
        return (await Promise.all(images)).filter(Boolean);
    }""")
    failed.extend(f"cannot decode {url[:160]}" for url in broken)
    if failed:
        sys.exit("\n".join(sorted(set(failed))))


def measure(project):
    """Everything on the five frames, as data; writes frame pictures and rasters to build/."""
    from playwright.sync_api import sync_playwright

    for folder in ["frames-html", "raster"]:
        shutil.rmtree(project / "build" / folder, ignore_errors=True)
        (project / "build" / folder).mkdir(parents=True)
    (width, height), _, _ = frame_spec(config(project)["platforms"])
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=chrome())
        page = browser.new_page(viewport={"width": max(2000, width + 800), "height": max(2000, height + 800)}, device_scale_factor=1 if max(width, height) >= 3000 else 2)
        open_board(page, project, "storyboard")
        board = page.evaluate((SKILL / "scripts/extract.js").read_text())
        ids = [frame["id"] for frame in board["frames"]]
        if len(set(ids)) < len(ids) or not all(re.fullmatch(r"[a-zA-Z][\w-]*", i) for i in ids):
            sys.exit(f"error: every frame needs its own id of letters and digits, starting with a letter; found {ids}")
        for show_safe in [False, True]:
            page.evaluate("(on) => document.documentElement.classList.toggle('show-safe', on)", show_safe)
            for frame in board["frames"]:
                name = frame["id"] + ("-safe" if show_safe else "")
                page.locator(f"#{frame['id']}").screenshot(path=project / f"build/frames-html/{name}.png", scale="css")
        page.evaluate("document.documentElement.classList.remove('show-safe'); document.documentElement.classList.add('raster')")
        for frame in board["frames"]:
            for item in (i for g in frame["groups"] for i in g["items"] if "raster" in i):
                rasterize(page, project, frame, item)
        browser.close()
    return board


def rasterize(page, project, frame, item):
    """Photograph one element alone, at twice the size, on transparency."""
    x, y = math.floor(item["x"]) - 2, math.floor(item["y"]) - 2
    w, h = math.ceil(item["x"] + item["w"]) + 2 - x, math.ceil(item["y"] + item["h"]) + 2 - y
    offset = page.evaluate(
        """([id, frame]) => {
          document.querySelector(".raster-target")?.classList.remove("raster-target");
          document.querySelector(`[data-raster-id="${id}"]`).classList.add("raster-target");
          const r = document.getElementById(frame).getBoundingClientRect();
          return [r.left + scrollX, r.top + scrollY];
        }""",
        [item["raster"], frame["id"]],
    )
    # Keep what bleeds off the frame, up to the page margin in board.css: the camera moves.
    left, top = max(-400, x), max(-400, y)
    right, bottom = min(frame["width"] + 400, x + w), min(frame["height"] + 400, y + h)
    item["seen"] = {side: item[side] for side in "xywh"}  # without the margin, for the checks
    item.update(x=left, y=top, w=right - left, h=bottom - top, file=f"/build/raster/{item.pop('raster')}.png")
    clip = {"x": offset[0] + left, "y": offset[1] + top, "width": right - left, "height": bottom - top}
    page.screenshot(path=project / item["file"][1:], clip=clip, omit_background=True, full_page=True)


def bare(word):
    return re.sub(r"[^\w]", "", word).casefold()


def cue_index(say, cue):
    """Which spoken word a cue names: the first that starts with it, ignoring case."""
    return next((i for i, word in enumerate(say.split()) if bare(word).startswith(bare(cue))), None)


def luminance(color):
    r, g, b = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in color[:3]]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(color, backdrop, opacity):
    a = color[3] * opacity
    seen = [c * a + b * (1 - a) for c, b in zip(color, backdrop)]
    lighter, darker = sorted([luminance(seen), luminance(backdrop)], reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def overlap(a, b):
    return min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"]) > 1 and min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"]) > 1


def boxes(item):
    if item["type"] != "text":
        return [item.get("seen", item)]
    return [{"text": r["text"], "x": r["x"], "y": r["baseline"] - 0.72 * item["size"], "w": r["w"], "h": 0.72 * item["size"]} for r in item["runs"]]


def check(project, board):
    """Errors stop the build; warnings are for the designer's judgement."""
    errors, warnings = list(board["problems"]), []
    (width, height), safe, rails = frame_spec(config(project)["platforms"])
    if board["safe"] != safe:
        errors.append(f"storyboard.html declares safe zone {board['safe']}, but the platforms in reel.json need {safe}")
    for file in ["assets/pages/brand-guidelines.html", "assets/brand/tokens.css", "brief.md", "assets/pages/storyboard.html"]:
        if "FILLME" in (project / file).read_text():
            errors.append(f"{file} still contains FILLME")
    if len(board["frames"]) != 5:
        warnings.append(f"{len(board['frames'])} frames instead of 5")
    depths = {"back": 0, "mid": 1, "front": 2}
    for frame in board["frames"]:
        here, say = frame["id"], frame["say"]
        if (frame["width"], frame["height"]) != (width, height):
            errors.append(f"{here}: is {frame['width']}x{frame['height']}, not {width}x{height}")
        if frame["background"][3] < 1:
            errors.append(f"{here}: needs an opaque background colour")
        if frame["transition"] not in TRANSITIONS:
            errors.append(f"{here}: unknown data-transition {frame['transition']!r}; use {', '.join(TRANSITIONS)}")
        if not say and not frame["seconds"]:
            errors.append(f"{here}: needs data-say or data-seconds")
        if frame["voice"] and re.sub(r"\[[^\]]*\]", " ", frame["voice"]).split() != say.split():
            errors.append(f"{here}: data-voice may only add [tags] to data-say")
        texts = []
        for index, group in enumerate(frame["groups"]):
            name = f"{here}/{group['name']}"
            if group["motion"] not in MOTIONS:
                errors.append(f"{name}: unknown data-motion {group['motion']!r}; use {', '.join(MOTIONS)}")
            if group["depth"] not in depths:
                errors.append(f"{name}: unknown data-depth {group['depth']!r}; use {', '.join(depths)}")
            else:
                for other in frame["groups"][:index]:
                    if depths.get(other["depth"], 0) > depths[group["depth"]] and any(
                        overlap(a, b) for i in group["items"] for a in boxes(i) for j in other["items"] if j["type"] != "shadow" for b in boxes(j)
                    ):
                        errors.append(f"{name}: is drawn over {other['name']} but has a deeper data-depth, so Blender would hide it")
            for cue in [group["cue"], *(s["cue"] for i in group["items"] for s in i.get("shots", []))]:
                if cue and cue_index(say, cue) is None:
                    errors.append(f"{name}: cue {cue!r} is not a word in data-say")
            for item in group["items"]:
                label = item["runs"][0]["text"] if item["type"] == "text" else item.get("name", item["type"])
                if (item["type"] == "text" and not item["bleed"]) or item.get("safe") or group["persist"]:
                    for b in boxes(item):
                        what = b.get("text", label)
                        outside = [
                            side
                            for side, gap in zip(SIDES, [b["y"], width - b["x"] - b["w"], height - b["y"] - b["h"], b["x"]])
                            if gap < safe[side] - 1
                        ]
                        if outside:
                            errors.append(f"{name}: {what!r} crosses the {' and '.join(outside)} safe zone")
                        if any(b["x"] + b["w"] > width - w and b["y"] + b["h"] > y for w, y in rails):
                            errors.append(f"{name}: {what!r} sits under the platform's button column")
                if item["type"] == "text":
                    short = min(width, height)
                    if not item["overImage"] and (ratio := contrast(item["color"], item["backdrop"], item["opacity"])) < (3 if item["size"] >= 40 * short / 1080 else 4.5):
                        warnings.append(f"{name}: {label!r} has contrast {ratio:.1f}:1")
                    if item["overImage"]:
                        warnings.append(f"{name}: {label!r} sits on an image; judge its contrast by eye")
                    if item["size"] < short * 0.024:
                        warnings.append(f"{name}: {label!r} is {item['size']:.0f}px, too small to read comfortably")
                    texts += [(b["text"], b) for b in boxes(item)]
        for i, (label, a) in enumerate(texts):
            if hit := next((other for other, b in texts[:i] if overlap(a, b)), None):
                errors.append(f"{here}: {label!r} overlaps {hit!r}")
    for warning in dict.fromkeys(warnings):
        print("warning:", warning)
    if errors:
        sys.exit("\n".join(f"error: {e}" for e in dict.fromkeys(errors)))


def contact_sheet(pictures, target, height=960, landscape=False):
    n = len(pictures)
    inputs = [arg for picture in pictures for arg in ("-i", picture)]
    cell_h = 540 if landscape else height
    pad_y = 16 if landscape and n > 3 else 0
    scaled = "".join(f"[{i}]scale=-2:{cell_h},pad=iw+16:ih+{pad_y}:8:{pad_y // 2}:white[s{i}];" for i in range(n))
    joined = "".join(f"[s{i}]" for i in range(n))
    if n == 1:
        stack = f"{joined}null"
    elif landscape and n > 3:
        cols = math.ceil(n / 2)
        slots = [
            f"{'+'.join(f'w{c}' for c in range(i % cols)) or '0'}_{'h0' if i >= cols else '0'}"
            for i in range(n)
        ]
        stack = f"{joined}xstack=inputs={n}:layout={'|'.join(slots)}:fill=white"
    else:
        stack = f"{joined}hstack={n}"
    ffmpeg(*inputs, "-filter_complex", scaled + stack, "-frames:v", "1", "-update", "1", target)


def storyboard(args):
    board = measure(args.project)
    pages(args)
    (width, height), _, _ = frame_spec(config(args.project)["platforms"])
    for suffix, name in [("", "storyboard"), ("-safe", "storyboard-safe")]:
        contact_sheet([args.project / f"build/frames-html/{f['id']}{suffix}.png" for f in board["frames"]], args.project / f"build/{name}.png", landscape=width > height)
    check(args.project, board)
    prepare_fonts(args.project, board)
    timeline(args.project, board)
    print_timeline(args.project, board)
    print(f"ok: {board['total'] / board['fps']:.1f} s, see {args.project}/build/storyboard-safe.png")


# --- Still graphics: measure, check, preview ---------------------------------------------------


def measure_graphics(project):
    """Screenshot each still graphic at its exact pixel size and read its text and safe boxes."""
    from playwright.sync_api import sync_playwright

    folder = project / "build/frames-html"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    specs = graphic_spec(graphics_config(project)["formats"])
    sizes = [spec["size"] for spec in specs.values()]
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=chrome())
        page = browser.new_page(
            viewport={"width": max(1600, max(w for w, _ in sizes) + 800), "height": max(1600, max(h for _, h in sizes) + 800)},
            device_scale_factor=1,
        )
        open_board(page, project, "graphics")
        board = page.evaluate((SKILL / "scripts/stills.js").read_text())
        ids = [frame["id"] for frame in board["frames"]]
        if sorted(ids) != sorted(specs):
            sys.exit(f"error: expected one frame per format {list(specs)}, found {ids}")
        for frame in board["frames"]:
            page.locator(f"#{frame['id']}").screenshot(path=folder / f"{frame['id']}.png", scale="css")
        browser.close()
    return board


def check_graphics(project, board):
    """Errors stop the export; warnings are for the designer's judgement."""
    errors, warnings = list(board["problems"]), []
    specs = graphic_spec(graphics_config(project)["formats"])
    for file in ["assets/pages/brand-guidelines.html", "assets/brand/tokens.css", "brief.md", "assets/pages/graphics.html"]:
        if "FILLME" in (project / file).read_text():
            errors.append(f"{file} still contains FILLME")
    for frame in board["frames"]:
        name = frame["id"]
        spec = specs[name]
        width, height = spec["size"]
        safe = dict(zip(SIDES, spec["safe"]))
        if (frame["width"], frame["height"]) != (width, height):
            errors.append(f"{name}: is {frame['width']:g}x{frame['height']:g}, not {width}x{height}")
        if frame["background"][3] < 1 and frame["backgroundImage"] == "none":
            errors.append(f"{name}: needs an opaque background colour or image")
        texts = []
        for item in frame["texts"]:
            label = item["text"]
            for b in item["rects"]:
                if item["bleed"]:
                    continue
                outside = [
                    side
                    for side, gap in zip(SIDES, [b["y"], width - b["x"] - b["w"], height - b["y"] - b["h"], b["x"]])
                    if gap < safe[side] - 1
                ]
                if outside:
                    errors.append(f"{name}: {label!r} crosses the {' and '.join(outside)} safe zone")
            if not item["overImage"]:
                ratio = contrast(item["color"], item["backdrop"], item["opacity"])
                if ratio < (3 if item["size"] >= 40 * min(width, height) / 1080 else 4.5):
                    warnings.append(f"{name}: {label!r} has contrast {ratio:.1f}:1")
            else:
                warnings.append(f"{name}: {label!r} sits on an image or gradient; judge its contrast by eye")
            if item["size"] < max(14, min(width, height) * 0.024):
                warnings.append(f"{name}: {label!r} is {item['size']:.0f}px, too small to read comfortably")
            texts += [(label, b) for b in item["rects"]]
        for item in frame["safes"]:
            for side, gap in zip(SIDES, [item["y"], width - item["x"] - item["w"], height - item["y"] - item["h"], item["x"]]):
                if gap < safe[side] - 1:
                    errors.append(f"{name}: <{item['type']} data-safe> crosses the {side} safe zone")
        for i, (label, a) in enumerate(texts):
            if hit := next((other for other, b in texts[:i] if overlap(a, b)), None):
                errors.append(f"{name}: {label!r} overlaps {hit!r}")
    for warning in dict.fromkeys(warnings):
        print("warning:", warning)
    if errors:
        sys.exit("\n".join(f"error: {e}" for e in dict.fromkeys(errors)))


def graphic_sheet(pictures, target, cell_w=720, cell_h=540, cols=2):
    """A grid of stills, each fitted inside one cell so wide and tall formats stay readable."""
    n = len(pictures)
    inputs = [arg for picture in pictures for arg in ("-i", picture)]
    graph = [
        f"[{i}:v]scale={cell_w}:{cell_h}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
        f"pad={cell_w}:{cell_h}:(ow-iw)/2:(oh-ih)/2:color=0x2b2b2b[s{i}]"
        for i in range(n)
    ]
    joined = "".join(f"[s{i}]" for i in range(n))
    if n == 1:
        graph.append(f"{joined}null,format=rgb24[out]")
    else:
        layout = "|".join(f"{(i % cols) * cell_w}_{(i // cols) * cell_h}" for i in range(n))
        graph.append(f"{joined}xstack=inputs={n}:layout={layout}:fill=0x2b2b2b,format=rgb24[out]")
    ffmpeg(*inputs, "-filter_complex", ";".join(graph), "-map", "[out]", "-frames:v", "1", "-update", "1", target)


def graphics(args):
    board = measure_graphics(args.project)
    pages(args)
    check_graphics(args.project, board)
    graphic_sheet(
        [args.project / f"build/frames-html/{frame['id']}.png" for frame in board["frames"]],
        args.project / "build/graphics.png",
    )
    print(f"ok: {len(board['frames'])} graphics, see {args.project}/build/graphics.png")


# --- Voice ------------------------------------------------------------------------------------


def elevenlabs(path, body=None):
    key = os.environ.get("ELEVENLABS_API_KEY") or sys.exit("Set ELEVENLABS_API_KEY in the environment.")
    request = urllib.request.Request(ELEVENLABS + path, json.dumps(body).encode() if body else None, {"xi-api-key": key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        sys.exit(f"ElevenLabs answered {error.code}: {error.read().decode()[:500]}")


def voices(args):
    query = {"page_size": 100} | ({"language": args.language} if args.language else {})
    for voice in elevenlabs(f"/v2/voices?{urllib.parse.urlencode(query)}")["voices"]:
        labels = voice.get("labels") or {}
        print(voice["voice_id"], voice["name"], " ".join(str(v) for v in labels.values()), voice.get("preview_url") or "", sep="  ")


def voice(args):
    """One take for the whole reel, so the delivery carries from beat to beat."""
    board = measure(args.project)
    script = "\n\n".join(f["voice"] or f["say"] for f in board["frames"] if f["say"])
    print(f"{len(script)} characters with {args.model}")
    take = elevenlabs(
        f"/v1/text-to-speech/{urllib.parse.quote(args.voice_id)}/with-timestamps?output_format=mp3_44100_192",
        {"text": script, "model_id": args.model, "language_code": board["language"][:2]},
    )
    audio = args.project / "assets/audio"
    audio.mkdir(exist_ok=True)
    (audio / "voiceover.mp3").write_bytes(base64.b64decode(take["audio_base64"]))
    if not take.get("alignment"):
        sys.exit(f"The take is saved in {audio}/voiceover.mp3, but without word times. Transcribe it as references/voice.md describes.")
    (audio / "words.json").write_text(json.dumps(words_from_characters(take["alignment"]), ensure_ascii=False, indent=1))
    settings = config(args.project) | {"voice": {"file": "assets/audio/voiceover.mp3", "words": "assets/audio/words.json", "id": args.voice_id, "model": args.model}}
    (args.project / "reel.json").write_text(json.dumps(settings, ensure_ascii=False, indent=2) + "\n")
    timeline(args.project, board)
    print_timeline(args.project, board)


def words_from_characters(alignment):
    """Words with start and end, leaving out the [tags] that only direct the voice."""
    words, tag = [], False
    current = None
    for char, start, end in zip(alignment["characters"], alignment["character_start_times_seconds"], alignment["character_end_times_seconds"]):
        tag = tag or char == "["
        if char.isspace() or tag:
            current = None
        elif current:
            current["text"] += char
            current["end"] = end
        else:
            current = {"text": char, "start": start, "end": end}
            words.append(current)
        tag = tag and char != "]"
    return words


# --- Timeline --------------------------------------------------------------------------------------


def estimated(say):
    """Word timings for a reel without a recording: a calm reading pace."""
    words, t = [], 0.0
    for text in say.split():
        length = 0.12 + 0.052 * len(text)
        words.append({"text": text, "start": t, "end": t + length * 0.9})
        t += length + (0.25 if text[-1] in ".?!:;" else 0.12 if text[-1] == "," else 0)
    return words


def spoken(project, board):
    """Each frame's words, and where its line sits in the recording."""
    recording = config(project)["voice"]
    if not recording:
        return [(estimated(f["say"]), None) for f in board["frames"]]
    words = json.loads((project / recording["words"]).read_text())
    expected = [(f["id"], w) for f in board["frames"] for w in f["say"].split()]
    for i, (frame, word) in enumerate(expected):
        if i >= len(words) or bare(words[i]["text"]) != bare(word):
            heard = words[i]["text"] if i < len(words) else "nothing"
            sys.exit(f"error: {frame}: the recording says {heard!r} where data-say has {word!r}. Record again, or fix {recording['words']}.")
        start, end = words[i].get("start"), words[i].get("end")
        valid = all(isinstance(t, (int, float)) and math.isfinite(t) for t in (start, end))
        previous = words[i - 1]["start"] if i else 0
        if not valid or not previous <= start < end:
            sys.exit(f"error: {frame}: invalid timestamps for {word!r} in {recording['words']}")
    if len(words) > len(expected):
        sys.exit(f"error: the recording has {len(words) - len(expected)} more words than the storyboard.")
    result, i = [], 0
    for frame in board["frames"]:
        line = words[i : i + len(frame["say"].split())]
        if not line:
            result.append(([], None))
            continue
        # Cut in the middle of the silence on either side of the line.
        before = (words[i - 1]["end"] + line[0]["start"]) / 2 if i else max(0, line[0]["start"] - 0.1)
        i += len(line)
        after = (line[-1]["end"] + words[i]["start"]) / 2 if i < len(words) else line[-1]["end"] + 0.4
        result.append((line, (before, after)))
    return result


def timeline(project, board):
    """Give every frame, group, word and shot its time. Adds to `board` in place."""
    fps = config(project)["fps"]
    at = 0
    clips = []
    frames = board["frames"]
    for frame, (words, cut) in zip(frames, spoken(project, board)):
        last = frame is frames[-1]
        voice_at = at + round(LEAD * fps)
        zero = words[0]["start"] if words else 0
        said = [voice_at + round((w["start"] - zero) * fps) for w in words]
        length = words[-1]["end"] - zero if words else 0
        seconds = max(frame["seconds"], LEAD + length + (HOLD if last else TAIL))
        frame["start"], frame["end"] = at, at + math.ceil(seconds * fps)
        if cut:
            clips.append({"from": cut[0], "to": cut[1], "at": voice_at / fps - (zero - cut[0])})
        cue = lambda name: said[cue_index(frame["say"], name)]
        for group in frame["groups"]:
            group["start"] = (cue(group["cue"]) - 2 if group["cue"] else at) + round(group["delay"] * fps)
            group["end"] = frame["end"] - (0 if last else EXIT)
            for item in group["items"]:
                if item.get("caption"):
                    for part in item["runs"]:
                        part["start"] = said[part["word"]] - 2
                for shot in item.get("shots", []):
                    shot["start"] = cue(shot["cue"])
        at = frame["end"]
    # A persisting element runs straight on into a neighbour that shows the same one.
    for before, after in zip(frames, frames[1:]):
        for a in (g for g in before["groups"] if g["persist"]):
            for b in (g for g in after["groups"] if g["persist"] == a["persist"]):
                a["continues"], b["continued"] = True, True
                a["end"] = b["start"] = after["start"]
    board.update(total=at, fps=fps, clips=clips)


def print_timeline(project, board):
    fps = board["fps"]
    for f in board["frames"]:
        pace = len(f["say"].split()) / ((f["end"] - f["start"]) / fps)
        print(f"{f['start'] / fps:6.2f}s  {(f['end'] - f['start']) / fps:5.2f}s  {f['id']:10} {f['say']}" + ("  (fast)" if pace > 3.2 else ""))
        for g in f["groups"]:
            if (g["end"] - g["start"]) / fps < 0.8:
                print(f"warning: {f['id']}/{g['name']} is on screen for {max(0, g['end'] - g['start']) / fps:.1f} s; cue it earlier or lengthen the beat")
    seconds, target = board["total"] / fps, config(project)["seconds"]
    if abs(seconds - target) > target * 0.1:
        print(f"warning: the reel is {seconds:.1f} s, and reel.json asks for {target} s")
    for platform in config(project)["platforms"]:
        shortest, longest = PLATFORMS[platform]["seconds"]
        if not shortest <= seconds <= longest:
            sys.exit(f"error: {platform} takes {shortest} to {longest} s, the reel is {seconds:.1f} s.")


# --- Fonts -----------------------------------------------------------------------------------------------


def covers(face, item):
    weights = [float(w) for w in face["weight"].replace("normal", "400").replace("bold", "700").split()]
    return face["family"] == item["family"] and weights[0] <= item["weight"] <= weights[-1] and face["style"].split()[0] == item["style"].split()[0]


def prepare_fonts(project, board):
    """One static TTF or OTF per family, weight and style used; Blender reads neither woff2 nor variable axes."""
    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont

    folder = project / "build/fonts"
    folder.mkdir(parents=True, exist_ok=True)
    fonts = {}
    for item in (i for f in board["frames"] for g in f["groups"] for i in g["items"] if i["type"] == "text"):
        key = item["font"] = re.sub(r"\W+", "-", f"{item['family']}-{item['weight']}-{item['style']}".lower())
        letters = {ord(c) for r in item["runs"] for c in r["text"] if not c.isspace()}
        if key not in fonts:
            face = next((f for f in board["fonts"] if covers(f, item)), None)
            if not face:
                sys.exit(f"error: no @font-face for {item['family']} {item['weight']} {item['style']}; the browser is faking it.")
            font = TTFont(project / face["url"].lstrip("/"))
            if "fvar" in font:
                axes = {a.axisTag: a.defaultValue for a in font["fvar"].axes}
                font = instantiateVariableFont(font, {t: item["weight"] if t == "wght" else v for t, v in axes.items()})
            font.flavor = None
            file = folder / f"{key}.{'otf' if 'CFF ' in font else 'ttf'}"
            font.save(file)
            cmap = font.getBestCmap()
            from fontTools.pens.boundsPen import BoundsPen

            pen = BoundsPen(font.getGlyphSet())
            font.getGlyphSet()[cmap[ord("H")]].draw(pen)
            fonts[key] = {"file": str(file.relative_to(project)), "cap": pen.bounds[3] / font["head"].unitsPerEm, "letters": set(cmap)}
        if missing := letters - fonts[key]["letters"]:
            sys.exit(f"error: {item['family']} {item['weight']} has no glyph for {' '.join(map(chr, sorted(missing)))}")
    board["fonts"] = {key: {"file": f["file"], "cap": f["cap"]} for key, f in fonts.items()}


# --- Audio -----------------------------------------------------------------------------------------------------


def mix(project, board):
    """Voice lines at their times over the music, at -14 LUFS, as build/mix.wav."""
    settings = config(project)
    seconds = board["total"] / board["fps"]
    target = project / "build/mix.wav"
    inputs, graph, tracks = [], [], []
    if settings["voice"] and board["clips"]:
        inputs += ["-i", project / settings["voice"]["file"]]
        graph.append(f"[0:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit={len(board['clips'])}" + "".join(f"[v{i}]" for i in range(len(board["clips"]))))
        for i, clip in enumerate(board["clips"]):
            fade = clip["to"] - clip["from"] - 0.03
            graph.append(
                f"[v{i}]atrim={clip['from']:.4f}:{clip['to']:.4f},asetpts=PTS-STARTPTS,"
                f"afade=t=in:d=0.01,afade=t=out:st={fade:.4f}:d=0.03,adelay={max(0, round(clip['at'] * 1000))}:all=1[l{i}]"
            )
            tracks.append(f"[l{i}]")
    if music := settings["music"]:
        graph.append(
            f"[{1 if inputs else 0}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={music['volume']},"
            f"afade=t=in:d=0.2,afade=t=out:st={max(0, seconds - 1.5):.3f}:d=1.5[music]"
        )
        inputs += ["-stream_loop", "-1", "-t", f"{seconds:.3f}", "-i", project / music["file"]]
        tracks.append("[music]")
    if not tracks:
        ffmpeg("-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{seconds:.3f}", target)
        return
    # A silent track under the others holds the full length.
    graph.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{seconds:.3f}[base]")
    graph.append(f"[base]{''.join(tracks)}amix=inputs={len(tracks) + 1}:normalize=0")
    graph = ";".join(graph)
    # Two passes, so the level is set by one gain instead of being ridden up and down.
    level = "loudnorm=I=-14:TP=-1.5:LRA=11"
    log = run("ffmpeg", "-hide_banner", "-nostats", *inputs, "-filter_complex", f"{graph},{level}:print_format=json", "-f", "null", "-", capture_output=True, text=True).stderr
    found = json.loads(log[log.rindex("{") : log.rindex("}") + 1])
    level += f":measured_I={found['input_i']}:measured_TP={found['input_tp']}:measured_LRA={found['input_lra']}:measured_thresh={found['input_thresh']}:offset={found['target_offset']}:linear=true"
    ffmpeg(*inputs, "-filter_complex", f"{graph},{level}", "-ar", "48000", "-t", f"{seconds:.3f}", target)


# --- Build and render ---------------------------------------------------------------------------------------------

MOTIONS = ["none", "fade", "rise", "pop", "slide-left", "slide-right"]
TRANSITIONS = ["rise", "fade", "cut"]


def build(args):
    project, source = args.project, args.project / "source"
    if config(project)["beats_approved"] is not True:
        sys.exit('error: the five beats are not approved. Show them to the user; when they agree, set "beats_approved": true in reel.json.')
    engine = config(project)["engine"]
    started = (source / {"blender": "build.py", "remotion": "package.json"}[engine]).exists()
    if source.exists() and not started:
        sys.exit(f"error: {source} was not made for {engine}; move it away first.")
    scene_file = project / "build/scene.json"
    scene_file.unlink(missing_ok=True)
    board = measure(project)
    check(project, board)
    timeline(project, board)
    prepare_fonts(project, board)
    mix(project, board)
    (width, height), _, _ = frame_spec(config(project)["platforms"])
    keep = ["frames", "fonts", "tokens", "total", "fps"]
    scene = {k: board[k] for k in keep} | {"title": config(project)["title"], "grain": config(project)["grain"], "width": width, "height": height, "exit": EXIT}
    try:
        scene_file.write_text(json.dumps(scene, ensure_ascii=False, indent=1))
        shutil.rmtree(project / "build/frames", ignore_errors=True)
        if not started:
            shutil.copytree(ASSETS / engine, source)
        print_timeline(project, board)
        if engine == "blender":
            log = subprocess.run([blender() or sys.exit("Blender not found; set BLENDER or use \"engine\": \"remotion\"."), "-b", "--factory-startup", "--python-exit-code", "1", "-P", source / "build.py"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
            if log.returncode:
                sys.exit(log.stdout[-3000:] + log.stderr[-3000:])
            print(f"built {source}/reel.blend")
        else:
            if not (source / "node_modules").exists():
                run("bun", "install", cwd=source)
            run("bun", "run", "lint", cwd=source)
            print(f"built {source}; preview with: cd {source} && bun run dev")
    except BaseException:
        scene_file.unlink(missing_ok=True)
        raise


def load_scene(project):
    file = project / "build/scene.json"
    if not file.exists():
        sys.exit("error: there is no finished build; run build first.")
    built = file.stat().st_mtime_ns
    inputs = [project / "reel.json", *(project / "assets").rglob("*")]
    for item in inputs:
        if item.stat().st_mtime_ns > built:
            sys.exit(f"error: {item.relative_to(project)} changed since the last build; run build again.")
    return json.loads(file.read_text())


def draw(project, folder, frames=None):
    """Render all frames, or only `frames`, as PNG files named f_0000.png."""
    folder.mkdir(parents=True, exist_ok=True)
    if config(project)["engine"] == "blender":
        what = ["-f", ",".join(map(str, frames))] if frames else ["-a"]
        run(blender(), "-b", project / "source/reel.blend", "-o", folder / "f_####", *what, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
        return
    # Remotion's own headless Chrome does not paint on every system, so use the installed one.
    options = ["--public-dir=..", f"--browser-executable={chrome()}", "--chrome-mode=chrome-for-testing", "--image-format=png", "--log=error"]
    if frames:
        for n in frames:
            run("bunx", "remotion", "still", "src/index.ts", "Reel", folder / f"f_{n:04d}.png", f"--frame={n}", *options, cwd=project / "source")
    else:
        run("bunx", "remotion", "render", "src/index.ts", "Reel", folder, "--sequence", "--image-sequence-pattern=f_[frame].[ext]", *options, cwd=project / "source")


def still(args):
    """Test frames, by default one late in every beat, when everything is on screen."""
    scene = load_scene(args.project)
    frames = [round(t * scene["fps"]) for t in args.at] if args.at else [f["end"] - EXIT - 4 for f in scene["frames"]]
    frames = sorted({min(max(0, n), scene["total"] - 1) for n in frames})
    folder = args.project / "build/stills"
    shutil.rmtree(folder, ignore_errors=True)
    draw(args.project, folder, frames)
    contact_sheet(sorted(folder.glob("f_*.png")), args.project / "build/stills.png", landscape=scene["width"] > scene["height"])
    print(f"frames {frames}: {args.project}/build/stills.png")


def render(args):
    project = args.project
    if (project / "graphics.json").exists():
        if args.master:
            sys.exit("error: --master is only for video projects.")
        return render_graphics(project)
    scene = load_scene(project)
    folder = project / "build/frames"
    blend = project / "source/reel.blend"
    if any(f.stat().st_mtime < blend.stat().st_mtime for f in folder.glob("f_*.png") if blend.exists()):
        shutil.rmtree(folder)  # the file was edited after these frames
    draw(project, folder)
    count = len(list(folder.glob("f_*.png")))
    if count != scene["total"]:
        sys.exit(f"error: {count} frames rendered instead of {scene['total']}; run render again to resume.")
    name = re.sub(r"\W+", "-", scene["title"].lower()).strip("-") or "reel"
    picture = ["-framerate", scene["fps"], "-pattern_type", "glob", "-i", "f_*.png", "-i", project / "build/mix.wav"]
    # PNG is full-range RGB; convert with accurate BT.709 chroma handling and write matching 1-1-1 tags.
    bt709 = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]
    to_709 = "scale=in_range=full:out_color_matrix=bt709:out_range=tv:flags=spline+accurate_rnd+full_chroma_int+full_chroma_inp"
    tag_709 = "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv"
    (project / "exports").mkdir(exist_ok=True)
    if args.master:
        master = project / f"exports/{name}-master.mov"
        ffmpeg(
            *picture, "-vf", f"{to_709},format=yuv422p10le,{tag_709}",
            "-c:v", "prores_ks", "-profile:v", "3", "-vendor", "apl0", "-bits_per_mb", "8000", "-pix_fmt", "yuv422p10le",
            *bt709, "-movflags", "+write_colr",
            "-c:a", "pcm_s24le", "-ar", "48000", master, cwd=folder,
        )
        print(master)
    ffmpeg("-i", project / f"build/frames-html/{scene['frames'][0]['id']}.png", "-q:v", "2", "-update", "1", project / f"exports/{name}-cover.jpg")
    x264 = "ref=4:open-gop=0:aq-mode=3:deblock=-1,-1:colorprim=bt709:transfer=bt709:colormatrix=bt709:fullrange=off"
    for platform in config(project)["platforms"]:
        spec = PLATFORMS[platform]
        rate = spec["video"]["maxrate"]
        level = spec["video"].get("level", "4.2")
        target = project / f"exports/{name}-{platform}.mp4"
        ffmpeg(
            *picture, "-vf", f"{to_709},format=yuv420p,{tag_709}",
            "-c:v", "libx264", "-preset", "slow", "-profile:v", "high", "-level:v", level, "-pix_fmt", "yuv420p", "-crf", spec["video"]["crf"],
            "-maxrate", f"{rate}M", "-bufsize", f"{rate * 2}M", "-bf", "2", "-g", scene["fps"] // 2, "-flags", "+cgop",
            "-x264-params", x264, *bt709,
            "-c:a", "aac", "-profile:a", "aac_low", "-b:a", f"{spec['audio']}k", "-ar", "48000", "-ac", "2",
            # Instagram and YouTube reject edit lists and want the index first.
            "-use_editlist", "0", "-movflags", "+faststart+negative_cts_offsets", target,
            cwd=folder,
        )
        verify(target, platform, scene)


def verify(target, platform, scene):
    spec = PLATFORMS[platform]
    entries = "stream=codec_name,profile,level,width,height,pix_fmt,color_space,color_primaries,color_transfer,color_range,field_order,r_frame_rate,nb_frames,sample_rate:format=duration,size,bit_rate"
    data = json.loads(run("ffprobe", "-v", "error", "-show_entries", entries, "-of", "json", target, capture_output=True, text=True).stdout)
    v = next(s for s in data["streams"] if "width" in s)
    a = next((s for s in data["streams"] if "width" not in s), {})
    size, seconds = int(data["format"]["size"]) / 1e6, float(data["format"]["duration"])
    facts = {
        "video": (v["codec_name"], "h264"), "size": ([v["width"], v["height"]], spec["size"]), "pixels": (v["pix_fmt"], "yuv420p"),
        "matrix": (v.get("color_space"), "bt709"), "primaries": (v.get("color_primaries"), "bt709"),
        "transfer": (v.get("color_transfer"), "bt709"), "range": (v.get("color_range"), "tv"),
        "scan": (v.get("field_order"), "progressive"),
        "rate": (v["r_frame_rate"], f"{scene['fps']}/1"), "frames": (int(v["nb_frames"]), scene["total"]),
        "audio": (a.get("codec_name"), "aac"), "audio rate": (a.get("sample_rate"), "48000"),
    }
    wrong = [f"{k} is {got}, expected {want}" for k, (got, want) in facts.items() if got != want]
    if size > spec["megabytes"]:
        wrong.append(f"{size:.0f} MB is over the {spec['megabytes']} MB limit")
    print(f"{target}: {seconds:.1f} s, {size:.1f} MB, {int(data['format']['bit_rate']) / 1e6:.1f} Mbps, H.264 {v['profile']} L{v['level'] / 10:.1f}, BT.709")
    if wrong:
        sys.exit("error: " + "; ".join(wrong))


def render_graphics(project):
    """Encode each still graphic as a high-quality JPEG and verify its size, pixels and file limit."""
    board = measure_graphics(project)
    check_graphics(project, board)
    specs = graphic_spec(graphics_config(project)["formats"])
    name = re.sub(r"\W+", "-", graphics_config(project)["title"].lower()).strip("-") or "graphic"
    (project / "exports").mkdir(exist_ok=True)
    for frame in board["frames"]:
        fid = frame["id"]
        spec = specs[fid]
        target = project / f"exports/{name}-{fid}.jpg"
        source = project / f"build/frames-html/{fid}.png"
        limit = spec.get("megabytes")
        for quality in range(2, 32, 2):
            ffmpeg("-i", source, "-q:v", str(quality), "-frames:v", "1", "-update", "1", target)
            if not limit or target.stat().st_size <= limit * 1e6:
                break
        verify_graphic(target, fid, spec)


def verify_graphic(target, fid, spec):
    entries = "stream=codec_name,width,height:format=size"
    data = json.loads(run("ffprobe", "-v", "error", "-show_entries", entries, "-of", "json", target, capture_output=True, text=True).stdout)
    v = data["streams"][0]
    size = int(data["format"]["size"])
    width, height = spec["size"]
    facts = {"codec": (v["codec_name"], "mjpeg"), "width": (v["width"], width), "height": (v["height"], height)}
    wrong = [f"{k} is {got}, expected {want}" for k, (got, want) in facts.items() if got != want]
    if spec.get("megabytes") and size > spec["megabytes"] * 1e6:
        wrong.append(f"{size / 1e6:.1f} MB is over the {spec['megabytes']} MB limit")
    print(f"{target}: {v['width']}x{v['height']}, {size / 1e6:.2f} MB, JPEG")
    if wrong:
        sys.exit("error: " + "; ".join(wrong))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(required=True)

    def command(function, project=True):
        sub = commands.add_parser(function.__name__, description=function.__doc__)
        sub.set_defaults(run=function)
        if project:
            sub.add_argument("project", type=lambda path: Path(path).resolve())
        return sub

    command(doctor, project=False)
    sub = command(new)
    kind = sub.add_mutually_exclusive_group(required=True)
    kind.add_argument("--platform", action="append", choices=PLATFORMS, help="video platform; repeat to share one frame")
    kind.add_argument("--format", action="append", choices=GRAPHICS, help="still graphic format; repeat for more formats")
    sub.add_argument("--language", default="en")
    sub.add_argument("--title")
    sub.add_argument("--seconds", type=int, default=30, help="target length for video")
    command(pages)
    command(storyboard)
    command(graphics)
    command(voices, project=False).add_argument("--language")
    sub = command(voice)
    sub.add_argument("--voice-id", required=True)
    sub.add_argument("--model", default="eleven_v4")
    command(build)
    command(still).add_argument("--at", type=float, nargs="+", metavar="SECONDS")
    command(render).add_argument("--master", action="store_true", help="also write a ProRes 422 HQ master")
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
