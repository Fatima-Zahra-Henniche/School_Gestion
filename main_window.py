from PyQt5.QtWidgets import QWidget, QHBoxLayout, QListWidget, QStackedWidget
from login_ui import LoginPage
from students_ui import StudentsPage
from groupes_ui import GroupsPage
from assign_students_ui import AssignStudentsToGroups
from presence_ui import PresencePage
from dashboard_ui import DashboardPage
from reports_ui import ReportsPage 

class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("نظام إدارة مركز الدروس المتكامل")
        self.resize(1200, 800)
        self.init_ui()

    def init_ui(self):
        layout = QHBoxLayout(self)

        self.menu = QListWidget()
        self.menu.addItems(["لوحة التحكم", "الطلاب", "الأفواج", "ربط الطلاب بالأفواج", "الحضور", "التقارير", "تسجيل الخروج"])
        self.menu.setFixedWidth(250)
        layout.addWidget(self.menu)

        self.pages = QStackedWidget()
        
        # إضافة صفحة لوحة التحكم
        self.dashboard_page = DashboardPage()
        self.pages.addWidget(self.dashboard_page)
        
        self.students_page = StudentsPage()
        self.groups_page = GroupsPage(refresh_students_cb=self.students_page.load_students)
        self.assign_page = AssignStudentsToGroups(
            refresh_students_cb=self.students_page.load_students,
            refresh_groups_cb=self.groups_page.load_groups
        )
        self.presence_page = PresencePage(
            refresh_groups_cb=self.groups_page.load_groups,
            refresh_students_cb=self.students_page.load_students
        )
        
        

        self.pages.addWidget(self.students_page)
        self.pages.addWidget(self.groups_page)
        self.pages.addWidget(self.assign_page)
        self.pages.addWidget(self.presence_page)
        self.reports_page = ReportsPage()
        self.pages.addWidget(self.reports_page)
        layout.addWidget(self.pages)

        self.menu.currentRowChanged.connect(self.on_change)
        self.menu.setCurrentRow(0)

    def on_change(self, i):
        self.pages.setCurrentIndex(i)
        if i == 0:  # لوحة التحكم
            self.dashboard_page.load_stats()
        elif i == 1:  # الطلاب
            self.students_page.load_students()
        elif i == 2:  # الأفواج
            self.groups_page.load_groups()
        elif i == 3:  # ربط الطلاب
            self.assign_page.load_groups()
            self.assign_page.load_students()
        elif i == 4:  # الحضور
            self.presence_page.load_groups()
            self.presence_page.load_group_students()
        elif i == 5:  # التقارير  # ADD THIS CASE
            self.reports_page.load_reports()
        elif i == 6:  # تسجيل الخروج
            from PyQt5.QtWidgets import QMessageBox, QApplication
            confirm = QMessageBox.question(self, "تأكيد الخروج", "هل أنت متأكد أنك تريد تسجيل الخروج؟", 
                                        QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if confirm == QMessageBox.Yes:
                self.close()
                self.login_window = LoginPage(on_login_success=self.show)
                self.login_window.show()
            else:
                self.menu.setCurrentRow(0)
