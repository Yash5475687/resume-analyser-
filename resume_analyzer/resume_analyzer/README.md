# Resume Analyzer

A simple website that lets you upload a resume (PDF) and get a strict score out of 10, along with a list of what's missing and suggestions to improve it.

Created by Saksham.

## Project structure
```
resume_analyzer/
├── app.py                # Flask backend (PDF reading + scoring logic)
├── requirements.txt      # Python dependencies
├── templates/
│   └── index.html        # Frontend page
├── static/
│   ├── style.css         # Styling
│   └── script.js         # Frontend logic (upload + analyze buttons)
└── uploads/               # Uploaded PDFs get saved here (auto-created)
```

## How to run this in VS Code

1. **Open the folder in VS Code**
   - File → Open Folder → select the `resume_analyzer` folder.

2. **Open a terminal in VS Code**
   - Terminal → New Terminal

3. **(Recommended) Create a virtual environment**
   ```bash
   python -m venv venv
   ```
   Activate it:
   - Windows: `venv\Scripts\activate`
   - Mac/Linux: `source venv/bin/activate`

4. **Install the dependencies**
   ```bash
   pip install -r requirements.txt
   ```

5. **Run the app**
   ```bash
   python app.py
   ```

6. **Open the website**
   - Go to `http://127.0.0.1:5000` in your browser.

7. **Use it**
   - Click "Choose PDF file" and select your resume.
   - Click "Upload PDF".
   - Click "Analyze".
   - You'll see your score out of 10, what's working, what's missing, and suggestions to improve.

## How the scoring works

The score is out of 10 points, split across these checks:

| Check | Points |
|---|---|
| Email address | 0.5 |
| Phone number | 0.5 |
| LinkedIn / GitHub link | 0.5 |
| Summary / Objective section | 0.5 |
| Education section | 1.0 |
| Skills section | 1.5 |
| Experience and/or Projects section | up to 2.0 |
| Quantifiable achievements (numbers/%) | up to 1.0 |
| Action verbs (developed, led, built, etc.) | up to 1.0 |
| Certifications / Achievements | 0.5 |
| Resume length (not too short/long) | up to 1.0 |

If something is missing entirely (e.g. no email, no Education section), it shows up under **"Missing / Needs Attention."** If something is present but weak (e.g. only 1 action verb), it shows up under **"Suggestions."**

## Notes
- Only PDF files are accepted.
- If your resume is a scanned image (not real text), the tool won't be able to read it — export your resume as a text-based PDF (e.g. from Word or Google Docs).
- To change the port, edit the last line of `app.py`.
