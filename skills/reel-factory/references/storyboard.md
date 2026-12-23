# The storyboard

`assets/pages/storyboard.html` holds the five story beats, each a `<section class="frame">`
at full pixel size, shown smaller on the page. Write normal HTML and CSS. Open the file in a
browser and press S to toggle the safe zone.

```html
<section class="frame" id="proof" data-say="Pick your loaf, pick your days." style="background: var(--dusk)">
  <div class="logo" data-persist="logo"><img src="../brand/logo.svg" alt="" />Sevenloaf</div>
  <p class="headline" data-caption data-motion="rise"></p>
  <img class="photo" data-motion="slide-left" data-depth="front" data-shots="days 1.6 70 40" src="../media/app.png" alt="" />
  <p class="chip" data-motion="pop" data-cue="loaf">Country sourdough</p>
</section>
```

## On the frame

| Attribute | Meaning |
| --- | --- |
| `data-say` | The spoken line. Also the script of record. |
| `data-voice` | The same words with ElevenLabs `[tags]`, when the delivery needs directing. |
| `data-seconds` | Shortest length. Required when there is no `data-say`. |
| `data-transition` | How its background arrives: `rise` (default), `fade`, `cut`. |

## On elements

| Attribute | Meaning |
| --- | --- |
| `data-motion` | `rise`, `fade`, `pop`, `slide-left`, `slide-right`, `none`. The element and all in it move as one. |
| `data-cue="word"` | Enters when that word is spoken: the first word of the line that starts with it. |
| `data-delay="0.3"` | Seconds after the cue, or after the beat starts. |
| `data-caption` | Filled with `data-say`; each word lights up as it is spoken. |
| `data-persist="logo"` | The same element in neighbouring beats: it stays while the beat changes. |
| `data-tilt="12"` | Turns slowly in perspective, from about this many degrees. For screens and cards. |
| `data-depth` | `back`, `mid` (default), `front`. Nearer layers move more with the camera. |
| `data-shots="word scale x y; ..."` | On a PNG, JPG or WebP: pushes in on the point x%, y% when the word is spoken. |
| `data-raster` | Photograph this element as one picture: for gradients, filters, masks, rotated or very intricate parts. |
| `data-safe` | This picture must stay inside the safe zone, as text must. **Put it on every logo** that has no `data-persist`. |
| `data-bleed` | Text in here is illustration and may leave the safe zone. |
| `data-over-image` | This text sits on a picture, so its contrast cannot be computed. |

## What survives

Boxes, round corners, even borders, one outer `box-shadow`, images with
`object-fit`, SVG, and text with its kerning, tracking and case are rebuilt as
real objects. The rest needs `data-raster`, and the check names it: gradients,
filters, transforms, clipping, uneven borders or corners, text decoration, and
`opacity` on an element with several parts. Text inside a raster cannot be
edited in Blender, so keep real copy out of it. Video clips are not supported;
use a still.

Elements with `data-motion` or `data-persist` cannot be nested. An element that
comes later in the HTML is drawn on top, so it may not have a deeper
`data-depth` than what it covers. Let art that touches the frame's edge run 50 px past it: the camera moves.

## Designing the five

- Everything that must be read stays in the safe zone. Pictures may bleed
  under the platform's interface, but nothing there may be essential.
- One focal point per frame. At 1080p (`1080x1920`, `1080x1350` or `1920x1080`),
  keep headlines at 72 px or more and nothing to be read below 28 px; double
  both numbers at 4K (`3840x2160`).
- **16:9 landscape frames (`1920x1080` or `3840x2160`):** compose horizontally.
  Use split-screen pairs (copy on the left, product screen or artwork on the
  right, or reversed), asymmetric two-column grids and wide typographic
  statements. Never drop a tall 9:16 stack into the middle of a widescreen canvas.
- Product screens are unreadable at phone size: crop to the part that matters,
  or use `data-shots`. Cue the push on an early word, since it takes a second.
- Use the brand's own shapes, spacing and imagery. Five centred headlines on
  coloured cards is the template showing through; a viewer who knows the brand
  should recognise frame two with the logo covered.
- Let the frames differ in composition but share one grid, so that the cuts
  have something to hold on to.
- Two or three kinds of motion in the whole reel. Match the brand's tempo.
- The last frame holds still long enough to read the address twice.
