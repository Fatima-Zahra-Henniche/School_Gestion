from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QComboBox, QDateEdit, QGroupBox, QTabWidget
)
from PyQt5.QtCore import Qt, QDate
from database import get_conn, get_balance

class ReportsPage(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()
        self.load_reports()

    def init_ui(self):
        self.setLayoutDirection(Qt.RightToLeft)
        layout = QVBoxLayout(self)
        
        title = QLabel("التقارير والإحصائيات")
        title.setStyleSheet("font-weight:bold; font-size:16px;")
        layout.addWidget(title)

        # فلاتر التاريخ
        filter_group = QGroupBox("فلاتر البحث")
        filter_layout = QHBoxLayout(filter_group)
        
        self.date_from = QDateEdit()
        self.date_from.setDate(QDate.currentDate().addMonths(-1))
        self.date_from.setCalendarPopup(True)
        
        self.date_to = QDateEdit()
        self.date_to.setDate(QDate.currentDate())
        self.date_to.setCalendarPopup(True)
        
        filter_btn = QPushButton("تطبيق الفلتر")
        filter_btn.clicked.connect(self.load_reports)
        
        filter_layout.addWidget(filter_btn)
        filter_layout.addWidget(QLabel("إلى:"))
        filter_layout.addWidget(self.date_to)
        filter_layout.addWidget(QLabel("من:"))
        filter_layout.addWidget(self.date_from)
        
        layout.addWidget(filter_group)

        self.tabs = QTabWidget()
        
        # تبويب تقرير الحضور
        attendance_tab = QWidget()
        attendance_layout = QVBoxLayout(attendance_tab)
        
        attendance_info = QLabel("تقرير الحضور والغياب للطلاب")
        attendance_info.setStyleSheet("font-weight:bold; color: #333; margin:10px;")
        attendance_layout.addWidget(attendance_info)
        
        self.attendance_table = QTableWidget()
        self.attendance_table.setColumnCount(7)  # تم زيادة العمود لرقم التسجيل
        self.attendance_table.setHorizontalHeaderLabels(["التاريخ", "الفوج", "رقم التسجيل", "الطالب", "الحالة", "المبلغ المخصوم", "ملاحظات"])
        attendance_layout.addWidget(self.attendance_table)
        
        # تبويب تقرير المدفوعات
        payments_tab = QWidget()
        payments_layout = QVBoxLayout(payments_tab)
        
        payments_info = QLabel("تقرير المدفوعات والرصيد")
        payments_info.setStyleSheet("font-weight:bold; color: #333; margin:10px;")
        payments_layout.addWidget(payments_info)
        
        self.payments_table = QTableWidget()
        self.payments_table.setColumnCount(6)  # تم زيادة العمود لرقم التسجيل
        self.payments_table.setHorizontalHeaderLabels(["التاريخ", "رقم التسجيل", "الطالب", "المبلغ", "نوع الدفع", "ملاحظات"])
        payments_layout.addWidget(self.payments_table)
        
        # تبويب تقرير الطلاب
        students_tab = QWidget()
        students_layout = QVBoxLayout(students_tab)
        
        students_info = QLabel("تقرير الطلاب والأفواج")
        students_info.setStyleSheet("font-weight:bold; color: #333; margin:10px;")
        students_layout.addWidget(students_info)
        
        self.students_table = QTableWidget()
        self.students_table.setColumnCount(7)  # تم زيادة العمود لرقم التسجيل
        self.students_table.setHorizontalHeaderLabels(["رقم التسجيل", "الاسم", "اللقب", "المستوى", "تاريخ التسجيل", "عدد الأفواج", "الرصيد"])
        students_layout.addWidget(self.students_table)

        self.tabs.addTab(attendance_tab, "تقرير الحضور")
        self.tabs.addTab(payments_tab, "تقرير المدفوعات")
        self.tabs.addTab(students_tab, "تقرير الطلاب")
        
        layout.addWidget(self.tabs)

    def load_reports(self):
        date_from = self.date_from.date().toString("yyyy-MM-dd")
        date_to = self.date_to.date().toString("yyyy-MM-dd")
        
        conn = get_conn()
        c = conn.cursor()
        
        # تقرير الحضور
        c.execute("""SELECT p.date, g.nom, e.id_etudiant, e.nom || ' ' || e.prenom, p.statut, p.montant_debite, p.notes 
                     FROM presence p 
                     JOIN etudiants e ON p.etudiant_id = e.id 
                     JOIN groupes g ON p.groupe_id = g.id 
                     WHERE p.date BETWEEN ? AND ? 
                     ORDER BY p.date DESC""", (date_from, date_to))
        attendance_data = c.fetchall()
        
        self.attendance_table.setRowCount(0)
        for row_data in attendance_data:
            row = self.attendance_table.rowCount()
            self.attendance_table.insertRow(row)
            for col, value in enumerate(row_data):
                item = QTableWidgetItem(str(value) if value is not None else "")
                # تلوين الحضور باللون الأخضر والغياب باللون الأحمر
                if col == 4:  # عمود الحالة (أصبح في العمود 4 بعد إضافة رقم التسجيل)
                    if value == "Present":
                        item.setForeground(Qt.darkGreen)
                    elif value == "Absent":
                        item.setForeground(Qt.red)
                self.attendance_table.setItem(row, col, item)
        
        # تقرير المدفوعات
        c.execute("""SELECT p.date_paiement, e.id_etudiant, e.nom || ' ' || e.prenom, p.montant, p.type_paiement, p.notes 
                     FROM paiements p 
                     JOIN etudiants e ON p.etudiant_id = e.id 
                     WHERE p.date_paiement BETWEEN ? AND ? 
                     ORDER BY p.date_paiement DESC""", (date_from, date_to))
        payments_data = c.fetchall()
        
        self.payments_table.setRowCount(0)
        for row_data in payments_data:
            row = self.payments_table.rowCount()
            self.payments_table.insertRow(row)
            for col, value in enumerate(row_data):
                self.payments_table.setItem(row, col, QTableWidgetItem(str(value) if value is not None else ""))
        
        # تقرير الطلاب
        c.execute("""SELECT e.id_etudiant, e.nom, e.prenom, e.niveau, e.date_inscription, 
                            COUNT(DISTINCT eg.groupe_id), 
                            COALESCE((SELECT SUM(montant) FROM paiements WHERE etudiant_id = e.id), 0) - 
                            COALESCE((SELECT SUM(montant_debite) FROM presence WHERE etudiant_id = e.id), 0) as balance
                     FROM etudiants e 
                     LEFT JOIN etudiants_groupes eg ON e.id = eg.etudiant_id 
                     WHERE e.actif=1 
                     GROUP BY e.id 
                     ORDER BY e.date_inscription DESC""")
        students_data = c.fetchall()
        
        self.students_table.setRowCount(0)
        for row_data in students_data:
            row = self.students_table.rowCount()
            self.students_table.insertRow(row)
            for col, value in enumerate(row_data):
                item = QTableWidgetItem(str(value) if value is not None else "")
                # تلوين الرصيد السلبي باللون الأحمر
                if col == 6 and value < 0:  # الرصيد أصبح في العمود 6 بعد إضافة رقم التسجيل
                    item.setForeground(Qt.red)
                self.students_table.setItem(row, col, item)
        
        conn.close()
        
        # تحديث عناوين الجداول بعدد السجلات
        self.tabs.setTabText(0, f"تقرير الحضور ({len(attendance_data)})")
        self.tabs.setTabText(1, f"تقرير المدفوعات ({len(payments_data)})")
        self.tabs.setTabText(2, f"تقرير الطلاب ({len(students_data)})")