import pathlib, re, unittest
import flashdrill
_V = flashdrill.__version__
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(*p):
    return ROOT.joinpath(*p).read_text(
        encoding="utf-8").replace("\r\n", "\n")

def specificity(sel):
    ids = len(re.findall(r"#[\w-]+", sel))
    classes = len(re.findall(r"\.[\w-]+", sel))
    classes += len(re.findall(r"\[[^\]]+\]", sel))
    pseudo_el = len(re.findall(r"::[\w-]+", sel))
    rest = re.sub(r"#[\w-]+|\.[\w-]+|\[[^\]]+\]|::[\w-]+"
                  r"|:[\w-]+(\([^)]*\))?", " ", sel)
    elems = len([t for t in re.split(r"[\s>+~]+", rest)
                 if t and t != "*"])
    return (ids, classes, elems + pseudo_el)

def base(sel):
    # Strip state classes/pseudos for coverage matching:
    # .blocks-block.pop is covered by .blocks-block only
    # if specificity also suffices (checked separately).
    return sel

class V31030(unittest.TestCase):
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
                    log.index("## [3.10.29]")]
        self.assertIn("blocks-block.pop", entry)
        self.assertIn("reduced-motion", entry)

    def test_every_animation_covered_by_reduced_motion(self):
        css = re.sub(r"/\*.*?\*/", "", read("mobile", "style.css"),
                     flags=re.S)
        # Locate reduced-motion blocks by brace matching.
        rm_ranges, rm_selectors = [], []
        for m in re.finditer(
                r"@media \(prefers-reduced-motion:reduce\)\{", css):
            depth, j = 1, m.end()
            while depth:
                depth += {"{": 1, "}": -1}.get(css[j], 0)
                j += 1
            rm_ranges.append((m.end(), j - 1))
            block = css[m.end():j - 1]
            for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}",
                                        block):
                if "animation:none" in body.replace(" ", ""):
                    rm_selectors += [s.strip()
                                     for s in sel.split(",")
                                     if s.strip()]
        def in_rm(pos):
            return any(s <= pos < e for s, e in rm_ranges)
        animated = []
        for m in re.finditer(r"([^{}@]+)\{([^{}]*)\}", css):
            body = m.group(2).replace(" ", "")
            if in_rm(m.start()) or "animation:" not in body:
                continue
            if "animation:none" in body:
                continue
            for s in m.group(1).split(","):
                s = s.strip().split("\n")[-1].strip()
                if s:
                    animated.append(s)
        self.assertIn(".blocks-block.pop", animated)
        self.assertIn(".match-tile.wrong", animated)
        for sel in animated:
            covered = any(
                (rm == sel or sel.startswith(rm + ".")
                 or sel.startswith(rm + ":")
                 or sel.startswith(rm + " "))
                and specificity(rm) >= specificity(sel)
                for rm in rm_selectors)
            self.assertTrue(
                covered,
                f"{sel} not covered by reduced-motion "
                f"animation:none at >= specificity")

    def test_icons_still_unified(self):
        html = read("mobile", "index.html")
        for svg in re.findall(r"<svg[^>]*>", html):
            if "plan-ring" in svg or "stats-ring" in svg:
                continue
            self.assertIn('viewBox="0 0 24 24"', svg)
            self.assertIn('stroke-width="1.9"', svg)
