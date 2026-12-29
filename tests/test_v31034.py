"""v3.10.66: image occlusion cards."""
import unittest

import flashdrill as f


class OcclusionTests(unittest.TestCase):
    def test_parse_and_clamp(self):
        occ = f.parse_occlusions(
            "![m](x.png) {{occ:10,20,30,15:台北}} {{occ:0,0,200,5}}")
        self.assertEqual(len(occ), 2)
        self.assertEqual(occ[0]["label"], "台北")
        self.assertEqual(occ[1]["w"], 100.0)

    def test_label_becomes_answer(self):
        cards, issues = f.parse_text(
            "Q: ![m](x.png) {{occ:10,20,30,15:台北}}\n")
        self.assertEqual(len(cards), 1)
        self.assertEqual(cards[0].answer, "台北")
        self.assertIn("{{occ:", cards[0].question)

    def test_occlusion_not_cloze(self):
        cards, _ = f.parse_text(
            "Q: {{巴黎}} {{occ:1,2,3,4:x}}\nA: 巴黎\n")
        self.assertTrue(cards[0].question.startswith("[...]"))
        self.assertIn("{{occ:1,2,3,4:x}}", cards[0].question)

    def test_strip_and_normalize(self):
        self.assertEqual(
            f.strip_occlusions("![m](x.png) {{occ:1,2,3,4:x}} hi"),
            "![m](x.png)  hi")
        self.assertNotIn(
            "occ", f.normalize_question("Q {{occ:1,2,3,4:x}}"))

    def test_junk_ignored(self):
        self.assertEqual(f.parse_occlusions("{{occ:a,b,c,d}}"), [])
        self.assertEqual(f.parse_occlusions(""), [])


if __name__ == "__main__":
    unittest.main()
