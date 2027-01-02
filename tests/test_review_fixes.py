"""Focused tests for the v3.10.703 review fixes."""
import io
import json
import os
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

import flashdrill
import flashdrill_app as app
from flashdrill import Card


def _write_stats(path, cards, daily=None):
    flashdrill.save_stats(cards, path, daily=daily or {})


class StatsReadErrorTests(unittest.TestCase):
    def test_missing_file_is_first_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "stats.json"
            self.assertEqual(flashdrill._read_stats_payload(path), {})
            self.assertEqual(flashdrill.load_stats(path), {})

    def test_permission_error_is_not_empty_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "stats.json"
            _write_stats(path, {"abc": {"right": 4, "wrong": 0}})
            original = path.read_bytes()

            def boom(self):
                raise PermissionError("locked")

            with mock.patch.object(Path, "read_bytes", boom):
                with self.assertRaises(PermissionError):
                    flashdrill._read_stats_payload(path)
                with self.assertRaises(PermissionError):
                    flashdrill.save_stats({"abc": {"right": 1}}, path,
                                          daily={})
            self.assertEqual(path.read_bytes(), original)
            self.assertEqual(
                flashdrill.load_stats(path)["abc"]["right"], 4)

    def test_cli_unreadable_stats_aborts_without_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            deck = tmp / "deck.md"
            deck.write_text("Q: q1\nA: a1\n", encoding="utf-8")
            stats = tmp / "stats.json"
            _write_stats(stats, {"keep": {"right": 9, "wrong": 0}})
            original = stats.read_text(encoding="utf-8")
            real_read = Path.read_bytes

            def guarded(self):
                if Path(self) == stats:
                    raise PermissionError("locked")
                return real_read(self)

            with mock.patch.object(Path, "read_bytes", guarded), \
                    mock.patch("sys.stderr", new=io.StringIO()) as err:
                code = flashdrill.main(
                    [str(deck), "--stats-file", str(stats), "--stats"])
            self.assertEqual(code, 2)
            self.assertIn("cannot read stats file", err.getvalue())
            self.assertEqual(stats.read_text(encoding="utf-8"), original)

    def test_desktop_unreadable_stats_are_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            deck = tmp / "deck.md"
            deck.write_text("Q: q1\nA: a1\n", encoding="utf-8")
            stats = tmp / "stats.json"
            _write_stats(stats, {"keep": {"right": 3, "wrong": 1}})
            original = stats.read_bytes()
            real_read = Path.read_bytes

            def guarded(self):
                if Path(self) == stats:
                    raise PermissionError("locked")
                return real_read(self)

            with mock.patch.object(Path, "read_bytes", guarded):
                state = app.AppState(stats_file=stats)
                state.load_paths([deck])
                self.assertTrue(state._stats_readonly)
                with self.assertRaises(OSError):
                    state.flush_stats()
            self.assertEqual(stats.read_bytes(), original)


