# Bundled fonts

The desktop GUI embeds three open-source type families so the Windows
`.exe` renders with the same editorial typography on every machine.
They are registered privately at runtime (Windows
`AddFontResourceExW` / `FR_PRIVATE`, fontconfig app fonts on Linux,
CoreText process scope on macOS) and are never installed system-wide.

| File | Family | Role |
| --- | --- | --- |
| `PlayfairDisplay-SemiBold.ttf` | Playfair Display SemiBold | Display serif: masthead wordmark, card question |
| `Inter-Regular.ttf` | Inter | UI sans: answers, body text |
| `Inter-Medium.ttf` | Inter Medium | UI sans: buttons, labels |
| `Inter-SemiBold.ttf` | Inter SemiBold | UI sans: emphasis, micro-labels |
| `jf-openhuninn-2.1.ttf` | jf-openhuninn-2.1 （jf open 粉圓 2.1) | Rounded Traditional-Chinese UI + card text |

Sources (official Google Fonts repository,
<https://github.com/google/fonts>):

- Playfair Display — `ofl/playfairdisplay`, static SemiBold (wght 600)
  instance of the variable font.
- Inter — `ofl/inter`, static Regular / Medium / SemiBold
  (opsz 14; wght 400 / 500 / 600) instances of the variable font.
- jf open 粉圓 2.1 (open huninn) — justfont's rounded
  Traditional-Chinese face, official release
  <https://github.com/justfont/open-huninn-font/releases> (v2.1,
  `jf-openhuninn-2.1.ttf`, ~4.9 MB, full glyph coverage). The mobile
  app ships the same face as woff2 (~2.1 MB) in `mobile/fonts/`
  via `@font-face`; both copies keep the licence text beside them.

Static instances are used deliberately: variable fonts render
unreliably through Tk/GDI on Windows.

All three families are licensed under the SIL Open Font License 1.1;
the full licence texts ship alongside the fonts as
`OFL-PlayfairDisplay.txt`, `OFL-Inter.txt` and `OFL-openhuninn.txt`.
Chinese text renders in huninn first, falling back to the platform
Traditional-Chinese system font (Microsoft JhengHei UI / PingFang TC /
Noto Sans CJK TC) for anything huninn lacks.

The Medium / SemiBold / Playfair SemiBold instances carry their
weight in the family name (`Inter Medium`, `Inter SemiBold`,
`Playfair Display SemiBold`) so Tk can address each weight as a
distinct family on both Windows (GDI) and Linux (fontconfig) —
Tk exposes no numeric font-weight axis.
