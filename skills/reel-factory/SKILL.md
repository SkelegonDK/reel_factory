---
name: reel-factory
description: Create a branded short video (Instagram or Facebook Reel, TikTok, YouTube Short, Story, feed or landscape video) from brand guidelines to finished file. Takes a brand source, sets tone and purpose, writes a 5-beat story and script, designs five HTML frames inside the platform's safe zones, adds an optional ElevenLabs voiceover, and renders in Blender, or in Remotion when Blender is missing. Use when the user wants a reel, a short, a promo video or a motion ad for a brand.
license: MIT
metadata:
  version: "1.1"
---

# Reel factory

Five HTML frames, one per story beat, are the whole reel: design, copy,
voiceover lines and motion live in `assets/pages/storyboard.html`. A script
measures every letter and box in Chrome, and Blender or Remotion is built from
those measurements. What the user approves in the browser is what renders, and a
change is made in one place.

`REEL` below stands for `uv run <this skill's directory>/scripts/reel.py`.

## The folder

Every reel gets its own folder, created in the directory where the user invoked
you. Everything you make goes in it, and nothing outside it. Tell the user its
full path before you create it.

```
spring-launch/
  brand-guidelines.html   colours, type, logo, tone
  storyboard.html         the five story beats, for a 30-second ad
  source/                 the Blender file, or the Remotion project
  exports/                the finished videos, one per platform
  assets/                 the pages to edit, with their fonts, logos, pictures and sound
  brief.md, reel.json     purpose, and settings
  build/                  measurements and previews, written by the script
```

The two HTML pages at the top are for reading: single files with everything
inside, so they look right in any viewer. Never edit them. Edit the versions in
`assets/pages/`, and `REEL pages <dir>` writes them again; `storyboard` does so
too. Give the user links to the top ones.

## Rules

- **Stop at each gate.** Steps marked ⏸ end with the user's approval. Show the
  work, ask, and wait. Rendering takes minutes; a wrong script wastes all of it.
- **No source files before the five beats are approved.** Only then set
  `"beats_approved": true` in `reel.json`; `build` refuses without it. If a beat
  changes later, show it again before you build.
- **Never commit a video to git.** The folder's `.gitignore` leaves out
  `exports/` and video files; do not force them in.
- Ask only what you cannot find out. Group the questions, and offer a
  recommendation with each.
- Never invent a brand, a claim, a customer, a number or a quote. What the
  source does not say, mark **Assumed** and show to the user.
- Never ask for an API key in chat, and never write one to a file.
- Do not publish or upload the result.

## 1. Brand source ⏸

