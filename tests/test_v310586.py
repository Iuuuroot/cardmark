"""v3.10.586: backup re-checked, settings written as
key/value entries and decks written as a name map
restore whole (plain words).

[{"key": "theme", "value": "dark"}] restored as
settings literally named key/value, [["theme", "dark"]]
not at all; {"食物": [cards]} was skipped whole and
{"食物": {"cards": [...]}} restored as a deck named
"Deck".
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def parse(**kw):
    data = {"kind": "cardmark-backup", "backup_version": 1,
            "stats": {}, "daily": {}}
    data.update(kw)
    return f.parse_backup(data)


class SettingsEntries(unittest.TestCase):
    def test_key_value_entries(self):
        for settings in (
                [{"key": "theme", "value": "dark"}],
                [{"name": "theme", "value": "dark"}],
                [{"名稱": "theme", "值": "dark"}],
                [["theme", "dark"]],
                [{"theme": "dark"}]):
            self.assertEqual(
                parse(settings=settings)["settings"],
                {"theme": "dark"}, settings)
            self.assertEqual(
                f.make_backup({}, {}, settings)["settings"],
                {"theme": "dark"}, settings)

    def test_secret_entry_stays_on_device(self):
        parsed = parse(settings=[
            {"key": "gemini_api_key", "value": "SECRET"},
            {"key": "theme", "value": "dark"}])
        self.assertNotIn("SECRET", json.dumps(parsed))
        self.assertEqual(parsed["settings"],
                         {"theme": "dark"})

    def test_plain_map_unchanged(self):
        self.assertEqual(
            parse(settings={"theme": "dark",
                            "key": "x"})["settings"],
            {"theme": "dark", "key": "x"})


class DeckNameMap(unittest.TestCase):
    def test_name_to_cards(self):
        decks = parse(decks={
            "食物": [{"q": "apple", "a": "蘋果"}]})["decks"]
        self.assertEqual(len(decks), 1)
        self.assertEqual(decks[0]["name"], "食物")
        self.assertEqual(decks[0]["cards"][0]["q"], "apple")

    def test_name_to_deck_object(self):
        decks = parse(decks={
            "食物": {"cards": [{"q": "a", "a": "1"}]},
            "d1": {"name": "N", "cards": []}})["decks"]
        self.assertEqual([d["name"] for d in decks],
                         ["食物", "N"])
        self.assertEqual(decks[0]["cards"][0]["q"], "a")

    def test_make_backup_name_map(self):
        made = f.make_backup({}, {}, {}, decks={
            "食物": [{"q": "a", "a": "1"}]})
        self.assertEqual(made["decks"][0]["name"], "食物")
        self.assertEqual(
            made["decks"][0]["cards"][0]["q"], "a")


class Wiring(unittest.TestCase):
    def test_mobile_mirror(self):
        script = """
const m = require(process.argv[1]);
const base = { kind: "cardmark-backup",
  backup_version: 1, stats: {}, daily: {} };
const a = m.parseBackup({ ...base, settings: [
  { key: "theme", value: "dark" },
  { key: "gemini_api_key", value: "SECRET" }] });
const b = m.parseBackup({ ...base,
  settings: [["theme", "dark"]] });
const c = m.parseBackup({ ...base, decks: {
  "食物": [{ q: "apple", a: "蘋果" }],
  "飲料": { cards: [{ q: "tea", a: "茶" }] } } });
console.log(JSON.stringify({
  a: a.settings, b: b.settings,
  names: c.decks.map((d) => d.name),
  qs: c.decks.map((d) => d.cards[0].q),
}));
"""
        proc = subprocess.run(
            ["node", "-e", script,
             str(ROOT / "mobile" / "app.js")],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        out = json.loads(proc.stdout)
        self.assertEqual(out["a"], {"theme": "night"})
        self.assertEqual(out["b"], {"theme": "night"})
        self.assertEqual(out["names"], ["食物", "飲料"])
        self.assertEqual(out["qs"], ["apple", "tea"])

    def test_version_consistent(self):
        self.assertIn(f'__version__ = "{f.__version__}"',
                      read("flashdrill.py"))
        self.assertIn(f'"version": "{f.__version__}"',
                      read("package.json"))
        self.assertIn(f'version = "{f.__version__}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{f.__version__}",
                      read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{f.__version__}"'), 2)
        self.assertIn(f"## [{f.__version__}]",
                      read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn(f"v{f.__version__} —", notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
