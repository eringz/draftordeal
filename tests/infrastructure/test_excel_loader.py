from __future__ import annotations

from io import BytesIO
from pathlib import Path

import pytest
from openpyxl import Workbook

from draftordeal.domain.models import (
    Identity,
    ExperienceRole, 
    ExperienceFact,
    Skill,
    Education,
    Certification,
    Project
)
from draftordeal.infrastructure.excel_loader import (
    _cell_to_text,
    _is_empty_row,
    _iter_sheet_rows,
    _split_csv_cell,
    load_workbook_sheets,
    load_workbook_from_bytes,
    map_skills,
    map_projects,
    map_certifications,
    map_education,
    map_experience_roles,
    map_experience_facts,
    map_identity,
    build_master_profile
)

def test_cell_to_text_normalizes_values() -> None:
    assert _cell_to_text(None) == ""
    assert _cell_to_text(" ") == ""
    assert _cell_to_text("  John Ronald     ") == "John Ronald"
    assert _cell_to_text(4) == "4"
    
def test_is_empty_row_identifies_blank_rows() -> None:
    assert _is_empty_row((None, "", "   ")) is True
    assert _is_empty_row((None, "role_01", None)) is False
    

def test_iter_sheet_rows_maps_headers_and_skips_blanks() -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "projects"
    
    ws.append(["project_id", "project_name", "tags"])
    ws.append([None, "", "  "])
    ws.append(["proj_01", "DraftorDeal", "python, clean_arch"])
    ws.append(["proj_02", "Portfolio"])
    
    rows = _iter_sheet_rows(ws)
    wb.close()
    
    assert rows == [
        {
            "project_id": "proj_01",
            "project_name": "DraftorDeal",
            "tags": "python, clean_arch",
        },
        {
            "project_id": "proj_02",
            "project_name": "Portfolio",
            "tags": None
        },
    ]
    
    
def test_split_csv_cell_returns_cleaned_tuple() -> None:
    assert _split_csv_cell(None) == ()
    assert _split_csv_cell("    ,   ") == ()
    assert _split_csv_cell("    python, , pytest, fastapi ") == ("python", "pytest", "fastapi")
    
def test_load_workbook_sheets_reads_workbook_from_disk(tmp_path: Path) -> None:
    xlsx_path = tmp_path / "masterlist.xlsx"
    
    wb = Workbook()
    ws = wb.active
    ws.title = "skills"
    ws.append(["skill_id", "skill_name"])
    ws.append(["sk_01", "Python"])
    wb.save(xlsx_path)
    wb.close()
    
    data = load_workbook_sheets(xlsx_path)
    
    assert data == {
        "skills": [{"skill_id": "sk_01", "skill_name": "Python"}]
    }

def test_load_workbook_sheets_raises_when_missing(tmp_path) -> None:
    with pytest.raises(FileNotFoundError):
        load_workbook_sheets(tmp_path / "missing.xlsx")

def test_load_workbook_from_bytes_reads_sheets() -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "projects"
    ws.append(["project_id", "project_name"])
    ws.append(["proj_01", "DraftorDeal"])

    buffer = BytesIO()
    wb.save(buffer)
    wb.close()

    data = load_workbook_from_bytes(buffer.getvalue())

    assert data == {
        "projects": [{"project_id": "proj_01", "project_name": "DraftorDeal"}],
    }
    
def test_map_skills_maps_rows_and_applies_defaults() -> None:
    rows = [
        {
            "skill_id": "sk_excel",
            "skill_name": "Microsoft Excel",
            "category": "Data & Spreadsheets",
            "proficiency_level": "Intermediate",
            "evidence_note": "Data extraction and cleaning",
            "tags": "excel, data, etl",
            "priority_weight": 4,
        },
        {
            "skill_id": "sk_python",
            "skill_name": "Python",
        },
    ]

    result = map_skills(rows)

    assert result == [
        Skill(
            skill_id="sk_excel",
            skill_name="Microsoft Excel",
            category="Data & Spreadsheets",
            proficiency_level="Intermediate",
            evidence_note="Data extraction and cleaning",
            tags=("excel", "data", "etl"),
            priority_weight=4,
        ),
        Skill(
            skill_id="sk_python",
            skill_name="Python",
            category="",
            proficiency_level="",
            evidence_note="",
            tags=(),
            priority_weight=1,
        ),
    ]

