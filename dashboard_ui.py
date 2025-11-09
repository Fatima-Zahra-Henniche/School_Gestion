from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QGroupBox
)
from PyQt5.QtCore import Qt
from database import get_conn

class DashboardPage(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()
        self.load_stats()

    def init_ui(self):
        self.setLayoutDirection(Qt.RightToLeft)
        layout = QVBoxLayout(self)
        
        title = QLabel("لوحة التحكم")
        title.setStyleSheet("font-weight:bold; font-size:18px; margin:10px;")
        layout.addWidget(title)

        # بطاقات الإحصائيات
        stats_layout = QHBoxLayout()
        
        # إجمالي الطلاب
        self.students_card = self.create_stat_card("الطلاب", "0", "طلاب مسجلين", "#2E7D32")
        stats_layout.addWidget(self.students_card)
        
        # إجمالي الأفواج
        self.groups_card = self.create_stat_card("الأفواج", "0", "فوج نشط", "#1565C0")
        stats_layout.addWidget(self.groups_card)
        
        # إجمالي المدفوعات (يمكن إضافته لاحقاً)
        # self.payments_card = self.create_stat_card("المدفوعات", "0", "دينار اليوم", "#FF9800")
        # stats_layout.addWidget(self.payments_card)
        
        layout.addLayout(stats_layout)

        # القسم السفلي
        bottom_layout = QHBoxLayout()
        
        # الطلاب الجدد
        recent_students_group = QGroupBox("آخر الطلاب المسجلين")
        recent_layout = QVBoxLayout(recent_students_group)
        self.recent_students_table = QTableWidget()
        self.recent_students_table.setColumnCount(5)
        self.recent_students_table.setHorizontalHeaderLabels(["رقم التسجيل", "الاسم", "اللقب", "المستوى", "تاريخ التسجيل"])
        recent_layout.addWidget(self.recent_students_table)
        
        # الأفواج النشطة
        active_groups_group = QGroupBox("الأفواج النشطة")
        active_layout = QVBoxLayout(active_groups_group)
        self.active_groups_table = QTableWidget()
        self.active_groups_table.setColumnCount(3)
        self.active_groups_table.setHorizontalHeaderLabels(["اسم الفوج", "عدد الطلاب", "سعر الحصة"])
        active_layout.addWidget(self.active_groups_table)

        bottom_layout.addWidget(recent_students_group, 1)
        bottom_layout.addWidget(active_groups_group, 1)
        layout.addLayout(bottom_layout)

    def create_stat_card(self, title, value, description, color):
        card = QGroupBox()
        card.setStyleSheet(f"""
            QGroupBox {{
                border: 2px solid {color};
                border-radius: 8px;
                margin: 5px;
                padding: 10px;
                background-color: white;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                padding: 0 5px;
            }}
        """)
        card_layout = QVBoxLayout(card)
        
        value_label = QLabel(value)
        value_label.setStyleSheet(f"font-size:28px; font-weight:bold; color: {color}; margin:5px;")
        value_label.setObjectName("value_label")  # لإيجاده لاحقاً
        
        title_label = QLabel(title)
        title_label.setStyleSheet("font-size:16px; font-weight:bold; color: #333; margin:2px;")
        
        desc_label = QLabel(description)
        desc_label.setStyleSheet("color: #666; font-size:12px; margin:2px;")
        
        card_layout.addWidget(value_label)
        card_layout.addWidget(title_label)
        card_layout.addWidget(desc_label)
        
        return card

    def load_stats(self):
        conn = get_conn()
        c = conn.cursor()
        
        try:
            # إحصائيات أساسية
            c.execute("SELECT COUNT(*) FROM etudiants WHERE actif=1")
            total_students = c.fetchone()[0]
            
            c.execute("SELECT COUNT(*) FROM groupes WHERE actif=1")
            total_groups = c.fetchone()[0]
            
            students_value_label = self.students_card.findChild(QLabel, "value_label")
            if students_value_label:
                students_value_label.setText(str(total_students))
            
            groups_value_label = self.groups_card.findChild(QLabel, "value_label")
            if groups_value_label:
                groups_value_label.setText(str(total_groups))
            
            c.execute("""
                SELECT id_etudiant, nom, prenom, niveau, date_inscription 
                FROM etudiants 
                WHERE actif=1 
                ORDER BY date_inscription DESC, id DESC 
                LIMIT 5
            """)
            recent_students = c.fetchall()
            
            self.recent_students_table.setRowCount(0)
            for student in recent_students:
                row = self.recent_students_table.rowCount()
                self.recent_students_table.insertRow(row)
                for col, value in enumerate(student):
                    self.recent_students_table.setItem(row, col, QTableWidgetItem(str(value) if value is not None else ""))
            
            # الأفواج النشطة
            c.execute("""
                SELECT g.nom, COUNT(eg.etudiant_id), g.prix_seance 
                FROM groupes g 
                LEFT JOIN etudiants_groupes eg ON g.id = eg.groupe_id 
                WHERE g.actif=1 
                GROUP BY g.id, g.nom, g.prix_seance
                ORDER BY COUNT(eg.etudiant_id) DESC 
                LIMIT 5
            """)
            active_groups = c.fetchall()
            
            self.active_groups_table.setRowCount(0)
            for group in active_groups:
                row = self.active_groups_table.rowCount()
                self.active_groups_table.insertRow(row)
                self.active_groups_table.setItem(row, 0, QTableWidgetItem(group[0] or ""))
                self.active_groups_table.setItem(row, 1, QTableWidgetItem(str(group[1])))
                self.active_groups_table.setItem(row, 2, QTableWidgetItem(f"{group[2]:,.2f} DA" if group[2] else "0.00 DA"))

            self.active_groups_table.resizeColumnsToContents()
            self.recent_students_table.resizeColumnsToContents()
            
            
        except Exception as e:
            print(f"Error loading dashboard stats: {e}")
        finally:
            conn.close()

    # إضافة دالة التحديث إذا أردت تحديث البيانات لاحقاً
    def refresh_data(self):
        self.load_stats()