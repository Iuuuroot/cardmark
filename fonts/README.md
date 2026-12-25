# Bundled fonts

The desktop GUI embeds two open-source type families so the Windows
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

Sources (official Google Fonts repository,
<https://github.com/google/fonts>):

- Playfair Display — `ofl/playfairdisplay`, static SemiBold (wght 600)
  instance of the variable font.
- Inter — `ofl/inter`, static Regular / Medium / SemiBold
  (opsz 14; wght 400 / 500 / 600) instances of the variable font.

Static instances are used deliberately: variable fonts render
unreliably through Tk/GDI on Windows.

Both families are licensed under the SIL Open Font License 1.1;
the full licence texts ship alongside the fonts as
`OFL-PlayfairDisplay.txt` and `OFL-Inter.txt`. Chinese text uses the
platform Traditional-Chinese system font (Microsoft JhengHei UI /
PingFang TC / Noto Sans CJK TC) — no CJK font is bundled.

The Medium / SemiBold / Playfair SemiBold instances carry their
weight in the family name (`Inter Medium`, `Inter SemiBold`,
`Playfair Display SemiBold`) so Tk can address each weight as a
distinct family on both Windows (GDI) and Linux (fontconfig) —
Tk exposes no numeric font-weight axis.
