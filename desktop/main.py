import sys
from PySide6.QtWidgets import QApplication
from bavarian.ui import Window

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Bavarian Tools")
    window = Window()
    window.show()
    if "--smoke-test" in sys.argv:
        from PySide6.QtCore import QTimer
        QTimer.singleShot(100, window.close)
    return app.exec()

if __name__ == "__main__":
    sys.exit(main())
