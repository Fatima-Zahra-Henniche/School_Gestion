import sys, os
from PyQt5.QtWidgets import (
    QWidget, QLabel, QLineEdit, QPushButton, QVBoxLayout,
    QHBoxLayout, QMessageBox, QGraphicsDropShadowEffect
)
from PyQt5.QtGui import QPixmap, QFont, QColor
from PyQt5.QtCore import Qt


def resource_path(relative_path):
    """إرجاع المسار الصحيح للملفات سواء أثناء التطوير أو بعد التحويل إلى exe"""
    try:
        base_path = sys._MEIPASS  # يستخدمه PyInstaller أثناء تشغيل exe
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


class LoginPage(QWidget):
    def __init__(self, on_login_success):
        super().__init__()
        self.on_login_success = on_login_success
        self.setWindowTitle("تسجيل الدخول")
        self.setFixedSize(420, 520)
        self.setStyleSheet("""
            QWidget {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 #b388ff, stop:1 #7c4dff
                );
                color: white;
                font-family: "Cairo";
            }
            QLineEdit {
                background: white;
                color: #333;
                border-radius: 10px;
                padding: 8px;
                font-size: 15px;
            }
            QPushButton {
                background-color: #6a1b9a;
                border-radius: 10px;
                color: white;
                font-weight: bold;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: #8e24aa;
            }
        """)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignCenter)

        # --- شعار المركز ---
        logo = QLabel()
        pixmap = QPixmap(resource_path("logo.png"))
        pixmap = pixmap.scaled(130, 130, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        logo.setPixmap(pixmap)
        logo.setAlignment(Qt.AlignCenter)

        # --- الحقول ---
        self.username = QLineEdit()
        self.username.setPlaceholderText("اسم المستخدم")

        self.password = QLineEdit()
        self.password.setPlaceholderText("كلمة المرور")
        self.password.setEchoMode(QLineEdit.Password)

        # --- زر إظهار كلمة المرور ---
        show_btn = QPushButton("👁")
        show_btn.setFixedWidth(40)
        show_btn.clicked.connect(self.toggle_password)

        pass_layout = QHBoxLayout()
        pass_layout.addWidget(self.password)
        pass_layout.addWidget(show_btn)

        # --- زر الدخول ---
        login_btn = QPushButton("دخول")
        login_btn.clicked.connect(self.check_login)

        # --- تأثير ظل ---
        for widget in [self.username, self.password, login_btn]:
            effect = QGraphicsDropShadowEffect()
            effect.setBlurRadius(20)
            effect.setOffset(2, 2)
            effect.setColor(QColor(0, 0, 0, 100))
            widget.setGraphicsEffect(effect)

        layout.addWidget(logo)
        layout.addSpacing(15)
        layout.addWidget(self.username)
        layout.addLayout(pass_layout)
        layout.addSpacing(10)
        layout.addWidget(login_btn)

        self.setLayout(layout)

    def toggle_password(self):
        if self.password.echoMode() == QLineEdit.Password:
            self.password.setEchoMode(QLineEdit.Normal)
        else:
            self.password.setEchoMode(QLineEdit.Password)

    def check_login(self):
        user = self.username.text().strip()
        pwd = self.password.text().strip()

        if user == "admin" and pwd == "1234":
            self.on_login_success()
            self.close()
        else:
            QMessageBox.warning(self, "خطأ", "اسم المستخدم أو كلمة المرور غير صحيحة")
