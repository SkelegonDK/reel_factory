# Platforms: frames, safe zones, codecs

Use `scripts/platforms.json` for video and `scripts/graphics.json` for stills.
Treat margins and caps as project defaults. Check current delivery requirements
for the intended placement before promising compatibility.

## Safe zones, in px

| Platform | Frame | Top | Right | Bottom | Left | Source |
| --- | --- | --- | --- | --- | --- | --- |
| `instagram-reels`, `facebook-reels`, `stories` | 1080x1920 | 269 | 65 | 672 | 65 | Meta: 14% top, 35% bottom, 6% sides ([help](https://www.facebook.com/business/help/980593475366490)) |
| `tiktok` | 1080x1920 | 240 | 120 | 660 | 120 | [TikTok's template](https://ads.tiktok.com/help/article/tiktok-auction-in-feed-ads), as measured by third parties; 300 on the right from y = 840 |
| `youtube-shorts` | 1080x1920 | 288 | 192 | 672 | 48 | [Google's diagram](https://support.google.com/google-ads/answer/9128498) |
| `instagram-feed`, `linkedin` | 1080x1350 | 68 | 54 | 68 | 54 | None published. A 5% margin. |
| `youtube`, `instagram-landscape`, `tiktok-landscape` | 1920x1080 | 54 | 96 | 54 | 96 | Standard 16:9 Full HD. A 5% title-safe margin. |
| `youtube-4k` | 3840x2160 | 108 | 192 | 108 | 192 | Native 16:9 4K UHD. A 5% title-safe margin. |

These are published for ads, whose interface covers the most. Organic posts are
covered less, so the zones are on the safe side. Meta asks for 40% at the
bottom when a Reels ad carries a disclaimer.

With several platforms in one project, each side takes the largest margin.
`youtube`, `instagram-landscape` and `tiktok-landscape` all share `1920x1080`,
so one 16:9 project can export a matched file for each.

## Still graphic formats

| Format | Label | Frame | Top | Right | Bottom | Left | Safe zone |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `youtube-thumbnail` | YouTube thumbnail | 3840x2160 | 108 | 192 | 108 | 192 | 5% title-safe. Keep key content clear of the duration badge at bottom right. |
| `shorts-cover` | Shorts cover | 2160x3840 | 576 | 384 | 1344 | 96 | `youtube-shorts` safe zone, doubled to 4K. |
| `youtube-banner` | YouTube banner | 2560x1440 | 509 | 507 | 508 | 507 | Centered 1546x423 all-devices area. |
| `linkedin-page-cover` | LinkedIn Page cover | 1512x256 | 13 | 76 | 13 | 76 | No published zone. 5% margin. |
| `linkedin-profile` | LinkedIn profile | 1584x396 | 20 | 79 | 20 | 79 | No published zone. 5% margin. |
| `link-preview` | Link preview | 1200x630 | 32 | 60 | 32 | 60 | No published zone. 5% margin. |
| `google-play-graphic` | Google Play graphic | 1024x500 | 25 | 51 | 25 | 51 | No published zone. 5% margin. |
| `instagram-post` | Instagram post | 1080x1440 | 72 | 54 | 72 | 54 | No published zone. 5% margin. |
| `reel-and-story` | Reel and Story | 1080x1920 | 269 | 65 | 672 | 65 | Same safe zone as Instagram Reels and Stories. |

## Encoding and verification

For stills, `render` retries JPEG compression until the file fits the configured
cap or the quality range runs out. Inspect small lettering at delivery size.

For video, compose at native resolution. Choose `youtube-4k` for a 4K source.
Blender writes 16-bit RGB PNGs. The encoder converts full-range RGB to
limited-range BT.709, tags the output and produces fast-start MP4 with
progressive H.264 High, 4:2:0 pixels, closed half-second GOPs and stereo
48 kHz AAC-LC. See each preset for CRF, peak rate and audio bitrate.

`ffprobe` checks MP4 dimensions, frame count and rate, codecs, sample rate,
pixel format, scan, colour metadata and file size. Compare brand colours and
fine edges visually. The optional ProRes 422 HQ master uses 10-bit 4:2:2
and 24-bit PCM. The MP4 checks do not cover the master.

Sources: [Instagram](https://developers.facebook.com/documentation/instagram-platform/instagram-graph-api/reference/ig-user/media/),
[Instagram Reels help](https://help.instagram.com/1038071743007909),
[TikTok](https://developers.tiktok.com/doc/content-posting-api-media-requirements),
[YouTube](https://support.google.com/youtube/answer/1722171),
[LinkedIn](https://www.linkedin.com/help/linkedin/answer/a548372).
The Stories and YouTube file-size limits in `platforms.json` are conservative
guesses, not published figures.

`grain` in `reel.json` (0.03) keeps flat colours from banding. More than 0.05
looks good locally and turns to mush in the platform's encode.

## Another frame size

Copy the reel's folder without `build/`, `source/` and `exports/`, change `platforms` in `reel.json`, and set `--w`,
`--h` and the `--safe-*` values at the top of `assets/pages/storyboard.html`; the check
names the right ones. Reset `beats_approved` and compose the frames again. A 9:16 layout cropped to
4:5 or 16:9 does not work, and a 16:9 layout should use horizontal compositions
(split-screen, left/right anchors, wide typography) rather than a centred vertical stack.

To add a video platform, add an entry to `platforms.json`: `safe` is top, right,
bottom, left; `rail` is the width of a button column and the y it starts at;
`maxrate` is in Mbps; `level` is the H.264 level (`"4.2"` for 1080p, `"5.1"` for 4K).
To add a still format, add an entry to `graphics.json` with `label`, `size`,
`safe` in the same order, and `megabytes` if it has a file-size cap.
