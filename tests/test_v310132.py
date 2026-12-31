"""v3.10.384: reminder/goal settings healing parity.

Desktop study-plan reminder is
bool(raw.get("reminder", True)): missing defaults on,
explicit 0/null/"" means off.  Mobile used
reminder !== false, healing every explicit off (stored
as 0/null by another client, hand edit or backup merge)
back to ON — the phone notified while desktop stayed
off.  Daily goal: desktop clean(True)=1, mobile
parseInt(true)=NaN fell back to the default 20.  Mobile
now checks key presence for reminder and heals bool
goals like desktop.  (v3.10.469: string "false"/"off"
now heals off on both, like other boolean settings.)
Gemini flash-lite concurred.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class ReminderGoalHealingTests(unittest.TestCase):
    def test_desktop_reference(self):
        for v in (0, None, ""):
            plan = f.clean_study_plan(
                {"daily_new": 5, "reminder": v})
            self.assertFalse(plan["reminder"])
        self.assertTrue(
            f.clean_study_plan({"daily_new": 5})["reminder"])
        self.assertEqual(f.clean_daily_goal(True), 1)
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        # v3.10.469: cleanBool, so "false"/"off" stays off.
        # v3.10.502: any spelling of the switch counts.
        self.assertIn("reminder: planReminderValue(raw),", js)
        # v3.10.527: readable switch words too
        # (reminderSwitchValue falls through to cleanBool).
        self.assertIn(
            "const on = reminderSwitchValue(raw[key]);", js)
        self.assertNotIn("reminder: raw.reminder !== false", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
