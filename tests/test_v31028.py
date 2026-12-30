import pathlib, re, unittest
import flashdrill
_V = flashdrill.__version__
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(*p):
    return ROOT.joinpath(*p).read_text(
        encoding="utf-8").replace("\r\n", "\n")

class V31028(unittest.TestCase):
    def test_version_and_notes(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(f'version = "{_V}"', read("pyproject.toml"))
        self.assertIn(f'"version": "{_V}"', read("package.json"))
        self.assertIn(f"cardmark-v{_V}", read("mobile", "sw.js"))
        self.assertIn(f'app_version: "{_V}"',
                      read("mobile", "app.js"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            body = read(".github", "workflows", wf)
            notes = re.findall(r"- \*\*v(\d+\.\d+\.\d+) —", body)
            self.assertEqual(notes[0], _V, wf)
            self.assertLessEqual(len(notes), 8, wf)
        log = read("CHANGELOG.md")
        entry = log[log.index(f"## [{_V}]"):
                    log.index("## [3.10.27]")]
        self.assertIn("backdrop-filter", entry)
        self.assertIn("reduced-motion", entry)

    def test_glass_fallback_and_reduced_motion(self):
        css = read("mobile", "style.css")
        # Engines without backdrop-filter get the solid
        # panel surface, not translucent unblurred glass.
        self.assertIn(
            "@supports not ((backdrop-filter:blur(1px))",
            css)
        tail = css[css.index("v3.10.28:"):]
        self.assertIn("background:var(--panel)", tail)
        # Stats ring + learn pips stop under reduced motion.
        self.assertIn(".ring-fill,.learn-pip{transition:none}",
                      tail)
        # Spec anchors stay: glass blur, switch spring,
        # button press scale, safe-area.
        self.assertIn("--glass-blur:blur(24px) saturate(1.6)",
                      css)
        self.assertIn(
            "--fluid-switch:cubic-bezier(.34,1.32,.42,1)", css)
        self.assertIn("env(safe-area-inset-bottom)", css)

    def test_icons_still_unified(self):
        html = read("mobile", "index.html")
        for svg in re.findall(r"<svg[^>]*>", html):
            if "plan-ring" in svg or "stats-ring" in svg:
                continue  # progress rings, not icons
            self.assertIn('viewBox="0 0 24 24"', svg)
            self.assertIn('stroke-width="1.9"', svg)
