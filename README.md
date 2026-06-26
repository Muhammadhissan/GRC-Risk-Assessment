# GRC Risk Assessment — AI-Powered Compliance Gap Analyzer

An AI tool that reads a company's security policy document and checks it against ISO/IEC 27001:2022 Annex A controls — flagging exactly what's missing and how to fix it. Built as an MVP: 17 high-impact controls, real AI assessment (not mocked), audit-style PDF export.

> Think of it as an AI auditor: upload a policy doc, get a compliance score, a control-by-control breakdown, and a downloadable report — instead of paying a GRC consultant to do it manually.

## How it works

1. Upload a `.pdf`, `.docx`, or `.txt` security policy
2. The backend extracts the text and sends it to Groq (`llama-3.1-8b-instant`), once per control
3. Each control gets scored: **Compliant / Partial / Non-Compliant**, with an AI-written gap reason + fix recommendation
4. Results render in a dashboard with an overall compliance score
5. Export the whole thing as a clean PDF report

## Tech stack

- **Backend:** FastAPI (Python) + Groq API
- **Frontend:** Plain HTML/CSS/JS (no framework, no build step)
- **PDF generation:** ReportLab
- **Text extraction:** pypdf, python-docx

## Project structure

```
GRC-Risk-Assessment/
├── backend/
│   ├── main.py              # FastAPI app, AI matching engine, PDF export
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── app.js
└── data/
    ├── iso_controls.json        # 17-control ISO 27001 Annex A subset
    └── sample_weak_policy.txt   # test document for demoing
```

## Setup

### 1. Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# edit .env and paste your Groq API key:
# GROQ_API_KEY=gsk_xxxxxxxxxxxx

uvicorn main:app --reload --port 8000
```

Get a free Groq API key at [console.groq.com](https://console.groq.com).

### 2. Frontend

No build step needed — just open it.

```bash
cd frontend
# either open index.html directly in your browser, or serve it:
python -m http.server 5500
```

Then visit `http://127.0.0.1:5500`.

### 3. Try it

Upload `data/sample_weak_policy.txt` (included) to see a realistic gap analysis — it's a deliberately weak/incomplete policy so you'll see a mix of Compliant / Partial / Non-Compliant results.

## API reference

| Endpoint | Method | Description |
|---|---|---|
| `/api/health` | GET | Check server + Groq config status |
| `/api/controls` | GET | List the loaded ISO 27001 control set |
| `/api/analyze` | POST | Upload a file (`multipart/form-data`, field `file`) → get assessment results |
| `/api/export-pdf` | GET | Download a PDF of the last assessment |

## Roadmap / v2 ideas

- [ ] Full 93-control ISO 27001 Annex A coverage (or multi-framework: NIST CSF, PCI-DSS)
- [ ] Live Azure Policy / Defender for Cloud integration — pull real-time compliance posture from a connected subscription
- [ ] Persistent storage (Postgres) + historical trend tracking across assessments
- [ ] Auth + multi-user support for team/consultancy use
- [ ] Confidence scoring per AI assessment, with manual override/review workflow

## Why this project

Most student cybersecurity portfolios lean entirely offensive (pentesting, recon, CTFs). GRC/compliance is a real, well-paid career lane that's underrepresented — and pairs naturally with cloud security certifications like AZ-500, since cloud platforms have their own native compliance tooling this project's roadmap extends into.

---
Built by Hisso
