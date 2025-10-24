from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QHBoxLayout, QLineEdit, QPushButton, QTableWidget,
    QTableWidgetItem, QMessageBox, QComboBox, QTabWidget, QTextEdit,
    QDateEdit, QFormLayout, QGroupBox, QInputDialog
)
from PyQt5.QtCore import Qt, QDate
from functools import partial
from PyQt5.QtWidgets import QDialog, QDialogButtonBox
from database import get_conn, get_balance, add_payment, get_student_groups
from receipt_printer import print_pos_receipt
from datetime import datetime


class StudentsPage(QWidget):
    def __init__(self, refresh_groups_cb=None):
        super().__init__()
        self.refresh_groups_cb = refresh_groups_cb
        self.init_ui()
        self.load_students()

    def init_ui(self):
        self.setLayoutDirection(Qt.RightToLeft)
        layout = QVBoxLayout(self)
        
        # العنوان والإحصائيات
        title_layout = QHBoxLayout()
        title = QLabel("الطلاب")
        title.setStyleSheet("font-weight:bold; font-size:16px;")
        
        # إحصائيات سريعة
        stats_layout = QHBoxLayout()
        total_students = QLabel("عدد الطلاب: 0")
        total_students.setObjectName("total_students")
        stats_layout.addWidget(total_students)
        
        title_layout.addWidget(title)
        title_layout.addLayout(stats_layout)
        layout.addLayout(title_layout)

        # تبويبات
        self.tabs = QTabWidget()
        
        # تبويب إضافة طالب
        add_tab = QWidget()
        add_layout = QVBoxLayout(add_tab)
        
        form_group = QGroupBox("معلومات الطالب")
        form_layout = QFormLayout(form_group)

        self.id_etudiant = QLineEdit()
        self.nom = QLineEdit()
        self.prenom = QLineEdit()
        self.date_naissance = QDateEdit()
        self.date_naissance.setDate(QDate(2000, 1, 1))
        self.date_naissance.setCalendarPopup(True)
        self.niveau = QComboBox()
        self.niveau.addItems(["", "الابتدائي","متوسط","الثانوي","بكالوريا","جامعي"])
        self.tel = QLineEdit()
        self.email = QLineEdit()
        self.adresse = QTextEdit()
        self.adresse.setMaximumHeight(60)
        self.nom_parent = QLineEdit()
        self.tel_parent = QLineEdit()
        self.notes = QTextEdit()
        self.notes.setMaximumHeight(60)
        
        form_layout.addRow("رقم التسجيل:", self.id_etudiant)
        form_layout.addRow("الاسم:", self.nom)
        form_layout.addRow("اللقب:", self.prenom)
        form_layout.addRow("تاريخ الميلاد:", self.date_naissance)
        form_layout.addRow("المستوى:", self.niveau)
        form_layout.addRow("الهاتف:", self.tel)
        form_layout.addRow("البريد الإلكتروني:", self.email)
        form_layout.addRow("العنوان:", self.adresse)
        form_layout.addRow("اسم ولي الأمر:", self.nom_parent)
        form_layout.addRow("هاتف ولي الأمر:", self.tel_parent)
        form_layout.addRow("ملاحظات:", self.notes)
        
        add_layout.addWidget(form_group)
        
        add_btn = QPushButton("إضافة طالب")
        add_btn.clicked.connect(self.add_student)
        add_layout.addWidget(add_btn)
        
        # تبويب قائمة الطلاب
        list_tab = QWidget()
        list_layout = QVBoxLayout(list_tab)
        
        # البحث والتصفية
        filter_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("ابحث عن طالب...")
        self.search_input.textChanged.connect(self.load_students)
        
        self.niveau_filter = QComboBox()
        self.niveau_filter.addItems(["جميع المستويات", "الابتدائي","متوسط","الثانوي","بكالوريا","جامعي"])
        self.niveau_filter.currentTextChanged.connect(self.load_students)
        
        filter_layout.addWidget(QLabel("المستوى:"))
        filter_layout.addWidget(self.niveau_filter)
        filter_layout.addWidget(self.search_input)
        
        list_layout.addLayout(filter_layout)
        
        self.table = QTableWidget()
        self.table.setColumnCount(11)  # تم التصحيح من 10 إلى 11
        self.table.setHorizontalHeaderLabels(["ID", "رقم التسجيل", "الاسم", "اللقب", "المستوى", "هاتف", "البريد", "ولي الأمر", "الأفواج", "الرصيد", "إجراءات"])

        list_layout.addWidget(self.table)

        self.tabs.addTab(add_tab, "إضافة طالب")
        self.tabs.addTab(list_tab, "قائمة الطلاب")
        
        layout.addWidget(self.tabs)

    def add_student(self):
        nom = self.nom.text().strip()
        prenom = self.prenom.text().strip()
        if not nom or not prenom:
            QMessageBox.warning(self, "خطأ", "الاسم واللقب مطلوبان")
            return
        
        conn = get_conn()
        c = conn.cursor()
        c.execute("""INSERT INTO etudiants 
                    (nom, id_etudiant, prenom, date_naissance, niveau, telephone, email, adresse, nom_parent, tel_parent, notes, date_inscription) 
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, date('now'))""",  # تم التصحيح - إضافة ? للnotes
                  (nom, self.id_etudiant.text(), prenom, self.date_naissance.date().toString("yyyy-MM-dd"), 
                   self.niveau.currentText(), self.tel.text(), self.email.text(),
                   self.adresse.toPlainText(), self.nom_parent.text(), 
                   self.tel_parent.text(), self.notes.toPlainText()))
        conn.commit()
        conn.close()
        
        # تنظيف الحقول
        for widget in [self.id_etudiant, self.nom, self.prenom, self.tel, self.email, self.adresse,
                      self.nom_parent, self.tel_parent, self.notes]:
            if isinstance(widget, QLineEdit):
                widget.clear()
            elif isinstance(widget, QTextEdit):
                widget.clear()
        
        self.load_students()
        if self.refresh_groups_cb:
            self.refresh_groups_cb()

    def load_students(self):
        search = self.search_input.text().strip()
        niveau_filter = self.niveau_filter.currentText()
        
        conn = get_conn()
        c = conn.cursor()

        query = "SELECT id, id_etudiant, nom, prenom, niveau, telephone, email, nom_parent FROM etudiants WHERE actif=1"
        params = []
        
        if search:
            query += " AND (nom LIKE ? OR prenom LIKE ? OR id_etudiant LIKE ? OR telephone LIKE ?)"
            params.extend([f"%{search}%", f"%{search}%", f"%{search}%", f"%{search}%"])
        
        if niveau_filter != "جميع المستويات":
            query += " AND niveau = ?"
            params.append(niveau_filter)
        
        query += " ORDER BY nom, prenom"
        c.execute(query, params)
        rows = c.fetchall()
        conn.close()
        
        self.table.setRowCount(0)
        
        # تحديث الإحصائيات
        total_students = len(rows)
        self.findChild(QLabel, "total_students").setText(f"عدد الطلاب: {total_students}")

        for r in rows:
            row = self.table.rowCount()
            self.table.insertRow(row)
            
            self.table.setItem(row, 0, QTableWidgetItem(str(r[0])))  # ID
            self.table.setItem(row, 1, QTableWidgetItem(r[1] or ""))  # رقم التسجيل
            self.table.setItem(row, 2, QTableWidgetItem(r[2]))  # الاسم
            self.table.setItem(row, 3, QTableWidgetItem(r[3]))  # اللقب
            self.table.setItem(row, 4, QTableWidgetItem(r[4]))  # المستوى
            self.table.setItem(row, 5, QTableWidgetItem(r[5] or ""))  # الهاتف
            self.table.setItem(row, 6, QTableWidgetItem(r[6] or ""))  # البريد
            self.table.setItem(row, 7, QTableWidgetItem(r[7] or ""))  # ولي الأمر
            
            # جلب الأفواج المنتمي إليها الطالب
            groups = get_student_groups(r[0])
            if groups:
                group_names = "، ".join([g[1] for g in groups])
            else:
                group_names = "بدون فوج"
            self.table.setItem(row, 8, QTableWidgetItem(group_names))  # الأفواج

            # الرصيد
            balance = get_balance(r[0])
            balance_item = QTableWidgetItem(f"{balance:,.2f} DA")
            if balance < 0:
                balance_item.setForeground(Qt.red)
            self.table.setItem(row, 9, balance_item)  # الرصيد
            
            # أزرار الإجراءات - تصميم محسن
            actions_widget = QWidget()
            actions_layout = QHBoxLayout(actions_widget)
            actions_layout.setContentsMargins(4, 4, 4, 4)
            actions_layout.setSpacing(4)
            
            # زر الدفع - لون أخضر
            pay_btn = QPushButton("💳 دفع")
            pay_btn.clicked.connect(partial(self.add_payment_dialog, r[0]))
            pay_btn.setStyleSheet("""
                QPushButton {
                    background-color: #28a745;
                    color: white;
                    font-weight: bold;
                    padding: 6px 10px;
                    border: none;
                    border-radius: 4px;
                    min-width: 60px;
                }
                QPushButton:hover {
                    background-color: #218838;
                }
                QPushButton:pressed {
                    background-color: #1e7e34;
                }
            """)
            pay_btn.setCursor(Qt.PointingHandCursor)

            # زر التعديل - لون أزرق
            edit_btn = QPushButton("✏️ تعديل")
            edit_btn.clicked.connect(partial(self.edit_student, r[0]))
            edit_btn.setStyleSheet("""
                QPushButton {
                    background-color: #007bff;
                    color: white;
                    font-weight: bold;
                    padding: 6px 10px;
                    border: none;
                    border-radius: 4px;
                    min-width: 60px;
                }
                QPushButton:hover {
                    background-color: #0069d9;
                }
                QPushButton:pressed {
                    background-color: #0062cc;
                }
            """)
            edit_btn.setCursor(Qt.PointingHandCursor)

            # زر الحذف - لون أحمر
            delete_btn = QPushButton("🗑️ حذف")
            delete_btn.clicked.connect(partial(self.delete_student, r[0]))
            delete_btn.setStyleSheet("""
                QPushButton {
                    background-color: #dc3545;
                    color: white;
                    font-weight: bold;
                    padding: 6px 10px;
                    border: none;
                    border-radius: 4px;
                    min-width: 60px;
                }
                QPushButton:hover {
                    background-color: #c82333;
                }
                QPushButton:pressed {
                    background-color: #bd2130;
                }
            """)
            delete_btn.setCursor(Qt.PointingHandCursor)

            # زر الطباعة - لون بنفسجي
            print_btn = QPushButton("🖨️ طباعة")
            print_btn.setStyleSheet("""
                QPushButton {
                    background-color: #6f42c1;
                    color: white;
                    font-weight: bold;
                    padding: 6px 10px;
                    border: none;
                    border-radius: 4px;
                    min-width: 60px;
                }
                QPushButton:hover {
                    background-color: #5a32a3;
                }
                QPushButton:pressed {
                    background-color: #4c2b87;
                }
            """)
            print_btn.setCursor(Qt.PointingHandCursor)
            print_btn.clicked.connect(partial(self.print_student_receipt, r[0]))

            # إضافة الأزرار إلى التخطيط
            actions_layout.addWidget(print_btn)
            actions_layout.addWidget(pay_btn)
            actions_layout.addWidget(edit_btn)
            actions_layout.addWidget(delete_btn)
            actions_layout.addStretch()  # لدفع الأزرار إلى اليمين

            self.table.setCellWidget(row, 10, actions_widget)  # الإجراءات - العمود 10
        
        # ضبط عرض الأعمدة ليكون أكثر ملاءمة
        self.table.setColumnWidth(0, 50)   # ID
        self.table.setColumnWidth(1, 100)  # رقم التسجيل
        self.table.setColumnWidth(2, 100)  # الاسم
        self.table.setColumnWidth(3, 100)  # اللقب
        self.table.setColumnWidth(4, 80)   # المستوى
        self.table.setColumnWidth(5, 100)  # الهاتف
        self.table.setColumnWidth(6, 120)  # البريد
        self.table.setColumnWidth(7, 100)  # ولي الأمر
        self.table.setColumnWidth(8, 150)  # الأفواج
        self.table.setColumnWidth(9, 100)  # الرصيد
        self.table.setColumnWidth(10, 300)  # الإجراءات (عرض أكبر للأزرار)

    def add_payment_dialog(self, student_id):
        conn = get_conn()
        c = conn.cursor()
        
        # جلب رقم التسجيل مع البيانات الأخرى
        c.execute("SELECT id_etudiant, nom, prenom FROM etudiants WHERE id=?", (student_id,))
        result = c.fetchone()
        conn.close()

        if not result:
            QMessageBox.warning(self, "خطأ", "الطالب غير موجود في قاعدة البيانات.")
            return

        id_etudiant, nom, prenom = result  # تم التصحيح هنا
        full_name = f"{prenom} {nom}"

        # الحصول على الأفواج المنتمي إليها الطالب
        groups = get_student_groups(student_id)
        if groups:
            group_names = [g[1] for g in groups]
            group_text = "، ".join(group_names)
        else:
            group_text = "بدون فوج"

        # فتح نافذة إدخال مبلغ الدفع
        montant, ok = QInputDialog.getDouble(
            self, "إضافة دفعة", f"الطالب: {full_name}\nرقم التسجيل: {id_etudiant}\nالفوج: {group_text}\n\nأدخل المبلغ:", 0.0, 0.0, 1000000, 2
        )

        if ok and montant > 0:
            add_payment(student_id, montant)

            # حساب الرصيد المتبقي
            reste = get_balance(student_id)

            # ✅ طباعة فورية على طابعة POS
            try:
                print_pos_receipt(
                    id_etudiant=id_etudiant,  # تم التصحيح هنا
                    student_name=full_name,
                    group_name=group_text,
                    amount=montant,
                    remaining=reste,
                )
            except Exception as e:
                QMessageBox.warning(self, "خطأ في الطباعة", f"تعذر الطباعة:\n{e}")

            QMessageBox.information(self, "تم", f"تم تسجيل الدفع بنجاح للطالب {full_name}.")
            self.load_students()



    def delete_student(self, student_id):
        reply = QMessageBox.question(
            self, "تأكيد الحذف", 
            "هل أنت متأكد من حذف هذا الطالب نهائيًا من النظام؟",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            conn = get_conn()
            c = conn.cursor()
            try:
                # حذف كل البيانات المرتبطة بالطالب
                c.execute("DELETE FROM etudiants_groupes WHERE etudiant_id=?", (student_id,))
                c.execute("DELETE FROM paiements WHERE etudiant_id=?", (student_id,))
                c.execute("DELETE FROM etudiants WHERE id=?", (student_id,))
                conn.commit()
            except Exception as e:
                QMessageBox.warning(self, "خطأ", f"حدث خطأ أثناء الحذف: {e}")
            finally:
                conn.close()

            # تحديث القوائم بعد الحذف
            self.load_students()
            if self.refresh_groups_cb:
                self.refresh_groups_cb()
                
            QMessageBox.information(self, "تم", "تم حذف الطالب.")


    def edit_student(self, student_id):
        # جلب بيانات الطالب من قاعدة البيانات
        conn = get_conn()
        c = conn.cursor()
        c.execute("""SELECT nom, prenom, date_naissance, niveau, telephone, email, adresse, nom_parent, tel_parent, notes 
                    FROM etudiants WHERE id=?""", (student_id,))
        row = c.fetchone()
        conn.close()

        if not row:
            QMessageBox.warning(self, "خطأ", "الطالب غير موجود.")
            return

        # إنشاء حوار التعديل
        dialog = QDialog(self)
        dialog.setWindowTitle("تعديل بيانات الطالب")
        form = QFormLayout(dialog)

        nom_edit = QLineEdit(row[0])
        prenom_edit = QLineEdit(row[1])
        date_edit = QDateEdit()
        date_edit.setCalendarPopup(True)
        try:
            y, m, d = map(int, row[2].split("-"))
            date_edit.setDate(QDate(y, m, d))
        except Exception:
            date_edit.setDate(QDate(2000, 1, 1))
        niveau_edit = QComboBox()
        niveaux = ["", "الابتدائي","متوسط","الثانوي","بكالوريا","جامعي"]
        niveau_edit.addItems(niveaux)
        if row[3] in niveaux:
            niveau_edit.setCurrentText(row[3])
        tel_edit = QLineEdit(row[4] or "")
        email_edit = QLineEdit(row[5] or "")
        adresse_edit = QTextEdit(row[6] or "")
        adresse_edit.setMaximumHeight(60)
        nom_parent_edit = QLineEdit(row[7] or "")
        tel_parent_edit = QLineEdit(row[8] or "")
        notes_edit = QTextEdit(row[9] or "")
        notes_edit.setMaximumHeight(60)

        form.addRow("الاسم:", nom_edit)
        form.addRow("اللقب:", prenom_edit)
        form.addRow("تاريخ الميلاد:", date_edit)
        form.addRow("المستوى:", niveau_edit)
        form.addRow("الهاتف:", tel_edit)
        form.addRow("البريد الإلكتروني:", email_edit)
        form.addRow("العنوان:", adresse_edit)
        form.addRow("اسم ولي الأمر:", nom_parent_edit)
        form.addRow("هاتف ولي الأمر:", tel_parent_edit)
        form.addRow("ملاحظات:", notes_edit)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)

        if dialog.exec_() == QDialog.Accepted:
            # حفظ التعديلات في القاعدة
            conn = get_conn()
            c = conn.cursor()
            c.execute("""
                UPDATE etudiants
                SET nom=?, prenom=?, date_naissance=?, niveau=?, telephone=?, email=?, adresse=?, nom_parent=?, tel_parent=?, notes=?
                WHERE id=?
            """, (
                nom_edit.text().strip(), prenom_edit.text().strip(),
                date_edit.date().toString("yyyy-MM-dd"), niveau_edit.currentText(),
                tel_edit.text().strip(), email_edit.text().strip(),
                adresse_edit.toPlainText(), nom_parent_edit.text().strip(),
                tel_parent_edit.text().strip(), notes_edit.toPlainText().strip(),
                student_id
            ))
            conn.commit()
            conn.close()

            # تحديث الواجهة والجداول المرتبطة
            self.load_students()
            if self.refresh_groups_cb:
                try:
                    self.refresh_groups_cb()
                except Exception:
                    pass

            QMessageBox.information(self, "تم", "تم حفظ التعديلات بنجاح.")


    def print_student_receipt(self, student_id):
        """طباعة إيصال يدوي مع إدخال المبلغ"""
        conn = get_conn()
        c = conn.cursor()
        c.execute("SELECT id_etudiant, nom, prenom FROM etudiants WHERE id=?", (student_id,))
        result = c.fetchone()
        conn.close()

        if not result:
            QMessageBox.warning(self, "خطأ", "الطالب غير موجود في قاعدة البيانات.")
            return

        id_etudiant, nom, prenom = result  # تم التصحيح هنا
        full_name = f"{prenom} {nom}"

        # جلب الأفواج
        groups = get_student_groups(student_id)
        if groups:
            group_names = "، ".join([g[1] for g in groups])
        else:
            group_names = "بدون فوج"

        # فتح نافذة لإدخال المبلغ المراد طباعته
        montant, ok = QInputDialog.getDouble(
            self, "إدخال المبلغ", 
            f"الطالب: {full_name}\nرقم التسجيل: {id_etudiant}\nالفوج: {group_names}\n\nأدخل المبلغ المراد طباعته:", 
            0.0, 0.0, 1000000, 2
        )

        if not ok:
            return  # تم الإلغاء

        # حساب المستحقات المتبقية (من قاعدة البيانات)
        balance = get_balance(student_id)

        try:
            # استدعاء كود الطباعة الجديد مع رقم التسجيل
            print_pos_receipt(
                id_etudiant=id_etudiant,  # تم التصحيح هنا
                student_name=full_name,
                group_name=group_names,
                amount=montant,
                remaining=balance
            )
            QMessageBox.information(self, "تم", "تم إرسال الإيصال إلى الطابعة بنجاح.")
        except Exception as e:
            QMessageBox.warning(self, "خطأ في الطباعة", f"تعذر الطباعة:\n{e}")




        
      
