# Reel Factory

Create branded short videos and social graphics from a website, brand book,
repository or local asset folder. Review the design in HTML before exporting
an MP4 for each video platform or a JPEG for each still format.

**Version 1.3.1** · [Changelog](CHANGELOG.md) · [CLI guide](docs/usage.md) · [Test results](docs/testing.md)

![Five animated scenes for Sevenloaf, a fictional bread delivery service](docs/sevenloaf.gif)

## Install

To install the version on the default branch, run

```sh
bunx skills add SkelegonDK/reel_factory
```

To use this checkout with Codex, run these commands from the repository root.
Use the same approach with `~/.claude/skills` for Claude Code.

```sh
mkdir -p ~/.codex/skills
ln -s "$PWD/skills/reel-factory" ~/.codex/skills/reel-factory
```

Both workflows use [uv](https://docs.astral.sh/uv/), Chrome, FFmpeg and ffprobe.
Video also needs FFmpeg with libx264 and either [Blender](https://www.blender.org/download/)
5.3+ or [Bun](https://bun.sh) for Remotion. Narration is optional.
See the [setup checks](docs/usage.md#check-your-setup) for troubleshooting.

## Try it with an agent

> Use Reel Factory to make a 30-second Instagram Reel and TikTok for our
> spring launch. Use the brand book and product screenshots in this folder.
> Keep it readable on mute.

> Make a YouTube banner, thumbnail and link preview for the same launch.
> Show me the three layouts together before exporting.

The agent reviews the brand, audience, tone and call to action with you.
For video, it drafts five beats, builds a storyboard and renders sample
frames for review. For stills, it composes each size separately and shows
a contact sheet. Exports stay local.

![Sevenloaf storyboard with platform interface areas shaded red](docs/storyboard-safe.png)

## Choose an output

| Output | Dimensions in pixels | Destinations |
| --- | --- | --- |
| Vertical video | 1080 × 1920 | Instagram and Facebook Reels, Stories, TikTok, YouTube Shorts |
| Feed video | 1080 × 1350 | Instagram, LinkedIn |
| Landscape video | 1920 × 1080 | YouTube, Instagram, TikTok |
| UHD video | 3840 × 2160 | YouTube |
| Still graphics | [Nine sizes and safe zones](skills/reel-factory/references/platforms.md#still-graphic-formats) | YouTube, LinkedIn, Instagram, Google Play, link previews and vertical covers |

Video projects animate text, illustrations, photos and product screens.
They do not edit filmed footage. Each project includes editable Blender or
Remotion source, a cover JPEG and verified H.264 MP4s. An optional ProRes
422 HQ master is available. Remotion omits Blender's camera motion,
motion blur and grain.

## Work from the repository

- Follow the [CLI guide](docs/usage.md) to preview [Sevenloaf](examples/sevenloaf), start a project or rebuild an export.
- Read the [skill instructions](skills/reel-factory/SKILL.md) for the approval workflow.
- Run `uv run tests/check.py` to check instruction budgets and output correctness.
  The [test report](docs/testing.md) explains the baseline and limitations.

## Licences

The code and Sevenloaf drawings use the [MIT licence](LICENSE). The example
uses Bricolage Grotesque under the [SIL Open Font License](examples/sevenloaf/assets/brand/fonts/OFL.txt).
Check the [Remotion licence](https://www.remotion.dev/license) and your rights
to use fonts, recordings and imagery before distribution.
