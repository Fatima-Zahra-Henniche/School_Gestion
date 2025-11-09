from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QComboBox, QListWidget, QListWidgetItem, QPushButton,
    QTableWidget, QTableWidgetItem, QMessageBox, QHBoxLayout, QDateEdit, QGroupBox, QTimeEdit
)
from PyQt5.QtCore import Qt, QDate
from database import get_conn, debit_for_presence


class PresencePage(QWidget):
    def __init__(self, refresh_students_cb=None, refresh_groups_cb=None):
        super().__init__()
        self.refresh_students_cb = refresh_students_cb
        self.refresh_groups_cb = refresh_groups_cb
        self.init_ui()

    def init_ui(self):
        self.setLayoutDirection(Qt.RightToLeft)
        layout = QVBoxLayout(self)
        title = QLabel("الحضور")
        title.setStyleSheet("font-weight:bold; font-size:16px;")
        layout.addWidget(title)

        # 🗓️ مجموعة التاريخ والوقت
        date_group = QGroupBox("تاريخ ووقت الحضور")
        date_layout = QHBoxLayout(date_group)

        self.date_select = QDateEdit()
        self.date_select.setDate(QDate.currentDate())
        self.date_select.setCalendarPopup(True)

        self.time_start = QTimeEdit()
        self.time_start.setDisplayFormat("HH:mm")
        self.time_start.setTimeRange(self.time_start.time().fromString("06:00", "HH:mm"),
                                     self.time_start.time().fromString("22:00", "HH:mm"))
        self.time_start.setTime(self.time_start.time().fromString("08:00", "HH:mm"))

        self.time_end = QTimeEdit()
        self.time_end.setDisplayFormat("HH:mm")
        self.time_end.setTimeRange(self.time_end.time().fromString("06:00", "HH:mm"),
                                   self.time_end.time().fromString("22:00", "HH:mm"))
        self.time_end.setTime(self.time_end.time().fromString("10:00", "HH:mm"))

        date_layout.addWidget(QLabel("التاريخ:"))
        date_layout.addWidget(self.date_select)
        date_layout.addSpacing(10)
        date_layout.addWidget(QLabel("من:"))
        date_layout.addWidget(self.time_start)
        date_layout.addWidget(QLabel("إلى:"))
        date_layout.addWidget(self.time_end)
        layout.addWidget(date_group)

        # مجموعة اختيار الفوج والطلاب
        group_box = QGroupBox("اختيار الفوج والطلاب")
        group_layout = QVBoxLayout(group_box)

        self.group_select = QComboBox()
        self.students_list = QListWidget()
        self.load_groups()

        self.group_select.currentIndexChanged.connect(self.load_group_students)

        btn_save = QPushButton("💾 حفظ الحضور وخصم السعر")
        btn_save.clicked.connect(self.save_presence)

        group_layout.addWidget(QLabel("الفوج:"))
        group_layout.addWidget(self.group_select)
        group_layout.addWidget(self.students_list)
        group_layout.addWidget(btn_save)
        layout.addWidget(group_box)

        # جدول التقرير
        self.report_table = QTableWidget(0, 5)
        self.report_table.setHorizontalHeaderLabels(["اللقب", "الاسم", "الحالة", "الرصيد قبل", "الرصيد بعد"])
        layout.addWidget(self.report_table)

    # ============================
    # دوال داخلية
    # ============================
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
                     WHERE eg.groupe_id=%s AND e.actif=1 ORDER BY e.nom, e.prenom""", (gid,))
        rows = c.fetchall()
        conn.close()
        for r in rows:
            item = QListWidgetItem(f"{r[1]} {r[2]} (ID:{r[0]})")
            item.setData(Qt.UserRole, r[0])
            item.setCheckState(Qt.Unchecked)
            self.students_list.addItem(item)

    def get_student_balance(self, cursor, student_id):
        cursor.execute("SELECT balance FROM etudiants WHERE id=%s", (student_id,))
        row = cursor.fetchone()
        return float(row[0]) if row and row[0] is not None else 0.0

    def save_presence(self):
        """Prepare presence records for preview before saving to DB."""
        gid = self.group_select.currentData()
        if not gid:
            QMessageBox.warning(self, "خطأ", "اختر فوجًا أولاً")
            return

        today = self.date_select.date().toString("yyyy-MM-dd")
        start_time = self.time_start.time().toString("HH:mm")
        end_time = self.time_end.time().toString("HH:mm")

        # Prepare the pending_presences list
        self.pending_presences = []
        for i in range(self.students_list.count()):
            item = self.students_list.item(i)
            sid = item.data(Qt.UserRole)
            student_name = item.text()
            checked = item.checkState() == Qt.Checked
            self.pending_presences.append({
                "student_id": sid,
                "name": student_name,
                "present": checked
            })

        # Show preview in report_table
        self.report_table.setRowCount(0)
        for p in self.pending_presences:
            row = self.report_table.rowCount()
            self.report_table.insertRow(row)
            self.report_table.setItem(row, 0, QTableWidgetItem(p["name"]))
            self.report_table.setItem(row, 2, QTableWidgetItem("حاضر" if p["present"] else "غائب"))
            self.report_table.setItem(row, 3, QTableWidgetItem("-"))  # Balance before
            self.report_table.setItem(row, 4, QTableWidgetItem("-"))  # Balance after

        self.report_table.resizeColumnsToContents()

        # Add Confirm button if it doesn't exist
        if not hasattr(self, "_confirm_btn"):
            self._confirm_btn = QPushButton("✅ تأكيد الحفظ")
            self._confirm_btn.clicked.connect(self.commit_presences)
            self.layout().addWidget(self._confirm_btn)


    def commit_presences(self):
        """Actually save the presences and update balances in DB."""
        if not hasattr(self, "pending_presences") or not self.pending_presences:
            QMessageBox.warning(self, "خطأ", "لا يوجد حضور للحفظ")
            return

        gid = self.group_select.currentData()
        today = self.date_select.date().toString("yyyy-MM-dd")
        start_time = self.time_start.time().toString("HH:mm")
        end_time = self.time_end.time().toString("HH:mm")

        conn = get_conn()
        c = conn.cursor()

        # Get session price
        c.execute("SELECT prix_seance FROM groupes WHERE id=%s", (gid,))
        row = c.fetchone()
        if not row:
            QMessageBox.warning(self, "خطأ", "سعر الحصة مفقود")
            conn.close()
            return
        prix = float(row[0])

        for p in self.pending_presences:
            sid = p["student_id"]
            # Get current balance
            before = self.get_student_balance(c, sid)
            
            if p["present"]:
                # For present students: deduct price and set status
                new_balance = before - prix
                statut = "Present"
                montant = prix
                
                # Update balance using column operation (more efficient)
                c.execute("UPDATE etudiants SET balance = balance - %s WHERE id=%s", (prix, sid))
            else:
                # For absent students: no deduction
                new_balance = before
                statut = "Absent"
                montant = 0.0
                # No need to update balance for absent students

            # Insert presence record
            c.execute("""INSERT INTO presence 
                        (etudiant_id, groupe_id, date, time_start, time_end, statut, montant_debite)
                        VALUES (%s,%s,%s,%s,%s,%s,%s)""",
                    (sid, gid, today, start_time, end_time, statut, montant))

            # Update report table with actual balances
            for row_idx in range(self.report_table.rowCount()):
                item_name = self.report_table.item(row_idx, 0).text()
                if item_name == p["name"]:
                    self.report_table.setItem(row_idx, 3, QTableWidgetItem(f"{before:.2f} DA"))
                    self.report_table.setItem(row_idx, 4, QTableWidgetItem(f"{new_balance:.2f} DA"))
                    break

        conn.commit()
        conn.close()
        QMessageBox.information(self, "تم", "تم حفظ الحضور وخصم السعر بنجاح")

        # Clear pending presences
        del self.pending_presences

        # Remove Confirm button
        if hasattr(self, "_confirm_btn"):
            self._confirm_btn.setParent(None)
            del self._confirm_btn

        # Refresh callbacks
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
