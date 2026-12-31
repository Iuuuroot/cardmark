"""Folders re-checked: a look-alike folder is the same folder.

Only the exact id/name/decks spellings were read, so a
folder written Name/Decks or with full-width keys restored
as an empty folder literally called "Folder", same-look
names survived as twins, a membership written as one key /
a map / member objects dropped, a duplicated deck key
counted twice in the summary, and duplicate create/rename
succeeded in the core because only the caller checked.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class FolderAliasFields(unittest.TestCase):
    def test_look_alike_fields_read(self):
        cleaned = f.clean_folders([
            {"Name": "英文", "Decks": ["d1"]},
            {"ｎａｍｅ": "數學", "ｄｅｃｋｓ": ["d2"]},
            {"名稱": "歷史", "牌組": ["d3"]},
            {"title": "地理", "members": ["d4"]},
        ])
        self.assertEqual(
            [(x["name"], x["decks"]) for x in cleaned],
            [("英文", ["d1"]), ("數學", ["d2"]),
             ("歷史", ["d3"]), ("地理", ["d4"])])

    def test_canonical_wins_blank_falls_through(self):
        cleaned = f.clean_folders([
            {"name": "正式", "Name": "別名",
             "decks": ["d1"], "Decks": ["d2"]},
            {"name": "  ", "Name": "補上",
             "decks": [], "Decks": ["d3"]},
        ])
        self.assertEqual(cleaned[0]["name"], "正式")
        self.assertEqual(cleaned[0]["decks"], ["d1"])
        self.assertEqual(cleaned[1]["name"], "補上")
        self.assertEqual(cleaned[1]["decks"], ["d3"])

    def test_membership_shapes_read(self):
        cleaned = f.clean_folders([
            {"name": "A", "decks": "d1"},
            {"name": "B", "decks": {"d2": True, "d3": False,
                                     "d4": "false"}},
            {"name": "C", "decks": [{"id": "d5"},
                                     {"key": "d6"}, "d5", 0]},
        ])
        self.assertEqual(cleaned[0]["decks"], ["d1"])
        self.assertEqual(cleaned[1]["decks"], ["d2"])
        self.assertEqual(cleaned[2]["decks"], ["d5", "d6", "0"])


class FolderTwinsMerge(unittest.TestCase):
    def test_same_look_names_merge_union(self):
        cleaned = f.clean_folders([
            {"id": "folder-1", "name": "英文", "decks": ["d1"]},
            {"id": "folder-2", "name": "英文", "decks": ["d2"]},
            {"name": "ＥＮＧＬＩＳＨ", "decks": ["d3"]},
            {"name": "english", "decks": ["d4", "d3"]},
        ])
        self.assertEqual(len(cleaned), 2)
        self.assertEqual(cleaned[0]["id"], "folder-1")
        self.assertEqual(cleaned[0]["decks"], ["d1", "d2"])
        self.assertEqual(cleaned[1]["decks"], ["d3", "d4"])

    def test_look_alike_id_is_same_folder(self):
        folders = [{"id": "folder-1", "name": "A", "decks": []},
                   {"id": "ＦＯＬＤＥＲ－１", "name": "B",
                    "decks": []}]
        cleaned = f.clean_folders(folders)
        self.assertNotEqual(
            f._backup_fold(cleaned[0]["id"]),
            f._backup_fold(cleaned[1]["id"]))
        self.assertEqual(
            f.find_folder(cleaned, "Ｆｏｌｄｅｒ－１")["name"],
            "A")
        renamed = f.rename_folder(cleaned, "FOLDER-1", "甲")
        self.assertEqual(renamed[0]["name"], "甲")
        self.assertEqual(
            len(f.delete_folder(cleaned, "folder_1")), 1)

    def test_duplicate_create_rename_refused_in_core(self):
        folders, folder = f.create_folder([], "英文")
        self.assertIsNotNone(folder)
        folders2, made = f.create_folder(folders, "英文")
        self.assertIsNone(made)
        self.assertEqual(len(folders2), 1)
        folders, _ = f.create_folder(folders, "數學")
        renamed = f.rename_folder(folders, folders[1]["id"],
                                  "英文")
        self.assertEqual(renamed[1]["name"], "數學")


class FolderSummaryCountsOnce(unittest.TestCase):
    def test_duplicate_key_counts_once(self):
        summary = f.folder_summary(
            {"Name": "A",
             "Decks": ["d1", "d1", "missing", "missing"]},
            [{"key": "d1", "cards": []}], {})
        self.assertEqual(summary["name"], "A")
        self.assertEqual(summary["deck_count"], 1)
        self.assertEqual(summary["missing"], 1)

    def test_folder_cards_alias_membership(self):
        card = f.Card("q", "a")
        cards = f.folder_cards(
            {"members": "d1"},
            [{"key": "d1", "cards": [card]}])
        self.assertEqual([c.question for c in cards], ["q"])


class MobileMirror(unittest.TestCase):
    def test_mobile_folders(self):
        code = (
            "const m=require(__APP__);"
            "const cleaned=m.cleanFolders(["
            "{Name:'英文',Decks:['d1']},"
            "{name:'英文',decks:['d2']},"
            "{'ｎａｍｅ':'數學','ｄｅｃｋｓ':'d3'},"
            "{name:'B',decks:{d4:true,d5:false}}]);"
            "const summary=m.folderSummary("
            "{Name:'A',Decks:['d1','d1','x','x']},"
            "[{key:'d1',cards:[]}],{});"
            "const dup=m.createFolder(cleaned,'英文');"
            "const renamed=m.renameFolder(cleaned,"
            "cleaned[1].id,'英文');"
            "console.log(JSON.stringify([cleaned,summary,"
            "dup.folder,renamed[1].name,"
            "m.folderRawDecks({members:[{id:'d9'}]}),"
            "m.cleanFolders([{id:0,name:0,decks:[0]}])]));"
        ).replace("__APP__",
                  json.dumps(str(ROOT / "mobile" / "app.js")))
        out = subprocess.run(["node", "-e", code],
                             capture_output=True, text=True,
                             timeout=30)
        self.assertEqual(out.returncode, 0, out.stderr)
        cleaned, summary, dup, renamed, raw, zero = \
            json.loads(out.stdout)
        self.assertEqual(
            [(x["name"], x["decks"]) for x in cleaned],
            [("英文", ["d1", "d2"]), ("數學", ["d3"]),
             ("B", ["d4"])])
        self.assertEqual(summary["deckCount"], 1)
        self.assertEqual(summary["missing"], 1)
        self.assertIsNone(dup)
        self.assertEqual(renamed, "數學")
        self.assertEqual(raw, ["d9"])
        self.assertEqual(zero[0]["name"], "0")
        self.assertEqual(zero[0]["decks"], ["0"])

    def test_version_consistent(self):
        v = f.__version__
        self.assertRegex(v, r"^\d+\.\d+\.\d+$")
        self.assertIn('"version": "%s"' % v,
                      read("package.json"))
        self.assertIn('version = "%s"' % v,
                      read("pyproject.toml"))
        self.assertIn("cardmark-v%s" % v,
                      read("mobile", "sw.js"))
        js = read("mobile", "app.js")
        self.assertEqual(js.count('app_version: "%s"' % v), 2)
        self.assertIn("## [%s]" % v, read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn("- **v%s —" % v, notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
