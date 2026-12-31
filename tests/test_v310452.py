"""v3.10.452: icons re-checked — nothing hugs the edge.

Every glyph surface is measured with its real path geometry
(arcs and curves sampled, not just anchors) plus half the
stroke: phone registry, More-menu CSS glyphs, inline HTML
icons and the desktop registry must all keep at least 1 unit
of margin inside the 24 grid, so no icon can clip or touch
its box edge.  The undo-grade icon used to paint to 23.95 of
24 and the new-deck plus to 23.45; icon.svg was also a stale
star design that matched no shipped icon.
"""
import math
import pathlib
import re
import struct
import unittest
import urllib.parse

import flashdrill
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
CSS = (ROOT / "mobile/style.css").read_text()
HTML = (ROOT / "mobile/index.html").read_text()
HALF = 0.95  # stroke-width 1.9 / 2
MARGIN = 1.0


def sample_path(d):
    toks = re.findall(r"[MLHVCSQTAZmlhvcsqtaz]"
                      r"|-?\d*\.?\d+(?:e-?\d+)?", d)
    pts, i, cmd = [], 0, None
    cur = start = (0.0, 0.0)
    prev_c = prev_q = None

    def num():
        nonlocal i
        v = float(toks[i])
        i += 1
        return v

    while i < len(toks):
        if re.match(r"[A-Za-z]", toks[i]):
            cmd = toks[i]
            i += 1
        if cmd is None:
            break
        rel, big = cmd.islower(), cmd.upper()
        if big == "Z":
            cur = start
            pts.append(cur)
            cmd = None
            continue
        if big == "M":
            x, y = num(), num()
            cur = (cur[0] + x, cur[1] + y) if rel else (x, y)
            start = cur
            pts.append(cur)
            cmd = "l" if rel else "L"
            prev_c = prev_q = None
            continue
        if big == "L":
            x, y = num(), num()
            cur = (cur[0] + x, cur[1] + y) if rel else (x, y)
            pts.append(cur)
        elif big == "H":
            x = num()
            cur = (cur[0] + x, cur[1]) if rel else (x, cur[1])
            pts.append(cur)
        elif big == "V":
            y = num()
            cur = (cur[0], cur[1] + y) if rel else (cur[0], y)
            pts.append(cur)
        elif big in ("C", "S"):
            if big == "C":
                x1, y1, x2, y2, x, y = (num() for _ in range(6))
            else:
                x2, y2, x, y = (num() for _ in range(4))
                x1, y1 = ((2 * cur[0] - prev_c[0],
                           2 * cur[1] - prev_c[1])
                          if prev_c else cur)
                if rel:
                    x1, y1 = x1 - cur[0], y1 - cur[1]
            if rel:
                p1 = (cur[0] + x1, cur[1] + y1)
                p2 = (cur[0] + x2, cur[1] + y2)
                p3 = (cur[0] + x, cur[1] + y)
            else:
                p1, p2, p3 = (x1, y1), (x2, y2), (x, y)
            p0 = cur
            for k in range(41):
                t, mt = k / 40, 1 - k / 40
                pts.append((
                    mt**3 * p0[0] + 3 * mt * mt * t * p1[0]
                    + 3 * mt * t * t * p2[0] + t**3 * p3[0],
                    mt**3 * p0[1] + 3 * mt * mt * t * p1[1]
                    + 3 * mt * t * t * p2[1] + t**3 * p3[1]))
            prev_c, cur, prev_q = p2, p3, None
            continue
        elif big in ("Q", "T"):
            if big == "Q":
                x1, y1, x, y = (num() for _ in range(4))
            else:
                x, y = num(), num()
                x1, y1 = ((2 * cur[0] - prev_q[0],
                           2 * cur[1] - prev_q[1])
                          if prev_q else cur)
                if rel:
                    x1, y1 = x1 - cur[0], y1 - cur[1]
            if rel:
                p1 = (cur[0] + x1, cur[1] + y1)
                p2 = (cur[0] + x, cur[1] + y)
            else:
                p1, p2 = (x1, y1), (x, y)
            p0 = cur
            for k in range(41):
                t, mt = k / 40, 1 - k / 40
                pts.append((
                    mt * mt * p0[0] + 2 * mt * t * p1[0]
                    + t * t * p2[0],
                    mt * mt * p0[1] + 2 * mt * t * p1[1]
                    + t * t * p2[1]))
            prev_q, cur, prev_c = p1, p2, None
            continue
        elif big == "A":
            rx, ry, rot, laf, sf, x, y = (num() for _ in range(7))
            end = (cur[0] + x, cur[1] + y) if rel else (x, y)
            phi = math.radians(rot)
            cp, sp = math.cos(phi), math.sin(phi)
            dx, dy = (cur[0] - end[0]) / 2, (cur[1] - end[1]) / 2
            x1p, y1p = cp * dx + sp * dy, -sp * dx + cp * dy
            rx, ry = abs(rx), abs(ry)
            lam = (x1p / rx) ** 2 + (y1p / ry) ** 2
            if lam > 1:
                rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
            den = rx * rx * y1p * y1p + ry * ry * x1p * x1p
            co = math.sqrt(max(
                0.0, (rx * rx * ry * ry - rx * rx * y1p * y1p
                      - ry * ry * x1p * x1p) / den)) if den else 0
            if bool(laf) == bool(sf):
                co = -co
            cxp, cyp = co * rx * y1p / ry, -co * ry * x1p / rx
            cx = cp * cxp - sp * cyp + (cur[0] + end[0]) / 2
            cy = sp * cxp + cp * cyp + (cur[1] + end[1]) / 2

            def ang(ux, uy, vx, vy):
                a = math.acos(max(-1, min(1, (ux * vx + uy * vy)
                                          / math.hypot(ux, uy)
                                          / math.hypot(vx, vy))))
                return -a if ux * vy - uy * vx < 0 else a

            th = ang(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry)
            dth = ang((x1p - cxp) / rx, (y1p - cyp) / ry,
                      (-x1p - cxp) / rx, (-y1p - cyp) / ry)
            if not sf and dth > 0:
                dth -= 2 * math.pi
            if sf and dth < 0:
                dth += 2 * math.pi
            for k in range(81):
                t = th + dth * k / 80
                pts.append((
                    cx + rx * cp * math.cos(t)
                    - ry * sp * math.sin(t),
                    cy + rx * sp * math.cos(t)
                    + ry * cp * math.sin(t)))
            cur = end
        prev_c = prev_q = None
    return pts


