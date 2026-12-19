# Platforms: frames, safe zones, codecs

The numbers the script uses are in `scripts/platforms.json`. They were checked
in December 2026. Platforms move their interface, so when a reel matters, read
the linked page again and update the file.

## Safe zones, in px

| Platform | Frame | Top | Right | Bottom | Left | Source |
| --- | --- | --- | --- | --- | --- | --- |
| `instagram-reels`, `facebook-reels`, `stories` | 1080x1920 | 269 | 65 | 672 | 65 | Meta: 14% top, 35% bottom, 6% sides ([help](https://www.facebook.com/business/help/980593475366490)) |
| `tiktok` | 1080x1920 | 240 | 120 | 660 | 120 | [TikTok's template](https://ads.tiktok.com/help/article/tiktok-auction-in-feed-ads), as measured by third parties; 300 on the right from y = 840 |
| `youtube-shorts` | 1080x1920 | 288 | 192 | 672 | 48 | [Google's diagram](https://support.google.com/google-ads/answer/9128498) |
| `instagram-feed`, `linkedin` | 1080x1350 | 68 | 54 | 68 | 54 | None published. A 5% margin. |
| `youtube` | 1920x1080 | 54 | 96 | 54 | 96 | None published. A 5% margin. |

These are published for ads, whose interface covers the most. Organic posts are
covered less, so the zones are on the safe side. Meta asks for 40% at the
bottom when a Reels ad carries a disclaimer.

With several platforms in one project, each side takes the largest margin.

## Codecs

Every platform re-encodes the upload. The best file is therefore the cleanest
one its pipeline takes without trouble, not the smallest or the newest codec.

| | Choice | Why |
| --- | --- | --- |
| Video | H.264 High, 8-bit 4:2:0, progressive | TikTok and YouTube recommend it; Instagram takes it or HEVC. HEVC and AV1 save upload size, which does not matter here. |
| Quality | CRF 16, or 14 for YouTube | Visually lossless, so the platform's encode is the only visible one. |
| Peak rate | 20 Mbps; 24 on LinkedIn; 40 on YouTube | Instagram stops at 25, LinkedIn at 30. YouTube sets no limit. |
| GOP | Closed, half a second, 2 B-frames | YouTube's recommendation; Instagram requires closed. |
| Colour | BT.709, limited range, tagged | Untagged files shift brand colours. |
| Audio | AAC-LC, 48 kHz stereo, 128 to 320 kbps | Instagram specifies 128. |
| Container | MP4, index first, no edit lists | Instagram requires both. |
| `--master` | ProRes 422 HQ, PCM | For further editing. LinkedIn does not process ProRes. |

Sources: [Instagram](https://developers.facebook.com/documentation/instagram-platform/instagram-graph-api/reference/ig-user/media/),
[TikTok](https://developers.tiktok.com/doc/content-posting-api-media-requirements),
[YouTube](https://support.google.com/youtube/answer/1722171),
[LinkedIn](https://www.linkedin.com/help/linkedin/answer/a548372).
The Stories and YouTube file-size limits in `platforms.json` are conservative
guesses, not published figures.

`grain` in `reel.json` (0.03) keeps flat colours from banding. More than 0.05
looks good locally and turns to mush in the platform's encode.

## Another frame size

Copy the reel's folder without `source/` and `exports/`, change `platforms` in `reel.json`, and set `--w`,
`--h` and the `--safe-*` values at the top of `assets/pages/storyboard.html`; the check
names the right ones. Then compose the frames again. A 9:16 layout cropped to
4:5 or 16:9 does not work.

To add a platform, add an entry to `platforms.json`: `safe` is top, right,
bottom, left; `rail` is the width of a button column and the y it starts at;
`maxrate` is in Mbps.
