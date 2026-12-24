---
name: reel-factory
description: Create or revise branded Reels, TikToks, Shorts, landscape promos, social graphics, thumbnails, covers, banners, link previews and Google Play graphics. Turn brand sources into reviewable HTML, JPEGs or editable Blender/Remotion projects and videos.
license: MIT
metadata:
  version: "1.3.1"
---

# Reel factory

Use `REEL` below as shorthand for `uv run <skill-directory>/scripts/reel.py`.
For revisions, start from the existing project and repeat the affected checks.
At each approval point show the work and wait unless the user already approved it.

## Set up

Run `REEL doctor`. Both paths need Chrome, ffmpeg and ffprobe. Video uses
Blender 5.3+ or Remotion with Bun. For Remotion, disclose the lack of camera
motion, motion blur and grain and flag the [licence](https://www.remotion.dev/license).

Gather missing brand sources, destinations, language and purpose together.
Announce the full project path under the working directory. Keep assets local.
Choose one command per folder. Repeat video platforms only for matching sizes.

```
REEL new launch --platform instagram-reels --platform tiktok --language da --seconds 30
REEL new covers --format youtube-thumbnail --format link-preview --title "Spring launch"
```

See `REEL new -h` for IDs and [platforms](references/platforms.md) for unusual
crops, safe zones or encoding questions. Edit HTML under `assets/pages/`.
Share the generated standalone pages at the project root.

1. Follow [brand](references/brand.md). Fill the guidelines and tokens, run
   `REEL pages <dir>`, inspect and get approval for `brand-guidelines.html`.
2. Document tone with examples and words to avoid. In `brief.md` record one
   audience, outcome, takeaway and action, plus evidence for each claim.
   Label assumptions. Get approval for tone and brief.

## Stills

Follow [graphics](references/graphics.md) through preview, approval and JPEG
export. Skip the video steps.

## Video

1. Follow [story](references/story.md). Show five rows with each beat's job,
   spoken line and visual. Get script approval and settle whether to narrate.
2. Follow [storyboard](references/storyboard.md). Keep captions for muted viewing.
   Run `REEL storyboard <dir>`. Resolve errors, review warnings and timing,
   and inspect `build/storyboard-safe.png`. Show it with `storyboard.html`.
   Set `beats_approved` in `reel.json` to true only after visual approval.
   Reset it and repeat review when beats change.
3. For narration follow [voice](references/voice.md) and get take approval.
   Never request keys in chat or store them in files. For supplied, cleared
   music set `"music": {"file":"assets/audio/music.mp3","volume":0.15}` in
   `reel.json`. Check timing again after audio changes.
4. Run `REEL build <dir>` then `REEL still <dir>`. Compare `build/stills.png`
   with the board. Sample transitions and zooms with `still <dir> --at 3.4 3.6`.
   Show the result for approval. **Rebuilding replaces source/reel.blend.**
   Preserve hand edits first. For custom motion edit the project's
   `source/build.py` or `source/src/Reel.tsx`.
5. Estimate render time from stills. Run `REEL render <dir>` in the background,
   adding `--master` for ProRes 422 HQ when requested. Rerun to resume Blender.
   Inspect frames from each MP4 and the hook cover. Link the editable source.

For either path report export paths, dimensions, file sizes, duration where
applicable, assumptions and unresolved rights. Never commit exports or publish.
