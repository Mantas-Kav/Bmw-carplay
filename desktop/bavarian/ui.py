import json
import re
from PySide6.QtNetwork import QNetworkInterface, QUdpSocket, QAbstractSocket
from PySide6.QtCore import QTimer
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QComboBox, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QStackedWidget, QButtonGroup, QTableWidget, QTableWidgetItem,
    QHeaderView, QScrollArea, QFileDialog, QMessageBox, QLineEdit, QCheckBox)
from .core import Store, Simulator, VERSION
from .theme import STYLE

PAGES = ["Dashboard", "Vehicle", "Diagnostics", "CarPlay", "Coding", "Backups", "Logs", "Settings"]

def label(text, style=""):
    w = QLabel(text)
    w.setWordWrap(True)
    w.setTextFormat(Qt.TextFormat.PlainText)
    if style:
        w.setObjectName(style)
    return w

def button(text, fn=None, primary=False, enabled=True):
    w = QPushButton(text)
    if primary:
        w.setObjectName("primary")
    w.setEnabled(enabled)
    if fn:
        w.clicked.connect(fn)
    return w

def card(layout, title, detail, metric=None):
    f = QFrame(objectName="card")
    box = QVBoxLayout(f)
    box.setContentsMargins(20, 17, 20, 17)
    box.addWidget(label(title, "sub"))
    if metric:
        box.addWidget(label(metric, "metric"))
    box.addWidget(label(detail))
    layout.addWidget(f)
    return box

