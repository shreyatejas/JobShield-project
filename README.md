# Scam Job Analysis — AI Fraud Detection & India Scam Dashboard

A full-stack web app that (1) checks whether a job offer is real or fake from pasted text, a screenshot (OCR) or a PDF,
and (2) shows an interactive India fraud-analytics dashboard backed by a database.

```
Browser (HTML + Tailwind + Plotly + JS)  ──►  Flask API  ──►  TF-IDF + ML model  +  rule engine
                                                  │
                                                  └──►  SQLite (default) / MySQL
```

## 1. Quick start

```bash
# 1. (optional) create a virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux

# 2. install dependencies
pip install -r requirements.txt

# 3. run
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

The trained model (`models/`), dataset (`data/`) and demo cases are already included, so there is nothing else to set up.
The SQLite database file is created and seeded automatically on the first run.

> **Internet needed in the browser:** the page loads Tailwind, Plotly, Tesseract.js, PDF.js, Google Fonts and Font Awesome
> from CDNs (same as your original HTML). The Flask backend itself works offline.

### Optional: screenshot OCR on the server
The browser already reads screenshots with Tesseract.js. If you also want the server endpoint to OCR images
(`POST /api/analyze` with an `image` file), install the Tesseract program:
Windows → https://github.com/UB-Mannheim/tesseract/wiki · macOS → `brew install tesseract` · Ubuntu → `sudo apt install tesseract-ocr`.
Text-only analysis and PDF upload do not need it.

## 2. Project structure

```
scam-job-analysis/
├── app.py                    Flask app + REST API routes
├── config.py                 Settings (env-var overridable)
├── services.py               Dashboard statistics + saving cases
├── train_model.py            Trains / evaluates / saves the classifier
├── requirements.txt
├── .env.example
├── ml/
│   ├── text_utils.py         clean_text() - shared by training and prediction
│   ├── rules.py              Transparent rule engine (fee words, no-interview bait, gmail/WhatsApp...)
│   ├── extractor.py          Auto-extracts company, city, scam type, platform, fee amount
│   ├── predictor.py          ML probability + rules  ->  final Fraud Risk % and reasons
│   └── file_readers.py       Server-side OCR (pytesseract) and PDF (pypdf) text extraction
├── database/
│   ├── db.py                 SQLite/MySQL access layer + auto-seeding
│   ├── schema_sqlite.sql
│   └── schema_mysql.sql
├── data/
│   ├── fake_job_postings.csv Training set: text,label  (synthetic, 2,999 rows)
│   └── scam_cases.csv        85 demo "reported cases" that seed the dashboard
├── models/                   tfidf_vectorizer.pkl, fake_job_model.pkl, explain_lr_model.pkl, metrics.json
├── scripts/
│   ├── generate_training_data.py
│   └── generate_seed_cases.py
├── templates/index.html      Frontend page
├── static/css/style.css
├── static/js/app.js          Frontend logic (calls the API)
└── tests/test_api.py
```

## 3. API

| Method | Route            | Purpose |
|--------|------------------|---------|
| GET    | `/`              | The web app |
| GET    | `/api/health`    | Server / model / DB status |
| GET    | `/api/dashboard` | KPIs, chart data, city hotspots, recent cases. `?city=Delhi` filters |
| POST   | `/api/analyze`   | Form fields `text`, optional files `image`, `pdf`. Returns `risk_score`, `verdict`, `reasons`, highlighted keywords, extracted `entities` |
| POST   | `/api/cases`     | JSON `{city, company, type, platform, risk, amount, reason}` — adds a report to the dashboard |

## 4. How the fraud score works

`Fraud Risk % = 50% × ML probability + 50% × rule score` (weight configurable via `ML_WEIGHT`).

* **ML**: text is cleaned → TF-IDF (1–2 grams) → classifier. `train_model.py` trains Logistic Regression, Random Forest and a
  calibrated Linear SVM, and keeps the best by F1. Logistic Regression is always saved too, because its coefficients tell the UI
  *which words* pushed a message toward "scam".
* **Rules**: upfront-payment words, "no interview / guaranteed" bait, free email / WhatsApp / Telegram contact, and a *reduction*
  for genuine signals such as "we never charge any fee" or official domains. The rules produce the plain-English reasons.
* **Verdict**: ≥65 High Fraud Risk, 40–64 Suspicious, <40 Likely Authentic.

## 5. Using a real dataset (important)

`data/fake_job_postings.csv` is **synthetic** (generated from templates by `scripts/generate_training_data.py`) so the project runs
out of the box. Because it is template-generated, the model scores ~100% on it — **that number does not reflect real-world accuracy**.
For your report / viva, train on real data:

1. Download the public *Fake Job Postings* (EMSCAD) dataset from Kaggle.
2. `python train_model.py --data path/to/fake_job_postings.csv`
   (the script reads its `title / company_profile / description / requirements / benefits / fraudulent` columns automatically).
3. Check `models/metrics.json` for accuracy, precision, recall, F1, ROC-AUC and the confusion matrix. Expect lower, more honest numbers.

Note: EMSCAD is English job *ads*, mostly US/UK. Indian WhatsApp-style scam messages are better covered by the synthetic set, so a
good approach is to concatenate both (same `text,label` format) and retrain.

Likewise, `data/scam_cases.csv` (the 85 dashboard cases) is **illustrative sample data, not real victim reports**.

## 6. Switching to MySQL

```sql
CREATE DATABASE scam_job_analysis CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```
```bash
pip install mysql-connector-python
set DB_BACKEND=mysql            # PowerShell: $env:DB_BACKEND="mysql"   |  Linux/macOS: export DB_BACKEND=mysql
set MYSQL_USER=root
set MYSQL_PASSWORD=your_password
python app.py                   # creates the tables from database/schema_mysql.sql and seeds the demo cases
```
(The MySQL path shares all code with SQLite but was not run against a live MySQL server while building this — if you hit an
error, it will most likely be a connection/credentials issue.)

## 7. Tests

```bash
python -m unittest discover -s tests -v
```

## 8. Reset / regenerate

```bash
# reset the dashboard to the original 85 demo cases
del database\scam_jobs.db                 # (rm database/scam_jobs.db on Linux/macOS), then restart app.py

# regenerate datasets and retrain
python scripts/generate_training_data.py
python scripts/generate_seed_cases.py
python train_model.py
```

## 9. The globe map

The dashboard map is a photo of the Earth (`static/img/earth.jpg`) with India marked by a white outline and the city hotspots on top. The India outline was traced from a supplied outline image and the city pins are placed by latitude/longitude. It starts as the whole globe, glides into India, and the **Zoom to India / Show globe** button switches between the two. The outline path and pin positions (`CITY_GEO`) are in Earth-photo coordinates in `static/js/app.js`; to use a different Earth photo they must be re-aligned.

## 10. Put it online (public link)

See **DEPLOY.md** for step-by-step instructions (Render, free). `render.yaml`, `Procfile` and `gunicorn` are already set up.

## 11. Known limitations

* The rule engine and extractor are keyword-based: an offer in Hindi/other languages, or a scam that avoids the listed
  phrases, may score lower than it should. Treat the score as decision support, not proof.
* The "Common Fraud Indicators" panel on the dashboard (38% / 29% / 33%) is static illustrative text from the original design.
* Reports added through the UI are not moderated or de-duplicated.
