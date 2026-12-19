from __future__ import annotations

from pathlib import Path
import re

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field

from draftordeal.web.service import (
    DEFAULT_JD_PATH,
    DEFAULT_PROFILE_PATH,
    OUTPUT_DIR,
    GenerateRequestData,
    generate_application_pdfs,
    load_scratch_jd,
)

STATIC_DIR = Path(__file__).resolve().parent / "static"
SAFE_FILENAME_RE = re.compile(r"^[a-zA-Z0-9._-]+\.pdf$")

app = FastAPI(title="DraftOrDeal Web", version="0.1.0")


class GeneratePayload(BaseModel):
    job_title: str = Field(..., min_length=1)
    company: str = ""
    jd_text: str = ""
    summary: str = ""
    recent_years: int = Field(default=15, ge=1, le=50)
    max_skills: int = Field(default=25, ge=1, le=100)
    include_empty_roles: bool = True
    save_jd_to_scratch: bool = True


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/defaults")
def defaults() -> dict[str, object]:
    return {
        "profile_path": str(DEFAULT_PROFILE_PATH),
        "profile_exists": DEFAULT_PROFILE_PATH.exists(),
        "jd_path": str(DEFAULT_JD_PATH),
        "jd_text": load_scratch_jd(),
        "recent_years": 15,
        "max_skills": 25,
        "include_empty_roles": True,
    }


@app.post("/api/generate")
def generate(payload: GeneratePayload) -> dict[str, str]:
    try:
        data = GenerateRequestData(
            job_title=payload.job_title,
            company=payload.company,
            jd_text=payload.jd_text,
            summary=payload.summary,
            recent_years=payload.recent_years,
            max_skills=payload.max_skills,
            include_empty_roles=payload.include_empty_roles,
            save_jd_to_scratch=payload.save_jd_to_scratch,
        )
        return generate_application_pdfs(data)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/download/{kind}")
def download_pdf(kind: str, filename: str = Query(...)) -> FileResponse:
    if kind not in {"resume", "cover-letter"}:
        raise HTTPException(status_code=400, detail="Invalid download kind.")
    if not SAFE_FILENAME_RE.match(filename):
        raise HTTPException(status_code=400, detail="Invalid filename.")

    target = (OUTPUT_DIR / filename).resolve()
    if target.parent != OUTPUT_DIR.resolve() or not target.exists():
        raise HTTPException(status_code=404, detail="Generated PDF not found.")

    return FileResponse(
        path=target,
        media_type="application/pdf",
        filename=target.name,
    )


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    html_path = STATIC_DIR / "index.html"
    return HTMLResponse(html_path.read_text(encoding="utf-8"))
