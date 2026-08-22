"""
Resume Analyzer - Backend
Created by Saksham

A simple Flask server that:
1. Accepts a PDF resume upload
2. Extracts the text from the PDF
3. Strictly checks the resume against things employers/ATS systems look for
4. Returns a score out of 10 + a list of missing/weak items
"""

import os
import re
from flask import Flask, request, jsonify, render_template
import pdfplumber

app = Flask(__name__)

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB limit


# ---------------------------------------------------------------------------
# TEXT EXTRACTION
# ---------------------------------------------------------------------------
def extract_text_from_pdf(pdf_path):
    """Pulls all text out of the uploaded PDF."""
    text = ""
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    return text


# ---------------------------------------------------------------------------
# ANALYSIS RULES
# Every check below maps to a fixed point value.
# All the point values add up to exactly 10.
# ---------------------------------------------------------------------------

SECTION_KEYWORDS = {
    "education": ["education", "academic", "b.tech", "bachelor", "degree", "university", "college", "cgpa", "gpa"],
    "experience": ["experience", "internship", "work history", "employment"],
    "projects": ["project", "projects"],
    "skills": ["skills", "technical skills", "technologies", "tools"],
    "certifications": ["certification", "certificate", "certified"],
    "summary": ["summary", "objective", "profile", "about me"],
    "achievements": ["achievement", "award", "honor", "accomplishment"],
}

ACTION_VERBS = [
    "developed", "built", "created", "designed", "implemented", "led", "managed",
    "improved", "increased", "decreased", "reduced", "achieved", "launched",
    "optimized", "automated", "analyzed", "engineered", "delivered", "collaborated",
    "organized", "coordinated", "solved", "trained", "mentored", "researched",
    "wrote", "programmed", "deployed", "tested", "debugged"
]

EMAIL_REGEX = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"
PHONE_REGEX = r"(\+?\d{1,3}[-.\s]?)?\(?\d{3,4}\)?[-.\s]?\d{3,4}[-.\s]?\d{3,4}"
LINKEDIN_REGEX = r"linkedin\.com/in/[A-Za-z0-9\-_/]+"
GITHUB_REGEX = r"github\.com/[A-Za-z0-9\-_/]+"
NUMBER_REGEX = r"\b\d+(\.\d+)?%?\b"


def check_section_present(text_lower, keywords):
    return any(kw in text_lower for kw in keywords)


