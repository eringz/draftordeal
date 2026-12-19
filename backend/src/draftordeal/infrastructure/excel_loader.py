from __future__ import annotations
from dataclasses import dataclass, field


from io import BytesIO
from pathlib import Path
from typing import Any

from openpyxl import load_workbook
from openpyxl.worksheet.worksheet import Worksheet 

from draftordeal.domain.models import (
    Identity,
    ExperienceRole, 
    ExperienceFact,
    Skill,
    Education,
    Certification,
    Project
)


def _cell_to_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()

def _is_empty_row(values: Any) -> bool:
    return all(_cell_to_text(cell) == "" for cell in values)

def _iter_sheet_rows(worksheet: Worksheet) -> list[dict[str, Any]]:
    rows_iter = worksheet.iter_rows(values_only=True)
    header_row = next(rows_iter, None)
    
    if header_row is None:
        return []
    
    headers = [_cell_to_text(col) for col in header_row]
    records: list[dict[str, Any]] = []
    
    for row in rows_iter:
        if _is_empty_row(row):
            continue
        
        record: dict[str, Any] = {}
        for idx, header in enumerate(headers):
            if not header:
                continue
            cell_value = row[idx] if idx < len(row) else None
            record[header] = cell_value
            
        records.append(record)
    
    return records

def _split_csv_cell(value: Any) -> tuple[str, ...]:
    raw_text = _cell_to_text(value)
    if not raw_text:
        return ()

    return tuple(part.strip() for part in raw_text.split(",") if part.strip())

def load_workbook_sheets(workbook_path: str | Path) -> dict[str, list[dict[str, Any]]]:
    path = Path(workbook_path)
    if not path.exists():
        raise FileNotFoundError(f"Workbook not found: {path}")
    
    workbook = load_workbook(filename=path, data_only=True)
    try:
        return {
            sheet_name: _iter_sheet_rows(workbook[sheet_name]) for sheet_name in workbook.sheetnames
        }
    finally:
        workbook.close()

def load_workbook_from_bytes(content: bytes) -> dict[str, list[dict[str, Any]]]:
    if not content:
        raise ValueError("Uploaded workbook content is empty.")
    
    workbook = load_workbook(filename=BytesIO(content), data_only=True)
    try:
        return {
            sheet_name: _iter_sheet_rows(workbook[sheet_name]) for sheet_name in workbook.sheetnames
        }
    finally:
        workbook.close()
        
def map_skills(rows: list[dict[str, Any]]) -> list[Skill]:
    mapped_skills: list[Skill] = []

    for row in rows:
        raw_priority = _cell_to_text(row.get("priority_weight"))
        priority_weight = int(raw_priority) if raw_priority else 1

        mapped_skills.append(
            Skill(
                skill_id=_cell_to_text(row.get("skill_id")),
                skill_name=_cell_to_text(row.get("skill_name")),
                category=_cell_to_text(row.get("category")),
                proficiency_level=_cell_to_text(row.get("proficiency_level")),
                evidence_note=_cell_to_text(row.get("evidence_note")),
                tags=_split_csv_cell(row.get("tags")),
                priority_weight=priority_weight,
            )
        )

    return mapped_skills

def map_projects(rows: list[dict[str, Any]]) -> list[Project]:
    mapped_projects: list[Project] = []

    for row in rows:
        raw_priority = _cell_to_text(row.get("priority_weight"))
        priority_weight = int(raw_priority) if raw_priority else 1

        mapped_projects.append(
            Project(
                project_id=_cell_to_text(row.get("project_id")),
                project_name=_cell_to_text(row.get("project_name")),
                role_or_type=_cell_to_text(row.get("role_or_type")),
                tech_stack=_split_csv_cell(row.get("tech_stack")),
                summary=_cell_to_text(row.get("summary")),
                repo_or_url=_cell_to_text(row.get("repo_or_url")),
                tags=_split_csv_cell(row.get("tags")),
                priority_weight=priority_weight,
            )
        )

    return mapped_projects

def map_certifications(rows: list[dict[str, Any]]) -> list[Certification]:
    mapped_certifications: list[Certification] = []

    for row in rows:
        raw_priority = _cell_to_text(row.get("priority_weight"))
        priority_weight = int(raw_priority) if raw_priority else 1

        mapped_certifications.append(
            Certification(
                cert_id=_cell_to_text(row.get("cert_id")),
                credential_title=_cell_to_text(row.get("credential_title")),
                issuing_organization=_cell_to_text(row.get("issuing_organization")),
                issue_date=_cell_to_text(row.get("issue_date")),
                credential_type_or_id=_cell_to_text(row.get("credential_type_or_id")),
                verification_url=_cell_to_text(row.get("verification_url")),
                relevant_skills_summary=_cell_to_text(row.get("relevant_skills_summary")),
                tags=_split_csv_cell(row.get("tags")),
                priority_weight=priority_weight,
            )
        )

    return mapped_certifications

