import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import tempfile
import unittest
from pathlib import Path
try:
    from PySide6.QtWidgets import QApplication
except ImportError:
    QApplication = None

@unittest.skipIf(QApplication is None, "PySide6 unavailable")
class UITests(unittest.TestCase):
    def test_navigation(self):
        from bavarian.ui import Window, PAGES
        from bavarian.core import Store
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as tmp:
            w = Window(Store(Path(tmp) / "demo.sqlite"))
            w.toggle()
            w.scan()
            self.assertEqual(len(w.results), 5)
            w.save_snapshot()
            self.assertEqual(len(w.store.snapshots()), 1)
            for page in PAGES:
                w.show_page(page)
                app.processEvents()
                self.assertEqual(w.current, page)
            w.toggle()
            self.assertFalse(w.results)
            w.close()
