"""
GRC Risk Assessment - AI-Powered Compliance Gap Analyzer
Backend: FastAPI + Groq (llama-3.1-8b-instant)

Run with: uvicorn main:app --reload --port 8000
Requires: GROQ_API_KEY environment variable
"""

import os
import json
import re
from datetime import datetime
from typing import List

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from groq import Groq
from pypdf import PdfReader
import docx
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

app = FastAPI(title="GRC Risk Assessment API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
with open(os.path.join(DATA_DIR, "iso_controls.json"), "r") as f:
    CONTROLS = json.load(f)

# in-memory store for the last assessment (no DB needed for MVP)
LAST_ASSESSMENT = {"results": [], "filename": None, "timestamp": None}


# ---------- helpers ----------

def extract_text(file: UploadFile, raw: bytes) -> str:
    name = file.filename.lower()
    if name.endswith(".pdf"):
        from io import BytesIO
        reader = PdfReader(BytesIO(raw))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    elif name.endswith(".docx"):
        from io import BytesIO
        d = docx.Document(BytesIO(raw))
        return "\n".join(p.text for p in d.paragraphs)
    else:
        return raw.decode("utf-8", errors="ignore")


def call_groq_for_control(policy_text: str, control: dict) -> dict:
    """Ask the model to assess one control against the policy text."""
    prompt = f"""You are a GRC compliance auditor. Assess whether the following company policy text addresses a specific ISO 27001 control.

POLICY TEXT (excerpt, may be truncated):
\"\"\"{policy_text[:6000]}\"\"\"

CONTROL TO ASSESS:
ID: {control['control_id']}
Name: {control['name']}
Description: {control['description']}

Respond with ONLY a JSON object, no preamble, no markdown, in this exact shape:
{{"status": "compliant" | "partial" | "non-compliant", "evidence": "short quote or paraphrase from policy if any, else empty string", "gap_reason": "1-2 sentence explanation of what is missing", "fix_recommendation": "1-2 sentence actionable recommendation"}}
"""
    try:
        resp = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=400,
        )
        raw = resp.choices[0].message.content.strip()
        raw = re.sub(r"^```json|```$", "", raw, flags=re.MULTILINE).strip()
        parsed = json.loads(raw)
    except Exception as e:
        parsed = {
            "status": "non-compliant",
            "evidence": "",
            "gap_reason": f"AI assessment failed for this control ({str(e)[:80]}).",
            "fix_recommendation": "Re-run assessment or review manually.",
        }

    return {
        "control_id": control["control_id"],
        "category": control["category"],
        "name": control["name"],
        "description": control["description"],
        **parsed,
    }


# ---------- models ----------

class AssessmentResponse(BaseModel):
    filename: str
    timestamp: str
    overall_score: float
    results: List[dict]


# ---------- routes ----------

@app.get("/api/health")
def health():
    return {"status": "ok", "groq_configured": bool(GROQ_API_KEY), "controls_loaded": len(CONTROLS)}


@app.get("/api/controls")
def get_controls():
    return CONTROLS


@app.post("/api/analyze", response_model=AssessmentResponse)
async def analyze(file: UploadFile = File(...)):
    if not client:
        raise HTTPException(status_code=500, detail="GROQ_API_KEY not configured on server.")

    raw = await file.read()
    text = extract_text(file, raw)

    if not text.strip():
        raise HTTPException(status_code=400, detail="Could not extract any text from the uploaded file.")

    results = [call_groq_for_control(text, control) for control in CONTROLS]

    weights = {"compliant": 1.0, "partial": 0.5, "non-compliant": 0.0}
    score = sum(weights.get(r["status"], 0) for r in results) / len(results) * 100

    LAST_ASSESSMENT["results"] = results
    LAST_ASSESSMENT["filename"] = file.filename
    LAST_ASSESSMENT["timestamp"] = datetime.now().isoformat()
    LAST_ASSESSMENT["overall_score"] = round(score, 1)

    return AssessmentResponse(
        filename=file.filename,
        timestamp=LAST_ASSESSMENT["timestamp"],
        overall_score=round(score, 1),
        results=results,
    )


@app.get("/api/export-pdf")
def export_pdf():
    if not LAST_ASSESSMENT["results"]:
        raise HTTPException(status_code=400, detail="No assessment has been run yet.")

    import tempfile
    out_path = os.path.join(tempfile.gettempdir(), "grc_compliance_report.pdf")
    doc = SimpleDocTemplate(out_path, pagesize=A4, topMargin=2 * cm, bottomMargin=2 * cm)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("title", parent=styles["Title"], textColor=colors.HexColor("#111111"))
    h2 = styles["Heading2"]
    body = styles["BodyText"]

    elements = []
    elements.append(Paragraph("AI Compliance Gap Analysis Report", title_style))
    elements.append(Spacer(1, 0.3 * cm))
    elements.append(Paragraph(f"Source document: {LAST_ASSESSMENT['filename']}", body))
    elements.append(Paragraph(f"Generated: {LAST_ASSESSMENT['timestamp']}", body))
    elements.append(Paragraph(f"Framework: ISO/IEC 27001:2022 Annex A (subset)", body))
    elements.append(Paragraph(f"Overall compliance score: {LAST_ASSESSMENT['overall_score']}%", h2))
    elements.append(Spacer(1, 0.5 * cm))

    status_color = {
        "compliant": colors.HexColor("#1e7e34"),
        "partial": colors.HexColor("#b8860b"),
        "non-compliant": colors.HexColor("#b00020"),
    }

    table_data = [["Control", "Status", "Gap / Notes", "Recommendation"]]
    for r in LAST_ASSESSMENT["results"]:
        table_data.append([
            Paragraph(f"{r['control_id']}<br/>{r['name']}", body),
            Paragraph(r["status"].upper(), body),
            Paragraph(r.get("gap_reason", ""), body),
            Paragraph(r.get("fix_recommendation", ""), body),
        ])

    t = Table(table_data, colWidths=[4.2 * cm, 2.2 * cm, 5.5 * cm, 5.5 * cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#111111")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7f7f7")]),
    ]))
    elements.append(t)

    doc.build(elements)
    return FileResponse(out_path, filename="GRC_Compliance_Report.pdf", media_type="application/pdf")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)