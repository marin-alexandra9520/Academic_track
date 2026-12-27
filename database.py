import sqlite3
import os
import secrets
import string
from datetime import datetime, date

DB_PATH = os.path.join(os.path.dirname(__file__), "academic_track.db")

TIPURI_LUCRARE = [
    "Licență",
    "Disertație",
    "Teză de doctorat",
    "Lucrare de grad",
    "Proiect facultate",
    "Eseu",
]

STATUSURI = [
    "Plan / Cercetare",
    "Draft",
    "Redactare",
    "Corecturi",
    "Finalizată",
]


def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db():
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS meta (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS projects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT UNIQUE NOT NULL,
        client_name TEXT NOT NULL,
        title TEXT NOT NULL,
        work_type TEXT NOT NULL,
        faculty TEXT DEFAULT '',
        deadline TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'Plan / Cercetare',
        progress INTEGER NOT NULL DEFAULT 0,
        total_price REAL NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS milestones (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id INTEGER NOT NULL,
        label TEXT NOT NULL,
        done INTEGER NOT NULL DEFAULT 0,
        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id INTEGER NOT NULL,
        amount REAL NOT NULL,
        payment_date TEXT NOT NULL,
        note TEXT DEFAULT '',
        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id INTEGER NOT NULL,
        author TEXT NOT NULL,
        message TEXT NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS reviews (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id INTEGER UNIQUE NOT NULL,
        author_name TEXT NOT NULL,
        work_type TEXT NOT NULL,
        rating INTEGER NOT NULL CHECK(rating >= 1 AND rating <= 5),
        comment TEXT NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
    )
    """)

    conn.commit()

    # Populăm datele demo DOAR prima dată când se creează baza de date.
    # După ce le ștergi, nu mai reapar!
    cur.execute("SELECT value FROM meta WHERE key = 'demo_seeded'")
    already_seeded = cur.fetchone()
    if not already_seeded:
        cur.execute("SELECT COUNT(*) FROM projects")
        if cur.fetchone()[0] == 0:
            seed_demo_data(conn)
        cur.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('demo_seeded', '1')")
        conn.commit()

    conn.close()


def seed_demo_data(conn):
    cur = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    cur.execute("""
    INSERT INTO projects (code, client_name, title, work_type, faculty, deadline, status, progress, total_price, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        "LIC-2026-01",
        "Andrei Popescu",
        "Impactul inteligenței artificiale în marketingul digital",
        "Licență",
        "Facultatea de Economie și Administrarea Afacerilor",
        "2026-06-15",
        "Redactare",
        65,
        2400.0,
        now
    ))
    p1_id = cur.lastrowid
    cur.executemany(
        "INSERT INTO milestones (project_id, label, done) VALUES (?, ?, ?)",
        [
            (p1_id, "Cuprins și plan de cercetare", 1),
            (p1_id, "Introducere", 1),
            (p1_id, "Capitolul 1 – Cadru teoretic", 1),
            (p1_id, "Capitolul 2 – Studiu de caz", 0),
            (p1_id, "Concluzii și bibliografie", 0),
        ],
    )
    cur.executemany(
        "INSERT INTO payments (project_id, amount, payment_date, note) VALUES (?, ?, ?, ?)",
        [
            (p1_id, 700.0, "2026-11-05", "Avans inițial"),
            (p1_id, 500.0, "2026-12-01", "Tranșa 2 – după Cap. 1"),
        ],
    )
    cur.executemany(
        "INSERT INTO notes (project_id, author, message, created_at) VALUES (?, ?, ?, ?)",
        [
            (p1_id, "Admin", "Am finalizat Capitolul 1 și bibliografia aferentă. Aștept feedbackul de la coordonator.", "2026-12-01 14:20"),
            (p1_id, "Client", "Profesorul a aprobat Cap. 1! Putem trece la studiul de caz cu cele 3 companii discutate.", "2026-12-03 09:45"),
        ],
    )

    cur.execute("""
    INSERT INTO projects (code, client_name, title, work_type, faculty, deadline, status, progress, total_price, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        "DIS-2026-02",
        "Elena Ionescu",
        "Managementul resurselor umane în sistemul hibrid de muncă",
        "Disertație",
        "Facultatea de Științe Economice",
        "2026-05-20",
        "Corecturi",
        90,
        3000.0,
        now
    ))
    p2_id = cur.lastrowid
    cur.executemany(
        "INSERT INTO milestones (project_id, label, done) VALUES (?, ?, ?)",
        [
            (p2_id, "Plan și metodologie", 1),
            (p2_id, "Capitolul 1 – Teorie", 1),
            (p2_id, "Capitolul 2 – Chestionar & Analiză", 1),
            (p2_id, "Concluzii și propuneri", 1),
            (p2_id, "Corecturi finale & Formatare", 0),
        ],
    )
    cur.executemany(
        "INSERT INTO payments (project_id, amount, payment_date, note) VALUES (?, ?, ?, ?)",
        [
            (p2_id, 1000.0, "2026-10-12", "Avans"),
            (p2_id, 1000.0, "2026-11-20", "Tranșa 2"),
        ],
    )
    cur.execute(
        "INSERT INTO notes (project_id, author, message, created_at) VALUES (?, ?, ?, ?)",
        (p2_id, "Admin", "Lucrarea este redactată integral. Facem ultimele ajustări de formatare APA 7.", "2026-12-10 18:10"),
    )

    cur.execute("""
    INSERT INTO projects (code, client_name, title, work_type, faculty, deadline, status, progress, total_price, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        "ESE-2026-03",
        "Maria Dumitrescu",
        "Etica utilizării datelor personale în aplicațiile mobile",
        "Eseu",
        "Facultatea de Drept",
        "2026-11-30",
        "Finalizată",
        100,
        450.0,
        now
    ))
    p3_id = cur.lastrowid
    cur.executemany(
        "INSERT INTO milestones (project_id, label, done) VALUES (?, ?, ?)",
        [
            (p3_id, "Documentare și structură", 1),
            (p3_id, "Redactare și citări", 1),
            (p3_id, "Verificare finală", 1),
        ],
    )
    cur.execute(
        "INSERT INTO payments (project_id, amount, payment_date, note) VALUES (?, ?, ?, ?)",
        (p3_id, 450.0, "2026-11-18", "Plată integrală"),
    )
    cur.execute("""
    INSERT INTO reviews (project_id, author_name, work_type, rating, comment, created_at)
    VALUES (?, ?, ?, ?, ?, ?)
    """, (
        p3_id,
        "Maria D.",
        "Eseu",
        5,
        "Colaborare excelentă! Am primit eseul înainte de termen, impecabil structurat și cu surse academice actuale. Recomand cu încredere!",
        "2026-11-30 16:00"
    ))

    conn.commit()


def generate_project_code(work_type: str) -> str:
    prefix_map = {
        "Licență": "LIC",
        "Disertație": "DIS",
        "Teză de doctorat": "DRD",
        "Lucrare de grad": "GRD",
        "Proiect facultate": "PRJ",
        "Eseu": "ESE",
    }
    prefix = prefix_map.get(work_type, "PRJ")
    year = datetime.now().year
    rand_part = "".join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(4))
    return f"{prefix}-{year}-{rand_part}"