def test_map_projects_maps_rows_and_applies_defaults() -> None:
    rows = [
        {
            "project_id": "proj_01",
            "project_name": "DraftorDeal",
            "role_or_type": "Personal Tool",
            "tech_stack": "python, pytest, openpyxl",
            "summary": "Resume tailoring assistant",
            "repo_or_url": "https://github.com/eringz/draftordeal",
            "tags": "python, clean_arch",
            "priority_weight": 5,
        },
        {
            "project_id": "proj_02",
            "project_name": "Portfolio",
        },
    ]

    result = map_projects(rows)

    assert result == [
        Project(
            project_id="proj_01",
            project_name="DraftorDeal",
            role_or_type="Personal Tool",
            tech_stack=("python", "pytest", "openpyxl"),
            summary="Resume tailoring assistant",
            repo_or_url="https://github.com/eringz/draftordeal",
            tags=("python", "clean_arch"),
            priority_weight=5,
        ),
        Project(
            project_id="proj_02",
            project_name="Portfolio",
            role_or_type="",
            tech_stack=(),
            summary="",
            repo_or_url="",
            tags=(),
            priority_weight=1,
        ),
    ]

def test_map_certifications_maps_rows_and_applies_defaults() -> None:
    rows = [
        {
            "cert_id": "cert_01",
            "credential_title": "Data Analytics Fundamentals",
            "issuing_organization": "One Code Camp Academy",
            "issue_date": "2024-12",
            "credential_type_or_id": "Certificate",
            "verification_url": "https://example.com/cert/01",
            "relevant_skills_summary": "Excel, SQL, Data Cleaning",
            "tags": "data, analytics",
            "priority_weight": 4,
        },
        {
            "cert_id": "cert_02",
            "credential_title": "Web Fundamentals Track",
            "issuing_organization": "Village88",
        },
    ]

    result = map_certifications(rows)

    assert result == [
        Certification(
            cert_id="cert_01",
            credential_title="Data Analytics Fundamentals",
            issuing_organization="One Code Camp Academy",
            issue_date="2024-12",
            credential_type_or_id="Certificate",
            verification_url="https://example.com/cert/01",
            relevant_skills_summary="Excel, SQL, Data Cleaning",
            tags=("data", "analytics"),
            priority_weight=4,
        ),
        Certification(
            cert_id="cert_02",
            credential_title="Web Fundamentals Track",
            issuing_organization="Village88",
            issue_date="",
            credential_type_or_id="",
            verification_url="",
            relevant_skills_summary="",
            tags=(),
            priority_weight=1,
        ),
    ]

def test_map_education_maps_rows_and_applies_defaults() -> None:
    rows = [
        {
            "education_id": "edu_01",
            "degree_or_program": "BS Computer Engineering",
            "institution": "Colegio de Montalban",
            "start_date": "2019-09",
            "end_date": "2024-06",
            "status_or_notes": "Graduated",
            "tags": "engineering, cpe",
            "priority_weight": 5,
        },
        {
            "education_id": "edu_02",
            "degree_or_program": "Programming (Java) NC III",
            "institution": "TESDA",
        },
    ]

    result = map_education(rows)

    assert result == [
        Education(
            education_id="edu_01",
            degree_or_program="BS Computer Engineering",
            institution="Colegio de Montalban",
            start_date="2019-09",
            end_date="2024-06",
            status_or_notes="Graduated",
            tags=("engineering", "cpe"),
            priority_weight=5,
        ),
        Education(
            education_id="edu_02",
            degree_or_program="Programming (Java) NC III",
            institution="TESDA",
            start_date="",
            end_date="",
            status_or_notes="",
            tags=(),
            priority_weight=1,
        ),
    ]


