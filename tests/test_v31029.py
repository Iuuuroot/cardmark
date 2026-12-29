import pathlib, re, unittest
import flashdrill
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(*p):
    return ROOT.joinpath(*p).read_text(
        encoding="utf-8").replace("\r\n", "\n")

class V31029(unittest.TestCase):
    def test_version_and_notes(self):
        self.assertEqual(flashdrill.__version__, "3.10.100")
        self.assertIn('version = "3.10.100"', read("pyproject.toml"))
        self.assertIn('"version": "3.10.100"', read("package.json"))
        self.assertIn("cardmark-v3.10.100", read("mobile", "sw.js"))
        self.assertIn('app_version: "3.10.100"',
                      read("mobile", "app.js"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            body = read(".github", "workflows", wf)
            notes = re.findall(r"- \*\*v(\d+\.\d+\.\d+) —", body)
            self.assertEqual(notes[0], "3.10.100", wf)
            self.assertLessEqual(len(notes), 8, wf)
        log = read("CHANGELOG.md")
        entry = log[log.index("## [3.10.29]"):
                    log.index("## [3.10.28]")]
        self.assertIn("confirm-card", entry)
        self.assertIn("reduced-transparency", entry)

    def test_every_glass_surface_in_both_fallbacks(self):
        css = read("mobile", "style.css")
        # Collect selectors whose rule sets
        # background:var(--glass...) outside fallback blocks.
        glass = set()
        bare = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
        for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", bare):
            if "background:var(--glass" in body:
                for s in sel.split(","):
                    s = s.strip().split("\n")[-1].strip()
                    if s and not s.startswith("@"):
                        glass.add(s)
        self.assertIn(".confirm-card", glass)
        self.assertIn(".shortcuts-card", glass)
        tail = css[css.index("v3.10.29:"):]
        supports = tail[tail.index("@supports"):
                        tail.index("@media (prefers-reduced-"
                                   "transparency")]
        reduced = tail[tail.index("@media (prefers-reduced-"
                                   "transparency"):]
        for s in sorted(glass):
            self.assertIn(s, supports, s)
            self.assertIn(s, reduced, s)
        self.assertIn("background:var(--panel)", supports)
        self.assertIn("background:var(--panel)", reduced)

    def test_icons_still_unified(self):
        html = read("mobile", "index.html")
        for svg in re.findall(r"<svg[^>]*>", html):
            if "plan-ring" in svg or "stats-ring" in svg:
                continue
            self.assertIn('viewBox="0 0 24 24"', svg)
            self.assertIn('stroke-width="1.9"', svg)
