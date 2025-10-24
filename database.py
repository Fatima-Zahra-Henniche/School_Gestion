import sqlite3
from datetime import date, datetime

DB = "gestion_ecole.db"

def get_conn():
    return sqlite3.connect(DB)

def init_db():
    conn = get_conn()
    c = conn.cursor()
    
    # جدول الطلاب
    c.execute("""
    CREATE TABLE IF NOT EXISTS etudiants (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        id_etudiant TEXT UNIQUE NOT NULL,
        nom TEXT NOT NULL,
        prenom TEXT NOT NULL,
        date_naissance TEXT,
        niveau TEXT,
        telephone TEXT,
        email TEXT,
        adresse TEXT,
        nom_parent TEXT,
        tel_parent TEXT,
        date_inscription TEXT,
        notes TEXT,
        actif BOOLEAN DEFAULT 1
    )
    """)
    
    # جدول الأفواج
    c.execute("""
    CREATE TABLE IF NOT EXISTS groupes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nom TEXT NOT NULL UNIQUE,
        prix_seance REAL NOT NULL,
        capacite_max INTEGER DEFAULT 20,
        jour_cours TEXT,
        heure_debut TEXT,
        heure_fin TEXT,
        actif BOOLEAN DEFAULT 1
    )
    """)
    
    # جدول الربط many-to-many
    c.execute("""
    CREATE TABLE IF NOT EXISTS etudiants_groupes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        etudiant_id INTEGER,
        groupe_id INTEGER,
        date_inscription TEXT,
        FOREIGN KEY(etudiant_id) REFERENCES etudiants(id),
        FOREIGN KEY(groupe_id) REFERENCES groupes(id),
        UNIQUE(etudiant_id, groupe_id)
    )
    """)
    
    # جدول الدفعات (مبسط)
    c.execute("""
    CREATE TABLE IF NOT EXISTS paiements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        etudiant_id INTEGER,
        montant REAL NOT NULL,
        date_paiement TEXT,
        type_paiement TEXT DEFAULT 'Espèces',
        notes TEXT,
        FOREIGN KEY(etudiant_id) REFERENCES etudiants(id)
    )
    """)
    
    # جدول الحضور
    c.execute("""
    CREATE TABLE IF NOT EXISTS presence (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        etudiant_id INTEGER,
        groupe_id INTEGER,
        date TEXT,
        statut TEXT,
        montant_debite REAL DEFAULT 0,
        notes TEXT,
        FOREIGN KEY(etudiant_id) REFERENCES etudiants(id),
        FOREIGN KEY(groupe_id) REFERENCES groupes(id)
    )
    """)
    
    conn.commit()
    conn.close()

def add_payment(etudiant_id:int, montant:float):
    conn = get_conn()
    c = conn.cursor()
    today = date.today().isoformat()
    c.execute("INSERT INTO paiements (etudiant_id, montant, date_paiement) VALUES (?, ?, ?)", 
              (etudiant_id, montant, today))
    conn.commit()
    conn.close()

def get_balance(etudiant_id: int, conn=None):
    close_conn = False
    if conn is None:
        conn = get_conn()
        close_conn = True

    c = conn.cursor()
    
    # مجموع المدفوعات
    c.execute("SELECT SUM(montant) FROM paiements WHERE etudiant_id=?", (etudiant_id,))
    total_payments = c.fetchone()[0] or 0.0
    
    # مجموع المبالغ المخصومة للحضور
    c.execute("SELECT SUM(montant_debite) FROM presence WHERE etudiant_id=?", (etudiant_id,))
    total_debited = c.fetchone()[0] or 0.0

    if close_conn:
        conn.close()
    
    return total_payments - total_debited


def debit_for_presence(etudiant_id: int, groupe_id: int, prix: float, conn=None):
    close_conn = False
    if conn is None:
        conn = get_conn()
        close_conn = True

    c = conn.cursor()
    today = date.today().isoformat()

    # تسجيل الحضور وخصم المبلغ
    c.execute("INSERT INTO presence (etudiant_id, groupe_id, date, statut, montant_debite) VALUES (?, ?, ?, ?, ?)",
              (etudiant_id, groupe_id, today, "Present", prix))

    new_balance = get_balance(etudiant_id, conn)

    if close_conn:
        conn.commit()
        conn.close()

    return new_balance


# def get_total_payments():
#     conn = get_conn()
#     c = conn.cursor()
#     c.execute("SELECT SUM(montant) FROM paiements")
#     total = c.fetchone()[0] or 0.0
#     conn.close()
#     return total

def get_student_payments(student_id):
    """الحصول على سجل مدفوعات الطالب"""
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT date_paiement, montant, type_paiement, notes FROM paiements WHERE etudiant_id = ? ORDER BY date_paiement DESC", (student_id,))
    payments = c.fetchall()
    conn.close()
    return payments

def get_student_groups(student_id):
    """الحصول على الأفواج التي ينتمي إليها الطالب"""
    conn = get_conn()
    c = conn.cursor()
    c.execute("""SELECT g.id, g.nom, g.prix_seance 
                 FROM groupes g 
                 JOIN etudiants_groupes eg ON g.id = eg.groupe_id 
                 WHERE eg.etudiant_id = ? AND g.actif = 1""", (student_id,))
    groups = c.fetchall()
    conn.close()
    return groups

def get_group_students(group_id):
    """الحصول على الطلاب المنتمين لفوج معين"""
    conn = get_conn()
    c = conn.cursor()
    c.execute("""SELECT e.id, e.nom, e.prenom 
                 FROM etudiants e 
                 JOIN etudiants_groupes eg ON e.id = eg.etudiant_id 
                 WHERE eg.groupe_id = ? AND e.actif = 1""", (group_id,))
    students = c.fetchall()
    conn.close()
    return students

def get_student_attendance(student_id):
    """الحصول على سجل حضور الطالب"""
    conn = get_conn()
    c = conn.cursor()
    c.execute("""SELECT p.date, g.nom, p.statut, p.montant_debite 
                 FROM presence p 
                 JOIN groupes g ON p.groupe_id = g.id 
                 WHERE p.etudiant_id = ? 
                 ORDER BY p.date DESC""", (student_id,))
    attendance = c.fetchall()
    conn.close()
    return attendance

def get_student_count_by_level():
    """عدد الطلاب حسب المستوى"""
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT niveau, COUNT(*) FROM etudiants WHERE actif=1 GROUP BY niveau")
    levels = c.fetchall()
    conn.close()
    return levels

def get_student_payment_history(student_id, date_from=None, date_to=None):
    """الحصول على سجل مدفوعات الطالب مع إمكانية التصفية بالتاريخ"""
    conn = get_conn()
    c = conn.cursor()
    
    query = "SELECT date_paiement, montant, type_paiement, notes FROM paiements WHERE etudiant_id = ?"
    params = [student_id]
    
    if date_from and date_to:
        query += " AND date_paiement BETWEEN ? AND ?"
        params.extend([date_from, date_to])
    
    query += " ORDER BY date_paiement DESC"
    
    c.execute(query, params)
    payments = c.fetchall()
    conn.close()
    return payments