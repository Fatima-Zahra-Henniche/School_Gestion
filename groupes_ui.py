from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QHBoxLayout, QLineEdit, QPushButton, 
    QTableWidget, QTableWidgetItem, QMessageBox, QFormLayout, QGroupBox, QTabWidget, QInputDialog
)
from PyQt5.QtCore import Qt
from database import get_conn
from PyQt5.QtGui import QFont

class GroupsPage(QWidget):
    def __init__(self, refresh_students_cb=None):
        super().__init__()
        self.refresh_students_cb = refresh_students_cb
        self.init_ui()
        self.load_groups()

    def init_ui(self):
        self.setLayoutDirection(Qt.RightToLeft)
        layout = QVBoxLayout(self)
        title = QLabel("الأفواج")
        title.setStyleSheet("font-weight:bold; font-size:18px;")
        layout.addWidget(title)

        self.tabs = QTabWidget()
        
        # ✅ تبويب إضافة فوج
        add_tab = QWidget()
        add_layout = QVBoxLayout(add_tab)
        
        form_group = QGroupBox("معلومات الفوج")
        form_layout = QFormLayout(form_group)
        
        self.nom = QLineEdit()
        self.prix = QLineEdit()
        self.capacite = QLineEdit()
        self.capacite.setText("20")
        
        form_layout.addRow("اسم الفوج:", self.nom)
        form_layout.addRow("سعر الحصة (DA):", self.prix)
        form_layout.addRow("السعة القصوى:", self.capacite)
        
        add_layout.addWidget(form_group)
        
        add_btn = QPushButton("إنشاء الفوج")
        add_btn.setFont(QFont("Arial", 11))
        add_btn.clicked.connect(self.add_group)
        add_layout.addWidget(add_btn)
        
        # ✅ تبويب قائمة الأفواج
        list_tab = QWidget()
        list_layout = QVBoxLayout(list_tab)
        
        # 🔍 مربع البحث
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("ابحث عن فوج...")
        self.search_input.textChanged.connect(self.search_groups)
        search_layout.addWidget(QLabel("بحث:"))
        search_layout.addWidget(self.search_input)
        list_layout.addLayout(search_layout)

        # جدول عرض الأفواج
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels(["ID","اسم الفوج","سعر الحصة","السعة","عدد الطلاب","تعديل","حذف"])
        list_layout.addWidget(self.table)

        self.tabs.addTab(add_tab, "إضافة فوج")
        self.tabs.addTab(list_tab, "قائمة الأفواج")
        
        layout.addWidget(self.tabs)

    def add_group(self):
        nom = self.nom.text().strip()
        prix = self.prix.text().strip()
        capacite = self.capacite.text().strip()
        
        if not nom or not prix:
            QMessageBox.warning(self, "خطأ", "اسم الفوج وسعر الحصة مطلوبان")
            return
        
        try:
            prix_f = float(prix)
            capacite_i = int(capacite) if capacite else 20
        except:
            QMessageBox.warning(self, "خطأ", "السعر والسعة يجب أن يكونا أرقامًا")
            return
        
        conn = get_conn()
        c = conn.cursor()
        try:
            c.execute("""
                INSERT INTO groupes (nom, prix_seance, capacite_max, actif) 
                VALUES (%s, %s, %s, 1)
            """, (nom, prix_f, capacite_i))
            conn.commit()
        except Exception as e:
            QMessageBox.warning(self, "خطأ", str(e))
        conn.close()
        
        self.nom.clear()
        self.prix.clear()
        self.capacite.setText("20")
        self.load_groups()
        if self.refresh_students_cb:
            self.refresh_students_cb()

    def load_groups(self, search_text=""):
        conn = get_conn()
        c = conn.cursor()
        query = """
            SELECT g.id, g.nom, g.prix_seance, g.capacite_max,
                   COUNT(eg.etudiant_id) as student_count
            FROM groupes g 
            LEFT JOIN etudiants_groupes eg ON g.id = eg.groupe_id 
            WHERE g.actif=1
        """
        params = ()
        if search_text:
            query += " AND g.nom LIKE %s"
            params = (f"%{search_text}%",)
        query += " GROUP BY g.id ORDER BY g.id DESC"
        c.execute(query, params)
        rows = c.fetchall()
        conn.close()
        
        self.table.setRowCount(0)
        for r in rows:
            row = self.table.rowCount()
            self.table.insertRow(row)
            
            self.table.setItem(row, 0, QTableWidgetItem(str(r[0])))
            self.table.setItem(row, 1, QTableWidgetItem(r[1]))
            self.table.setItem(row, 2, QTableWidgetItem(f"{r[2]:,.2f} DA"))
            self.table.setItem(row, 3, QTableWidgetItem(str(r[3])))
            self.table.setItem(row, 4, QTableWidgetItem(str(r[4])))

            edit_btn = QPushButton("تعديل")
            edit_btn.clicked.connect(lambda checked, gid=r[0]: self.edit_group(gid))
            self.table.setCellWidget(row, 5, edit_btn)

            del_btn = QPushButton("حذف")
            del_btn.clicked.connect(lambda checked, gid=r[0]: self.delete_group(gid))
            self.table.setCellWidget(row, 6, del_btn)

    # 🔍 دالة البحث
    def search_groups(self):
        text = self.search_input.text().strip()
        self.load_groups(text)

    def edit_group(self, group_id):
        conn = get_conn()
        c = conn.cursor()
        c.execute("SELECT nom, prix_seance, capacite_max FROM groupes WHERE id=%s", (group_id,))
        row = c.fetchone()
        conn.close()
        if not row:
            QMessageBox.warning(self, "خطأ", "لم يتم العثور على هذا الفوج.")
            return
        
        nom, prix, cap = row
        new_nom, ok1 = QInputDialog.getText(self, "تعديل الاسم", "الاسم الجديد:", text=nom)
        if not ok1:
            return
        new_prix, ok2 = QInputDialog.getText(self, "تعديل السعر", "السعر الجديد:", text=str(prix))
        if not ok2:
            return
        new_cap, ok3 = QInputDialog.getText(self, "تعديل السعة", "السعة الجديدة:", text=str(cap))
        if not ok3:
            return

        try:
            conn = get_conn()
            c = conn.cursor()
            c.execute("""
                UPDATE groupes SET nom=%s, prix_seance=%s, capacite_max=%s WHERE id=%s
            """, (new_nom, float(new_prix), int(new_cap), group_id))
            conn.commit()
            conn.close()
            QMessageBox.information(self, "تم", "تم تحديث الفوج بنجاح.")
            self.load_groups()
            if self.refresh_students_cb:
                self.refresh_students_cb()
        except Exception as e:
            QMessageBox.warning(self, "خطأ", str(e))

    def delete_group(self, group_id):
        reply = QMessageBox.question(
            self, "تأكيد الحذف", "هل أنت متأكد من حذف هذا الفوج؟",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.No:
            return

        conn = get_conn()
        c = conn.cursor()
        try:
            c.execute("DELETE FROM etudiants_groupes WHERE groupe_id=%s", (group_id,))
            c.execute("UPDATE groupes SET actif=0 WHERE id=%s", (group_id,))
            conn.commit()
            conn.close()
            QMessageBox.information(self, "تم", "تم حذف الفوج بنجاح.")
            self.load_groups()
            if self.refresh_students_cb:
                self.refresh_students_cb()
        except Exception as e:
            QMessageBox.warning(self, "خطأ", str(e))
