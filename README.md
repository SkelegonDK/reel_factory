# reel_factory

An agent skill that makes branded short videos, from a brand's own guidelines
to a file ready to upload.

![The example reel: five beats for an invented bread delivery](docs/sevenloaf.gif)

You give your agent a website, a brand book or a repository. It writes the
brand guidelines, agrees the tone and the purpose with you, and writes a story
and script in five beats, for a 30-second ad unless you want another length. It
designs the five beats as HTML, which you open in a browser and comment on.
Once you approve them, it builds the reel in
[Blender](https://www.blender.org), or in [Remotion](https://www.remotion.dev)
if you do not have Blender, with an ElevenLabs voiceover if you want one.

![The same five beats, with the area the platform covers in red](docs/storyboard-safe.png)

- **What you approve is what renders.** The frames are measured in Chrome and
  rebuilt from the measurements: same letters, same kerning, same colours.
- **Nothing important under the buttons.** Text and the logos you mark are
  checked against the safe zones of every platform you pick.
- **A Blender file you can work in.** One collection per beat, a material per
  brand colour, live text, a few keys per move, sound in sync.
- **A file per platform**, encoded to its upload specification and verified.

It animates type, drawings, photos and product screens. It does not edit filmed
footage.

It supports vertical 9:16 (Instagram and Facebook Reels, Stories, TikTok,
YouTube Shorts), 4:5 feed video (Instagram, LinkedIn), and regular 16:9
widescreen video (YouTube 1080p & 4K, Instagram landscape, TikTok landscape),
encoded with minimal import compression and full BT.709 colour metadata.

## What you get

The skill creates one folder in the directory where you invoke it, and puts
everything it makes in there:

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

The two pages are single files with everything inside, so you can open them
anywhere or send them to someone. The source files are only made after you have
approved the five beats. The folder comes with a `.gitignore` that keeps videos
out of git.

[examples/sevenloaf](examples/sevenloaf) is such a folder.

## How it works

```mermaid
flowchart TD
    source(["Website, brand book or repository"]) --> brand
    brand["<b>1. Brand guidelines</b><br/>brand-guidelines.html"] --> tone
    tone["<b>2. Tone and purpose</b><br/>one audience, one call to action"] --> script
    script["<b>3. Story and script</b><br/>five beats"] --> frames
    frames["<b>4. The five beats</b><br/>storyboard.html"] --> approved
    approved{"All five<br/>approved?"} -- no --> frames
    approved -- yes --> voiced
    voiced{"Voiceover?"} -- yes --> voice
    voiced -- no --> engine
    voice["<b>5. ElevenLabs voice</b><br/>the reel retimes to the recording"] --> engine
    engine{"Blender 5.3<br/>or newer?"} -- yes --> blender
    engine -- no --> remotion
    blender["<b>6. Blender file</b><br/>source/"] --> render
    remotion["<b>6. Remotion project</b><br/>source/"] --> render
    render["<b>7. Export</b><br/>encoded and verified"] --> files(["One video per platform<br/>exports/"])

    classDef gate fill:#FFC93C,stroke:#141C4B,color:#141C4B
    classDef plain fill:#DDE4FF,stroke:#141C4B,color:#141C4B
    class brand,tone,script,frames,voice,blender,remotion gate
    class source,approved,voiced,engine,render,files plain
```

At every yellow step the agent shows you the work and waits for your approval.

## Install

```
npx skills add SkelegonDK/reel_factory
```

Or clone the repository and link `skills/reel-factory` into your agent's
skills directory:

```
ln -s "$PWD/skills/reel-factory" ~/.claude/skills/reel-factory
```

Then ask for a reel: "Make an Instagram reel for our spring launch. Our site
is example.com."

## Requirements

- [uv](https://docs.astral.sh/uv/), Google Chrome, and `ffmpeg` with x264
- The latest [Blender](https://www.blender.org/download/) (5.3 or newer), or [Bun](https://bun.sh) for the Remotion renderer
- For a voiceover: an ElevenLabs MCP server in your agent, or an
  `ELEVENLABS_API_KEY`

Tested on macOS with Blender 5.3.1. Linux should work. Windows is untested.

## Use it without an agent

```
uv run skills/reel-factory/scripts/reel.py doctor
uv run skills/reel-factory/scripts/reel.py storyboard examples/sevenloaf
uv run skills/reel-factory/scripts/reel.py build examples/sevenloaf
uv run skills/reel-factory/scripts/reel.py still examples/sevenloaf
uv run skills/reel-factory/scripts/reel.py render examples/sevenloaf
```

The videos land in `examples/sevenloaf/exports/`. The 30-second example takes
about seven minutes to render in Blender on an Apple silicon Mac, and under a
minute in Remotion. The Remotion version has the same layout, timing and
entrances, but no camera, motion blur or grain.

[The storyboard reference](skills/reel-factory/references/storyboard.md) lists
the HTML attributes that control timing and motion.

## What is where in this repository

| Path | Contents |
| --- | --- |
| `skills/reel-factory/SKILL.md` | The seven steps the agent follows |
| `skills/reel-factory/references/` | Guidance the agent reads when a step needs it |
| `skills/reel-factory/scripts/` | The `reel.py` command and the platform specifications |
| `skills/reel-factory/assets/` | Templates for a new reel, Blender and Remotion |
| `examples/sevenloaf/` | A complete reel project to try or copy |

## Licences

The code is under the [MIT licence](LICENSE). Sevenloaf is an invented company;
its drawings are part of this repository. The example uses
[Bricolage Grotesque](https://github.com/ateliertriay/bricolage) under the
[SIL Open Font License](examples/sevenloaf/assets/brand/fonts/OFL.txt).

Blender is free to use. Remotion needs a
[paid licence](https://www.remotion.dev/license) for companies of four or more
people. Check that your own fonts, music and photos are licensed for video.
