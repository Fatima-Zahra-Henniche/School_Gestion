from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QComboBox, QListWidget, QListWidgetItem, QPushButton,
    QTableWidget, QTableWidgetItem, QMessageBox, QHBoxLayout, QDateEdit, QGroupBox
)
from PyQt5.QtCore import Qt, QDate
from database import get_conn, debit_for_presence, get_balance

class PresencePage(QWidget):
    def __init__(self, refresh_groups_cb=None, refresh_students_cb=None):
        super().__init__()
        self.refresh_groups_cb = refresh_groups_cb
        self.refresh_students_cb = refresh_students_cb
        self.init_ui()

    def init_ui(self):
        self.setLayoutDirection(Qt.RightToLeft)
        layout = QVBoxLayout(self)
        title = QLabel("الحضور")
        title.setStyleSheet("font-weight:bold; font-size:16px;")
        layout.addWidget(title)

        # تاريخ الحضور
        date_group = QGroupBox("تاريخ الحضور")
        date_layout = QHBoxLayout(date_group)
        self.date_select = QDateEdit()
        self.date_select.setDate(QDate.currentDate())
        self.date_select.setCalendarPopup(True)
        date_layout.addWidget(QLabel("تاريخ اليوم:"))
        date_layout.addWidget(self.date_select)
        layout.addWidget(date_group)

        top_h = QHBoxLayout()
        self.group_select = QComboBox()
        self.group_select.currentIndexChanged.connect(self.load_group_students)
        top_h.addWidget(QLabel("اختر الفوج:"))
        top_h.addWidget(self.group_select)
        # load_btn = QPushButton("تحميل الطلاب")
        # load_btn.clicked.connect(self.load_group_students)
        # top_h.addWidget(load_btn)
        layout.addLayout(top_h)

        # تعليمات للمستخدم
        instructions = QLabel("✓ ضع علامة على الطلاب الحاضرين ثم انقر على 'حفظ الحضور'")
        instructions.setStyleSheet("color: #666; font-size:12px; margin:5px;")
        layout.addWidget(instructions)

        self.students_list = QListWidget()
        layout.addWidget(self.students_list)

        btn_h = QHBoxLayout()
        save_btn = QPushButton("حفظ الحضور وخصم السعر")
        save_btn.clicked.connect(self.save_presence)
        save_btn.setStyleSheet("font-size:14px; padding:8px; background-color: #4CAF50; color: white;")

        btn_h.addWidget(save_btn)
        layout.addLayout(btn_h)

        self.report_table = QTableWidget()
        self.report_table.setColumnCount(5)
        self.report_table.setHorizontalHeaderLabels(["الاسم","اللقب","الحالة","الرصيد قبل","الرصيد بعد"])
        layout.addWidget(self.report_table)

        self.load_groups()

    def load_groups(self):
        conn = get_conn()
        c = conn.cursor()
        c.execute("SELECT id, nom FROM groupes WHERE actif=1 ORDER BY nom")
        rows = c.fetchall()
        conn.close()
        self.group_select.clear()
        for r in rows:
            self.group_select.addItem(r[1], r[0])

    def load_group_students(self):
        gid = self.group_select.currentData()
        self.students_list.clear()
        if not gid:
            return
        conn = get_conn()
        c = conn.cursor()
        c.execute("""SELECT e.id, e.nom, e.prenom FROM etudiants e
                     JOIN etudiants_groupes eg ON e.id=eg.etudiant_id
                     WHERE eg.groupe_id=? AND e.actif=1 ORDER BY e.nom, e.prenom""", (gid,))
        rows = c.fetchall()
        conn.close()
        for r in rows:
            item = QListWidgetItem(f"{r[1]} {r[2]} (ID:{r[0]})")
            item.setData(Qt.UserRole, r[0])
            item.setCheckState(Qt.Unchecked)
            self.students_list.addItem(item)

    def mark_selected_present(self):
        for item in self.students_list.selectedItems():
            item.setCheckState(Qt.Checked)

    def mark_selected_absent(self):
        for item in self.students_list.selectedItems():
            item.setCheckState(Qt.Unchecked)

    def save_presence(self):
        gid = self.group_select.currentData()
        if not gid:
            QMessageBox.warning(self, "خطأ", "اختر فوجًا أولاً")
            return
        
        conn = get_conn()
        c = conn.cursor()
        c.execute("SELECT prix_seance FROM groupes WHERE id=?", (gid,))
        row = c.fetchone()
        if not row:
            QMessageBox.warning(self, "خطأ", "سعر الحصة مفقود")
            conn.close()
            return
        
        prix = float(row[0])
        report = []
        today = self.date_select.date().toString("yyyy-MM-dd")
        
        for i in range(self.students_list.count()):
            item = self.students_list.item(i)
            sid = item.data(Qt.UserRole)
            student_name = item.text()
            
            if item.checkState() == Qt.Checked:
                before = get_balance(sid)
                after = debit_for_presence(sid, gid, prix,conn)
                report.append((student_name, "حاضر", before, after))
            else:
                # تسجيل الغياب
                c.execute("INSERT INTO presence (etudiant_id, groupe_id, date, statut, montant_debite) VALUES (?, ?, ?, ?, ?)",
                          (sid, gid, today, "Absent", 0.0))
                before = get_balance(sid)
                report.append((student_name, "غائب", before, before))
        
        conn.commit()
        conn.close()
        
        # عرض التقرير
        self.report_table.setRowCount(0)
        for r in report:
            row = self.report_table.rowCount()
            self.report_table.insertRow(row)
            
            # فصل الاسم واللقب
            name_parts = r[0].split(" (ID:")[0].split()
            nom = name_parts[0] if name_parts else ""
            prenom = " ".join(name_parts[1:]) if len(name_parts) > 1 else ""
            
            self.report_table.setItem(row, 0, QTableWidgetItem(nom))
            self.report_table.setItem(row, 1, QTableWidgetItem(prenom))
            self.report_table.setItem(row, 2, QTableWidgetItem(r[1]))
            self.report_table.setItem(row, 3, QTableWidgetItem(f"{r[2]:.2f} DA"))
            self.report_table.setItem(row, 4, QTableWidgetItem(f"{r[3]:.2f} DA"))
        
        QMessageBox.information(self, "تم", "تم حفظ الحضور بنجاح")
        
        # تحديث الصفحات الأخرى
        if self.refresh_students_cb:
            try: 
                self.refresh_students_cb()
            except: 
                pass
        if self.refresh_groups_cb:
            try: 
                self.refresh_groups_cb()
            except: 
                pass