from flask import Flask, render_template, request, redirect, session, url_for
import mysql.connector
import random, json, string
from datetime import datetime, time

app = Flask(__name__)
app.secret_key = "exam_secret_key"

# ================= DATABASE =================
import os
import mysql.connector

db = mysql.connector.connect(
    host=os.getenv("DB_HOST"),
    port=os.getenv("DB_PORT"),
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASS"),
    database=os.getenv("DB_NAME")
)
)
cursor = db.cursor(dictionary=True, buffered=True)

# ================= AUTO SAVE =================
def save_progress(usn, paper, answers, current_q):
    cursor.execute("""
        INSERT INTO exam_progress (student_usn, paper, answers, current_q)
        VALUES (%s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE answers=%s, current_q=%s
    """, (usn, paper, json.dumps(answers), current_q, json.dumps(answers), current_q))
    db.commit()

def load_progress(usn, paper):
    cursor.execute("SELECT * FROM exam_progress WHERE student_usn=%s AND paper=%s", (usn, paper))
    return cursor.fetchone()

def delete_progress(usn, paper):
    cursor.execute("DELETE FROM exam_progress WHERE student_usn=%s AND paper=%s", (usn, paper))
    db.commit()

# ================= LOGIN =================
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        usn = request.form.get("usn")
        password = request.form.get("password")
        captcha_input = request.form.get("captcha")

        if captcha_input.lower() != session.get("captcha_text", "").lower():
            return render_template("login.html", error="Invalid CAPTCHA", captcha=session.get("captcha_text"))

        cursor.execute("SELECT * FROM students WHERE usn=%s AND password=%s", (usn, password))
        student = cursor.fetchone()

        if student:
            session["student"] = student
            return redirect(url_for("dashboard"))
        else:
            return render_template("login.html", error="Invalid Credentials", captcha=session.get("captcha_text"))

    letters = string.ascii_uppercase + string.digits
    captcha_text = ''.join(random.choices(letters, k=6))
    session["captcha_text"] = captcha_text
    return render_template("login.html", captcha=captcha_text)

# ================= LOGOUT =================
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ================= DASHBOARD =================
@app.route("/dashboard")
def dashboard():
    if "student" not in session:
        return redirect(url_for("login"))

    cursor.execute("SELECT DISTINCT paper FROM questions")
    papers = cursor.fetchall()
    active_papers = []
    now = datetime.now()

    for p in papers:
        cursor.execute("SELECT * FROM exam_slots WHERE paper=%s", (p["paper"],))
        slot = cursor.fetchone()
        if slot:
            start_time = slot["start_time"]
            end_time = slot["end_time"]
            if not isinstance(start_time, time):
                start_time = (datetime.min + start_time).time()
            if not isinstance(end_time, time):
                end_time = (datetime.min + end_time).time()
            start_dt = datetime.combine(slot["exam_date"], start_time)
            end_dt = datetime.combine(slot["exam_date"], end_time)
            if start_dt <= now <= end_dt:
                active_papers.append({"name": p["paper"]})

    return render_template("dashboard.html", papers=active_papers)

# ================= INSTRUCTIONS =================
@app.route("/instructions/<paper>", methods=["GET", "POST"])
def instructions(paper):
    if "student" not in session:
        return redirect(url_for("login"))
    if request.method == "POST":
        return redirect(url_for("start_exam", paper=paper))
    return render_template("instructions.html", paper=paper)

# ================= START EXAM =================
@app.route("/start/<paper>")
def start_exam(paper):
    if "student" not in session:
        return redirect("/")

    session["paper"] = paper
    usn = session["student"]["usn"]

    # Pick 60 random questions from DB for the selected paper
    cursor.execute(
        "SELECT * FROM questions WHERE paper=%s ORDER BY RAND() LIMIT 60",
        (paper,)
    )
    questions = cursor.fetchall()

    if not questions:
        return redirect("/dashboard")  # no questions in DB

    session["questions"] = questions

    # Load saved progress if exists
    progress = load_progress(usn, paper)
    if progress:
        session["answers"] = json.loads(progress["answers"])
        session["current"] = progress["current_q"]
    else:
        session["answers"] = {}
        session["current"] = 0

    return redirect("/exam")
# ================= EXAM =================
@app.route("/exam", methods=["GET", "POST"])
def exam():
    if "student" not in session or "questions" not in session:
        return redirect(url_for("login"))

    questions = session["questions"]
    current = session.get("current", 0)
    answers = session.get("answers", {})

    if request.method == "POST":
        action = request.form.get("action")
        selected = request.form.get("option")
        qid = str(questions[current]["id"])

        if selected:
            answers[qid] = selected

        if action == "next" and current < len(questions)-1:
            current += 1
        elif action == "prev" and current > 0:
            current -= 1
        elif action and action.startswith("goto_"):
            current = int(action.split("_")[1])

        session["current"] = current
        session["answers"] = answers
        save_progress(session["student"]["usn"], session["paper"], answers, current)

    return render_template("exam.html",
                           question=questions[current],
                           current=current,
                           total=len(questions),
                           answers=answers,
                           questions=questions,
                           student=session["student"],
                           time_left=3600)

# ================= SUBMIT =================
@app.route("/submit")
def submit():
    if "student" in session and "paper" in session:
        delete_progress(session["student"]["usn"], session["paper"])
    session.clear()
    return render_template("submit_success.html")

# ================= RUN =================
if __name__ == "__main__":
    app.run(debug=True)