def analyze_resume(text):
    text_lower = text.lower()
    word_count = len(text.split())

    score = 0.0
    max_score = 10.0
    missing = []
    suggestions = []
    found_good = []

    # ------------------------------------------------------------------
    # 1) CONTACT INFORMATION - 1.0 point
    #    email (0.5) + phone number (0.5)
    # ------------------------------------------------------------------
    has_email = re.search(EMAIL_REGEX, text) is not None
    has_phone = re.search(PHONE_REGEX, text) is not None

    contact_score = 0.0
    if has_email:
        contact_score += 0.5
        found_good.append("Email address found")
    else:
        missing.append("No email address found. Add a professional email at the top of your resume.")

    if has_phone:
        contact_score += 0.5
        found_good.append("Phone number found")
    else:
        missing.append("No phone number found. Recruiters need a way to contact you directly.")

    score += contact_score

    # ------------------------------------------------------------------
    # 2) PROFESSIONAL LINKS (LinkedIn / GitHub / Portfolio) - 0.5 point
    # ------------------------------------------------------------------
    has_linkedin = re.search(LINKEDIN_REGEX, text_lower) is not None
    has_github = re.search(GITHUB_REGEX, text_lower) is not None

    if has_linkedin or has_github:
        score += 0.5
        found_good.append("Professional link found (LinkedIn/GitHub)")
    else:
        missing.append("No LinkedIn or GitHub link found. Add these so recruiters can verify your work and profile.")

    # ------------------------------------------------------------------
    # 3) SUMMARY / OBJECTIVE - 0.5 point
    # ------------------------------------------------------------------
    if check_section_present(text_lower, SECTION_KEYWORDS["summary"]):
        score += 0.5
        found_good.append("Summary/Objective section found")
    else:
        missing.append("No summary or objective section. A 2-3 line summary at the top helps recruiters quickly understand who you are.")

    # ------------------------------------------------------------------
    # 4) EDUCATION SECTION - 1.0 point
    # ------------------------------------------------------------------
    if check_section_present(text_lower, SECTION_KEYWORDS["education"]):
        score += 1.0
        found_good.append("Education section found")
    else:
        missing.append("No Education section found. This is required by almost every employer.")

    # ------------------------------------------------------------------
    # 5) SKILLS SECTION - 1.5 points
    # ------------------------------------------------------------------
    if check_section_present(text_lower, SECTION_KEYWORDS["skills"]):
        score += 1.5
        found_good.append("Skills section found")
    else:
        missing.append("No dedicated Skills section found. List your technical and soft skills clearly.")

    # ------------------------------------------------------------------
    # 6) EXPERIENCE OR PROJECTS - 2.0 points
    #    (Experience 2.0, or Projects alone gives 1.5 - since actual
    #     work experience is weighted higher, but for students projects matter a lot)
    # ------------------------------------------------------------------
    has_experience = check_section_present(text_lower, SECTION_KEYWORDS["experience"])
    has_projects = check_section_present(text_lower, SECTION_KEYWORDS["projects"])

    if has_experience and has_projects:
        score += 2.0
        found_good.append("Both Experience and Projects sections found")
    elif has_experience or has_projects:
        score += 1.5
        found_good.append("Experience or Projects section found")
        if not has_experience:
            suggestions.append("You have Projects but no Experience/Internship section. Add internships or part-time work if you have any.")
        if not has_projects:
            suggestions.append("You have Experience but no Projects section. Adding personal/academic projects can strengthen your resume.")
    else:
        missing.append("No Experience or Projects section found. This is one of the most important parts of a resume.")

    # ------------------------------------------------------------------
    # 7) QUANTIFIABLE ACHIEVEMENTS (numbers/percentages) - 1.0 point
    # ------------------------------------------------------------------
    numbers_found = re.findall(NUMBER_REGEX, text)
    if len(numbers_found) >= 3:
        score += 1.0
        found_good.append("Resume contains quantifiable achievements (numbers/percentages)")
    elif len(numbers_found) >= 1:
        score += 0.5
        suggestions.append("Add more measurable results (e.g. 'improved performance by 30%', 'built app used by 100+ users').")
    else:
        missing.append("No quantifiable achievements found. Add numbers/percentages to show real impact (e.g. 'increased efficiency by 20%').")

    # ------------------------------------------------------------------
    # 8) ACTION VERBS - 1.0 point
    # ------------------------------------------------------------------
    verbs_found = [v for v in ACTION_VERBS if v in text_lower]
    if len(verbs_found) >= 5:
        score += 1.0
        found_good.append(f"Strong use of action verbs ({len(verbs_found)} found)")
    elif len(verbs_found) >= 2:
        score += 0.5
        suggestions.append("Use more strong action verbs (e.g. 'developed', 'led', 'optimized') to describe your work.")
    else:
        missing.append("Very few action verbs found. Start bullet points with strong action verbs instead of passive language.")

    # ------------------------------------------------------------------
    # 9) CERTIFICATIONS / ACHIEVEMENTS - 0.5 point
    # ------------------------------------------------------------------
    if check_section_present(text_lower, SECTION_KEYWORDS["certifications"]) or check_section_present(text_lower, SECTION_KEYWORDS["achievements"]):
        score += 0.5
        found_good.append("Certifications/Achievements section found")
    else:
        suggestions.append("Consider adding a Certifications or Achievements section if you have any relevant ones.")

    # ------------------------------------------------------------------
    # 10) LENGTH / FORMATTING CHECK - 1.0 point
    #     Resume should not be too short (looks empty) or too long (unfocused)
    # ------------------------------------------------------------------
    if 150 <= word_count <= 1000:
        score += 1.0
        found_good.append("Resume length is appropriate")
    elif word_count < 150:
        score += 0.3
        missing.append(f"Resume seems too short ({word_count} words). Add more detail about your projects, skills, and experience.")
    else:
        score += 0.5
        suggestions.append(f"Resume is quite long ({word_count} words). Try to keep it concise and focused on your most relevant information.")

    # ------------------------------------------------------------------
    # Final score, capped and rounded to 1 decimal
    # ------------------------------------------------------------------
    final_score = round(min(score, max_score), 1)

    return {
        "score": final_score,
        "max_score": 10,
        "word_count": word_count,
        "missing": missing,
        "suggestions": suggestions,
        "found_good": found_good,
    }


# ---------------------------------------------------------------------------
# ROUTES
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():
    if "resume" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["resume"]

    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    if not file.filename.lower().endswith(".pdf"):
        return jsonify({"error": "Only PDF files are allowed"}), 400

    save_path = os.path.join(app.config["UPLOAD_FOLDER"], file.filename)
    file.save(save_path)

    return jsonify({"message": "File uploaded successfully", "filename": file.filename})


@app.route("/analyze", methods=["POST"])
def analyze():
    data = request.get_json()
    if not data or "filename" not in data:
        return jsonify({"error": "No filename provided"}), 400

    filename = data["filename"]
    file_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)

    if not os.path.exists(file_path):
        return jsonify({"error": "File not found. Please upload again."}), 404

    try:
        text = extract_text_from_pdf(file_path)
    except Exception as e:
        return jsonify({"error": f"Could not read PDF: {str(e)}"}), 500

    if not text.strip():
        return jsonify({"error": "Could not extract any text from this PDF. Make sure it isn't a scanned image."}), 400

    result = analyze_resume(text)
    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
