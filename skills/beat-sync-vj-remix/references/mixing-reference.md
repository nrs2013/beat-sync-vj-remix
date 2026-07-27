# Mixing reference

Use this reference to choose contrast between sections. Do not run every effect
at once.

## Operation families

| Family | Operations | Best use |
| --- | --- | --- |
| Brightening | Add, Screen, Lighten, Dodge | luminous geometry, peaks, black-background footage |
| Darkening | Multiply, Darken, Burn | negative space, printed or dense passages |
| Contrast | Overlay, Hard Light, Soft Light | punch, texture, readable source retention |
| Comparative | Difference, Exclusion, Subtract | glitch, time-offset twins, transitions |
| Masking | Luma key, masked merge, threshold | hard reveals and source substitution |
| Spatial | quadrants, stripes, mirrors, nested frames | composition changes without new footage |
| Temporal | `tmix`, `tblend`, feedback-like echoes | trails, persistence, speed impression |
| Distortion | displace, pixelize, RGB shift | short interruptions and aggressive accents |
| Analysis | Sobel and edge detect | structure-preserving highlight layers |

## Musical assignment

- Beat: flashes, inversion, RGB split, tiny displacement.
- Half bar: direction changes, mirror changes, color answers.
- Bar: source reassignment and recipe changes.
- Two to four bars: switch operation family and spatial weight.
- Break: reduce density, use negative space or temporal residue.
- Build: shorten change intervals and increase layer count.
- Drop: use a hard cut into a clearly different operation family.
- Peak: combine one readable base with brightening and edge layers.

## Guardrails

- Add and Dodge clip quickly; retain detail by reducing opacity or following
  with contrast control.
- Multiply and Burn can disappear on black footage; lift brightness before or
  after the operation.
- Difference works best with related images at different time offsets.
- Displacement maps should stay near neutral gray to avoid uncontrolled jumps.
- Temporal mixing can smear rhythm; reset it at scene boundaries.
- Strobe timing must come from BPM and must be disclosed.

## Research basis

The effect bank is an original implementation built from public operation
descriptions and locally verified FFmpeg filters. Useful primary references:

- FFmpeg filter documentation: https://ffmpeg.org/ffmpeg-filters.html
- Resolume blend modes: https://resolume.com/support/en/blend-modes
- Resolume BPM-synced transport: https://resolume.com/support/en/video
- TouchDesigner Composite TOP: https://docs.derivative.ca/Composite_TOP
- Hydra blending: https://hydra.ojack.xyz/docs/docs/learning/video-synth-basics/blending/

The public agent-skill search also identified general FFmpeg and GLSL skills,
but no mature VJ-specific skill with comparable BPM planning and mix variation.
Do not copy third-party skill code without checking its license and attribution.
