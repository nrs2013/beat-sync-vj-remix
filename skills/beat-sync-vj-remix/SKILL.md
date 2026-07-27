---
name: beat-sync-vj-remix
description: Create varied, beat-synchronized VJ videos from folders of existing video loops with deterministic FFmpeg mixing, spatial recomposition, temporal effects, blend operations, palette control, and render validation. Use when Codex is asked to turn supplied clips into VJ material, concert visuals, BPM-synced loops, glitch edits, geometric motion, strobe sequences, LED source content, or effect showcases without paying for generative-video APIs.
---

# Beat Sync VJ Remix

Build new motion from supplied footage. Treat BPM and musical structure as the
editing clock; do not leave one clip, effect, or composition unchanged for the
whole output.

## Workflow

1. Resolve the actual input folder and inspect every candidate with `ffprobe`.
2. Confirm BPM, duration, frame size, frame rate, style, palette, and strobe
   tolerance. Use conservative defaults only when the user leaves them open.
3. Run `scripts/render_vj.py --dry-run` and inspect `render_plan.json`.
4. Render a small draft before a large or unusual canvas.
5. Inspect the contact sheet and actual playback. Revise the mix plan when
   adjacent sections read as the same composition.
6. Render the delivery size and run `scripts/validate_vj.py`.
7. Report exact stream properties, decode status, effect variety, and any
   strobe warning. Do not call a file final based only on command success.

## Quick start

Use complete absolute paths:

```bash
python3 scripts/render_vj.py \
  --input-dir "/absolute/path/to/vj-clips" \
  --output "/absolute/path/to/output.mp4" \
  --work-dir "/absolute/path/to/render-work" \
  --bpm 135 --duration 30 \
  --width 1920 --height 1080 --fps 25 \
  --style high-energy --palette red-white \
  --strobe medium --seed 2026

python3 scripts/validate_vj.py \
  --video "/absolute/path/to/output.mp4" \
  --plan "/absolute/path/to/render-work/render_plan.json" \
  --report "/absolute/path/to/render-work/validation_report.json" \
  --contact-sheet "/absolute/path/to/render-work/contact_sheet.jpg"
```

For a fast route check, add `--preview` and use a smaller frame size. Use
`--dry-run` to generate only the plan.

## Mixing rules

- Derive beat and bar durations exactly from BPM.
- Change both source assignment and spatial treatment at section boundaries.
- Avoid the same source in the same logical input slot in adjacent scenes.
- Prefer intentional contrast: brightening, darkening, comparative, masking,
  spatial, and temporal operations should answer one another.
- Quantize high-energy changes to beats, half-beats, or bars. Do not add
  arbitrary unsynchronized flashing.
- Keep at least one readable source layer in dense mixes.
- Use blackouts and strobes as punctuation, not as a permanent texture.
- Keep user media outside the skill and outside Git.

Read [references/mixing-reference.md](references/mixing-reference.md) when
choosing operations or extending recipes. Read
[references/production-gates.md](references/production-gates.md) for delivery,
strobe, chart, and quality rules.

## Styles and palettes

- `high-energy`: exercise the full spatial, temporal, glitch, and blend bank.
- `geometric`: emphasize symmetry, grids, stripes, nested frames, and edges.
- `glitch`: emphasize difference, displacement, RGB shift, pixel blocks, and
  temporal echoes.
- `minimal`: use fewer recipes with stronger negative space.
- `full`: preserve source color.
- `mono`: black, white, and grayscale.
- `red-white`: white and red emissive content on black, with codec edge values
  tolerated only during validation.

## LED charts

Build the VJ source first, then use an LED-chart controller or chart profile to
place it. When a chart is supplied, preserve its full canvas, container
geometry, protected black areas, and alpha rules. Do not move the whole chart
as an animation shortcut. For multi-panel treatments, reassign sources and
phases per panel rather than repeating the same full-frame composite everywhere.

## Quality gates

- Output duration is within one frame of the request.
- Width, height, frame rate, and codec match the delivery request.
- The complete file decodes with no FFmpeg errors.
- The plan uses multiple recipe families and changes source assignments.
- Adjacent scene samples show a material visual change.
- Palette restrictions and protected chart areas pass pixel-level checks when
  required.
- Actual playback has been reviewed at normal speed.
- Strong flashing is disclosed clearly.
