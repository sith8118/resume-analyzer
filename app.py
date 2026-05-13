from flask import Flask, request, send_file, render_template
import PyPDF2
import sqlite3
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import io

app = Flask(__name__)

# ---------------- DB INIT ----------------
def init_db():
    conn = sqlite3.connect('resume.db')
    c = conn.cursor()

    c.execute('''
        CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            score INTEGER,
            strengths TEXT,
            feedback TEXT
        )
    ''')

    conn.commit()
    conn.close()

init_db()

# ---------------- ROUTES ----------------
@app.route('/')
def home():
    return render_template("home.html")

@app.route('/dashboard')
def dashboard():
    return render_template("dashboard.html")

@app.route('/upload')
def upload():
    return render_template("upload.html")


# ---------------- PDF TEXT EXTRACTION ----------------
def extract_text(file):
    text = ""
    try:
        file.stream.seek(0)
        pdf = PyPDF2.PdfReader(file.stream)

        for page in pdf.pages:
            content = page.extract_text()
            if content:
                text += content.lower().replace("\n", " ")

    except Exception as e:
        print("PDF ERROR:", e)
        return ""

    return text.strip()


# ---------------- ANALYZE ----------------
@app.route('/analyze', methods=['POST'])
def analyze():

    file = request.files['file']
    sector = request.form.get("sector", "").strip().lower()

    text = extract_text(file)

    if len(text) < 20:
        return render_template(
            "result.html",
            score=0,
            feedback="❌ Cannot read PDF properly (use text-based PDF)",
            strengths=[],
            missing_skills=[],
            recommended_actions=["Upload a proper PDF (not scanned image PDF)"]
        )

    VALID_SECTORS = ["it", "marketing", "hr", "accounting", "engineering", "biology"]
    if sector not in VALID_SECTORS:
        sector = "it"

    # ---------------- KEYWORDS ----------------
    keywords_map = {
        "it": [
            ("python", 15),
            ("java", 10),
            ("sql", 10),
            ("html", 5),
            ("css", 5),
            ("javascript", 10),
            ("c#", 10),
        ]
    }

    keywords = keywords_map.get(sector, keywords_map["it"])

    strengths = []
    missing_skills = []
    recommended_actions = []

    earned_points = 0
    total_points = sum([p for _, p in keywords])

    # ---------------- SKILL SCORING ----------------
    for k, points in keywords:
        if k in text:
            earned_points += points
            strengths.append(f"{k.upper()} skill detected")
        else:
            missing_skills.append(k)
            recommended_actions.append(f"Improve {k} by building projects")

    # ---------------- PROJECT RULE (NEW 🔥) ----------------
    project_count = text.count("project")

    if project_count >= 3:
        earned_points += 25
        strengths.append("Good number of projects (3+)")
    else:
        missing_skills.append("projects")
        recommended_actions.append("Add at least 3 projects (VERY IMPORTANT for IT)")
    
    # ---------------- EXPERIENCE ----------------
    if "experience" in text or "internship" in text:
        earned_points += 15
        strengths.append("Experience section found")
    else:
        recommended_actions.append("Add internship or work experience")

    # ---------------- EDUCATION ----------------
    if "education" in text or "degree" in text:
        earned_points += 10
        strengths.append("Education section found")
    else:
        recommended_actions.append("Add education details")

    # ---------------- CONTACT ----------------
    if "@" in text:
        earned_points += 5
        strengths.append("Email found")
    else:
        recommended_actions.append("Add email contact")

    # ---------------- FINAL SCORE ----------------
    max_score = total_points + 25 + 15 + 10 + 5

    score = int((earned_points / max_score) * 100)

    # ---------------- FEEDBACK ----------------
    if score < 50:
        feedback = "❌ Weak IT Resume - Improve skills & projects"
    elif score < 80:
        feedback = "⚠️ Average Resume - Needs improvement"
    else:
        feedback = "🔥 Strong IT Resume"

    # Clean output
    if score >= 80:
        missing_skills = []
        recommended_actions = ["🎉 Excellent resume! Keep going!"]
    elif score >= 50:
        missing_skills = missing_skills[:3]
        recommended_actions = recommended_actions[:3]

    # ---------------- SAVE ----------------
    conn = sqlite3.connect('resume.db')
    c = conn.cursor()
    c.execute("""
        INSERT INTO results (score, strengths, feedback)
        VALUES (?, ?, ?)
    """, (score, str(strengths), feedback))
    conn.commit()
    conn.close()

    return render_template(
        "result.html",
        score=score,
        feedback=feedback,
        strengths=strengths,
        missing_skills=missing_skills,
        recommended_actions=recommended_actions
    )


# ---------------- DOWNLOAD PDF ----------------
@app.route('/download/<int:score>/<feedback>')
def download(score, feedback):

    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)

    c.setFont("Helvetica-Bold", 16)
    c.drawString(100, 750, "Resume Analysis Report")

    c.setFont("Helvetica", 12)
    c.drawString(100, 700, f"Score: {score}/100")
    c.drawString(100, 680, f"Feedback: {feedback}")

    c.save()
    buffer.seek(0)

    return send_file(buffer, as_attachment=True, download_name="report.pdf")


# ---------------- HISTORY ----------------
@app.route('/history')
def history():
    conn = sqlite3.connect('resume.db')
    c = conn.cursor()
    c.execute("SELECT * FROM results ORDER BY id DESC")
    data = c.fetchall()
    conn.close()

    return render_template("history.html", data=data)


# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run(debug=True)