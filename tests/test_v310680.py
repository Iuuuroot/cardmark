"""v680 stats tile containment, docs sync previous, tail-index guard."""
import pathlib, unittest, json, re
ROOT=pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT/p).read_text(encoding="utf-8")
class V680(unittest.TestCase):
    def test_perf(self):
        css=read("mobile/style.css"); tail=css[css.index("v3.10.680"):]
        self.assertIn(".stats-metrics div{contain:layout style}",tail)
        self.assertNotIn("contain:paint",tail)
        docs=set(re.findall(r"3\.10\.\d+",read("docs/index.html")))
        self.assertEqual(docs,{__import__("flashdrill").__version__})
        ver=json.loads(read("package.json"))["version"]
        self.assertIn(ver,read("CHANGELOG.md").split("## [")[1])
    def test_v674_assertion_intact(self):
        # regression: v676 bulk bump shifted this tail index to
        # v675, so content-visibility was outside the tail and
        # the Windows CI unit tests failed.
        t=read("tests/test_v310674.py")
        self.assertIn('css.index("v3.10.674")',t)
        css=read("mobile/style.css")
        tail=css[css.index("v3.10.674"):]
        self.assertIn("content-visibility:auto",tail)
    def test_tail_indices_match_filenames(self):
        # guard: bulk docs-version replaces must never shift a
        # test's own tail index away from its filename version.
        for f in sorted((ROOT/"tests").glob("test_v3106*.py")):
            m=re.fullmatch(r"test_v(3106\d\d)\.py",f.name)
            if not m: continue
            want="3.10."+m.group(1)[3:]
            for got in re.findall(r'tail=css\[css\.index\("(3\.10\.\d+)"\)',f.read_text(encoding="utf-8")):
                self.assertEqual(got,want,f.name)
        mob=read("tests/test_mobile.mjs")
        for block,got in re.findall(r"// v(3\.10\.\d+):[^\n]*\n\{[^}]*?indexOf\(\"(3\.10\.\d+)\"\)",mob):
            self.assertEqual(got,block)
    def test_release_note_plain_words(self):
        head=read("CHANGELOG.md").split("## [")[1]
        self.assertIn("plain words",head); self.assertIn("白話",head)
        self.assertIn("real-device unverified",head)
if __name__=="__main__": unittest.main()