def get_project_by_code(code: str):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM projects WHERE UPPER(code) = UPPER(?)", (code.strip(),))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None


def get_all_projects():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM projects ORDER BY id DESC")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def get_project_details(project_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM projects WHERE id = ?", (project_id,))
    project = cur.fetchone()
    if not project:
        conn.close()
        return None
    cur.execute("SELECT * FROM milestones WHERE project_id = ? ORDER BY id ASC", (project_id,))
    milestones = [dict(r) for r in cur.fetchall()]
    cur.execute("SELECT * FROM payments WHERE project_id = ? ORDER BY payment_date DESC, id DESC", (project_id,))
    payments = [dict(r) for r in cur.fetchall()]
    cur.execute("SELECT * FROM notes WHERE project_id = ? ORDER BY id DESC", (project_id,))
    notes = [dict(r) for r in cur.fetchall()]
    cur.execute("SELECT * FROM reviews WHERE project_id = ?", (project_id,))
    review = cur.fetchone()
    conn.close()
    total_paid = sum(p["amount"] for p in payments)
    return {
        "project": dict(project),
        "milestones": milestones,
        "payments": payments,
        "notes": notes,
        "review": dict(review) if review else None,
        "total_paid": total_paid,
        "remaining": max(0.0, float(project["total_price"]) - total_paid),
    }


