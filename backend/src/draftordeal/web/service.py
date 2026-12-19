from __future__ import annotations
import os

from dataclasses import dataclass
from pathlib import Path
import re

from draftordeal.application.cover_letter import (
    generate_cover_letter_text,
    render_cover_letter_pdf,
    write_cover_letter_output,
)
from draftordeal.application.matcher import JobTarget
from draftordeal.application.renderer import render_resume_pdf, write_resume_output
from draftordeal.application.tailor import SelectionConfig, tailor_resume_from_profile
from draftordeal.cli import DEFAULT_SUMMARY, _slugify_name
from draftordeal.infrastructure.excel_loader import build_master_profile, load_workbook_sheets
from draftordeal.infrastructure.synonym_loader import load_synonym_map

env_root = os.environ.get("DRAFTORDEAL_REPO_ROOT", "").strip()
REPO_ROOT = Path(env_root).resolve() if env_root else Path(__file__).resolve().parents[4]
DEFAULT_PROFILE_PATH = REPO_ROOT / "data" / "masterlist.xlsx"
DEFAULT_JD_PATH = REPO_ROOT / "data" / "jd.txt"
DEFAULT_SYNONYMS_PATH = REPO_ROOT / "config" / "synonyms.json"
OUTPUT_DIR = REPO_ROOT / "output"


@dataclass
class GenerateRequestData:
    job_title: str
    company: str = ""
    jd_text: str = ""
    summary: str = ""
    profile_path: Path = DEFAULT_PROFILE_PATH
    synonyms_path: Path = DEFAULT_SYNONYMS_PATH
    recent_years: int = 15
    max_skills: int = 25
    include_empty_roles: bool = True
    save_jd_to_scratch: bool = True


def load_scratch_jd() -> str:
    if DEFAULT_JD_PATH.exists():
        return DEFAULT_JD_PATH.read_text(encoding="utf-8")
    return ""


def _safe_pdf_filename(slug: str, suffix: str = "") -> str:
    clean_slug = re.sub(r"[^a-z0-9-]+", "-", slug.lower()).strip("-") or "resume"
    return f"{clean_slug}{suffix}.pdf"


def generate_application_pdfs(req: GenerateRequestData) -> dict[str, str]:
    profile_path = req.profile_path if req.profile_path.exists() else DEFAULT_PROFILE_PATH
    if not profile_path.exists():
        raise FileNotFoundError(f"Master profile not found: {profile_path}")

    jd_content = (req.jd_text or "").strip()
    if not jd_content:
        jd_content = load_scratch_jd().strip()
    if not jd_content:
        raise ValueError("Job description is empty. Paste a JD or populate data/jd.txt.")

    if req.save_jd_to_scratch:
        DEFAULT_JD_PATH.parent.mkdir(parents=True, exist_ok=True)
        DEFAULT_JD_PATH.write_text(jd_content + "\n", encoding="utf-8")

    sheets = load_workbook_sheets(profile_path)
    profile = build_master_profile(sheets)

    synonyms = (
        load_synonym_map(req.synonyms_path)
        if req.synonyms_path and req.synonyms_path.exists()
        else {}
    )

    summary_text = (req.summary or "").strip() or DEFAULT_SUMMARY
    target = JobTarget(
        job_title=req.job_title.strip(),
        company=req.company.strip(),
        jd_text=jd_content,
        summary=summary_text,
    )
    config = SelectionConfig(
        recent_years=req.recent_years,
        max_skills=req.max_skills,
        include_empty_roles=req.include_empty_roles,
    )

    tailored = tailor_resume_from_profile(profile, target, synonyms=synonyms, config=config)
    resume_bytes = render_resume_pdf(tailored)

    applicant_name = getattr(profile.identity, "full_name", None) if profile.identity else None
    slug = _slugify_name(applicant_name or "")
    resume_filename = _safe_pdf_filename(slug, "")
    cover_filename = _safe_pdf_filename(slug, "-cover-letter")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    resume_path = write_resume_output(resume_bytes, OUTPUT_DIR / resume_filename)

    cover_text = generate_cover_letter_text(tailored, target)
    cover_bytes = render_cover_letter_pdf(cover_text)
    cover_path = write_cover_letter_output(cover_bytes, OUTPUT_DIR / cover_filename)

    return {
        "applicant_name": applicant_name or "Applicant",
        "resume_filename": resume_path.name,
        "cover_letter_filename": cover_path.name,
        "resume_url": f"/api/download/resume?filename={resume_path.name}",
        "cover_letter_url": f"/api/download/cover-letter?filename={cover_path.name}",
        "jd_saved": str(req.save_jd_to_scratch),
    }
