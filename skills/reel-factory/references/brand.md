# Brand guidelines from a source

The goal is a short document that decides things. Read the source itself;
do not recall what a known brand looks like.

## Reading the source

- **Website.** Open it in a browser tool and read computed styles on the
  heading, body, button, link and section backgrounds. Colours in a stylesheet
  that nothing uses are not brand colours. Look at a screenshot, too: how much
  space, which shapes, what the photos have in common. Read three pages of copy
  for the tone.
- **Brand book (PDF, slides).** Its rules win over what the website does.
- **Repository or design system.** Find the tokens, theme or Tailwind config,
  the logo component and the real interface copy.
- **Folder of assets.** List what is there and what is missing.
- **Nothing.** Say so, propose a small identity (two or three colours, one
  typeface, a tone), label it as a proposal, and have it approved.

When sources disagree, name the conflict and ask.

## Writing it down

`assets/pages/brand-guidelines.html` has the headings. Keep each rule testable: "headlines in
ExtraBold, sentence case, -2% tracking" rather than "bold, modern type".

`assets/brand/tokens.css` holds the colours and fonts. Name colours by the
brand's own names; those names become the material names in Blender. The page
reads its values from there: list each colour as `data-token="name"`, and each
pair that may carry text as `data-pair="text surface"`, which shows its contrast.

- A text pair needs a contrast of 4.5:1, or 3:1 above 40 px.
- Colours must be plain values. Gradients belong on single elements in the
  storyboard, with `data-raster`.

## Fonts

Copy the font files into `assets/brand/fonts/` (woff2, ttf, otf; variable fonts are
fine) with one `@font-face` each. A font installed on the machine or loaded
from a CDN does not count.

Licences matter: a web-font licence often does not cover video or rendered images. Record the
licence of every file. If it is unknown, tell the user before the reel is
published, and offer an open alternative.

## Logo

Use the supplied file, unaltered. Never redraw or retype a logo. SVG is
photographed by the browser, so any valid SVG renders correctly. Get the
version for dark backgrounds if the reel has any.