def create_project(client_name, title, work_type, faculty, deadline, total_price, initial_deposit=0.0, default_milestones=None, progress=0):
    conn = get_conn()
    cur = conn.cursor()
    code = generate_project_code(work_type)
    while True:
        cur.execute("SELECT 1 FROM projects WHERE code = ?", (code,))
        if not cur.fetchone():
            break
        code = generate_project_code(work_type)

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    cur.execute("""
    INSERT INTO projects (code, client_name, title, work_type, faculty, deadline, status, progress, total_price, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (code, client_name.strip(), title.strip(), work_type, faculty.strip(), str(deadline), "Plan / Cercetare", int(progress), float(total_price), now))
    pid = cur.lastrowid

    if initial_deposit and float(initial_deposit) > 0:
        cur.execute(
            "INSERT INTO payments (project_id, amount, payment_date, note) VALUES (?, ?, ?, ?)",
            (pid, float(initial_deposit), date.today().isoformat(), "Avans inițial"),
        )

    if default_milestones:
        cur.executemany(
            "INSERT INTO milestones (project_id, label, done) VALUES (?, ?, 0)",
            [(pid, m.strip()) for m in default_milestones if m.strip()],
        )

    conn.commit()
    conn.close()
    return pid, code


def update_project_status_progress(project_id, status, progress, total_price, deadline):
    conn = get_conn()
    conn.execute(
        "UPDATE projects SET status = ?, progress = ?, total_price = ?, deadline = ? WHERE id = ?",
        (status, int(progress), float(total_price), str(deadline), project_id),
    )
    conn.commit()
    conn.close()


def replace_milestones(project_id, labels):
    conn = get_conn()
    conn.execute("DELETE FROM milestones WHERE project_id = ?", (project_id,))
    conn.executemany(
        "INSERT INTO milestones (project_id, label, done) VALUES (?, ?, 0)",
        [(project_id, lbl.strip()) for lbl in labels if lbl.strip()],
    )
    conn.commit()
    conn.close()


def toggle_milestone(milestone_id, done):
    conn = get_conn()
    conn.execute("UPDATE milestones SET done = ? WHERE id = ?", (1 if done else 0, milestone_id))
    conn.commit()
    conn.close()


def add_milestone(project_id, label):
    conn = get_conn()
    conn.execute("INSERT INTO milestones (project_id, label, done) VALUES (?, ?, 0)", (project_id, label.strip()))
    conn.commit()
    conn.close()


def add_payment(project_id, amount, payment_date, note):
    conn = get_conn()
    conn.execute(
        "INSERT INTO payments (project_id, amount, payment_date, note) VALUES (?, ?, ?, ?)",
        (project_id, float(amount), str(payment_date), note.strip()),
    )
    conn.commit()
    conn.close()


def add_note(project_id, author, message):
    conn = get_conn()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    conn.execute(
        "INSERT INTO notes (project_id, author, message, created_at) VALUES (?, ?, ?, ?)",
        (project_id, author, message.strip(), now),
    )
    conn.commit()
    conn.close()


def add_review(project_id, author_name, work_type, rating, comment):
    conn = get_conn()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    conn.execute("""
    INSERT OR REPLACE INTO reviews (project_id, author_name, work_type, rating, comment, created_at)
    VALUES (?, ?, ?, ?, ?, ?)
    """, (project_id, author_name.strip(), work_type, int(rating), comment.strip(), now))
    conn.commit()
    conn.close()


def get_all_reviews():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM reviews ORDER BY id DESC")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def delete_project(project_id):
    conn = get_conn()
    conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
    conn.commit()
    conn.close()
