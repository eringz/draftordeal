from __future__ import annotations

import json
from pathlib import Path

from openpyxl import Workbook

from draftordeal.cli import run_cli


def _create_sample_workbook(path: Path) -> None:
    wb = Workbook()

    ws_identity = wb.active
    assert ws_identity is not None
    ws_identity.title = "identity"
    ws_identity.append(["full_name", "email", "city", "country"])
    ws_identity.append(["John Ronald Santos", "ron@dreamplanfix.com", "Makati", "Philippines"])

    ws_exp = wb.create_sheet("experience")
    ws_exp.append(["id", "company", "job_title", "start_date", "end_date"])
    ws_exp.append(["exp_01", "Foundever", "Customer Service Representative", "2025-11", "Present"])

    ws_bullets = wb.create_sheet("experience_bullets")
    ws_bullets.append(["fact_id", "experience_id", "action", "tools_used", "tags", "priority_weight"])
    ws_bullets.append(["f_01", "exp_01", "Automated workflow checks with Python", "py", "automation", 5])

    ws_skills = wb.create_sheet("skills")
    ws_skills.append(["skill_id", "skill_name", "tags", "priority_weight"])
    ws_skills.append(["s_01", "Python", "automation", 5])

    ws_projects = wb.create_sheet("projects")
    ws_projects.append(["project_id", "project_name", "tech_stack", "summary", "tags", "priority_weight"])
    ws_projects.append(["p_01", "DraftorDeal", "py, pytest", "Tailors resumes from Excel.", "automation", 5])

    ws_edu = wb.create_sheet("education")
    ws_edu.append(["education_id", "degree_or_program", "institution", "start_date", "end_date", "priority_weight"])
    ws_edu.append(["edu_01", "BS in Computer Engineering", "Colegio de Montalban", "2019-09", "2024-06", 5])

    ws_certs = wb.create_sheet("certifications")
    ws_certs.append(["cert_id", "credential_title", "issuing_organization", "issue_date", "priority_weight"])
    ws_certs.append(["cert_01", "Programming (Java) NC III", "TESDA", "2026-11", 5])

    wb.save(path)


def test_run_cli_generates_markdown_resume_with_synonyms(tmp_path: Path) -> None:
    workbook_path = tmp_path / "master_profile.xlsx"
    _create_sample_workbook(workbook_path)

    # synonyms_path = tmp_path / "synonyms.json"
    # synonyms_path.write_text(json.dumps({"py": "python"}), encoding="utf-8")
    
    synonyms_path = tmp_path / "synonyms.json"
    synonyms_path.write_text(json.dumps({"python": ["py"]}), encoding="utf-8")


    jd_path = tmp_path / "jd.txt"
    jd_path.write_text("Looking for py automation and pytest experience.", encoding="utf-8")

    output_path = tmp_path / "out" / "resume.md"

    exit_code = run_cli(
        [
            "--profile",
            str(workbook_path),
            "--job-title",
            "Python Automation Engineer",
            "--jd-file",
            str(jd_path),
            "--synonyms",
            str(synonyms_path),
            "--format",
            "md",
            "--output",
            str(output_path),
            "--reference-year",
            "2026",
        ]
    )

    assert exit_code == 0
    assert output_path.exists()
    content = output_path.read_text(encoding="utf-8")
    assert "# John Ronald Santos" in content
    assert "DraftorDeal" in content
