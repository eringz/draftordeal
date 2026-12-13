from __future__ import annotations

import json
from pathlib import Path

from openpyxl import Workbook


def create_sample_assets(base_dir: Path) -> None:
    data_dir = base_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    workbook_path = data_dir / "master_profile.xlsx"
    wb = Workbook()

    # 1. identity
    ws_identity = wb.active
    assert ws_identity is not None
    ws_identity.title = "identity"
    ws_identity.append([
        "full_name",
        "email",
        "phone",
        "city",
        "region",
        "country",
        "work_setup_preferences",
        "portfolio_url",
        "github_url",
        "linkedin_url",
    ])
    ws_identity.append([
        "John Ronald Santos",
        "ron@dreamplanfix.com",
        "+63 917 000 0000",
        "Makati",
        "NCR",
        "Philippines",
        "Remote, Hybrid",
        "https://ron.dreamplanfix.com",
        "https://github.com/eringz",
        "",
    ])

    # 2. experience
    ws_exp = wb.create_sheet("experience")
    ws_exp.append([
        "id",
        "company",
        "job_title",
        "start_date",
        "end_date",
        "location",
        "employment_type",
    ])
    ws_exp.append([
        "exp_01",
        "Foundever",
        "Customer Service Representative",
        "2025-11",
        "Present",
        "Makati, Philippines",
        "Full-time",
    ])
    ws_exp.append([
        "exp_02",
        "Teleperformance",
        "Business Intelligence Analyst I",
        "2025-03",
        "2025-06",
        "Quezon City, Philippines",
        "Full-time",
    ])

    # 3. experience_bullets
    ws_bullets = wb.create_sheet("experience_bullets")
    ws_bullets.append([
        "fact_id",
        "experience_id",
        "action",
        "method",
        "tools_used",
        "result",
        "tags",
        "priority_weight",
    ])
    ws_bullets.append([
        "f_01",
        "exp_01",
        "Automated daily operational tracking checks",
        "Built lightweight Python validation scripts",
        "py, pandas",
        "Reduced manual reporting overhead",
        "automation, scripting",
        5,
    ])
    ws_bullets.append([
        "f_02",
        "exp_02",
        "Cleaned and transformed multi-sheet KPI datasets",
        "Standardized Excel lookup formulas and ETL templates",
        "excel, sql",
        "Delivered accurate weekly performance dashboards",
        "data, reporting, etl",
        4,
    ])

    # 4. skills
    ws_skills = wb.create_sheet("skills")
    ws_skills.append([
        "skill_id",
        "skill_name",
        "category",
        "proficiency_level",
        "evidence_note",
        "tags",
        "priority_weight",
    ])
    ws_skills.append(["s_01", "Python", "Language", "Intermediate", "Automation and CLI tools", "automation, backend", 5])
    ws_skills.append(["s_02", "SQL", "Database", "Intermediate", "Relational querying", "data, backend", 4])
    ws_skills.append(["s_03", "Pytest", "Testing", "Intermediate", "Unit and integration testing", "testing, qa", 4])
    ws_skills.append(["s_04", "Git", "Tooling", "Intermediate", "Version control", "devops", 3])

    # 5. projects
    ws_projects = wb.create_sheet("projects")
    ws_projects.append([
        "project_id",
        "project_name",
        "role_or_type",
        "tech_stack",
        "summary",
        "repo_or_url",
        "tags",
        "priority_weight",
    ])
    ws_projects.append([
        "p_01",
        "DraftorDeal",
        "Creator / Developer",
        "py, openpyxl, pytest",
        "CLI resume tailoring engine built with Clean Architecture.",
        "https://github.com/eringz/draftordeal",
        "automation, cli, backend",
        5,
    ])

    # 6. education
    ws_edu = wb.create_sheet("education")
    ws_edu.append([
        "education_id",
        "degree_or_program",
        "institution",
        "start_date",
        "end_date",
        "status_or_notes",
        "tags",
        "priority_weight",
    ])
    ws_edu.append([
        "edu_01",
        "Bachelor of Science in Computer Engineering",
        "Colegio de Montalban",
        "2019-09",
        "2024-06",
        "Graduated",
        "engineering, software",
        5,
    ])

    # 7. certifications
    ws_certs = wb.create_sheet("certifications")
    ws_certs.append([
        "cert_id",
        "credential_title",
        "issuing_organization",
        "issue_date",
        "credential_type_or_id",
        "verification_url",
        "relevant_skills_summary",
        "tags",
        "priority_weight",
    ])
    ws_certs.append([
        "cert_01",
        "Data Analytics Fundamentals",
        "One Code Camp Academy",
        "2024-12",
        "Certificate",
        "",
        "Python, Pandas, Data Cleaning",
        "data, python",
        4,
    ])

    wb.save(workbook_path)

    # 8. synonyms.json
    synonyms_path = data_dir / "synonyms.json"
    synonyms_path.write_text(
        json.dumps(
            {
                "python": ["py", "python3"],
                "postgresql": ["postgres"],
                "javascript": ["js"],
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    # 9. sample_jd.txt
    jd_path = data_dir / "sample_jd.txt"
    jd_path.write_text(
        (
            "Junior Python Backend & Automation Developer\n"
            "We are looking for a developer experienced in py scripting, automated testing with pytest, "
            "data cleaning with pandas, and SQL databases. Familiarity with Clean Architecture and CLI tools is a plus."
        ),
        encoding="utf-8",
    )

    print(f"Created:\n- {workbook_path}\n- {synonyms_path}\n- {jd_path}")


if __name__ == "__main__":
    create_sample_assets(Path.cwd())
