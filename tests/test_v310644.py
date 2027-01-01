"""v3.10.644: design tokens learned natively, no install."""
import pathlib, unittest
ROOT=pathlib.Path(__file__).resolve().parent.parent
CSS=(ROOT/"mobile/style.css").read_text(encoding="utf-8")
DESIGN=(ROOT/"DESIGN.md").read_text(encoding="utf-8")
class DesignTokensTest(unittest.TestCase):
    def test_tokens_defined(self):
        for tok in ["--tracking-eyebrow:.14em","--motion-fast:160ms",
                    "--motion-base:220ms","--motion-slow:340ms",
                    "--motion-advance:420ms","--elev-card:"]:
            self.assertIn(tok,CSS)
    def test_no_stretched_tracking_in_v644_layer(self):
        layer=CSS.split("v3.10.644 design tokens")[1].split("v3.10.644 scroll repair")[0].split("*/",1)[1]
        self.assertNotIn(".28em",layer); self.assertNotIn(".3em",layer)
        self.assertIn("letter-spacing:.06em",layer)
    def test_text_wrap_and_tabular(self):
        layer=CSS.split("v3.10.644 design tokens")[1].split("v3.10.644 scroll repair")[0].split("*/",1)[1]
        self.assertIn("text-wrap:balance",layer)
        self.assertIn("text-wrap:pretty",layer)
        self.assertIn("tabular-nums",layer)
    def test_scroll_repairs_untouched(self):
        self.assertIn(".sheet-card{overflow-y:auto;overflow-x:hidden;",CSS)
        self.assertIn("touch-action:pan-y",CSS)
        layer=CSS.split("v3.10.644 design tokens")[1].split("v3.10.644 scroll repair")[0].split("*/",1)[1]
        self.assertNotIn("overflow",layer)
        self.assertNotIn("touch-action",layer)
    def test_design_md_records_lessons(self):
        self.assertIn("never",DESIGN); self.assertIn("pan-y",DESIGN)
        self.assertIn("24 soft themes",DESIGN)
if __name__=="__main__": unittest.main()

class ScrollRepairTest(unittest.TestCase):
    def test_root_scroller_integrated(self):
        layer=CSS.split("integrated main scroll fix")[1]
        self.assertIn("html{height:auto!important;overflow-y:auto!important",layer)
        self.assertIn("body{height:auto!important;min-height:100vh;overflow-y:auto!important",layer)
        self.assertIn('[id$="-sheet"]:not([hidden])',layer)
        self.assertNotIn(":has(.sheet",layer)
    def test_inner_scrollers_pan_y(self):
        layer=CSS.split("v3.10.644 scroll repair")[1]
        for sel in [".sheet-card","#stats-page","#match-page","#sprint-page"]:
            self.assertIn(sel,layer)
        self.assertIn("touch-action:pan-y",layer)
        self.assertIn(".sheet-card.sheet-morphing{overflow-y:auto",layer)
    def test_js_heals_stuck_layers(self):
        js=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("closingSince",js)
        self.assertIn("setTimeout(done, 600)",js)