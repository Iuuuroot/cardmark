"""v3.10.383 batch auto queue."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_src(self):
        self.assertIn("self._image_queue.advance()",pathlib.Path("flashdrill_app.py").read_text())
    def test_version(self): self.assertEqual(f.__version__,"3.10.383")
if __name__=="__main__": unittest.main()
