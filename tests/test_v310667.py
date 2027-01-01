"""v3.10.667 cancel on-device OCR from any sheet exit."""
import pathlib, unittest, json
ROOT=pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT/p).read_text(encoding="utf-8")
class V667(unittest.TestCase):
    def test_cancel_wired_to_close_sheet(self):
        app=read("mobile/app.js")
        # state declared before closeSheet uses it (no TDZ)
        self.assertLess(app.index("let ocrRunId"),
                        app.index("function closeSheet()"))
        close=app[app.index("function closeSheet()"):]
        self.assertIn("cancelOcr();",close[:200])
        # cancel frees the button and stops a live worker
        cancel=app[app.index("const cancelOcr"):]
        cancel=cancel[:cancel.index("function openSheet")]
        self.assertIn("btn.disabled = false",cancel)
        self.assertIn("worker.terminate()",cancel)
        self.assertIn("ocrRunId++",cancel)
        # stale run cannot relabel a newer run's button
        self.assertIn("if (runId === ocrRunId) { ocrRunning = false;",app)
        self.assertIn("runId !== ocrRunId",app)
        # docs still point at one published version, not
        # this unpublished local one
        import re
        ver=json.loads(read("package.json"))["version"]
        docs=set(re.findall(r"3\.10\.\d+",read("docs/index.html")))
        self.assertEqual(len(docs),1)
        self.assertNotIn(ver,docs)
        self.assertIn(ver,read("CHANGELOG.md").split("## [")[1])
    def test_release_note_plain_words(self):
        head=read("CHANGELOG.md").split("## [")[1]
        self.assertIn("plain words",head); self.assertIn("白話",head)
        self.assertIn("real-device unverified",head)
if __name__=="__main__": unittest.main()
