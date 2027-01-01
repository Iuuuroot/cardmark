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

## On-device reading decision (v3.10.647, reverses v646)
- Desktop: bundled Tesseract (chi_tra+eng) in EXE/Setup; icon-like
  non-text regions detected with Pillow connected components only,
  cropped and attached to the question side after preview confirm.
- Phone/PWA: real-device proof (v644) that TextDetector-only is a
  dead button in Android WebView / iOS. The bundled offline engine
  is now mandatory: CI copies Tesseract.js 6.0.1 + core WASM
  (Apache-2.0) and official tessdata_fast chi_tra/eng (Apache-2.0)
  into mobile/ocr (~20 MB raw, ~8.4 MB compressed in the APK). It lazy-loads only when
  Make on this device is tapped (instant open/scrolling untouched),
  TextDetector runs first where present, missing/empty falls to the
  bundled engine with threshold/plain/invert preprocessing variants;
  partial text opens the editable preview. OCR assets cache in a
  dedicated service-worker cache after first use. Never uploads.
- Gemini: paste-key honestly (no direct sign-in exists for apps;
  no OAuth borrowing). First use walks step by step: AI Studio
  sign-in -> create+copy key -> paste and link (encrypted on
  device) -> photo auto-make (uploads, labelled). Puter cancelled
  by the user; do not reintroduce third-party login card-making.

## Theme layer (v3.10.648)

Design-tool principles applied natively, nothing installed: restraint (ThinkUI), one accent + clear surface hierarchy (Taste/Impeccable), motion stays on existing tokens (Emil). All 24 themes derive `--card/--hair/--track/--mode/--badge/--shadow` from their single `--accent` via color-mix; fg/card contrast >= 7 and accent-fg/accent >= 4.5 verified for every theme in tests. Colour-only layer: no layout/overflow/touch changes, scrolling repair untouched.
