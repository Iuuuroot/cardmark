import pathlib, re, unittest
import flashdrill as _fd
_V = _fd.__version__
import flashdrill_app as app
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(*p): return ROOT.joinpath(*p).read_text(encoding="utf-8")

def settle_ms(duration):
    omega = app.animator_omega(duration)
    spring = app.Spring(0.0, 1.0, stiffness=omega * omega,
                        damping=2.0 * omega)
    elapsed = 0.0
    while elapsed < 5 and not spring.settled(0.001, 0.02):
        spring.step(1 / 120)  # real Animator frame step
        elapsed += 1 / 120
    return elapsed * 1000

class V3109(unittest.TestCase):
    def test_version(self):
        self.assertIn(f'__version__ = "{_V}"', read("flashdrill.py"))
        self.assertIn(f"cardmark-v{_V}", read("mobile/sw.js"))
        self.assertIn(f'app_version: "{_V}"', read("mobile/app.js"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            first = read(".github", "workflows", wf).split("- **v", 1)[1]
            self.assertTrue(first.startswith(_V), wf)
    def test_animator_short_duration_measured(self):
        self.assertAlmostEqual(app.animator_omega(80), 11.0 / 0.08)
        self.assertEqual(app.animator_omega(16), 180.0)
        # measured 120Hz: 80->92 (1.15x, was 125/1.56x)
        self.assertLessEqual(settle_ms(80) / 80, 1.25)
        self.assertLessEqual(settle_ms(120) / 120, 1.25)
        self.assertLessEqual(settle_ms(220) / 220, 1.15)
        # cap floor stated plainly: 40ms cannot settle in 40ms
        self.assertLessEqual(settle_ms(40), 90)
    def test_type_floor_11px(self):
        css = read("mobile/style.css")
        sizes = [float(x) for x in
                 re.findall(r"font-size:\s*([0-9.]+)px", css)]
        self.assertGreaterEqual(min(sizes), 11)
    def test_transform_only_pop_and_skeleton(self):
        css = read("mobile/style.css")
        self.assertIn("@keyframes blocks-pop{0%{transform:scale(.94)}", css)
        self.assertNotIn("{scale:", css)
        self.assertIn("animation:skeleton-sweep", css)
        tail = css.split("v3.10.9: skeleton shimmer")[1]
        self.assertIn("translateX(-100%)", tail)
        self.assertNotIn("background-position:", tail)
    def test_icons_evidence_complete(self):
        html = read("mobile/index.html"); css = read("mobile/style.css")
        used = set(re.findall(r'data-icon="([^"]+)"', html))
        self.assertEqual(len(used), 30)
        for name in sorted(used):
            m = re.search(rf'\[data-icon="{name}"\][^}}]*--glyph:url\("data:image/svg[^"]*"\)', css)
            self.assertIsNotNone(m, name)
            self.assertIn("viewBox%3D%270%200%2024%2024%27", m.group(), name)
            self.assertIn("stroke-width%3D%271.9%27", m.group(), name)
    def test_changelog_bilingual_honest(self):
        head = read("CHANGELOG.md").split("## [3.10.8]")[0]
        self.assertIn("## [3.10.12]", head)
        for owed in ["hit-test", "AAB", "真機"]:
            self.assertIn(owed, head)
        self.assertIn("顯示答案", head)
        self.assertIn("125 ms", head)  # measured before-value kept
if __name__ == "__main__":
    unittest.main()
