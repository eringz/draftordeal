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
    recent_years: int | None = None
    max_skills: int | None = None
    include_empty_roles: bool = False
    save_jd_to_scratch: bool = False


def load_scratch_jd() -> str:
    if DEFAULT_JD_PATH.exists():
        return DEFAULT_JD_PATH.read_text(encoding="utf-8")
    return ""


def _safe_pdf_filename(slug: str, suffix: str = "") -> str:
    clean_slug = re.sub(r"[^a-z0-9-]+", "-", slug.lower()).strip("-") or "resume"
    return f"{clean_slug}{suffix}.pdf"


def _infer_tuning(job_title: str, jd_text: str) -> tuple[int, int]:
    text = f"{job_title} {jd_text}".lower()
    if any(k in text for k in ("principal", "staff", "architect", "director", "head of", "lead", "senior", "sr.")):
        recent_years = 15
    elif any(k in text for k in ("mid", "intermediate", "analyst", "engineer", "developer")):
        recent_years = 6
    else:
        recent_years = 6

    if any(k in text for k in ("full stack", "fullstack", "platform", "data analyst", "devops", "cloud")):
        max_skills = 20
    else:
        max_skills = 14
    return recent_years, max_skills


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
        job_description=jd_content,
        company=req.company.strip(),
    )
    inferred_years, inferred_skills = _infer_tuning(req.job_title, jd_content)
    effective_recent_years = req.recent_years if req.recent_years is not None else inferred_years
    effective_max_skills = req.max_skills if req.max_skills is not None else inferred_skills
    include_empty = bool(req.include_empty_roles)
    config = SelectionConfig(
        max_skills=effective_max_skills,
        recent_role_cutoff_years=effective_recent_years,
    )

    tailored = tailor_resume_from_profile(profile, target, synonym_map=synonyms, summary=summary_text, config=config, include_empty_roles=include_empty)
    resume_bytes = render_resume_pdf(tailored)

    applicant_name = getattr(profile.identity, "full_name", None) if profile.identity else None
    slug = _slugify_name(applicant_name or "")
    resume_filename = _safe_pdf_filename(slug, "")
    cover_filename = _safe_pdf_filename(slug, "-cover-letter")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    resume_path = write_resume_output(resume_bytes, OUTPUT_DIR / resume_filename)

    cover_text = generate_cover_letter_text(profile, target, tailored)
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
