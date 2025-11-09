from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QLineEdit, QListWidget, QPushButton,
    QHBoxLayout, QComboBox, QMessageBox, QListWidgetItem
)
from PyQt5.QtCore import Qt
from database import get_conn  # Your MySQL connection function

class AssignStudentsToGroups(QWidget):
    def __init__(self, refresh_students_cb=None, refresh_groups_cb=None):
        super().__init__()
        self.refresh_students_cb = refresh_students_cb
        self.refresh_groups_cb = refresh_groups_cb
        self.init_ui()
        self.load_groups()
        self.load_students()

    def init_ui(self):
        self.setLayoutDirection(Qt.RightToLeft)
        layout = QVBoxLayout(self)

        title = QLabel("ربط الطلاب بالأفواج")
        title.setStyleSheet("font-weight:bold; font-size:16px;")
        layout.addWidget(title)

        # Search bar
        search_h = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("ابحث عن طالب بالاسم أو اللقب")
        self.search.textChanged.connect(self.load_students)
        search_h.addWidget(self.search)
        layout.addLayout(search_h)

        # Students list
        self.students_list = QListWidget()
        layout.addWidget(self.students_list)

        # Groups combo
        self.group_combo = QComboBox()
        layout.addWidget(QLabel("اختر الفوج:"))
        layout.addWidget(self.group_combo)

        # Buttons
        btn_h = QHBoxLayout()
        assign_btn = QPushButton("ربط الطلاب بالفوج")
        assign_btn.clicked.connect(self.assign_selected)
        unassign_btn = QPushButton("إلغاء انتساب الطالب المختار")
        unassign_btn.clicked.connect(self.unassign_selected)
        btn_h.addWidget(unassign_btn)
        btn_h.addWidget(assign_btn)
        layout.addLayout(btn_h)

    def load_groups(self):
        conn = get_conn()
        try:
            with conn.cursor() as c:
                c.execute("SELECT id, nom FROM groupes ORDER BY id DESC")
                rows = c.fetchall()
                self.group_combo.clear()
                for r in rows:
                    self.group_combo.addItem(r[1], r[0])
        finally:
            conn.close()

    def load_students(self):
        keyword = self.search.text().strip()
        conn = get_conn()
        try:
            with conn.cursor() as c:
                if keyword:
                    query = ("SELECT id, nom, prenom FROM etudiants "
                             "WHERE nom LIKE %s OR prenom LIKE %s ORDER BY nom")
                    c.execute(query, (f"%{keyword}%", f"%{keyword}%"))
                else:
                    c.execute("SELECT id, nom, prenom FROM etudiants ORDER BY prenom")
                rows = c.fetchall()

            self.students_list.clear()
            for r in rows:
                item = QListWidgetItem(f"{r[2]} {r[1]} (ID:{r[0]})")
                item.setData(Qt.UserRole, r[0])
                item.setCheckState(Qt.Unchecked)
                self.students_list.addItem(item)
        finally:
            conn.close()

    def assign_selected(self):
        gid = self.group_combo.currentData()
        if gid is None:
            QMessageBox.warning(self, "خطأ", "اختر فوجًا أولاً")
            return

        conn = get_conn()
        count = 0
        try:
            with conn.cursor() as c:
                for i in range(self.students_list.count()):
                    item = self.students_list.item(i)
                    if item.checkState() == Qt.Checked:
                        sid = item.data(Qt.UserRole)
                        try:
                            # MySQL: use INSERT IGNORE to skip duplicates
                            c.execute(
                                "INSERT IGNORE INTO etudiants_groupes (etudiant_id, groupe_id) VALUES (%s, %s)",
                                (sid, gid)
                            )
                            count += 1
                        except Exception:
                            pass
            conn.commit()
        finally:
            conn.close()

        QMessageBox.information(self, "تم", f"تم ربط {count} طالب/ـة بالفوج.")
        if self.refresh_students_cb:
            self.refresh_students_cb()
        if self.refresh_groups_cb:
            self.refresh_groups_cb()
        self.load_students()

    def unassign_selected(self):
        gid = self.group_combo.currentData()
        if gid is None:
            QMessageBox.warning(self, "خطأ", "اختر فوجًا أولاً")
            return

        selected_items = [self.students_list.item(i) for i in range(self.students_list.count())
                          if self.students_list.item(i).checkState() == Qt.Checked]

        if not selected_items:
            QMessageBox.warning(self, "خطأ", "اختر طالبًا واحدًا على الأقل")
            return

        conn = get_conn()
        try:
            with conn.cursor() as c:
                for item in selected_items:
                    sid = item.data(Qt.UserRole)
                    c.execute(
                        "DELETE FROM etudiants_groupes WHERE etudiant_id=%s AND groupe_id=%s",
                        (sid, gid)
                    )
            conn.commit()
        finally:
            conn.close()

        QMessageBox.information(self, "تم", f"تم إلغاء انتساب {len(selected_items)} طالب/ـة من الفوج")
        if self.refresh_students_cb:
            self.refresh_students_cb()
        if self.refresh_groups_cb:
            self.refresh_groups_cb()
        self.load_students()
