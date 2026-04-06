from flask import Flask, request, send_file, render_template
import PyPDF2
import sqlite3
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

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

# ---------------- HOME ----------------
@app.route('/')
def home():
    return render_template("home.html")

# ---------------- DASHBOARD ----------------
@app.route('/dashboard')
def dashboard():
    return render_template("dashboard.html")

# ---------------- UPLOAD ----------------
@app.route('/upload')
def upload():
    return render_template("upload.html")

# ---------------- TEXT EXTRACTION ----------------
def extract_text(file):
    text = ""
    try:
        pdf = PyPDF2.PdfReader(file)
        for page in pdf.pages:
            content = page.extract_text()
            if content:
                text += content.lower()
    except:
        return ""
    return text

# ---------------- ANALYZE ----------------
@app.route('/analyze', methods=['POST'])
def analyze():

    file = request.files['file']
    sector = request.form.get("sector", "").strip().lower()

    text = extract_text(file)

    if not text:
        return render_template(
            "result.html",
            score=0,
            feedback="❌ Invalid PDF File",
            strengths=[],
            missing_skills=[],
            recommended_actions=["Upload a valid PDF"]
        )

    # ---------------- VALID SECTORS ----------------
    VALID_SECTORS = ["it", "marketing", "hr", "accounting", "engineering", "biology"]
    if sector not in VALID_SECTORS:
        sector = "it"

    # ---------------- IMPROVEMENT MAP ----------------
    improvement_tips = {
        "it": {
            "python": "Build Flask/Django projects and upload to GitHub.",
            "java": "Practice OOP and build Java applications.",
            "sql": "Learn SQL joins and database projects."
        },
        "marketing": {
            "seo": "Learn SEO tools like Google Analytics.",
            "social media": "Run Instagram/Facebook campaigns.",
            "branding": "Study brand strategy and case studies."
        },
        "hr": {
            "recruitment": "Practice interview and hiring process.",
            "training": "Develop employee training programs.",
            "employee": "Improve HR communication skills."
        },
        "accounting": {
            "excel": "Master Excel formulas and dashboards.",
            "finance": "Learn financial reporting.",
            "audit": "Study auditing standards."
        },
        "engineering": {
            "autocad": "Practice CAD drawings.",
            "design": "Work on engineering design tools.",
            "project": "Build engineering projects."
        },
        "biology": {
            "lab": "Gain lab practical experience.",
            "research": "Write research reports.",
            "analysis": "Learn biological data analysis."
        }
    }

    # ---------------- KEYWORDS ----------------
    keywords_map = {
        "it": [
            ("python", 20, "Python skill found"),
            ("java", 15, "Java skill found"),
            ("sql", 10, "SQL skill found"),
        ],
        "marketing": [
            ("seo", 20, "SEO skill found"),
            ("social media", 15, "Social media skill found"),
            ("branding", 10, "Branding skill found"),
        ],
        "hr": [
            ("recruitment", 20, "Recruitment skill found"),
            ("training", 15, "Training skill found"),
            ("employee", 10, "HR skill found"),
        ],
        "accounting": [
            ("excel", 20, "Excel skill found"),
            ("finance", 15, "Finance skill found"),
            ("audit", 10, "Audit skill found"),
        ],
        "engineering": [
            ("autocad", 20, "AutoCAD skill found"),
            ("design", 15, "Design skill found"),
            ("project", 10, "Project skill found"),
        ],
        "biology": [
            ("lab", 20, "Lab skill found"),
            ("research", 15, "Research skill found"),
            ("analysis", 10, "Analysis skill found"),
        ]
    }

    keywords = keywords_map[sector]

    # ---------------- SCORING FIX ----------------
    total_points = sum([p for _, p, _ in keywords])
    earned_points = 0

    strengths = []
    missing_skills = []
    recommended_actions = []

    for k, points, label in keywords:
        if k in text:
            earned_points += points
            strengths.append(label)
        else:
            missing_skills.append(k)
            recommended_actions.append(
                improvement_tips[sector].get(k, f"Improve {k}")
            )

    score = int((earned_points / total_points) * 100)

    # ---------------- FEEDBACK ----------------
    if score < 50:
        feedback = f"Weak {sector.upper()} Resume ❌ - Needs Major Improvements"

    elif score < 80:
        feedback = f"{sector.upper()} Resume Needs Improvement ⚠️"

    else:
        feedback = f"Excellent {sector.upper()} Resume 🔥"

    # ---------------- FINAL OUTPUT FIX (IMPORTANT) ----------------
    if score < 50:
        # FULL IMPROVEMENTS SHOW
        pass

    elif score < 80:
        missing_skills = missing_skills[:3]
        recommended_actions = recommended_actions[:3]

    else:
        missing_skills = []
        recommended_actions = ["🎉 Great job! No major improvements needed."]

    # ---------------- SAVE TO DB ----------------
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

# ---------------- DOWNLOAD ----------------
@app.route('/download/<int:score>/<feedback>')
def download(score, feedback):

    filename = "report.pdf"
    c = canvas.Canvas(filename, pagesize=letter)

    c.setFont("Helvetica-Bold", 16)
    c.drawString(100, 750, "Resume Analysis Report")

    c.setFont("Helvetica", 12)
    c.drawString(100, 700, f"Score: {score}/100")
    c.drawString(100, 680, f"Feedback: {feedback}")

    c.save()

    return send_file(filename, as_attachment=True)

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