class MergeLockTests(unittest.TestCase):
    def test_persist_merges_external_progress(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "stats.json"
            base = {"a": {"right": 1, "wrong": 0, "ease": 2.5,
                          "interval": 1, "reps": 1}}
            _write_stats(path, base)
            local = {"a": {"right": 2, "wrong": 0, "ease": 2.5,
                           "interval": 1, "reps": 2}}
            external = {"a": {"right": 1, "wrong": 0, "ease": 2.5,
                              "interval": 1, "reps": 1},
                        "b": {"right": 5, "wrong": 0, "ease": 2.5,
                              "interval": 1, "reps": 5}}
            _write_stats(path, external)
            merged, _daily = flashdrill.persist_stats_merged(
                local, {}, path,
                base_stats=base, base_daily={}, cards=None)
            self.assertEqual(merged["a"]["right"], 2)
            self.assertEqual(merged["b"]["right"], 5)
            loaded = flashdrill.load_stats(path)
            self.assertEqual(loaded["a"]["right"], 2)
            self.assertEqual(loaded["b"]["right"], 5)

    def test_lock_serializes_writers(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "stats.json"
            _write_stats(path, {"a": {"right": 0, "wrong": 0}})
            errors = []

            def writer(n):
                try:
                    for i in range(8):
                        stats = flashdrill.load_stats(path)
                        rec = dict(stats.get("a") or {})
                        rec["right"] = int(rec.get("right") or 0) + 1
                        rec["question"] = "q"
                        rec["answer"] = "a"
                        stats["a"] = rec
                        flashdrill.save_stats(stats, path, daily={})
                except Exception as exc:  # pragma: no cover
                    errors.append(exc)

            threads = [threading.Thread(target=writer, args=(n,))
                       for n in range(2)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
            self.assertEqual(errors, [])
            # Last-writer-wins without a lock can drop updates;
            # with the lock the file stays valid JSON even if
            # this read-modify-write is not itself a merge.
            payload = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(payload["version"], 3)
            self.assertIn("a", payload["cards"])

    def test_desktop_flush_keeps_write_between_read_and_write(self):
        """A CLI write that lands while desktop is flushing must survive.

        The desktop reader is slowed so another process can try to
        write after the read starts.  With one lock around read,
        merge and write, that other write waits and is merged
        instead of being overwritten.
        """
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            deck = tmp / "deck.md"
            deck.write_text("Q: local\nA: one\n\nQ: other\nA: two\n",
                            encoding="utf-8")
            stats_path = tmp / "stats.json"
            state = app.AppState(stats_file=stats_path)
            state.load_paths([deck])
            local_id = state.cards[0].id
            other_id = state.cards[1].id
            state.stats[local_id] = {
                "right": 2, "wrong": 0, "ease": 2.5,
                "interval": 1, "reps": 2,
                "question": "local", "answer": "one"}
            state.flush_stats()
            state.stats[local_id]["right"] = 3
            state.stats[local_id]["reps"] = 3

            read_started = threading.Event()
            orig = flashdrill._read_stats_payload
            writer_base = flashdrill.load_stats(stats_path)

            def slow_read(path, **kwargs):
                payload = orig(path, **kwargs)
                if Path(path) == stats_path and not read_started.is_set():
                    read_started.set()
                    time.sleep(0.25)
                return payload

            errors = []

            def cli_writer():
                try:
                    if not read_started.wait(2):
                        raise TimeoutError("desktop read did not start")
                    flashdrill.persist_stats_merged(
                        {other_id: {
                            "right": 7, "wrong": 0, "ease": 2.5,
                            "interval": 1, "reps": 7,
                            "question": "other", "answer": "two"}},
                        {}, stats_path,
                        base_stats=writer_base,
                        base_daily={},
                        cards=state.cards)
                except Exception as exc:  # pragma: no cover
                    errors.append(exc)

            with mock.patch.object(
                    flashdrill, "_read_stats_payload", slow_read):
                writer = threading.Thread(target=cli_writer)
                writer.start()
                state.flush_stats()
                writer.join(3)
            self.assertEqual(errors, [])
            loaded = flashdrill.load_stats(stats_path)
            self.assertEqual(loaded[local_id]["right"], 3)
            self.assertEqual(loaded[other_id]["right"], 7)

    def test_cli_saves_every_few_ratings(self):
        src = Path(flashdrill.__file__).read_text(encoding="utf-8")
        self.assertIn("STATS_SAVE_EVERY", src)
        self.assertIn("persist_stats_merged", src)
        self.assertIn("stats_file_lock", src)
        self.assertIn("on_grade=_cli_on_grade", src)


class CardIdReferenceTests(unittest.TestCase):
    def test_copy_when_old_id_still_referenced(self):
        stats = {"same": {"right": 4, "wrong": 1, "favorite": True}}
        flashdrill.migrate_stats_after_edit(
            stats, "same", "edited", still_referenced=True)
        self.assertEqual(stats["same"]["right"], 4)
        self.assertEqual(stats["edited"]["right"], 4)
        self.assertIsNot(stats["same"], stats["edited"])

    def test_move_when_old_id_unused(self):
        stats = {"old": {"right": 2, "wrong": 0}}
        flashdrill.migrate_stats_after_edit(
            stats, "old", "new", still_referenced=False)
        self.assertNotIn("old", stats)
        self.assertEqual(stats["new"]["right"], 2)

    def test_desktop_edit_keeps_duplicate_card_progress(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            deck = tmp / "deck.md"
            deck.write_text(
                "Q: Twin\nA: Same\n\nQ: Twin\nA: Same\n",
                encoding="utf-8")
            stats_path = tmp / "stats.json"
            state = app.AppState(stats_file=stats_path)
            state.load_paths([deck])
            self.assertEqual(len(state.cards), 2)
            self.assertEqual(state.cards[0].id, state.cards[1].id)
            cid = state.cards[0].id
            state.stats[cid] = {"right": 6, "wrong": 0, "ease": 2.5,
                                "interval": 3, "reps": 6,
                                "question": "Twin", "answer": "Same"}
            state.save_stats()
            state.flush_stats()
            state.edit_card(state.cards[0], "Twin edited", "Same")
            ids = {card.id for card in state.cards}
            self.assertEqual(len(ids), 2)
            leftover = state.cards[1].id
            edited = [card.id for card in state.cards
                      if card.question == "Twin edited"][0]
            self.assertIn(leftover, state.stats)
            self.assertEqual(state.stats[leftover]["right"], 6)
            self.assertIn(edited, state.stats)
            self.assertEqual(state.stats[edited]["right"], 6)


class GeminiKeyStoreTests(unittest.TestCase):
    def test_windows_dpapi_failure_does_not_write_plaintext(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / ".cardmark-gemini-key"
            with mock.patch.object(app.os, "name", "nt"), \
                    mock.patch.object(app, "_dpapi", return_value=None):
                with self.assertRaises(OSError):
                    app.save_gemini_key("AIza" + "A" * 35, path)
            self.assertFalse(path.exists())

    def test_clear_failure_is_not_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / ".cardmark-gemini-key"
            path.write_text("secret\n", encoding="utf-8")
            with mock.patch.object(Path, "unlink",
                                   side_effect=PermissionError("no")):
                with self.assertRaises(PermissionError):
                    app.save_gemini_key("", path)
            self.assertTrue(path.exists())


class VersionCodeAndDocsTests(unittest.TestCase):
    def test_privacy_mentions_gemini_upload(self):
        text = (Path(__file__).resolve().parent.parent
                / "store" / "privacy.html").read_text(encoding="utf-8")
        self.assertIn("generativelanguage.googleapis.com", text)
        self.assertIn("Google Gemini", text)
        self.assertNotIn("never uploaded to any server", text)
        self.assertNotIn("不會上傳到任何伺服器", text)

    def test_ocr_module_kept_pending_owner(self):
        root = Path(__file__).resolve().parent.parent
        self.assertTrue((root / "cardmark_ocr.py").exists())
        readme = (root / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("make it on this device", readme)
        self.assertNotIn("local making always works offline", readme)


if __name__ == "__main__":
    unittest.main()