def map_education(rows: list[dict[str, Any]]) -> list[Education]:
    mapped_education: list[Education] = []

    for row in rows:
        raw_priority = _cell_to_text(row.get("priority_weight"))
        priority_weight = int(raw_priority) if raw_priority else 1

        mapped_education.append(
            Education(
                education_id=_cell_to_text(row.get("education_id")),
                degree_or_program=_cell_to_text(row.get("degree_or_program")),
                institution=_cell_to_text(row.get("institution")),
                start_date=_cell_to_text(row.get("start_date")),
                end_date=_cell_to_text(row.get("end_date")),
                status_or_notes=_cell_to_text(row.get("status_or_notes")),
                tags=_split_csv_cell(row.get("tags")),
                priority_weight=priority_weight,
            )
        )

    return mapped_education

def map_experience_roles(rows: list[dict[str, Any]]) -> list[ExperienceRole]:
    mapped_roles: list[ExperienceRole] = []

    for row in rows:
        mapped_roles.append(
            ExperienceRole(
                id=_cell_to_text(row.get("id")),
                company=_cell_to_text(row.get("company")),
                job_title=_cell_to_text(row.get("job_title")),
                start_date=_cell_to_text(row.get("start_date")),
                company_group_id=_cell_to_text(row.get("company_group_id")),
                end_date=_cell_to_text(row.get("end_date")),
                role_progression_note=_cell_to_text(row.get("role_progression_note")),
                location=_cell_to_text(row.get("location")),
                employment_type=_cell_to_text(row.get("employment_type")),
            )
        )

    return mapped_roles


def map_experience_facts(rows: list[dict[str, Any]]) -> list[ExperienceFact]:
    mapped_facts: list[ExperienceFact] = []

    for row in rows:
        raw_priority = _cell_to_text(row.get("priority_weight"))
        priority_weight = int(raw_priority) if raw_priority else 1

        mapped_facts.append(
            ExperienceFact(
                fact_id=_cell_to_text(row.get("fact_id")),
                experience_id=_cell_to_text(row.get("experience_id")),
                action=_cell_to_text(row.get("action")),
                method=_cell_to_text(row.get("method")),
                tools_used=_split_csv_cell(row.get("tools_used")),
                result=_cell_to_text(row.get("result")),
                tags=_split_csv_cell(row.get("tags")),
                priority_weight=priority_weight,
            )
        )

    return mapped_facts


def map_identity(rows: list[dict[str, Any]]) -> Identity | None:
    if not rows:
        return None

    is_kv = any(
        isinstance(r, dict) and ("key" in r or "KEY" in r) and ("value" in r or "VALUE" in r)
        for r in rows
    )

    if is_kv:
        kv: dict[str, Any] = {}
        for r in rows:
            raw_key = r.get("key") if "key" in r else r.get("KEY")
            raw_val = r.get("value") if "value" in r else r.get("VALUE")
            if raw_key is not None:
                norm_key = str(raw_key).strip().lower()
                if norm_key:
                    kv[norm_key] = raw_val
        row = kv
    else:
        row = rows[0]

    portfolio_val = row.get("portfolio_url") if row.get("portfolio_url") not in (None, "") else row.get("portfolio")

    return Identity(
        full_name=_cell_to_text(row.get("full_name")),
        email=_cell_to_text(row.get("email")),
        phone=_cell_to_text(row.get("phone")),
        city=_cell_to_text(row.get("city")),
        region=_cell_to_text(row.get("region")),
        country=_cell_to_text(row.get("country")),
        work_setup_preferences=_split_csv_cell(row.get("work_setup_preferences")),
        portfolio_url=_cell_to_text(portfolio_val),
        github_url=_cell_to_text(row.get("github_url") if row.get("github_url") not in (None, "") else row.get("github")),
        linkedin_url=_cell_to_text(row.get("linkedin_url") if row.get("linkedin_url") not in (None, "") else row.get("linkedin")),
    )

@dataclass(frozen=True)
class MasterProfile:
    identity: Identity | None
    experience_roles: list[ExperienceRole]
    experience_facts: list[ExperienceFact]
    skills: list[Skill]
    education: list[Education]
    certifications: list[Certification]
    projects: list[Project]


def build_master_profile(sheets: dict[str, list[dict[str, Any]]]) -> MasterProfile:
    education_rows = sheets.get("education")
    if education_rows is None:
        education_rows = sheets.get("ediuation", [])

    return MasterProfile(
        identity=map_identity(sheets.get("identity", [])),
        experience_roles=map_experience_roles(sheets.get("experience", [])),
        experience_facts=map_experience_facts(sheets.get("experience_bullets", [])),
        skills=map_skills(sheets.get("skills", [])),
        education=map_education(education_rows),
        certifications=map_certifications(sheets.get("certifications", [])),
        projects=map_projects(sheets.get("projects", [])),
    )
