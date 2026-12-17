# Project 2: Automated Resume Parser

## Objective
A Flask web application that extracts common candidate details from PDF/DOCX
resumes and stores them in a searchable database.

## Features
- Upload PDF and DOCX files (5 MB limit).
- Extract text using pdfplumber and python-docx.
- Identify likely name, email, phone number, skills, and education lines.
- Save extracted information in SQLite.
- Search saved candidates by name, email, skills, or education.

## Technology
Python, Flask, pdfplumber, python-docx, regular expressions, SQLite.
The internship brief mentions PostgreSQL; SQLite is used here to make the
starter project simple to run locally. It can be upgraded to PostgreSQL.

## Run locally
1. Install Python 3.10 or newer.
2. Create and activate a virtual environment.
3. Install dependencies: `pip install -r requirements.txt`
4. Run: `python app.py`
5. Open `http://127.0.0.1:5000`.

## How it works
The upload route validates the file extension, extracts text from each PDF
page or DOCX paragraph, then applies regular expressions and a small skills
dictionary. The extracted fields and original text are stored in `resumes.db`.

## Important limitations
- Resume layouts differ, so extraction is heuristic and may miss or mislabel
  fields. Always verify extracted information manually.
- Scanned/image-only PDFs need OCR, which is not included in this version.
- This demo is not a hiring decision tool. Do not use automated extraction to
  rank or reject candidates.
- Uploaded files are stored in the local `uploads/` directory. Add access
  controls, retention rules, and secure storage before real-world use.

## PostgreSQL extension
For a production-style extension, replace the SQLite helper with SQLAlchemy
and configure a PostgreSQL connection string through an environment variable.
Do not commit database passwords or secret keys to GitHub.

## Internship submission checklist
- [ ] Test with at least one sample PDF and one DOCX.
- [ ] Verify extracted fields against the original sample.
- [ ] Add screenshots and your own name to this README.
- [ ] Push this folder to a GitHub repository.