def test_map_experience_roles_maps_rows_and_applies_defaults() -> None:
    rows = [
        {
            "id": "exp_01",
            "company": "Foundever",
            "job_title": "Customer Service Representative",
            "start_date": "2025-11",
            "company_group_id": "grp_bpo",
            "end_date": "Present",
            "role_progression_note": "Dual-chat support",
            "location": "Makati City",
            "employment_type": "Full-time",
        },
        {
            "id": "exp_02",
            "company": "Teleperformance",
            "job_title": "Business Intelligence Analyst I",
            "start_date": "2023-09",
        },
    ]

    result = map_experience_roles(rows)

    assert result == [
        ExperienceRole(
            id="exp_01",
            company="Foundever",
            job_title="Customer Service Representative",
            start_date="2025-11",
            company_group_id="grp_bpo",
            end_date="Present",
            role_progression_note="Dual-chat support",
            location="Makati City",
            employment_type="Full-time",
        ),
        ExperienceRole(
            id="exp_02",
            company="Teleperformance",
            job_title="Business Intelligence Analyst I",
            start_date="2023-09",
            company_group_id="",
            end_date="",
            role_progression_note="",
            location="",
            employment_type="",
        ),
    ]

def test_map_experience_facts_maps_rows_and_applies_defaults() -> None:
    rows = [
        {
            "fact_id": "fact_01",
            "experience_id": "exp_01",
            "action": "Resolved dual-chat customer inquiries",
            "method": "Using CRM knowledge base and structured troubleshooting",
            "tools_used": "EverAssist, OneDesk",
            "result": "Maintained high CSAT and FCR scores",
            "tags": "support, troubleshooting",
            "priority_weight": 5,
        },
        {
            "fact_id": "fact_02",
            "experience_id": "exp_02",
            "action": "Cleaned and transformed operational datasets",
        },
    ]

    result = map_experience_facts(rows)

    assert result == [
        ExperienceFact(
            fact_id="fact_01",
            experience_id="exp_01",
            action="Resolved dual-chat customer inquiries",
            method="Using CRM knowledge base and structured troubleshooting",
            tools_used=("EverAssist", "OneDesk"),
            result="Maintained high CSAT and FCR scores",
            tags=("support", "troubleshooting"),
            priority_weight=5,
        ),
        ExperienceFact(
            fact_id="fact_02",
            experience_id="exp_02",
            action="Cleaned and transformed operational datasets",
            method="",
            tools_used=(),
            result="",
            tags=(),
            priority_weight=1,
        ),
    ]

def test_map_identity_maps_first_row_and_returns_none_when_empty() -> None:
    assert map_identity([]) is None

    rows = [
        {
            "full_name": "  John Ronald Santos  ",
            "email": "ron.garcia.santos@dreamplanfix.com",
            "phone": "+63 900 000 0000",
            "city": "Makati",
            "region": "Metro Manila",
            "country": "Philippines",
            "work_setup_preferences": "hybrid, remote",
            "portfolio_url": "https://ron.dreamplanfix.com",
            "github_url": "https://github.com/eringz",
            "linkedin_url": "",
        }
    ]

    result = map_identity(rows)

    assert result == Identity(
        full_name="John Ronald Santos",
        email="ron.garcia.santos@dreamplanfix.com",
        phone="+63 900 000 0000",
        city="Makati",
        region="Metro Manila",
        country="Philippines",
        work_setup_preferences=("hybrid", "remote"),
        portfolio_url="https://ron.dreamplanfix.com",
        github_url="https://github.com/eringz",
        linkedin_url="",
    )

def test_build_master_profile_supports_ediuation_fallback_and_missing_sheets() -> None:
    sheets = {
        "identity": [
            {
                "full_name": "John Ronald Santos",
                "email": "ron.garcia.santos@dreamplanfix.com",
            }
        ],
        "ediuation": [
            {
                "education_id": "edu_01",
                "degree_or_program": "BS Computer Engineering",
                "institution": "Colegio de Montalban",
            }
        ],
        "skills": [
            {
                "skill_id": "sk_01",
                "skill_name": "Python",
            }
        ],
    }

    profile = build_master_profile(sheets)

    assert profile.identity is not None
    assert profile.identity.full_name == "John Ronald Santos"
    assert len(profile.education) == 1
    assert profile.education[0].education_id == "edu_01"
    assert len(profile.skills) == 1
    assert profile.experience_roles == []
    assert profile.experience_facts == []
    assert profile.certifications == []
    assert profile.projects == []
