# Production gates

## Before rendering

- Resolve actual source paths; never ship personal absolute paths in the skill.
- Probe all video streams and reject unreadable inputs.
- Record BPM, beats per bar, duration, size, frame rate, palette, style, energy,
  strobe level, and deterministic seed.
- Keep source footage read-only and outside Git.
- Generate a render plan before spending time on the full render.

## Visual review

- Review a contact sheet for whole-composition changes.
- Watch the actual video at normal speed.
- Reject a result when one source remains visually anchored for too long even
  if the source assignment changed technically.
- Reject global color washes when the brief calls for localized color.
- Check black levels after Add, Screen, and temporal echo passages.

## LED chart handoff

- Use the supplied chart or profile as geometry authority.
- Keep the full chart canvas and every protected region intact.
- Map content inside containers with explicit coordinates and safe margins.
- For irregular shapes, use the real alpha mask; bounding boxes alone are not
  sufficient proof.
- Sample full-size frames and count outside-mask pixels.

## Delivery

- Decode the entire video with FFmpeg.
- Verify duration within one frame, frame size, frame rate, codec, frame count,
  pixel format, and audio presence.
- Keep H.264 as a broadly playable preview. Produce a higher-quality master
  when the production workflow requires one.
- State strong-strobe risk next to the final link.
