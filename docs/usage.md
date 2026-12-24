# Reel Factory CLI guide

Run the commands below from the repository root. The CLI creates templates,
checks layouts and renders your work. When working without an agent, you
supply the copy, brand assets and HTML layouts.

## Check your setup

```sh
uv run skills/reel-factory/scripts/reel.py doctor
uv run skills/reel-factory/scripts/reel.py new -h
```

The first command reports installed tools and the default video engine.
The second lists the accepted platform and format IDs. Set `CHROME` or
`BLENDER` to an executable path if discovery fails. Stills only need Chrome,
FFmpeg and ffprobe in addition to uv. An unset ElevenLabs key is fine for
silent video, supplied recordings and stills.

## Preview the example

```sh
uv run skills/reel-factory/scripts/reel.py storyboard examples/sevenloaf
```

Open `examples/sevenloaf/build/storyboard-safe.png` to inspect margins.
The [example settings](../examples/sevenloaf/reel.json) select Blender.
For a Remotion trial, copy the example without generated files or source,
then change the copy's engine to `remotion` before building.

## Start a project

Use a new or empty directory. Choose one of these two workflows.

### Still graphics

```sh
uv run skills/reel-factory/scripts/reel.py new launch-art --format youtube-thumbnail --format link-preview --title "Spring launch"
```

Complete the [shared project files](#shared-project-files). Edit
`assets/pages/graphics.html` following the [graphics guide](../skills/reel-factory/references/graphics.md).
Keep each generated frame ID and its dimensions. Different sizes can share a project.

```sh
uv run skills/reel-factory/scripts/reel.py graphics launch-art
```

Inspect `build/graphics.png` and the full-size PNGs in `build/frames-html/`.
After approval, export one JPEG per format to `launch-art/exports/`.

```sh
uv run skills/reel-factory/scripts/reel.py render launch-art
```

### Video

```sh
uv run skills/reel-factory/scripts/reel.py new launch-video --platform instagram-reels --platform tiktok --language en --seconds 30
```

Combine platforms with identical dimensions. The checker uses the largest
margin on each side and checks platform button columns separately.
Create another project for a different frame size.

Complete the [shared project files](#shared-project-files), write the
[five beats](../skills/reel-factory/references/story.md) and edit
`assets/pages/storyboard.html` using the [storyboard attributes](../skills/reel-factory/references/storyboard.md).

```sh
uv run skills/reel-factory/scripts/reel.py storyboard launch-video
```

Review the timing and `build/storyboard-safe.png`. Press S in the HTML preview
to toggle the margins. Set `"beats_approved": true` in `reel.json` after
approval. For [narration](../skills/reel-factory/references/voice.md), check
the recording and word timestamps, then run the storyboard check again.

```sh
uv run skills/reel-factory/scripts/reel.py build launch-video
uv run skills/reel-factory/scripts/reel.py still launch-video
```

Compare `build/stills.png` with the storyboard. Use `still launch-video --at 3.4 3.6`
to sample specific seconds. After approval, render the MP4s and hook cover.

```sh
uv run skills/reel-factory/scripts/reel.py render launch-video
```

Append `--master` for an additional ProRes MOV. The automatic video checks
cover the MP4s. Inspect the master separately.

## Shared project files

Replace every `FILLME` in `brief.md`, `assets/pages/brand-guidelines.html`,
`assets/brand/tokens.css` and the selected layout page. Follow the
[brand guide](../skills/reel-factory/references/brand.md) for local fonts,
logos and colours. Keep images in `assets/media/` and sound in `assets/audio/`.

Edit pages under `assets/pages/`. The `pages`, `graphics` and `storyboard`
commands regenerate standalone HTML at the project root. Changes made to
those generated copies will be lost.

## Revise or recover

- **Stills:** Fix errors in the source page, rerun `graphics` and review the new sheet before `render`.
- **Video:** Reset `beats_approved` when the beats change. Review them again.
  Changes to `reel.json` or newer files under `assets/` require a new build.
- **Hand edits:** Save a separate copy of `source/reel.blend` before rebuilding.
  A build replaces that file. Keep custom motion code in the project's
  `source/build.py` or `source/src/Reel.tsx`.
- **Interrupted Blender render:** Rerun `render` to resume. After a failed
  build, resolve the error and rerun `build` first.
