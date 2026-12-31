"""v3.10.469: reminders/notifications re-checked.

A stored reminder of "false"/"off" healed back to on on
both sides (bool("false") / JS truthiness), unlike every
other boolean setting since v3.10.464.  The phone's
notification button also only ever turned notifications
on — tapping it again re-requested permission and fired
a notification on the spot, even with the reminder switch
off, the plan done, or today's reminder already shown —
with no visible state and no way back off.  It is a
switch now: state shown, tap again to turn off, and
enabling sends nothing until the next app open (at most
once a day, like the toast).
"""
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
HTML = (ROOT / "mobile/index.html").read_text()


class ReminderHealing(unittest.TestCase):
    def test_explicit_off_spellings_stay_off(self):
        for value in ("false", "off", "no", "0", "", 0, None,
                      False):
            plan = flashdrill.clean_study_plan(
                {"daily_new": 5, "reminder": value})
            self.assertFalse(plan["reminder"], repr(value))

    def test_on_spellings_and_missing_default(self):
        for value in ("true", "on", "yes", 1, True):
            plan = flashdrill.clean_study_plan(
                {"daily_new": 5, "reminder": value})
            self.assertTrue(plan["reminder"], repr(value))
        self.assertTrue(flashdrill.clean_study_plan(
            {"daily_new": 5})["reminder"])

    def test_mobile_mirror_uses_clean_bool(self):
        # v3.10.502: any spelling of the switch counts,
        # values still heal through cleanBool.
        self.assertIn("reminder: planReminderValue(raw),", JS)
        # v3.10.527: readable switch words too
        # (reminderSwitchValue falls through to cleanBool).
        self.assertIn(
            "const on = reminderSwitchValue(raw[key]);", JS)
        self.assertNotIn("!!raw.reminder", JS)


class NotifySwitch(unittest.TestCase):
    def test_button_is_a_managed_switch(self):
        self.assertIn(
            '<button id="plan-notify" class="pill ghost '
            'plan-switch" role="switch" aria-checked="false">',
            HTML)
        # No data-i18n: render() would overwrite the state
        # label with the bare base string.
        self.assertNotIn('data-i18n="planNotify"', HTML)
        self.assertIn("refreshPlanNotifyButton();", JS)
        self.assertIn("planNotifyEffective()", JS)

    def test_tap_while_on_turns_off(self):
        at = JS.index('$("plan-notify").addEventListener')
        handler = JS[at:at + 2200]
        self.assertIn("if (planNotifyEffective()) {", handler)
        self.assertIn("state.planNotify = false;", handler)
        self.assertIn('t("planNotifyDisabled")', handler)

    def test_enabling_sends_nothing_now(self):
        at = JS.index('$("plan-notify").addEventListener')
        handler = JS[at:at + 2200]
        self.assertNotIn("new Notification", handler)
        # The once-a-day open reminder still notifies.
        # v3.10.502: one tag per day, second tab replaces.
        self.assertIn('new Notification("CardMark",', JS)
        self.assertIn('tag: "cardmark-plan-" + today', JS)
        # Permission still requested only from the gesture.
        self.assertEqual(
            JS.count("Notification.requestPermission"), 1)

    def test_version_consistent(self):
        self.assertRegex(flashdrill.__version__,
                         r"^\d+\.\d+\.\d+$")
        for wf in ("build-apk.yml", "build-exe.yml"):
            body = (ROOT / ".github/workflows" / wf).read_text()
            first = [line for line in body.splitlines()
                     if line.lstrip().startswith("- **v")][0]
            self.assertIn(f"v{flashdrill.__version__}", first)
            self.assertIn("plain words", first)
            self.assertIn("Gemini photo cards", first)


if __name__ == "__main__":
    unittest.main()
