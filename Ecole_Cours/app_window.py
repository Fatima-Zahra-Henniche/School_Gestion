from PyQt5.QtWidgets import QMainWindow, QWidget, QHBoxLayout
from login_ui import LoginPage
from main_window import MainWindow

class AppWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("تسجيل الدخول")
        self.resize(420, 520)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        self.layout = QHBoxLayout(central_widget)
        self.layout.setContentsMargins(0,0,0,0)

        self.login_page = LoginPage(on_login_success=self.show_main_app)
        self.layout.addWidget(self.login_page)

    def show_main_app(self):
        self.layout.removeWidget(self.login_page)
        self.login_page.deleteLater()

        self.main_window = MainWindow()
        self.layout.addWidget(self.main_window)
        self.resize(1200, 800)
        self.setWindowTitle("نظام إدارة مركز الدروس المتكامل")