def table(layout, headers, rows):
    t = QTableWidget(len(rows), len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.setAlternatingRowColors(True)
    t.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    t.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
    t.verticalHeader().hide()
    t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            t.setItem(i, j, QTableWidgetItem(str(value)))
    t.setMinimumHeight(190)
    layout.addWidget(t)
    return t

class Window(QMainWindow):
    def __init__(self, store=None):
        super().__init__()
        self.store = store or Store()
        self.sim = Simulator()
        self.results = []
        self.current = "Dashboard"
        self.setWindowTitle("Bavarian Tools | Desktop Workshop")
        self.resize(1160, 780)
        self.setMinimumSize(820, 560)
        self.setStyleSheet(STYLE)
        root = QWidget()
        self.setCentralWidget(root)
        row = QHBoxLayout(root)
        row.setContentsMargins(0,0,0,0)
        row.setSpacing(0)
        sidebar = QFrame(objectName="sidebar")
        sidebar.setFixedWidth(205)
        nav = QVBoxLayout(sidebar)
        nav.setContentsMargins(15,24,15,20)
        nav.addWidget(label("BAVARIAN / TOOLS", "brand"))
        nav.addWidget(label("DESKTOP WORKSHOP   •   " + VERSION, "sub"))
        nav.addSpacing(25)
        self.group = QButtonGroup(self)
        self.navs = {}
        for page in PAGES:
            b = button(page, lambda checked=False, p=page: self.show_page(p))
            b.setObjectName("nav")
            b.setCheckable(True)
            self.group.addButton(b)
            self.navs[page] = b
            nav.addWidget(b)
        nav.addStretch()
        nav.addWidget(label("LOCAL WORKSHOP", "sub"))
        row.addWidget(sidebar)
        self.stack = QStackedWidget()
        row.addWidget(self.stack, 1)
        self.store.log("Application started")
        if self.store.get("auto_demo") == "1":
            self.sim.connect()
            self.store.log("Auto-connected fictional G30 simulator")
        self.show_page("Dashboard")

    def show_page(self, name):
        self.current = name
        self.navs[name].setChecked(True)
        while self.stack.count():
            old = self.stack.widget(0)
            self.stack.removeWidget(old)
            old.deleteLater()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        layout = QVBoxLayout(body)
        layout.setContentsMargins(30,26,30,26)
        layout.setSpacing(14)
        layout.addWidget(label(name, "heading"))
        layout.addWidget(label("SIMULATION ACTIVE — all vehicle values are fictional" if self.sim.vehicle else "Simulator offline • Live ENET discovery available under Vehicle", "sub"))
        getattr(self, "page_" + name.lower())(layout)
        layout.addStretch()
        scroll.setWidget(body)
        self.stack.addWidget(scroll)
        self.statusBar().showMessage(("SIMULATOR CONNECTED" if self.sim.vehicle else "DISCONNECTED") + "   |   ECU writes unavailable   |   v" + VERSION)

    def toggle(self):
        if self.sim.vehicle:
            self.sim.disconnect()
            self.results = []
            self.store.log("Simulator disconnected")
        else:
            self.sim.connect()
            self.store.log("Connected fictional G30 simulator")
        self.show_page(self.current)

    def page_dashboard(self, l):
        v = self.sim.vehicle
        c = card(l, "WORKSHOP / VEHICLE SESSION", "Fictional 530i • G30 • NBT EVO" if v else "Start a fictional session to explore the application.", "Simulator connected" if v else "No vehicle connected")
        c.addWidget(button("Disconnect simulator" if v else "Connect G30 simulator", self.toggle, True))
        r = QHBoxLayout()
        l.addLayout(r)
        card(r, "CONNECTION", "Open Vehicle to test live ENET discovery", "Demo" if v else "Offline")
        card(r, "WORKSPACE", "Local SQLite metadata snapshots", str(len(self.store.snapshots())))
        for title, detail in [("Diagnostics", "Inspect fictional control units"), ("CarPlay", "View sample compatibility checklist"), ("Backups", "Save and export local demo metadata")]:
            c = card(l, title.upper(), detail)
            c.addWidget(button("Open " + title, lambda checked=False, p=title: self.show_page(p)))

    def page_vehicle(self, l):
        l.addWidget(button("Disconnect simulator" if self.sim.vehicle else "Connect G30 simulator", self.toggle, True))
        table(l, ["Vehicle attribute", "Value"], list(self.sim.vehicle.items()) if self.sim.vehicle else [("Connection", "Offline")])
        l.addWidget(button("Test live ENET connection", self.test_enet, True))

    def test_enet(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Live ENET vehicle discovery")
        box = QVBoxLayout(dialog)
        box.addWidget(label("Select the Ethernet adapter plugged into the BMW."))
        adapters = QComboBox()
        for adapter in QNetworkInterface.allInterfaces():
            flags = adapter.flags()
            if not flags & QNetworkInterface.InterfaceFlag.IsUp or flags & QNetworkInterface.InterfaceFlag.IsLoopBack:
                continue
            for entry in adapter.addressEntries():
                if entry.ip().protocol() == QAbstractSocket.NetworkLayerProtocol.IPv4Protocol and not entry.broadcast().isNull():
                    adapters.addItem(f"{adapter.humanReadableName()} ({entry.ip().toString()})", entry)
        box.addWidget(adapters)
        status = label("Ready" if adapters.count() else "No active IPv4 adapter. Connect ENET and reopen this window.")
        box.addWidget(status)
        sock = QUdpSocket(dialog)
        timer = QTimer(dialog)
        timer.setSingleShot(True)

        def finish(message):
            timer.stop()
            sock.close()
            status.setText(message)
            start.setEnabled(True)

        def receive():
            while sock.hasPendingDatagrams():
                data, peer, port = sock.readDatagram(sock.pendingDatagramSize())
                if port == 6811:
                    match = re.search(rb"BMWVIN([A-HJ-NPR-Z0-9]{17})(?![A-Z0-9])", bytes(data))
                    if match:
                        finish(f"BMW gateway identified via ENET at {peer.toString()}\nVIN: {match[1].decode('ascii')}")
                        return
                if port != 13400 or len(data) not in (40, 41):
                    continue
                if data[1] != (255 ^ data[0]) or data[2:4] != bytes.fromhex("0004"):
                    continue
                if int.from_bytes(data[4:8], "big") != len(data) - 8:
                    continue
                vin = data[8:25]
                if re.fullmatch(b"[A-HJ-NPR-Z0-9]{17}", vin):
                    finish(f"Vehicle identified via DoIP at {peer.toString()}\nVIN: {vin.decode('ascii')}")
                    return

        def discover():
            entry = adapters.currentData()
            if not sock.bind(entry.ip(), 0):
                finish(sock.errorString())
                return
            request = bytes.fromhex("FF 00 00 01 00 00 00 00")
            sent_doip = sock.writeDatagram(request, entry.broadcast(), 13400)
            enet_request = bytes.fromhex("00 00 00 00 00 11")
            sent_enet = sock.writeDatagram(enet_request, entry.broadcast(), 6811)
            if sent_doip < 0 and sent_enet < 0:
                finish(sock.errorString())
                return
            start.setEnabled(False)
            status.setText("Waiting for vehicle identification…")
            timer.start(4000)

        start = button("Discover vehicle", discover, True, adapters.count() > 0)
        box.addWidget(start)
        sock.readyRead.connect(receive)
        timer.timeout.connect(lambda: finish("No vehicle identification reply. Check adapter and ignition, then compare with E-Sys."))
        dialog.exec()
        timer.stop()
        sock.close()
        dialog.deleteLater()

    def page_diagnostics(self, l):
        l.addWidget(label("Read-only fictional control-unit inventory. Not a real diagnostic trouble-code scan."))
        l.addWidget(button("Scan demo control units", self.scan, True, bool(self.sim.vehicle)))
        table(l, ["Module", "Description", "Simulated status"], self.results)
        l.addWidget(button("Clear real fault codes — unavailable", enabled=False))

    def scan(self):
        self.results = self.sim.scan()
        self.store.log("Simulated module inventory scan completed")
        self.show_page("Diagnostics")

    def page_carplay(self, l):
        card(l, "HEAD UNIT", "Example only; not a compatibility determination.", "NBT EVO (fictional)" if self.sim.vehicle else "Unknown")
        table(l, ["Compatibility gate", "Status"], [("Head unit identification", "Demo only" if self.sim.vehicle else "Not checked"), ("Wi-Fi hardware", "Not verified"), ("FSC authorization", "Not verified"), ("Firmware support", "Not verified")])
        l.addWidget(button("Activate CarPlay — unavailable", enabled=False))
        l.addWidget(button("Fullscreen coding — unavailable", enabled=False))

    def page_coding(self, l):
        card(l, "SAFETY LOCK", "No ECU coding, flashing, security access, or write commands exist in this release.", "Read-only foundation")
        table(l, ["Feature", "Availability"], [("Read real coding data", "Future"), ("Preview changes", "Future"), ("Write or restore ECU data", "Unavailable")])

    def page_backups(self, l):
        card(l, "LOCAL SNAPSHOTS", "Snapshots contain fictional metadata only. They are NOT ECU backups and cannot restore a car.")
        l.addWidget(button("Save simulator snapshot", self.save_snapshot, True, bool(self.sim.vehicle)))
        self.backup_rows = self.store.snapshots()
        self.backup_table = table(l, ["ID", "Created (UTC)", "Type"], [(i,t,"Demo metadata") for i,t,_ in self.backup_rows])
        l.addWidget(button("Export selected snapshot as JSON", self.export_snapshot, enabled=bool(self.backup_rows)))
        l.addWidget(button("Restore ECU — unavailable", enabled=False))

    def save_snapshot(self):
        self.store.snapshot(self.sim.vehicle)
        self.show_page("Backups")

    def export_snapshot(self):
        idx = self.backup_table.currentRow()
        if idx < 0:
            QMessageBox.information(self, "Select snapshot", "Select a snapshot row first.")
            return
        i,t,payload = self.backup_rows[idx]
        path,_ = QFileDialog.getSaveFileName(self, "Export demo snapshot", f"demo-{i}.json", "JSON (*.json)")
        if path:
            try:
                with open(path,"w",encoding="utf-8") as f:
                    json.dump({"id":i,"created":t,**json.loads(payload)},f,indent=2)
                self.store.log("Exported demo metadata snapshot")
            except OSError as exc:
                QMessageBox.warning(self, "Export failed", str(exc))

    def page_logs(self, l):
        l.addWidget(label("Latest 500 local events. Times shown in UTC."))
        table(l, ["Time (UTC)", "Level", "Event"], self.store.logs())
        l.addWidget(button("Refresh logs", lambda: self.show_page("Logs")))

    def page_settings(self, l):
        card(l, "APPLICATION DATA", str(self.store.path))
        c = QCheckBox("Auto-connect fictional simulator on startup")
        c.setChecked(self.store.get("auto_demo") == "1")
        c.toggled.connect(lambda checked: self.store.set("auto_demo", "1" if checked else "0"))
        l.addWidget(c)
        card(l, "ABOUT", "Independent research software. Not affiliated with BMW AG. Real vehicle functions are not implemented.", VERSION)

    def closeEvent(self, event):
        self.store.log("Application closed")
        self.store.close()
        super().closeEvent(event)
