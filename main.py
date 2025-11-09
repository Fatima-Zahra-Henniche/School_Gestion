import sys
from tkinter import font
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
from database import init_db
from PyQt5.QtGui import QIcon
from PyQt5.QtGui import QFont
from app_window import AppWindow

def main():
    init_db()
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon("logo.ico"))
    font = QFont("Arial", 14)  
    app.setFont(font)
    app.setLayoutDirection(Qt.RightToLeft)

    window = AppWindow()
    window.show()

    sys.exit(app.exec_())

if __name__ == "__main__":
    main()