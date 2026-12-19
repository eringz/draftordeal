from __future__ import annotations

import argparse
import os
from pathlib import Path
import re
import subprocess
import sys

from draftordeal.application.cover_letter import (
    generate_cover_letter_text,
    render_cover_letter_pdf,
    write_cover_letter_output,
)
from draftordeal.application.matcher import JobTarget
from draftordeal.application.renderer import (
    render_resume_pdf,
    write_resume_output,
)
from draftordeal.application.tailor import SelectionConfig, tailor_resume_from_profile
from draftordeal.infrastructure.excel_loader import build_master_profile, load_workbook_sheets
from draftordeal.infrastructure.synonym_loader import load_synonym_map

DEFAULT_SUMMARY = (
    "Computer Engineering graduate combining analytical data handling, Excel reporting, "
    "and workflow automation with practical web, software, and IT support experience. "
    "Experienced in cleaning, validating, and organizing operational data alongside building "
    "web and mobile applications and supporting technical operations. Focused on turning raw "
    "information into clear, reliable outputs and practical technical solutions."
)


def _slugify_name(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", name.strip().lower()).strip("-")
    return cleaned or "resume"


def _resolve_output_path(args: argparse.Namespace, applicant_name: str | None) -> Path:
    if args.output is not None:
        return Path(args.output)
    slug = _slugify_name(applicant_name or "")
    return Path("output") / f"{slug}.pdf"


def _resolve_cover_letter_path(args: argparse.Namespace, applicant_name: str | None) -> Path:
    if args.cover_letter_output is not None:
        return Path(args.cover_letter_output)
    slug = _slugify_name(applicant_name or "")
    return Path("output") / f"{slug}-cover-letter.pdf"


def _open_file(path: Path) -> None:
    try:
        if sys.platform.startswith("win"):
            os.startfile(os.fspath(path))
        elif sys.platform == "darwin":
            subprocess.Popen(["open", os.fspath(path)])
        else:
            subprocess.Popen(["xdg-open", os.fspath(path)])
    except Exception as exc:
        print(f"Warning: Could not auto-open {path}: {exc}")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="draftordeal",
        description="Generate a tailored PDF resume and cover letter from a master Excel profile and job target",
    )
    parser.add_argument(
        "--profile",
        required=True,
        type=Path,
        help="Path to the master profile Excel (.xlsx) workbook",
    )
    parser.add_argument(
        "--job-title",
        required=True,
        help="Target job title",
    )

    jd_group = parser.add_mutually_exclusive_group(required=True)
    jd_group.add_argument(
        "--jd",
        default=None,
        help="Job Description text",
    )
    jd_group.add_argument(
        "--jd-file",
        type=Path,
        default=None,
        help="Path to a text/markdown file containing the job description",
    )

    summary_group = parser.add_mutually_exclusive_group(required=False)
    summary_group.add_argument(
        "--summary",
        default=None,
        help="Optional Professional Summary text",
    )
    summary_group.add_argument(
        "--summary-file",
        type=Path,
        default=None,
        help="Optional path to a text/markdown file containing the Professional Summary",
    )

    parser.add_argument(
        "--company",
        default="",
        help="Optional target company name",
    )
    parser.add_argument(
        "--synonyms",
        type=Path,
        default=None,
        help="Optional path to synonyms JSON file",
    )
    parser.add_argument(
        "--output",
        default=None,
        type=Path,
        help="Output PDF file path (default: output/<applicant-name>.pdf)",
    )
    parser.add_argument(
        "--cover-letter-output",
        default=None,
        type=Path,
        help="Output cover letter PDF file path (default: output/<applicant-name>-cover-letter.pdf)",
    )
    parser.add_argument(
        "--no-cover-letter",
        action="store_true",
        help="Skip generating the cover letter file",
    )
    parser.add_argument(
        "--no-open",
        action="store_true",
        help="Do not automatically open generated files",
    )
    parser.add_argument(
        "--reference-year",
        type=int,
        default=None,
        help="Optional reference year for recent-role cutoff.",
    )
    parser.add_argument(
        "--recent-years",
        type=int,
        default=9,
        help="Include roles within the last N years from reference year (default: 9).",
    )
    parser.add_argument(
        "--max-skills",
        type=int,
        default=18,
        help="Maximum number of skills in the resume (default: 18).",
    )
    parser.add_argument(
        "--include-empty-roles",
        action="store_true",
        help="Include roles even if no experience bullets are selected",
    )
    return parser


def _resolve_job_description(args: argparse.Namespace) -> str:
    if args.jd is not None:
        return str(args.jd)

    if args.jd_file is not None:
        jd_path: Path = args.jd_file
        if not jd_path.exists():
            raise FileNotFoundError(f"Job description file not found: {jd_path}")
        return jd_path.read_text(encoding="utf-8")

    return ""


def _resolve_summary(args: argparse.Namespace) -> str:
    if args.summary is not None:
        text = str(args.summary).strip()
        return text if text else DEFAULT_SUMMARY

    if args.summary_file is not None:
        summary_path: Path = args.summary_file
        if not summary_path.exists():
            raise FileNotFoundError(f"Summary file not found: {summary_path}")
        text = summary_path.read_text(encoding="utf-8").strip()
        return text if text else DEFAULT_SUMMARY

    return DEFAULT_SUMMARY


def run_cli(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    job_description = _resolve_job_description(args)
    summary_text = _resolve_summary(args)
    job_target = JobTarget(
        job_title=args.job_title,
        job_description=job_description,
        company=args.company,
    )

    sheets = load_workbook_sheets(args.profile)
    profile = build_master_profile(sheets)
    if args.synonyms is not None:
        synonym_map = load_synonym_map(args.synonyms)
    elif Path("config/synonyms.json").exists():
        synonym_map = load_synonym_map("config/synonyms.json")
    else:
        synonym_map = {}

    sel_config = SelectionConfig(
        max_skills=args.max_skills,
        max_certifications=5,
        recent_role_cutoff_years=args.recent_years,
    )
    tailored_resume = tailor_resume_from_profile(
        profile=profile,
        job_target=job_target,
        synonym_map=synonym_map,
        summary=summary_text,
        config=sel_config,
        reference_year=args.reference_year,
        include_empty_roles=args.include_empty_roles,
    )

    applicant_name = getattr(profile.identity, "full_name", None) if profile.identity else None
    target_output = _resolve_output_path(args, applicant_name)

    pdf_bytes = render_resume_pdf(tailored_resume)
    out_path = write_resume_output(pdf_bytes, target_output)
    print(f"Wrote: {out_path}")

    cl_path: Path | None = None
    if not args.no_cover_letter:
        cl_text = generate_cover_letter_text(profile, job_target, tailored_resume)
        cl_target = _resolve_cover_letter_path(args, applicant_name)
        if cl_target.suffix.lower() == ".txt":
            cl_target.parent.mkdir(parents=True, exist_ok=True)
            cl_target.write_text(cl_text, encoding="utf-8")
            cl_path = cl_target
        else:
            cl_pdf_bytes = render_cover_letter_pdf(cl_text)
            cl_path = write_cover_letter_output(cl_pdf_bytes, cl_target)
        print(f"Wrote: {cl_path}")

    if not args.no_open:
        _open_file(out_path)
        if cl_path is not None:
            _open_file(cl_path)

    return 0


def main() -> None:
    raise SystemExit(run_cli())


if __name__ == "__main__":
    main()
