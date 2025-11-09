from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QComboBox, QDateEdit, QGroupBox, QTabWidget, QLineEdit, QCheckBox,QMenu, QAction, QMessageBox
)
from PyQt5.QtCore import Qt, QDate, QTimer
from database import get_conn


class ReportsPage(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()
        self.load_reports()

    def init_ui(self):
        self.setLayoutDirection(Qt.RightToLeft)
        layout = QVBoxLayout(self)

        # 🔍 مربع البحث عن طالب
        search_group = QGroupBox("بحث عن طالب")
        search_layout = QHBoxLayout(search_group)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("اكتب اسم الطالب أو اللقب أو رقم التسجيل...")
        self.search_input.textChanged.connect(self.on_search_text_changed)

        self.exact_match_checkbox = QCheckBox("بحث متطابق")
        self.exact_match_checkbox.stateChanged.connect(self.on_search_text_changed)

        search_layout.addWidget(self.search_input)
        search_layout.addWidget(self.exact_match_checkbox)
        
        layout.addWidget(search_group)

        # 🧾 العنوان
        title = QLabel("التقارير والإحصائيات")
        title.setStyleSheet("font-weight:bold; font-size:16px;")
        layout.addWidget(title)

        # 📅 فلاتر التاريخ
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
        filter_layout.addWidget(QLabel("إلى التاريخ:"))
        filter_layout.addWidget(self.date_to)
        filter_layout.addWidget(QLabel("من التاريخ:"))
        filter_layout.addWidget(self.date_from)

        layout.addWidget(filter_group)

        # 🗂️ التبويبات
        self.tabs = QTabWidget()

        # تقرير الحضور
        self.attendance_table = QTableWidget()
        self.attendance_table.setAlternatingRowColors(True)
        self.attendance_table.setColumnCount(9)
        self.attendance_table.setHorizontalHeaderLabels([
            "التاريخ", "الفوج", "رقم التسجيل", "الطالب",
            "من", "إلى", "الحالة", "المبلغ المخصوم", "ملاحظات"
        ])
        self.attendance_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.attendance_table.customContextMenuRequested.connect(self.show_status_menu)

        attendance_tab = QWidget()
        attendance_layout = QVBoxLayout(attendance_tab)
        attendance_layout.addWidget(QLabel("تقرير الحضور والغياب للطلاب"))
        attendance_layout.addWidget(self.attendance_table)

        
        # تقرير المدفوعات
        self.payments_table = QTableWidget()
        self.payments_table.setAlternatingRowColors(True)
        self.payments_table.setColumnCount(6)
        self.payments_table.setHorizontalHeaderLabels([
            "التاريخ", "رقم التسجيل", "الطالب", "المبلغ", "نوع الدفع", "ملاحظات"
        ])

        payments_tab = QWidget()
        payments_layout = QVBoxLayout(payments_tab)
        payments_layout.addWidget(QLabel("تقرير المدفوعات والرصيد"))
        payments_layout.addWidget(self.payments_table)

        # تقرير الطلاب
        self.students_table = QTableWidget()
        self.students_table.setAlternatingRowColors(True)
        self.students_table.setColumnCount(7)
        self.students_table.setHorizontalHeaderLabels([
            "رقم التسجيل",  "اللقب","الاسم", "المستوى",
            "تاريخ التسجيل", "عدد الأفواج", "الرصيد"
        ])

        students_tab = QWidget()
        students_layout = QVBoxLayout(students_tab)
        students_layout.addWidget(QLabel("تقرير الطلاب والأفواج"))
        students_layout.addWidget(self.students_table)

        # إضافة التبويبات
        self.tabs.addTab(attendance_tab, "تقرير الحضور")
        self.tabs.addTab(payments_tab, "تقرير المدفوعات")
        self.tabs.addTab(students_tab, "تقرير الطلاب")
        layout.addWidget(self.tabs)

        # تايمر للبحث التلقائي
        self.search_timer = QTimer()
        self.search_timer.setSingleShot(True)
        self.search_timer.timeout.connect(self.search_student_reports)

    def on_search_text_changed(self):
        """بدء البحث التلقائي بعد توقف المستخدم عن الكتابة"""
        self.search_timer.start(500)

    # =================================================================
    # تحميل التقارير العامة
    # =================================================================
    def load_reports(self):
        date_from = self.date_from.date().toString("yyyy-MM-dd")
        date_to = self.date_to.date().toString("yyyy-MM-dd")

        conn = get_conn()
        c = conn.cursor()

        # تقرير الحضور
        c.execute("""
        SELECT p.date, g.nom, e.id_etudiant, CONCAT(e.prenom, ' ', e.nom),
               p.time_start, p.time_end, p.statut, p.montant_debite, p.notes
        FROM presence p 
        JOIN etudiants e ON p.etudiant_id = e.id 
        JOIN groupes g ON p.groupe_id = g.id 
        WHERE p.date BETWEEN %s AND %s
        ORDER BY p.date DESC, p.time_start
        """, (date_from, date_to))
        attendance_data = c.fetchall()
        self.fill_table(self.attendance_table, attendance_data, status_col=6)

        # تقرير المدفوعات
        c.execute("""
        SELECT p.date_paiement, e.id_etudiant, CONCAT(e.prenom, ' ', e.nom),
               p.montant, p.type_paiement, p.notes 
        FROM paiements p 
        JOIN etudiants e ON p.etudiant_id = e.id 
        WHERE p.date_paiement BETWEEN %s AND %s
        ORDER BY p.date_paiement DESC
        """, (date_from, date_to))
        payments_data = c.fetchall()
        self.fill_table(self.payments_table, payments_data)

        # تقرير الطلاب
        c.execute("""
        SELECT e.id_etudiant, e.prenom, e.nom, e.niveau, e.date_inscription, 
               COUNT(DISTINCT eg.groupe_id), 
               COALESCE((SELECT SUM(montant) FROM paiements WHERE etudiant_id = e.id), 0)
             - COALESCE((SELECT SUM(montant_debite) FROM presence WHERE etudiant_id = e.id), 0)
               AS balance
        FROM etudiants e 
        LEFT JOIN etudiants_groupes eg ON e.id = eg.etudiant_id 
        WHERE e.actif = 1
        GROUP BY e.id 
        ORDER BY e.date_inscription DESC
        """)
        students_data = c.fetchall()
        self.fill_table(self.students_table, students_data, balance_col=6)

        conn.close()
        self.update_tab_titles(attendance_data, payments_data, students_data)

    # =================================================================
    # البحث حسب الكلمة المفتاحية - IMPROVED LIKE StudentsPage
    # =================================================================
    def search_student_reports(self):
        search_text = self.search_input.text().strip()
        date_from = self.date_from.date().toString("yyyy-MM-dd")
        date_to = self.date_to.date().toString("yyyy-MM-dd")
        exact_match = self.exact_match_checkbox.isChecked()

        conn = get_conn()
        c = conn.cursor()

        if not search_text:
            self.load_reports()
            return

        # بناء استعلام البحث بنفس منطق StudentsPage
        query_conditions = []
        params = []

        if search_text:
            words = search_text.split()
            operator = "=" if exact_match else "LIKE"

            # تحضير القيمة حسب النمط المطلوب
            def pattern(value):
                return value if exact_match else f"%{value}%"

            # مجموعة الشروط الممكنة
            conditions = []

            # ---- 1️⃣ البحث المباشر برقم التسجيل ----
            conditions.append(f"e.id_etudiant {operator} %s")
            params.append(pattern(search_text))

            # ---- 2️⃣ البحث على الاسم واللقب منفردين ----
            conditions.append(f"e.nom {operator} %s")
            conditions.append(f"e.prenom {operator} %s")
            params.extend([pattern(search_text), pattern(search_text)])

            # ---- 3️⃣ البحث على تركيبات الاسم+اللقب / اللقب+الاسم ----
            conditions.append(f"CONCAT(e.nom, ' ', e.prenom) {operator} %s")
            conditions.append(f"CONCAT(e.prenom, ' ', e.nom) {operator} %s")
            params.extend([pattern(search_text), pattern(search_text)])

            # ---- 4️⃣ البحث مع تاريخ الميلاد ----
            conditions.append(f"CONCAT(e.nom, ' ', e.prenom, ' ', e.date_naissance) {operator} %s")
            conditions.append(f"CONCAT(e.prenom, ' ', e.nom, ' ', e.date_naissance) {operator} %s")
            conditions.append(f"CONCAT(e.nom, ' ', e.date_naissance) {operator} %s")
            conditions.append(f"CONCAT(e.prenom, ' ', e.date_naissance) {operator} %s")
            params.extend([pattern(search_text)] * 4)

            # ---- 5️⃣ إذا كانت هناك كلمات متعددة، إنشاء تركيبات ذكية ----
            if len(words) >= 2:
                # اسم + لقب
                conditions.append(f"CONCAT(e.nom, ' ', e.prenom) {operator} %s")
                conditions.append(f"CONCAT(e.prenom, ' ', e.nom) {operator} %s")
                params.extend([pattern(" ".join(words)), pattern(" ".join(words))])

            if len(words) >= 3:
                # اسم + لقب + تاريخ أو متغيرات
                conditions.append(f"CONCAT(e.nom, ' ', e.prenom, ' ', e.date_naissance) {operator} %s")
                conditions.append(f"CONCAT(e.prenom, ' ', e.nom, ' ', e.date_naissance) {operator} %s")
                params.extend([pattern(" ".join(words)), pattern(" ".join(words))])

            query_conditions = ["(" + " OR ".join(conditions) + ")"]

        # ===================== تقرير الحضور =====================
        attendance_query = f"""
            SELECT p.date, g.nom, e.id_etudiant, CONCAT(e.prenom, ' ', e.nom),
                p.time_start, p.time_end, p.statut, p.montant_debite, p.notes
            FROM presence p 
            JOIN etudiants e ON p.etudiant_id = e.id 
            JOIN groupes g ON p.groupe_id = g.id 
            WHERE {" AND ".join(query_conditions)} AND p.date BETWEEN %s AND %s
            ORDER BY p.date DESC, p.time_start
        """
        c.execute(attendance_query, (*params, date_from, date_to))
        attendance_data = c.fetchall()
        self.fill_table(self.attendance_table, attendance_data, status_col=6)

        # ===================== تقرير المدفوعات =====================
        payments_query = f"""
            SELECT p.date_paiement, e.id_etudiant, CONCAT(e.prenom, ' ', e.nom),
                p.montant, p.type_paiement, p.notes 
            FROM paiements p 
            JOIN etudiants e ON p.etudiant_id = e.id 
            WHERE {" AND ".join(query_conditions)} AND p.date_paiement BETWEEN %s AND %s
            ORDER BY p.date_paiement DESC
        """
        c.execute(payments_query, (*params, date_from, date_to))
        payments_data = c.fetchall()
        self.fill_table(self.payments_table, payments_data)

        # ===================== تقرير الطلاب =====================
        students_query = f"""
            SELECT e.id_etudiant, e.prenom, e.nom, e.niveau, e.date_inscription,
                COUNT(DISTINCT eg.groupe_id),
                COALESCE((SELECT SUM(montant) FROM paiements WHERE etudiant_id = e.id), 0)
                - COALESCE((SELECT SUM(montant_debite) FROM presence WHERE etudiant_id = e.id), 0)
                AS balance
            FROM etudiants e 
            LEFT JOIN etudiants_groupes eg ON e.id = eg.etudiant_id 
            WHERE e.actif = 1 AND {" AND ".join(query_conditions)}
            GROUP BY e.id 
            ORDER BY e.date_inscription DESC
        """
        c.execute(students_query, (*params,))
        students_data = c.fetchall()
        self.fill_table(self.students_table, students_data, balance_col=6)

        conn.close()
        self.update_tab_titles(attendance_data, payments_data, students_data)

    # =================================================================
    # وظائف مساعدة
    # =================================================================
    def fill_table(self, table, data, status_col=None, balance_col=None):
        """ملء أي جدول بالبيانات"""
        table.setRowCount(0)
        for row_data in data:
            row = table.rowCount()
            table.insertRow(row)
            for col, value in enumerate(row_data):
                item = QTableWidgetItem(str(value) if value is not None else "")
                if status_col is not None and col == status_col:
                    if value == "Present":
                        item.setForeground(Qt.darkGreen)
                    elif value == "Absent":
                        item.setForeground(Qt.red)
                if balance_col is not None and col == balance_col and float(value) < 0:
                    item.setForeground(Qt.red)
                item.setTextAlignment(Qt.AlignCenter)
                table.setItem(row, col, item)
        table.resizeColumnsToContents()

    def update_tab_titles(self, attendance, payments, students):
        """تحديث العناوين بعدد السجلات"""
        self.tabs.setTabText(0, f"تقرير الحضور ({len(attendance)})")
        self.tabs.setTabText(1, f"تقرير المدفوعات ({len(payments)})")
        self.tabs.setTabText(2, f"تقرير الطلاب ({len(students)})")

    # -----------------------------
    # Right-click menu for status edit
    # -----------------------------
    def show_status_menu(self, pos):
        row = self.attendance_table.currentRow()
        if row < 0:
            return

        current_status = self.attendance_table.item(row, 6).text()
        menu = QMenu(self)
        if current_status == "Absent":
            mark_present = QAction("تعديل إلى حاضر", self)
            menu.addAction(mark_present)
        else:
            mark_absent = QAction("تعديل إلى غائب", self)
            menu.addAction(mark_absent)

        action = menu.exec_(self.attendance_table.viewport().mapToGlobal(pos))
        if not action:
            return

        # Get student id, date, group, start and end times
        student_id = self.attendance_table.item(row, 2).text()
        date = self.attendance_table.item(row, 0).text()
        group_name = self.attendance_table.item(row, 1).text()
        time_start = self.attendance_table.item(row, 4).text()
        time_end = self.attendance_table.item(row, 5).text()

        conn = get_conn()
        c = conn.cursor()

        # Get group id and price
        c.execute("SELECT id, prix_seance FROM groupes WHERE nom=%s", (group_name,))
        row_group = c.fetchone()
        if not row_group:
            QMessageBox.warning(self, "خطأ", "الفوج غير موجود")
            conn.close()
            return
        group_id, prix = row_group

        # Update presence for the exact session
        if action.text() == "تعديل إلى حاضر":
            c.execute("""
                UPDATE presence 
                SET statut='Present', montant_debite=%s
                WHERE etudiant_id=(SELECT id FROM etudiants WHERE id_etudiant=%s)
                AND date=%s
                AND groupe_id=%s
                AND time_start=%s
                AND time_end=%s
            """, (prix, student_id, date, group_id, time_start, time_end))
            new_status = "Present"
            new_debit = prix
        else:
            c.execute("""
                UPDATE presence 
                SET statut='Absent', montant_debite=0
                WHERE etudiant_id=(SELECT id FROM etudiants WHERE id_etudiant=%s)
                AND date=%s
                AND groupe_id=%s
                AND time_start=%s
                AND time_end=%s
            """, (student_id, date, group_id, time_start, time_end))
            new_status = "Absent"
            new_debit = 0

        # Update student's balance
        c.execute("""
            UPDATE etudiants e
            SET e.balance = COALESCE((SELECT SUM(montant) FROM paiements WHERE etudiant_id=e.id), 0)
                            - COALESCE((SELECT SUM(montant_debite) FROM presence WHERE etudiant_id=e.id), 0)
            WHERE e.id_etudiant=%s
        """, (student_id,))

        conn.commit()
        conn.close()

        # Update only the affected row in the table
        self.attendance_table.item(row, 6).setText(new_status)
        self.attendance_table.item(row, 7).setText(str(new_debit))
        if new_status == "Present":
            self.attendance_table.item(row, 6).setForeground(Qt.darkGreen)
        else:
            self.attendance_table.item(row, 6).setForeground(Qt.red)
        self.attendance_table.item(row, 7).setForeground(Qt.red if new_debit < 0 else Qt.black)

        # Update the student's balance in the students table
        # Find row by student_id
        for r in range(self.students_table.rowCount()):
            if self.students_table.item(r, 0).text() == student_id:
                conn = get_conn()
                c = conn.cursor()
                c.execute("""
                    SELECT COALESCE((SELECT SUM(montant) FROM paiements WHERE etudiant_id=e.id), 0)
                        - COALESCE((SELECT SUM(montant_debite) FROM presence WHERE etudiant_id=e.id), 0)
                    FROM etudiants e WHERE e.id_etudiant=%s
                """, (student_id,))
                balance = c.fetchone()[0]
                conn.close()
                self.students_table.item(r, 6).setText(str(balance))
                self.students_table.item(r, 6).setForeground(Qt.red if balance < 0 else Qt.black)
                break

        QMessageBox.information(self, "تم التعديل", f"تم تعديل الحالة إلى {new_status}")
