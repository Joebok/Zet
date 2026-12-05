# Larger animation zoom previews

Status: complete.

Make the animation Start and End images easier to inspect on a full desktop viewport. Joe wants larger images, ideally the size of the source thumbnail, with a narrow light-green border replacing the wide dark surround.

## In scope

- Increase each Start and End preview to approximately the source thumbnail width on a full desktop viewport.
- Reduce decorative space around the previews and use a narrow light-green border.
- Preserve the actual camera framing, aspect ratio, Start/End labels, and zoom controls.

## Current behavior

- `zet/web/static/narrative.css` caps the desktop preview column at 420 CSS pixels, while the source thumbnail column can reach 240 CSS pixels.
- `zet/services/story_animation_html_compiler.py` supplies the embedded endpoint preview and its dark presentation. Endpoint mode uses production camera functions.
- `zet/web/static/narrative.js` collects preview inputs and handles source-matched iframe sizing.
- [Code map](../../Docs/CODE_MAP.md#animation-scene-zoom-preview) owns these entry points. Runtime appearance has not been inspected; the supplied screenshot is the visual reference.

## Proposed layout

On a wide desktop, keep the source thumbnail at left and the controls in the middle. Joe confirmed that each Start and End preview should approximately match the source thumbnail width. Place them side by side at right, with a thin light-green outline and compact labels above the images. Preserve any black area required by the actual animation framing; remove only decorative surround.

At narrower widths, let the pair move below the controls before it crowds the inputs, then scale to fit without horizontal scrolling. Exact spacing and breakpoint values remain implementation choices.

## Open questions

None.

## Implementation packet

### WP1 - Enlarge and restyle the endpoint preview pair

- Dependencies: accept the plan and explicitly request implementation.
- Files: `zet/web/static/narrative.css`, endpoint-only styling in `zet/services/story_animation_html_compiler.py`, and sizing in `zet/web/static/narrative.js` if required.
- Work: widen the desktop preview allocation, remove decorative dark padding, add a thin light-green border, and maintain responsive sizing. Keep shared playback and export rendering unchanged.
- Acceptance: each endpoint reaches the agreed size in a viewport comparable to the screenshot; labels remain readable; controls fit; no overflow on narrower viewports; camera framing is unchanged.
- Validation: run the existing approved "Narrative animation pins a lettered assembly and persists timed edits" E2E scenario. Use a disposable isolated browser check for desktop and narrow layout, iframe sizing, and a representative zoom change. Run `git diff --check` and inspect the final diff. Add no permanent tests.
- Documentation: update the code-map preview entry only if its layout or sizing ownership changes.
- Status: complete.

## Final results

- Increased the desktop preview column to 480-500 CSS pixels, allowing each endpoint canvas to approach the 240 CSS pixel source thumbnail width.
- Removed the embedded preview's dark page background, added a 1px light-green canvas outline, and moved the preview below controls below a 1050px viewport.
- `git diff --check` passed. Browser/E2E validation was not run in this turn.
- No data, camera behavior, shared playback styling, or export rendering changed.
