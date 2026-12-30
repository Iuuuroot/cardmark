"""v3.10.3 regression: Windows symlink-loop refusal.

v3.10.2 relied on stat() raising ELOOP, which Windows does
not do for a self/mutual loop — the writer silently replaced
the link with a regular file and the Windows EXE build's
tests failed (OSError not raised).  Loop detection now walks
the link chain itself, so it raises ELOOP on every platform
without ever stat()-ing the loop.
"""
import errno
import pathlib
import tempfile
import unittest

import flashdrill
_V = flashdrill.__version__
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def link(src, dst):
    try:
        src.symlink_to(dst)
    except OSError:
        raise unittest.SkipTest("symlinks unavailable")


class WindowsLoopRefused(unittest.TestCase):
    def test_app_writer_keeps_self_loop(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "loop.json"
            link(p, p)
            with self.assertRaises(OSError) as ctx:
                app.atomic_write_text(p, "hi")
            self.assertEqual(ctx.exception.errno, errno.ELOOP)
            self.assertTrue(p.is_symlink())

    def test_core_writer_keeps_relative_mutual_loop(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = pathlib.Path(tmp) / "a.json"
            b = pathlib.Path(tmp) / "b.json"
            link(a, "b.json")          # relative targets, the
            link(b, "a.json")          # usual on-disk shape
            with self.assertRaises(OSError) as ctx:
                flashdrill._atomic_write_text(a, "hi")
            self.assertEqual(ctx.exception.errno, errno.ELOOP)
            self.assertTrue(a.is_symlink() and b.is_symlink())

    def test_resolver_raises_without_stat(self):
        # The Windows failure mode: stat() of the loop does
        # not raise.  The resolver must refuse on chain
        # structure alone (readlink + visited set).
        src = read("flashdrill.py")
        body = src[src.index("def _resolve_write_target"):]
        body = body[:body.index("def _atomic_write_text")]
        self.assertIn("os.readlink", body)
        self.assertIn("errno.ELOOP", body)
        self.assertNotIn("os.stat", body)
        self.assertIn("_resolve_write_target",
                      read("flashdrill_app.py"))

    def test_normal_chain_writes_through(self):
        with tempfile.TemporaryDirectory() as tmp:
            real = pathlib.Path(tmp) / "real.json"
            real.write_text("old", encoding="utf-8")
            mid = pathlib.Path(tmp) / "mid.json"
            top = pathlib.Path(tmp) / "top.json"
            link(mid, real)
            link(top, "mid.json")
            app.atomic_write_text(top, "new")
            self.assertTrue(top.is_symlink()
                            and mid.is_symlink())
            self.assertEqual(real.read_text(encoding="utf-8"),
                             "new")

    def test_dangling_chain_creates_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp) / "real.json"
            mid = pathlib.Path(tmp) / "mid.json"
            top = pathlib.Path(tmp) / "top.json"
            link(mid, target)
            link(top, mid)
            flashdrill._atomic_write_text(top, "hi")
            self.assertTrue(top.is_symlink()
                            and mid.is_symlink())
            self.assertEqual(target.read_text(encoding="utf-8"),
                             "hi")

    def test_overlong_chain_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            names = [base / f"l{i}.json" for i in range(45)]
            link(names[-1], base / "real.json")
            for i in range(len(names) - 1):
                link(names[i], names[i + 1])
            with self.assertRaises(OSError) as ctx:
                flashdrill._resolve_write_target(names[0])
            self.assertEqual(ctx.exception.errno, errno.ELOOP)


class VersionAndRules(unittest.TestCase):
    def test_version_3103(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertRegex(app.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(_V, read("package.json"))
        self.assertIn(f'version = "{_V}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{_V}",
                      read("mobile", "sw.js"))
        self.assertIn(f'app_version: "{_V}"',
                      read("mobile", "app.js"))
        head = read("CHANGELOG.md")[:1200]
        self.assertIn(f"## [{_V}]", head)
        for name in ("build-exe.yml", "build-apk.yml"):
            notes = [ln for ln in read(
                ".github", "workflows", name).splitlines()
                if "**v" in ln]
            self.assertIn(f"**v{_V} —", notes[0], name)


if __name__ == "__main__":
    unittest.main()
