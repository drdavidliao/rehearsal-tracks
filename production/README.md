# production/

Show-production aids that aren't rehearsal tracks.

- `lighting-safety-card.html` — one-page, airline-safety-card-style summary of photosensitivity-safe lighting (WCAG 2.3.1 flash limits, red flashes, effect modes). Published as an Artifact.
- `lighting-safety-card-dark.png` — dark-mode PNG of the card for pasting into chat; made by `_build/render_png.py dark 780`.
- `_build/render_png.py` — renders the card with headless Chrome (`dark` or `light`, CSS width) and crops to the card.
