"""v3.10.616: Windows Setup installer.

CardMark on Windows was a bare cardmark.exe: no install
folder to pick, no desktop or Start-menu shortcut, no
uninstaller.  Every release now also carries
cardmark-setup-v<version>.exe (Inno Setup) beside the
portable exe and the APK: pick the folder (per-user by
default, no admin prompt), Start-menu shortcuts plus an
optional desktop shortcut, a real uninstaller, in-place
upgrade under a never-changing AppId, and data in
%APPDATA%\\cardmark untouched by upgrade and uninstall.
"""
import pathlib
import re
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class SetupInstallerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.iss = read("installer", "cardmark.iss")
        cls.wf = read(".github", "workflows",
                      "build-exe.yml")

    def test_install_folder_pickable_per_user(self):
        self.assertIn("PrivilegesRequired=lowest", self.iss)
        self.assertIn(
            r"DefaultDirName={autopf}\{#MyAppName}",
            self.iss)
        self.assertIn("DisableDirPage=no", self.iss)
        self.assertIn("UsePreviousAppDir=yes", self.iss)

    def test_shortcuts_and_uninstaller(self):
        self.assertIn(r'Name: "{group}\{#MyAppName}"',
                      self.iss)
        self.assertIn("{uninstallexe}", self.iss)
        self.assertIn(
            r'Name: "{autodesktop}\{#MyAppName}"',
            self.iss)
        self.assertIn('Name: "desktopicon"', self.iss)
        self.assertIn("UninstallDisplayName=", self.iss)

    def test_upgrade_in_place_stable_appid(self):
        m = re.search(r"^AppId=\{\{([0-9A-F-]{36})\}",
                      self.iss, re.M)
        self.assertIsNotNone(m, "stable AppId GUID")
        self.assertIn("CloseApplications=yes", self.iss)
        self.assertIn("UsePreviousTasks=yes", self.iss)

    def test_data_kept_on_upgrade_and_uninstall(self):
        # No uninstall-delete section at all: data lives
        # in %APPDATA%\cardmark, outside {app}.
        self.assertIsNone(
            re.search(r"^\[UninstallDelete\]",
                      self.iss, re.M))
        self.assertNotIn(r"{userappdata}\cardmark",
                         self.iss)
        self.assertIn("%APPDATA%", self.iss)

    def test_setup_output_name_and_source(self):
        self.assertIn(
            "OutputBaseFilename="
            "cardmark-setup-v{#MyAppVersion}", self.iss)
        self.assertIn(r"{#SourceDir}\{#MyAppExeName}",
                      self.iss)
        self.assertIn(r"SetupIconFile=..\assets\icon.ico",
                      self.iss)

    def test_workflow_builds_and_publishes_setup(self):
        self.assertIn("ISCC.exe", self.wf)
        self.assertIn(r"installer\cardmark.iss", self.wf)
        self.assertIn("/DMyAppVersion=", self.wf)
        # Both assets publish to the same release, and
        # the portable exe stays.
        self.assertIn("dist/cardmark.exe", self.wf)
        self.assertGreaterEqual(
            self.wf.count("dist/cardmark-setup-*.exe"), 2)
        self.assertIn("cardmark-setup-v__VERSION__.exe",
                      self.wf)

    def test_readme_says_setup_and_data_kept(self):
        readme = read("README.md")
        self.assertIn("cardmark-setup-v<version>.exe",
                      readme)
        self.assertIn("解除安裝只移除程式和捷徑", readme)

    def test_mobile_mirror(self):
        out = subprocess.run(
            ["node", "tests/test_mobile.mjs"], cwd=ROOT,
            capture_output=True, text=True, timeout=600)
        self.assertEqual(out.returncode, 0,
                         out.stderr[-2000:])
        self.assertIn("mobile v3.10.616 setup tests OK",
                      out.stdout)

    def test_version_consistent(self):
        version = f.__version__
        for rel in ("package.json", "pyproject.toml",
                    "mobile/sw.js", "CHANGELOG.md",
                    "installer/cardmark.iss"):
            self.assertIn(version, read(rel), rel)
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{version}"'), 2)
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            entries = [line for line in notes.splitlines()
                       if "- **v" in line]
            self.assertEqual(len(entries), 5, wf)
            self.assertIn(f"v{version} —", entries[0])
            self.assertIn("plain words", entries[0])
            self.assertIn("Gemini photo cards", entries[0])
            self.assertNotIn("v3.10.611 —", notes)


if __name__ == "__main__":
    unittest.main()
