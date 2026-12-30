"""v3.10.418: second finger cancels every drag, no misfire."""
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()


class GestureCancel(unittest.TestCase):
    def test_photo_second_finger_and_cancel_drop_mark(self):
        # A pinch/palm second finger, or a system
        # pointercancel, drops the half stroke/box instead
        # of saving it; stranded fingers cannot block drawing.
        self.assertIn("const cancelPhotoGesture = () => {", JS)
        self.assertIn("drawStrokes.splice(i, 1)", JS)
        self.assertIn("downPointers.size > 1", JS)
        self.assertIn(
            'window.addEventListener("pointerup", forgetPointer)',
            JS)
        # pointercancel routes through the same drop path.
        cancel = JS.split(
            'canvas.addEventListener("pointercancel"', 1)[1]
        self.assertIn("cancelPhotoGesture();", cancel[:300])

    def test_sheet_second_finger_springs_home(self):
        # Lifting the first finger mid-pinch used to be able
        # to dismiss the sheet; now the drag cancels home.
        self.assertIn(
            "e.pointerId !== sheetDragState.pointerId", JS)
        self.assertIn("springSheetDrag(st, false, 0, true)", JS)

    def test_edge_second_finger_and_no_regrab_while_closing(self):
        self.assertIn(
            "e.pointerId !== edgeDragState.pointerId", JS)
        self.assertIn("springEdgeBack(page, st.x)", JS)
        self.assertIn("page.dataset.edgeClosing", JS)
        self.assertIn("delete page.dataset.edgeClosing;", JS)

    def test_version_consistent(self):
        for name in ("package.json", "pyproject.toml"):
            self.assertIn(flashdrill.__version__,
                          (ROOT / name).read_text())
        self.assertIn(f'cardmark-v{flashdrill.__version__}',
                      (ROOT / "mobile/sw.js").read_text())
        self.assertEqual(JS.count(
            f'app_version: "{flashdrill.__version__}"'), 2)
        for name in ("build-apk.yml", "build-exe.yml"):
            top = [line for line in
                   (ROOT / ".github/workflows" / name)
                   .read_text().splitlines()
                   if "- **v" in line][0]
            self.assertIn(f"v{flashdrill.__version__}", top)
            self.assertIn("plain words", top)
            self.assertIn("Gemini photo cards", top)


if __name__ == "__main__":
    unittest.main()