def svg_bounds(svg):
    pts = []
    for d in re.findall(r'<path d="([^"]+)"', svg):
        pts += sample_path(d)
    for m in re.finditer(
            r'<rect x="([\d.]+)" y="([\d.]+)"'
            r' width="([\d.]+)" height="([\d.]+)"', svg):
        x, y, w, h = map(float, m.groups())
        pts += [(x, y), (x + w, y + h)]
    for m in re.finditer(
            r'<circle cx="([\d.]+)" cy="([\d.]+)" r="([\d.]+)"',
            svg):
        cx, cy, r = map(float, m.groups())
        pts += [(cx - r, cy - r), (cx + r, cy + r)]
    return (min(p[0] for p in pts), min(p[1] for p in pts),
            max(p[0] for p in pts), max(p[1] for p in pts))


class IconEdgeAudit(unittest.TestCase):
    def assert_inside(self, name, svg):
        x0, y0, x1, y1 = svg_bounds(svg)
        self.assertGreaterEqual(x0 - HALF, MARGIN, name)
        self.assertGreaterEqual(y0 - HALF, MARGIN, name)
        self.assertLessEqual(x1 + HALF, 24 - MARGIN, name)
        self.assertLessEqual(y1 + HALF, 24 - MARGIN, name)

    def test_phone_registry_and_more_glyphs_inside(self):
        registry = re.search(
            r"const SVG_ICON_PATHS = \{(.*?)\n\};", JS, re.S)
        items = re.findall(r"^\s{2}(\w+): '([^']+)'",
                           registry.group(1), re.M)
        self.assertEqual(len(items), 34)
        for name, svg in items:
            self.assert_inside(f"registry {name}", svg)
        glyphs = {}
        for m in re.finditer(
                r'\.more-row\[data-icon="([^"]+)"\]\{[^}]*'
                r'--glyph:url\("data:image/svg\+xml,([^"]+)"\)',
                CSS):
            glyphs[m.group(1)] = urllib.parse.unquote(
                m.group(2)).replace("'", '"')
        self.assertEqual(len(glyphs), 30)
        for name, svg in glyphs.items():
            self.assert_inside(f"more {name}", svg)

    def test_inline_html_icons_inside(self):
        # The undo-grade icon painted to y=23.95 of 24.
        self.assertNotIn("a7 7 0 0 1 0 14", HTML)
        inlines = set(re.findall(
            r'<svg class="svg-icon[^"]*" viewBox="0 0 24 24"'
            r'[^>]*>(.*?)</svg>', HTML))
        self.assertGreaterEqual(len(inlines), 15)
        for svg in inlines:
            self.assert_inside("inline", svg)

    def test_desktop_glyphs_inside(self):
        half = app.ICON_STROKE / 2
        for name, primitives in app.ICONS.items():
            pts = []
            for kind, data, _layer in primitives:
                if kind in ("line", "curve", "fill"):
                    pts += list(data)
                elif kind in ("rect", "oval", "arc"):
                    x, y, w, h = data[:4]
                    pts += [(x, y), (x + w, y + h)]
                elif kind == "dot":
                    x, y, r = data
                    pts += [(x - r, y - r), (x + r, y + r)]
            self.assertGreaterEqual(
                min(p[0] for p in pts) - half, MARGIN, name)
            self.assertGreaterEqual(
                min(p[1] for p in pts) - half, MARGIN, name)
            self.assertLessEqual(
                max(p[0] for p in pts) + half, 24 - MARGIN, name)
            self.assertLessEqual(
                max(p[1] for p in pts) + half, 24 - MARGIN, name)

    def test_app_icons_match_shipped_design(self):
        # icon.svg was a stale star-on-card design; the shipped
        # icon is two white cards with an M.  Keep them in sync
        # and keep every manifest icon's real size honest.
        svg = (ROOT / "mobile/icon.svg").read_text()
        self.assertIn('viewBox="0 0 512 512"', svg)
        self.assertNotIn("63 7-47 43", svg)  # old star path
        self.assertEqual(svg.count('fill="#ffffff"'), 2)
        for name, size in (("icon-180.png", 180),
                           ("icon-192.png", 192),
                           ("icon-512.png", 512),
                           ("icon-maskable-512.png", 512)):
            head = (ROOT / "mobile" / name).read_bytes()[:24]
            self.assertEqual(head[:8], b"\x89PNG\r\n\x1a\n", name)
            w, h = struct.unpack(">II", head[16:24])
            self.assertEqual((w, h), (size, size), name)

    def test_version_consistent(self):
        for name in ("package.json", "pyproject.toml"):
            self.assertIn(flashdrill.__version__,
                          (ROOT / name).read_text())
        self.assertIn(f'cardmark-v{flashdrill.__version__}',
                      (ROOT / "mobile/sw.js").read_text())
        self.assertEqual(JS.count(
            f'app_version: "{flashdrill.__version__}"'), 2)
        for name in ("build-apk.yml", "build-exe.yml"):
            top = [line for line in
                   (ROOT / ".github/workflows" / name)
                   .read_text().splitlines()
                   if "- **v" in line][0]
            self.assertIn(f"v{flashdrill.__version__}", top)
            self.assertIn("plain words", top)
            self.assertIn("Gemini photo cards", top)


if __name__ == "__main__":
    unittest.main()
