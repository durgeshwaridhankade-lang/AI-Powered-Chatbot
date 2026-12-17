from pathlib import Path
import os
import re
import sqlite3
from datetime import datetime

import pdfplumber
from docx import Document
from flask import Flask, render_template, request, redirect, url_for, flash

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
DB_PATH = BASE_DIR / "resumes.db"
ALLOWED_EXTENSIONS = {"pdf", "docx"}
MAX_FILE_SIZE = 5 * 1024 * 1024

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "development-key-change-me")
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_SIZE

def get_connection():
    # SQLite works out of the box. Set DATABASE_URL and install SQLAlchemy +
    # psycopg2-binary to use PostgreSQL in a deployed/extended version.
    return sqlite3.connect(DB_PATH)

def init_db():
    with get_connection() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS candidates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                name TEXT,
                email TEXT,
                phone TEXT,
                skills TEXT,
                education TEXT,
                extracted_text TEXT,
                created_at TEXT NOT NULL
            )
        """)

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_text(path):
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        pages = []
        with pdfplumber.open(path) as pdf:
            for page in pdf.pages:
                pages.append(page.extract_text() or "")
        return "\n".join(pages)
    if suffix == ".docx":
        doc = Document(path)
        return "\n".join(p.text for p in doc.paragraphs)
    raise ValueError("Unsupported file type")

def extract_details(text):
    email_match = re.search(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", text)
    phone_match = re.search(r"(?<!\d)(?:\+?\d[\d\s().-]{8,}\d)(?!\d)", text)

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    # Heuristic: first short line that is not an email/phone is a name candidate.
    name = ""
    for line in lines[:8]:
        if len(line) <= 60 and not re.search(r"@|https?://", line, re.I) and not re.search(r"\d{5,}", line):
            if not re.search(r"\b(resume|curriculum vitae|cv)\b", line, re.I):
                name = line
                break

    skill_terms = [
        "python", "java", "c", "c++", "sql", "html", "css", "javascript",
        "flask", "django", "excel", "communication", "teamwork", "machine learning",
        "data analysis", "powerpoint", "word", "git", "linux"
    ]
    lower = text.lower()
    found_skills = sorted({skill for skill in skill_terms if re.search(
        r"(?<![a-z])" + re.escape(skill) + r"(?![a-z])", lower
    )})
    education_lines = [
        line for line in lines
        if re.search(r"\b(education|bachelor|master|b\.?sc|m\.?sc|b\.?tech|m\.?tech|12th|10th|university|college|degree)\b", line, re.I)
    ]
    return {
        "name": name,
        "email": email_match.group(0) if email_match else "",
        "phone": phone_match.group(0).strip() if phone_match else "",
        "skills": ", ".join(found_skills),
        "education": " | ".join(education_lines[:8]),
    }

@app.route("/")
def home():
    with get_connection() as con:
        con.row_factory = sqlite3.Row
        candidates = con.execute(
            "SELECT id, filename, name, email, phone, skills, education, created_at "
            "FROM candidates ORDER BY id DESC"
        ).fetchall()
    return render_template("index.html", candidates=candidates)

@app.post("/upload")
def upload():
    file = request.files.get("resume")
    if not file or not file.filename:
        flash("Please choose a PDF or DOCX resume.")
        return redirect(url_for("home"))
    if not allowed_file(file.filename):
        flash("Unsupported file. Please upload a PDF or DOCX file.")
        return redirect(url_for("home"))

    # Store under a generated filename to avoid path traversal and collisions.
    safe_name = f"{datetime.now().strftime('%Y%m%d%H%M%S%f')}.{file.filename.rsplit('.', 1)[1].lower()}"
    path = UPLOAD_DIR / safe_name
    file.save(path)

    try:
        raw_text = extract_text(path)
        details = extract_details(raw_text)
        with get_connection() as con:
            con.execute(
                """INSERT INTO candidates
                (filename, name, email, phone, skills, education, extracted_text, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (file.filename, details["name"], details["email"], details["phone"],
                 details["skills"], details["education"], raw_text,
                 datetime.now().isoformat(timespec="seconds"))
            )
        flash("Resume processed and saved successfully.")
    except Exception as exc:
        path.unlink(missing_ok=True)
        flash(f"Could not process this file: {exc}")
    return redirect(url_for("home"))

@app.get("/search")
def search():
    term = request.args.get("q", "").strip()
    with get_connection() as con:
        con.row_factory = sqlite3.Row
        rows = con.execute(
            """SELECT id, filename, name, email, phone, skills, education, created_at
            FROM candidates
            WHERE name LIKE ? OR email LIKE ? OR skills LIKE ? OR education LIKE ?
            ORDER BY id DESC""",
            tuple([f"%{term}%"] * 4)
        ).fetchall()
    return render_template("search.html", candidates=rows, term=term)

@app.errorhandler(413)
def too_large(_error):
    flash("File is too large. Maximum upload size is 5 MB.")
    return redirect(url_for("home"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
