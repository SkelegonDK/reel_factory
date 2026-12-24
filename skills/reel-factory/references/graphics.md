# Still graphics

Edit `assets/pages/graphics.html`. Keep one generated `section.frame` per
format with its ID, dimensions and margins intact. Press S to toggle safe zones.
Chrome captures the final pixels, so gradients, masks and transforms work.
Use static local assets and avoid animations.

Compose each shape separately. For thumbnails use one recognisable subject
and three to five words readable at 320 px wide. Keep the lower right clear
for the duration badge. Check link previews at 500 px. For banners use a
horizontal arrangement and check the narrowest crop. On vertical covers put
the focal point high inside the safe area.

Mark essential images and logos `data-safe`. Reserve `data-bleed` for decorative
text. Mark copy over photos `data-over-image` and check contrast by eye.

Run `REEL graphics <dir>`. Fix errors and assess warnings. Inspect
`build/graphics.png` for hierarchy and each full-size capture in
`build/frames-html/` for clipping, font fallback and overlaps. Show the sheet
and root `graphics.html` for approval. Then run `REEL render <dir>` and inspect
the JPEGs in `exports/`, especially fine text after compression to file limits.
