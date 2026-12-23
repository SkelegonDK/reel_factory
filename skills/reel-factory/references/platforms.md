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
| `youtube`, `instagram-landscape`, `tiktok-landscape` | 1920x1080 | 54 | 96 | 54 | 96 | Standard 16:9 Full HD. A 5% title-safe margin. |
| `youtube-4k` | 3840x2160 | 108 | 192 | 108 | 192 | Native 16:9 4K UHD. A 5% title-safe margin. |

These are published for ads, whose interface covers the most. Organic posts are
covered less, so the zones are on the safe side. Meta asks for 40% at the
bottom when a Reels ad carries a disclaimer.

With several platforms in one project, each side takes the largest margin.
`youtube`, `instagram-landscape` and `tiktok-landscape` all share `1920x1080`,
so one 16:9 project can export a matched file for each.

## Codecs and minimum compression on import

Every platform re-encodes the upload. The best file is therefore the cleanest
source its ingest pipeline accepts without extra conversion or rejection, so
the platform's own transcode is the only visible compression.

| | Choice | Why |
| --- | --- | --- |
| Intermediates | 16-bit RGB PNG (Blender) | Avoids double quantization between Blender's floating-point compositor/grain and YUV encoding; feeds true 10-bit precision to ProRes. |
| Video | H.264 High, progressive, 8-bit 4:2:0, `ref=4`, L4.2 (1080p) / L5.1 (4K) | Recommended by YouTube, Instagram and TikTok. Explicitly caps reference frames so 1080p stays at Level 4.2 instead of jumping to 5.0. HEVC saves upload size, which does not improve quality after ingest and can trigger 10-bit/HDR mismatches on social platforms. |
| Quality | CRF 12 (YouTube), CRF 14 (Instagram, TikTok, LinkedIn), CRF 16 (Stories) | Visually transparent source with `aq-mode=3` (protects dark brand surfaces from blocking) and `deblock=-1,-1` (keeps typography crisp). |
| Peak rate | 24 Mbps on Instagram/TikTok/LinkedIn (`bufsize 48M`); 12 Mbps on Stories (stays under 100 MB at 60 s); 50 Mbps on YouTube 1080p; 100 Mbps on YouTube 4K | Instagram's API ceiling is 25 Mbps; staying at 24 Mbps maximizes headroom without triggering rejection or harsher re-encode. YouTube sets no bitrate cap. |
| GOP | Closed (`+cgop`, `open-gop=0`), half a second, 2 B-frames | YouTube's recommendation; Instagram requires closed GOP. |
| Audio | AAC-LC (`aac_low`), 48 kHz stereo: 128 kbps on Instagram, 192 kbps on TikTok/LinkedIn, 384 kbps on YouTube | Matches each platform's published spec (Instagram Graph API specifies 128 kbps; YouTube specifies 384 kbps stereo). |
| Container | MP4, index first (`+faststart`), no edit lists (`-use_editlist 0`) | Required by both Instagram and YouTube. |
| `--master` | ProRes 422 HQ (`.mov`), 10-bit 4:2:2, 24-bit 48 kHz PCM, `colr nclc 1-1-1` | Virtually uncompressed intra-frame master for editing handoff — and YouTube accepts ProRes 422 HQ directly when upload bandwidth allows zero first-generation compression. LinkedIn does not process ProRes. |

**Getting the least compression on each platform:**
- **YouTube (16:9):** Use `youtube-4k` (`3840x2160`) when you want maximum sharpness — uploading native 4K (or 1440p+) unlocks YouTube's higher-quality VP9/AV1 playback streams even for viewers watching at 1080p. For absolute minimum ingest loss on 1080p or 4K, pass `--master` and upload the ProRes 422 HQ `.mov` directly.
- **Instagram (9:16, 4:5 or 16:9):** Instagram accepts landscape videos up to 1920 px wide (aspect ratio 1.91:1 to 9:16; 16:9 = 1.78:1) at up to 25 Mbps. Export with `instagram-landscape` (or `instagram-reels` / `instagram-feed`) and enable **Upload at highest quality** in Instagram's Media Quality settings.
- **TikTok (9:16 or 16:9):** TikTok Studio recommends 16:9 at 1920x1080 for horizontal videos (which show a Full Screen button on mobile) and H.264 MP4.

## Colour science

HTML/CSS brand tokens are sRGB (BT.709 primaries, D65 white point). Blender
renders with the `Raw` view transform so brand hex values pass through
unchanged to 16-bit PNGs. On export, `reel.py`:

1. Converts full-range RGB to limited-range (`tv`, 16–235/240) BT.709 YUV using
   high-precision `swscale` flags (`spline+accurate_rnd+full_chroma_int+full_chroma_inp`)
   so sharp coloured text and saturated brand surfaces do not bleed or shift.
2. Tags **all three layers** identically as **BT.709 1-1-1 limited range**
   (`color_primaries=bt709`, `color_trc=bt709`, `colorspace=bt709`, `color_range=tv`):
   the filter chain (`setparams`), the H.264 SPS VUI (`x264-params`), and the
   MP4/MOV container `colr` atom (`nclx` / `nclc`). `verify` checks every one
   of these tags via `ffprobe`.
3. Keeps `color_trc=bt709` rather than `iec61966-2-1` (sRGB TRC): YouTube's
   ingest explicitly converts `sRGB` TRC to `BT.709` TRC, which darkens
   midtones on upload. Tagging 1-1-1 matches YouTube, Instagram and TikTok's
   expected SDR baseline without triggering a destructive transfer conversion.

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

Copy the reel's folder without `source/` and `exports/`, change `platforms` in `reel.json`, and set `--w`,
`--h` and the `--safe-*` values at the top of `assets/pages/storyboard.html`; the check
names the right ones. Then compose the frames again. A 9:16 layout cropped to
4:5 or 16:9 does not work, and a 16:9 layout should use horizontal compositions
(split-screen, left/right anchors, wide typography) rather than a centred vertical stack.

To add a platform, add an entry to `platforms.json`: `safe` is top, right,
bottom, left; `rail` is the width of a button column and the y it starts at;
`maxrate` is in Mbps; `level` is the H.264 level (`"4.2"` for 1080p, `"5.1"` for 4K).
