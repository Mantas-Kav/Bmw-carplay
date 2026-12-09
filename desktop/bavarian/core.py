"""Offline-only application services. No vehicle transport or write operations."""
import json
import sqlite3
import os
from pathlib import Path
from datetime import datetime, timezone

VERSION = "0.1.0"
DEMO = {
    "vin": "DEMO-G30-NOT-A-VIN", "model": "530i (fictional)", "chassis": "G30",
    "head_unit": "NBT EVO (simulated)", "integration": "Demo software level",
    "voltage": "12.6 V (simulated)", "mode": "SIMULATION",
}
MODULES = [
    ("HU_NBT2", "Head unit", "Responding"),
    ("BDC", "Body domain controller", "Responding"),
    ("KOMBI", "Instrument cluster", "Responding"),
    ("DME", "Engine control", "Responding"),
    ("DSC", "Stability control", "Responding"),
]

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

class Store:
    def __init__(self, path=None):
        self.path = Path(path or Path(os.getenv("LOCALAPPDATA", Path.home() / ".local/share")) / "BavarianTools" / "workspace.sqlite")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS logs (id INTEGER PRIMARY KEY, time TEXT, level TEXT, message TEXT);
        CREATE TABLE IF NOT EXISTS snapshots (id INTEGER PRIMARY KEY, time TEXT, payload TEXT NOT NULL);
        """)
        self.db.commit()

    def get(self, key, default=""):
        row = self.db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row[0] if row else default

    def set(self, key, value):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO settings VALUES (?,?)", (key, value))

    def log(self, message, level="INFO"):
        with self.db:
            self.db.execute("INSERT INTO logs(time,level,message) VALUES (?,?,?)", (now(), level, message))

    def logs(self):
        return self.db.execute("SELECT time,level,message FROM logs ORDER BY id DESC LIMIT 500").fetchall()

    def snapshot(self, vehicle):
        if vehicle != DEMO:
            raise ValueError("Only fictional simulator snapshots are supported")
        with self.db:
            cur = self.db.execute("INSERT INTO snapshots(time,payload) VALUES (?,?)", (now(), json.dumps({"vehicle": vehicle, "modules": MODULES, "kind": "simulation-only metadata"})))
        self.log("Created simulated metadata snapshot")
        return cur.lastrowid

    def snapshots(self):
        return self.db.execute("SELECT id,time,payload FROM snapshots ORDER BY id DESC").fetchall()

    def close(self):
        self.db.close()

class Simulator:
    def __init__(self):
        self.vehicle = None

    def connect(self):
        self.vehicle = DEMO.copy()
        return self.vehicle

    def disconnect(self):
        self.vehicle = None

    def scan(self):
        if not self.vehicle:
            raise RuntimeError("Connect the simulator first")
        return list(MODULES)
