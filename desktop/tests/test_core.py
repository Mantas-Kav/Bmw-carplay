import tempfile
import unittest
from pathlib import Path
from bavarian.core import Store, Simulator, DEMO

class CoreTests(unittest.TestCase):
    def test_simulator(self):
        s = Simulator()
        with self.assertRaises(RuntimeError):
            s.scan()
        self.assertEqual(s.connect(), DEMO)
        self.assertEqual(len(s.scan()), 5)
        s.disconnect()
        self.assertIsNone(s.vehicle)

    def test_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.sqlite"
            db = Store(path)
            db.set("auto_demo", "1")
            db.snapshot(DEMO)
            with self.assertRaises(ValueError):
                db.snapshot({"vin": "real"})
            db.close()
            db = Store(path)
            self.assertEqual(db.get("auto_demo"), "1")
            self.assertEqual(len(db.snapshots()), 1)
            self.assertEqual(len(db.logs()), 1)
            db.close()
