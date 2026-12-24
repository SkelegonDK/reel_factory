# /// script
# requires-python = ">=3.12"
# dependencies = ["tiktoken==0.12.0", "pillow", "playwright>=1.50", "fonttools>=4.55", "brotli>=1.1"]
# ///
"""Run with uv run tests/check.py. Set SKILL_DIR to test a saved copy."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import tiktoken
from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SKILL = Path(os.environ.get("SKILL_DIR", ROOT / "skills/reel-factory")).resolve()
sys.path.insert(0, str(SKILL / "scripts"))
import reel

EXAMPLE = ROOT / "examples/sevenloaf"
SIZES = {
    "youtube-thumbnail": (3840, 2160), "shorts-cover": (2160, 3840),
    "youtube-banner": (2560, 1440), "linkedin-page-cover": (1512, 256),
    "linkedin-profile": (1584, 396), "link-preview": (1200, 630),
    "google-play-graphic": (1024, 500), "instagram-post": (1080, 1440),
    "reel-and-story": (1080, 1920),
}


class Instructions(unittest.TestCase):
    def test_context(self):
        enc = tiktoken.get_encoding("o200k_base")
        counts = {p.stem: len(enc.encode(p.read_text())) for p in [SKILL / "SKILL.md", *SKILL.glob("references/*.md")]}
        for route, files, budget in [
            ("entry", "SKILL", 1200),
            ("stills", "SKILL brand graphics", 2300),
            ("silent", "SKILL brand story storyboard", 3600),
            ("narrated", "SKILL brand story storyboard voice", 4300),
            ("all", " ".join(counts), 6500),
        ]:
            total = sum(counts[name] for name in files.split())
            print(f"{route}: {total} tokens", flush=True)
            with self.subTest(route=route):
                self.assertLessEqual(total, budget)


class Project(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = Path(temp.name).resolve()
        self.args = SimpleNamespace(project=self.project, format=["link-preview"], title="Test", language="en")

    def video(self):
        for name in ["reel.json", "brief.md"]:
            shutil.copy(EXAMPLE / name, self.project)
        shutil.copytree(EXAMPLE / "assets", self.project / "assets")

    def graphics(self, extra=""):
        reel.new(self.args)
        (self.project / "assets/brand/tokens.css").write_text(":root {--surface:white; --ink:black; --font:sans-serif}")
        for name in ["brief.md", "assets/pages/brand-guidelines.html", "assets/pages/graphics.html"]:
            file = self.project / name
            file.write_text(file.read_text().replace("FILLME", "Fresh bread").replace("</body>", extra + "</body>"))

    def test_title_is_text(self):
        self.args.title = "Bread & butter </title><b>sale</b>"
        self.graphics()
        page = (self.project / "assets/pages/graphics.html").read_text()
        self.assertIn("Bread &amp; butter &lt;/title&gt;", page)
        self.assertIn(self.args.title, (self.project / "brief.md").read_text())

    def test_exports(self):
        self.args.format = list(SIZES)
        self.graphics()
        reel.graphics(self.args)
        reel.render_graphics(self.project)
        for name, (w, h) in SIZES.items():
            file = self.project / f"exports/test-{name}.jpg"
            result = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height", "-of", "csv=p=0", file], text=True)
            self.assertEqual(result.strip(), f"mjpeg,{w},{h}")

    def test_corrupt_image(self):
        self.graphics('<img src="../media/bad.png">')
        (self.project / "assets/media/bad.png").write_bytes(b"broken")
        with self.assertRaisesRegex(SystemExit, "bad.png"):
            reel.measure_graphics(self.project)

    def test_duplicate_frame(self):
        self.graphics('<section class="frame" id="link-preview"></section>')
        with self.assertRaisesRegex(SystemExit, "link-preview"):
            reel.measure_graphics(self.project)

    def test_offline_background(self):
        self.graphics('<style>#link-preview { background-image:url(../media/logo.svg) !important }</style>')
        shutil.copy(EXAMPLE / "assets/brand/logo.svg", self.project / "assets/media")
        reel.pages(self.args)
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=reel.chrome())
            page = browser.new_page()
            for name in ["assets/pages/graphics.html", "graphics.html"]:
                page.goto((self.project / name).as_uri())
                page.locator(".frame").screenshot(path=self.project / (name + ".png"))
            browser.close()
        with Image.open(self.project / "assets/pages/graphics.html.png") as original, Image.open(self.project / "graphics.html.png") as preview:
            diff = ImageChops.difference(original.convert("RGB"), preview.convert("RGB"))
            changed = diff.width * diff.height - diff.convert("L").histogram()[0]
            print(f"Preview luminance mismatch: {changed}/{diff.width * diff.height} pixels")
            self.assertIsNone(diff.getbbox())

    def test_safe_zone(self):
        self.graphics()
        board = reel.measure_graphics(self.project)
        board["frames"][0]["texts"][0]["rects"][0]["x"] = 0
        with self.assertRaisesRegex(SystemExit, "left safe zone"):
            reel.check_graphics(self.project, board)

    def test_video_preview(self):
        self.video()
        reel.storyboard(self.args)
        self.assertTrue((self.project / "build/storyboard-safe.png").stat().st_size)

    def test_unapproved(self):
        self.video()
        with patch.object(reel, "config", return_value={"beats_approved": False}):
            with self.assertRaisesRegex(SystemExit, "approved"):
                reel.build(self.args)
        self.assertFalse((self.project / "source").exists())

    def test_failed_build(self):
        self.video()
        # Invoking Python with Blender's unsupported --factory-startup flag fails.
        with patch.object(reel, "blender", return_value=sys.executable):
            with self.assertRaises(SystemExit):
                reel.build(self.args)
        self.assertFalse((self.project / "build/scene.json").exists())

    def test_stale_media(self):
        self.video()
        scene = self.project / "build/scene.json"
        scene.parent.mkdir()
        scene.write_text("{}")
        media = self.project / "assets/media/door.svg"
        edited = scene.stat().st_mtime + 2
        os.utime(media, (edited, edited))
        with self.assertRaisesRegex(SystemExit, "build"):
            reel.load_scene(self.project)

    def test_invalid_word_times(self):
        self.video()
        (self.project / "words.json").write_text('[{"text":"bread","start":1,"end":0.5}]')
        with patch.object(reel, "config", return_value={"voice": {"words": "words.json"}}):
            with self.assertRaisesRegex(SystemExit, "bread"):
                reel.spoken(self.project, {"frames": [{"id": "hook", "say": "bread"}]})

    def test_mixed_sizes(self):
        with self.assertRaisesRegex(SystemExit, "different frame sizes"):
            reel.frame_spec(["youtube", "tiktok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
