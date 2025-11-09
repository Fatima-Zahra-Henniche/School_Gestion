import mysql.connector
from datetime import date, datetime
import os
os.environ['LANG'] = 'en'

# إعدادات الاتصال بقاعدة البيانات MySQL عبر XAMPP
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',  # اتركه فارغًا إن لم تضع كلمة مرور في XAMPP
    'database': 'gestion_ecole',
}

def get_conn():
    """الاتصال بقاعدة MySQL"""
    return mysql.connector.connect(**DB_CONFIG)

def init_db():
    conn = get_conn()
    c = conn.cursor()

    # جدول الطلاب
    c.execute("""
    CREATE TABLE IF NOT EXISTS etudiants (
        id INT AUTO_INCREMENT PRIMARY KEY,
        id_etudiant VARCHAR(50) UNIQUE NOT NULL,
        nom VARCHAR(100) NOT NULL,
        prenom VARCHAR(100) NOT NULL,
        date_naissance DATE,
        niveau VARCHAR(50),
        telephone VARCHAR(50),
        email VARCHAR(100),
        adresse TEXT,
        nom_parent VARCHAR(100),
        tel_parent VARCHAR(50),
        date_inscription DATE,
        notes TEXT,
        actif BOOLEAN DEFAULT TRUE
    )
    """)

    # جدول الأفواج
    c.execute("""
    CREATE TABLE IF NOT EXISTS groupes (
        id INT AUTO_INCREMENT PRIMARY KEY,
        nom VARCHAR(100) NOT NULL UNIQUE,
        prix_seance DOUBLE NOT NULL,
        capacite_max INT DEFAULT 20,
        jour_cours VARCHAR(100),
        heure_debut VARCHAR(20),
        heure_fin VARCHAR(20),
        actif BOOLEAN DEFAULT TRUE
    )
    """)

    # جدول العلاقة بين الطلاب والأفواج
    c.execute("""
    CREATE TABLE IF NOT EXISTS etudiants_groupes (
        id INT AUTO_INCREMENT PRIMARY KEY,
        etudiant_id INT,
        groupe_id INT,
        date_inscription DATE,
        FOREIGN KEY (etudiant_id) REFERENCES etudiants(id) ON DELETE CASCADE,
        FOREIGN KEY (groupe_id) REFERENCES groupes(id) ON DELETE CASCADE,
        UNIQUE(etudiant_id, groupe_id)
    )
    """)

    # جدول الدفعات
    c.execute("""
    CREATE TABLE IF NOT EXISTS paiements (
        id INT AUTO_INCREMENT PRIMARY KEY,
        etudiant_id INT,
        montant DOUBLE NOT NULL,
        date_paiement DATE,
        type_paiement VARCHAR(50) DEFAULT 'Espèces',
        notes TEXT,
        FOREIGN KEY (etudiant_id) REFERENCES etudiants(id) ON DELETE CASCADE
    )
    """)

    # جدول الحضور
    c.execute("""
    CREATE TABLE IF NOT EXISTS presence (
        id INT AUTO_INCREMENT PRIMARY KEY,
        etudiant_id INT,
        groupe_id INT,
        date DATE,
        time_start VARCHAR(20),
        time_end VARCHAR(20),
        statut VARCHAR(50),
        montant_debite DOUBLE DEFAULT 0,
        notes TEXT,
        FOREIGN KEY (etudiant_id) REFERENCES etudiants(id) ON DELETE CASCADE,
        FOREIGN KEY (groupe_id) REFERENCES groupes(id) ON DELETE CASCADE
    )
    """)

    conn.commit()
    conn.close()


def add_payment(etudiant_id: int, montant: float):
    conn = get_conn()
    c = conn.cursor()
    today = date.today()
    
    # الحصول على الرصيد الحالي
    c.execute("SELECT balance FROM etudiants WHERE id=%s", (etudiant_id,))
    current_balance = c.fetchone()[0] or 0.0
    
    # تحديث الرصيد
    new_balance = current_balance + montant
    c.execute("UPDATE etudiants SET balance = %s WHERE id = %s", (new_balance, etudiant_id))
    
    # إضافة سجل الدفع
    c.execute(
        "INSERT INTO paiements (etudiant_id, montant, date_paiement) VALUES (%s, %s, %s)",
        (etudiant_id, montant, today)
    )
    
    conn.commit()
    conn.close()
    return new_balance


def get_balance(etudiant_id: int, conn=None):
    close_conn = False
    if conn is None:
        conn = get_conn()
        close_conn = True
    
    c = conn.cursor()
    c.execute("SELECT balance FROM etudiants WHERE id=%s", (etudiant_id,))
    result = c.fetchone()
    balance = result[0] if result else 0.0
    
    if close_conn:
        conn.close()
    
    return balance



def debit_for_presence(etudiant_id: int, groupe_id: int, prix: float, conn=None):
    """
    Enregistre la présence et débite le montant correspondant.
    Utilise la connexion donnée si elle existe, sinon en crée une nouvelle.
    """
    close_conn = False
    if conn is None:
        conn = get_conn()
        close_conn = True

    c = conn.cursor()
    today = date.today()

    c.execute("""
        INSERT INTO presence (etudiant_id, groupe_id, date, statut, montant_debite)
        VALUES (%s, %s, %s, %s, %s)
    """, (etudiant_id, groupe_id, today, "Present", prix))

    if close_conn:
        conn.commit()
        conn.close()



def get_student_payments(student_id):
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT date_paiement, montant, type_paiement, notes FROM paiements WHERE etudiant_id=%s ORDER BY date_paiement DESC", (student_id,))
    payments = c.fetchall()
    conn.close()
    return payments


def get_student_groups(student_id):
    conn = get_conn()
    c = conn.cursor()
    c.execute("""
        SELECT g.id, g.nom, g.prix_seance
        FROM groupes g
        JOIN etudiants_groupes eg ON g.id = eg.groupe_id
        WHERE eg.etudiant_id = %s AND g.actif = TRUE
    """, (student_id,))
    groups = c.fetchall()
    conn.close()
    return groups


def get_group_students(group_id):
    conn = get_conn()
    c = conn.cursor()
    c.execute("""
        SELECT e.id, e.nom, e.prenom
        FROM etudiants e
        JOIN etudiants_groupes eg ON e.id = eg.etudiant_id
        WHERE eg.groupe_id = %s AND e.actif = TRUE
    """, (group_id,))
    students = c.fetchall()
    conn.close()
    return students


def get_student_attendance(student_id):
    conn = get_conn()
    c = conn.cursor()
    c.execute("""
        SELECT p.date, g.nom, p.statut, p.montant_debite
        FROM presence p
        JOIN groupes g ON p.groupe_id = g.id
        WHERE p.etudiant_id = %s
        ORDER BY p.date DESC
    """, (student_id,))
    attendance = c.fetchall()
    conn.close()
    return attendance


def get_student_count_by_level():
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT niveau, COUNT(*) FROM etudiants WHERE actif=TRUE GROUP BY niveau")
    levels = c.fetchall()
    conn.close()
    return levels


def get_student_payment_history(student_id, date_from=None, date_to=None):
    conn = get_conn()
    c = conn.cursor()

    query = "SELECT date_paiement, montant, type_paiement, notes FROM paiements WHERE etudiant_id = %s"
    params = [student_id]

    if date_from and date_to:
        query += " AND date_paiement BETWEEN %s AND %s"
        params.extend([date_from, date_to])

    query += " ORDER BY date_paiement DESC"

    c.execute(query, params)
    payments = c.fetchall()
    conn.close()
    return payments
