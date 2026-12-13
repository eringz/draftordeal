from __future__ import annotations

import argparse
from pathlib import Path
import sys

from draftordeal.application.matcher import JobTarget 
from draftordeal.application.renderer import (
    render_resume_html,
    render_resume_markdown,
    write_resume_output
)
from draftordeal.application.tailor import SelectionConfig, tailor_resume_from_profile
from draftordeal.infrastructure.excel_loader import build_master_profile, load_workbook_sheets
from draftordeal.infrastructure.synonym_loader import load_synonym_map

def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="draftordeal",
        description="Generate a tailored resume from a master Excel profile and job target"
    )
    parser.add_argument(
        "--format",
        choices=("md", "html"),
        default="md",
        help="Output format: 'md' (Markdown) or 'html' (HTML). Default: md"
    )
    parser.add_argument(
        "--profile",
        required=True,
        type=Path,
        help="Path to the master profile Excel (.xlsx) workbook"
    )
    parser.add_argument(
        "--job-title",
        required=True,
        help="Target job title"
    )
    
    jd_group = parser.add_mutually_exclusive_group(required=True)
    jd_group.add_argument(
        "--jd",
        help="Job Description text",    
    )
    jd_group.add_argument(
        "--jd-file",
        type=Path,
        help="Path to a text/markdown file containing the job description"
    )
    
    parser.add_argument(
        "--company",
        default="",
        help="Optional target company name"
    )
    parser.add_argument(
        "--synonyms",
        type=Path,
        default=None,
        help="Optional path to synonms JSON file"
    )
    parser.add_argument(
        "--output",
        required=True,
        type=Path,
        help="Output file path for the generated resume"
    )
    parser.add_argument(
        "--reference-year",
        type=int,
        default=None,
        help="Optional reference year for recent-role cutoff."
    )
    parser.add_argument(
        "--include-empty-roles",
        action="store_true",
        help="Include roles even if no experience bullets are selected"
    )
    return parser
    
def _resolve_job_description(args: argparse.Namespace) -> str:
    if args.jd is not None:
        return str(args.jd)
    
    jd_path: Path = args.jd_file
    if not jd_path.exists():
        raise FileNotFoundError(f"Job description file not found: {jd_path}")
    
    return jd_path.read_text(encoding="utf-8")

def run_cli(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    
    job_description = _resolve_job_description(args)
    job_target = JobTarget(
        job_title=args.job_title,
        job_description=job_description,
        company=args.company
    )
    
    sheets = load_workbook_sheets(args.profile)
    profile = build_master_profile(sheets)
    synonym_map = load_synonym_map(args.synonyms) if args.synonyms is not None else {}
    
    tailored_resume = tailor_resume_from_profile(
        profile=profile,
        job_target=job_target,
        synonym_map=synonym_map,
        config=SelectionConfig(),
        reference_year=args.reference_year,
        include_empty_roles=args.include_empty_roles
    )
    
    if args.format == "html":
        rendered = render_resume_html(tailored_resume)
    else:
        rendered = render_resume_markdown(tailored_resume)
        
    write_resume_output(rendered, args.output)
    return 0

def main() -> None:
    raise SystemExit(run_cli())

if __name__ == "__main__":
    main()
    
    
    
    