Run `REEL doctor` first; fix anything it calls required. Use the latest Blender:
compare the installed version with [the current release](https://www.blender.org/download/),
and offer to update when it is behind.

Ask the user for a source to build the brand guidelines from: a website, a
brand book, a design system or code repository, or a folder of assets. Ask in
the same message for the platforms, which set the frame, and the language.

Create the folder from the directory the user is in. Platforms that share a
frame size share one folder, and its safe zone satisfies all of them:

```
# Vertical 9:16 reel (1080x1920)
REEL new spring-launch --platform instagram-reels --platform tiktok --language da --title "Spring launch"

# Regular 16:9 widescreen video (1920x1080, or --platform youtube-4k for 3840x2160)
REEL new product-tour --platform youtube --platform instagram-landscape --platform tiktok-landscape --language en --title "Product tour"
```

The length is 30 seconds unless you pass `--seconds`. `REEL new -h` lists the
platforms, and [references/platforms.md](references/platforms.md) details the
codec, compression and BT.709 colour settings for each. Read [references/brand.md](references/brand.md),
then fill in `assets/pages/brand-guidelines.html` and `assets/brand/tokens.css`, and copy
fonts and logos into `assets/brand/`. Run `REEL pages <dir>`, look at the page,
give the user its path, and have the guidelines confirmed.

## 2. Tone and purpose ⏸

Settle the tone of the copy: form of address, three traits with an example line
each, words to use and to avoid. Derive it from the source's own writing, and
record it in the brand guidelines.

Then the purpose, in `brief.md`: one outcome, one audience, one thing to
remember, one call to action, the length, and the evidence for every claim.
If the user names two purposes, recommend one and suggest a second reel.

## 3. Story and script ⏸

Read [references/story.md](references/story.md). Show the five beats as a
table: beat, what it does, spoken line, what is on screen. Read the lines
aloud in your head for pace. When the user approves, the script is final.

Then ask: **should it have a voiceover?** Step 5 makes it. A reel must also
work muted, so the captions stay either way.

## 4. The five beats in HTML ⏸

Read [references/storyboard.md](references/storyboard.md), then design the
frames in `assets/pages/storyboard.html`. Run

```
REEL storyboard <dir>
```

It checks safe zones, contrast, fonts, overlaps, cues and unsupported CSS, and
draws `build/storyboard-safe.png` with the platform's own interface area tinted.
Fix every error, judge every warning, and **look at the picture** before
showing it. Give the user the picture and the path to `storyboard.html`.

This is the last cheap place to change something. Ask for notes by beat, and
ask plainly whether all five are approved. When they are, set
`"beats_approved": true` in `reel.json`.

## 5. Voiceover, if wanted ⏸

Read [references/voice.md](references/voice.md). Use a connected ElevenLabs
MCP server if there is one; otherwise ask for an API key in the
`ELEVENLABS_API_KEY` environment variable. Let the user choose the voice and
hear the take. The reel retimes itself to the recording.

Ask for music too. Use only a file the user has the rights to; set it in
`reel.json`: `"music": {"file": "assets/audio/music.mp3", "volume": 0.15}`.

## 6. Build the source files ⏸

`reel.json` has the engine: `blender` when version 5.3 or newer is installed,
else `remotion`. Tell the user when it is Remotion: that version has no camera,
motion blur or grain, and companies of four or more people need a
[Remotion licence](https://www.remotion.dev/license).

```
REEL build <dir>
REEL still <dir>                 # one late frame per beat
REEL still <dir> --at 3.4 3.6    # any moment, in seconds
```

Look at `build/stills.png`, also in the middle of transitions and push-ins.
Compare it with the storyboard.

The result is prepared for editing. `source/reel.blend` opens on the rendered
camera view with the sound in sync, one collection per beat, a marker per
beat, one material per brand colour, live text, and a few Bezier keys per
move. All fonts, images and sound are packed into it. Tell the user where to
change things:

| To change | Edit | Then |
| --- | --- | --- |
| Copy, layout, cues, motion | `assets/pages/storyboard.html` | `build` |
| Colours, fonts | `assets/brand/tokens.css` | `build` |
| Music, grain, platforms | `reel.json` | `build` |
| Motion the storyboard cannot describe | `source/build.py` (or `source/src/Reel.tsx`), this reel's own copy | `build` |
| One-off touches by hand | `source/reel.blend` | `render` |

**`build` replaces `reel.blend`.** Before building again, ask whether the user
has edited it by hand. If so, make the change in the file instead, or have
them save their version under another name.

## 7. Export

Tell the user roughly how long it takes: time a few stills and multiply. Run
it in the background. An interrupted Blender render resumes where it stopped.

```
REEL render <dir>             # one file per platform
REEL render <dir> --master    # and a 10-bit ProRes 422 HQ master (for editing or direct YouTube upload)
```

The videos land in `exports/`, each encoded with minimal first-generation
compression and full BT.709 1-1-1 colour metadata, then checked with `ffprobe`.
The hook frame is saved beside them as a cover image. The codec and colour choices are in
[references/platforms.md](references/platforms.md). Take frames from the
finished file, look at them, and report the paths, length, size and anything
that is still assumed or unlicensed.
