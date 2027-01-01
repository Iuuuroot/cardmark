# CardMark DESIGN.md

Design decisions for agents and humans. Learned from public design
references (Apple/Linear restraint, anti-template audits, transition
rhythm studies); principles only, no copied assets or code.

## Principles
- Small and precise: four modes, every surface earns its place.
- One accent per theme; 24 soft themes, low saturation, neutrals first.
- Hairlines and whitespace carry structure; shadows stay whisper-soft,
  never stacked with borders as decoration. No cheap gradients, no neon.
- Plain words in UI copy; say question side / answer side, never jargon.

## Tokens (mobile/style.css is the source of truth)
- Spacing: --space-1..8 on a 4px grid.
- Type: --text-2xs..display; eyebrow tracking --tracking-eyebrow (.14em,
  never .28em+ template spacing); titles --tracking-title (-.01em),
  text-wrap balance; body text-wrap pretty; numbers tabular-nums.
- Radius: --radius-sm/md/lg/xl/pill, concentric on nested surfaces.
- Motion: --motion-fast 160ms (press), --motion-base 220ms (state),
  --motion-slow 340ms (theme/surface), --motion-advance 420ms (next
  question, spring). Transform/opacity only. Reduced motion stills all.
- Glass: blur 24px saturate 1.6, hairline --glass-hair, one highlight.

## Hard lessons (do not regress)
- Sheets shrink to safe width; long labels wrap, chevrons never pushed out.
- Sheet cards are plain vertical scrollers: overflow-x hidden (never
  clip), touch-action pan-y, momentum; only the grabber drag-dismisses.
- Local tests passing is not real-device proof; mark unverified honestly.

## On-device reading decision (v3.10.646)
- Desktop: bundled Tesseract (chi_tra+eng) in EXE/Setup; icon-like
  non-text regions detected with Pillow connected components only,
  cropped and attached to the question side after preview confirm.
- Phone/PWA: TextDetector where the browser provides it. iOS Safari
  does not, so the fallback sheet says so plainly and offers paste-
  split, manual answer boxing, or Gemini (uploads, labelled).
- Tesseract WASM evaluated, not bundled: engine + chi_tra/eng data
  is tens of MB, first-load and cache invalidation would hurt the
  PWA's instant open and scrolling budget, and iOS memory limits
  risk tab kills mid-recognition. Revisit only as an opt-in
  download-once pack, never forced into the base bundle.
