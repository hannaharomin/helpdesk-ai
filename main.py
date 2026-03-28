import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFont
from ui import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("HelpDesk AI")
    app.setOrganizationName("HelpDesk AI")

    # Global font
    app.setFont(QFont(".SF NS Text", 13))

    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
