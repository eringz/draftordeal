from __future__ import annotations
from dataclasses import dataclass, field
import re

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_YEAR_MONTH_PATTERN = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")

def _clean_required_text(value: str, field_name: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    
    cleaned = value.strip()
    
    if not cleaned:
        raise ValueError(f"{field_name} must not be empty")
    
    return cleaned

def _clean_optional_text(value: str, field_name: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    
    return value.strip()

def _clean_str_tuple(values: tuple[str, ...], field_name: str) -> tuple[str, ...]:
    if not isinstance(values, tuple):
        raise ValueError(f"{field_name} must be a group of strings")
    
    cleaned_items: list[str] = [] 
    
    for item in values:
        if not isinstance(item, str):
            raise ValueError(f"All items in {field_name} must be strings")
        
        stripped = item.strip()
        
        if stripped:
            cleaned_items.append(stripped)
            
    return tuple(cleaned_items)

def _clean_priority_weight(value: int, field_name: str, lowest: int, highest: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{field_name} must be an integer")
    if not lowest <= value <= highest:
        raise ValueError(f"{field_name} must be between {lowest} and {highest}")
    
    return value
        

@dataclass(frozen=True)
class Identity:
    full_name: str
    email: str
    phone: str = ""
    city: str = ""
    region: str = ""
    country: str = ""
    work_setup_preferences: tuple[str, ...] = ()
    portfolio_url: str = ""
    github_url: str = ""
    linkedin_url: str = ""
    
    def __post_init__(self) -> None:
        cleaned_name = _clean_required_text(self.full_name, "full_name")
        cleaned_email = _clean_required_text(self.email, "email")
        
        if not _EMAIL_PATTERN.match(cleaned_email):
            raise ValueError(f"Email must be a valid email address")
        
        object.__setattr__(self, "full_name", cleaned_name)
        object.__setattr__(self, "email", cleaned_email)
        object.__setattr__(self, "phone", _clean_optional_text(self.phone, "phone"))
        object.__setattr__(self, "city", _clean_optional_text(self.city, "city"))
        object.__setattr__(self, "region", _clean_optional_text(self.region, "region"))
        object.__setattr__(self, "country", _clean_optional_text(self.country, "country"))
        object.__setattr__(
            self, 
            "work_setup_preferences", 
            _clean_str_tuple(self.work_setup_preferences, "work_preferences")
        )
        object.__setattr__(self, "portfolio_url", _clean_optional_text(self.portfolio_url, "portfolio_url"))
        object.__setattr__(self, "github_url", _clean_optional_text(self.github_url, "github_url"))
        object.__setattr__(self, "linkedin_url", _clean_optional_text(self.linkedin_url, "linkedin_url"))
        
    def formatted_location(self) -> str:
        parts = [part for part in (self.city, self.region, self.country) if part]
        
        return ", ".join(parts)
        

@dataclass(frozen=True)
class ExperienceRole:
    id: str
    company: str
    job_title: str 
    start_date: str 
    company_group_id: str = ""
    end_date: str = ""
    role_progression_note: str = ""
    location: str = ""
    employment_type: str = ""

    def __post_init__(self) -> None: 
        cleaned_id = _clean_required_text(self.id, "id")
        cleaned_company = _clean_required_text(self.company, "company")
        cleaned_job_title = _clean_required_text(self.job_title, "job_title")
        cleaned_start_date = _clean_required_text(self.start_date, "start_date")
        
        if not _YEAR_MONTH_PATTERN.match(cleaned_start_date):
            raise ValueError("Start date must follow YYYY-MM format")
        
        cleaned_end_date = _clean_optional_text(self.end_date, "end_date")
        if cleaned_end_date:
            if cleaned_end_date.lower() == "present":
                 cleaned_end_date = "Present"
            elif not _YEAR_MONTH_PATTERN.match(cleaned_end_date):
                raise ValueError("End date must follow YYYY-MM format")
            elif cleaned_end_date < cleaned_start_date:
                raise ValueError("end date cannot be earlier than start date")
            
        object.__setattr__(self, "id", cleaned_id)
        object.__setattr__(self, "company", cleaned_company)
        object.__setattr__(self, "job_title", cleaned_job_title)
        object.__setattr__(self, "start_date", cleaned_start_date)
        object.__setattr__(
            self, 
            "company_group_id", 
            _clean_optional_text(self.company_group_id, "company_group_id")
        )
        object.__setattr__(
            self,
            "end_date",
            cleaned_end_date
        )
        object.__setattr__(
            self,
            "role_progression_note",
            _clean_optional_text(self.role_progression_note, "role_progression_note")
        )
        object.__setattr__(
            self,
            "location",
            _clean_optional_text(self.location, "location")
        )
        object.__setattr__(
            self,
            "employment_type",
            _clean_optional_text(self.employment_type, "employment_type")
        )
        
    @property
    def is_current(self) -> bool:
        return self.end_date == "Present"
    
    def date_range_label(self) -> str:
        if not self.end_date:
            return self.start_date
        
        return f"{self.start_date} - {self.end_date}"
        
@dataclass(frozen=True)
class ExperienceFact:
    fact_id: str
    experience_id: str
    action: str
    method: str = ""
    tools_used: tuple[str, ...] = ()
    result: str = ""
    tags: tuple[str, ...] = ()
    priority_weight: int = 1

    def __post_init__(self) -> None:
        cleaned_fact_id = _clean_required_text(self.fact_id, "fact_id")
        cleaned_experience_id = _clean_required_text(self.experience_id, "experience_id")
        cleaned_action = _clean_required_text(self.action, "action")
        
        cleaned_priority_weight = _clean_priority_weight(self.priority_weight, "priority_weight", 1, 5)
        
        object.__setattr__(self, "fact_id", cleaned_fact_id)
        object.__setattr__(self, "experience_id", cleaned_experience_id)
        object.__setattr__(self, "action", cleaned_action)
        object.__setattr__(
            self,
            "method",
            _clean_optional_text(self.method, "method")
        )
        object.__setattr__(
            self,
            "tools_used",
            _clean_str_tuple(self.tools_used, "tools_used")
        )
        object.__setattr__(
            self,
            "result",
            _clean_optional_text(self.result, "result")
        )
        object.__setattr__(
            self,
            "tags",
            _clean_str_tuple(self.tags, "tags")
        )
        object.__setattr__(self, "priority_weight", cleaned_priority_weight)
        
    def has_tag(self, tag: str) -> bool:
        target = tag.strip().lower()
        
        if not target:
            return False
        
        return any(existing.lower() == target for existing in self.tags)

@dataclass(frozen=True)
class Skill:
    skill_id: str
    skill_name: str
    category: str = ""
    proficiency_level: str = ""
    evidence_note: str = ""
    tags: tuple[str, ...] = ()
    priority_weight: int = 1

    def __post_init__(self) -> None:
        cleaned_skill_id = _clean_required_text(self.skill_id, "skill_id")
        cleaned_skill_name = _clean_required_text(self.skill_name, "skill_name")
        
        cleaned_priority_weight = _clean_priority_weight(self.priority_weight, "priority_weight", 1, 5)
                    
        
        object.__setattr__(self, "skill_id", cleaned_skill_id)
        object.__setattr__(self, "skill_name", cleaned_skill_name)
        object.__setattr__(
            self,
            "category",
            _clean_optional_text(self.category, "category")
        )
        object.__setattr__(
            self,
            "proficiency_level",
            _clean_optional_text(self.proficiency_level, "proficiency_level")
        )
        object.__setattr__(
            self,
            "evidence_note",
            _clean_optional_text(self.evidence_note, "evidence_note")
        )
        object.__setattr__(
            self,
            "tags",
            _clean_str_tuple(self.tags, "tags")
        )
        object.__setattr__(self, "priority_weight", cleaned_priority_weight)
        
    def has_tag(self, tag: str) -> bool:
                target = tag.strip().lower()
                
                if not target:
                    return False
                
                return any(existing.lower() == target for existing in self.tags)    

@dataclass(frozen=True)
class Education:
    education_id: str
    degree_or_program: str
    institution: str
    start_date: str = ""
    end_date: str = ""
    status_or_notes: str = ""
    tags: tuple[str, ...] = ()
    priority_weight: int = 1

    def __post_init__(self) -> None:
        cleaned_education_id = _clean_required_text(self.education_id, "education_id")
        cleaned_degree_or_program = _clean_required_text(self.degree_or_program, "degree_or_program")
        cleaned_institution = _clean_required_text(self.institution, "institution")
        
        cleaned_start_date = _clean_optional_text(self.start_date, "start_date")
        if cleaned_start_date and not _YEAR_MONTH_PATTERN.match(cleaned_start_date):
            raise ValueError("Start date must follow YYYY-MM format")
        
        cleaned_end_date = _clean_optional_text(self.end_date, "end_date")
        if cleaned_end_date:
            if cleaned_end_date.lower() == "present":
                cleaned_end_date = "Present"
            elif not _YEAR_MONTH_PATTERN.match(cleaned_end_date):
                raise ValueError("End date must follow YYYY-MM format or Present")
            elif cleaned_start_date and cleaned_end_date < cleaned_start_date:
                raise ValueError("End date cannot be earlier than start date")
            
        cleaned_priority_weight = _clean_priority_weight(self.priority_weight, "priority_weight", 1, 5)
            
        object.__setattr__(self, "education_id", cleaned_education_id)
        object.__setattr__(self, "degree_or_program", cleaned_degree_or_program)
        object.__setattr__(self, "institution", cleaned_institution)
        object.__setattr__(self, "start_date", cleaned_start_date)
        object.__setattr__(self, "end_date", cleaned_end_date)
        object.__setattr__(
            self,
            "status_or_notes",
            _clean_optional_text(self.status_or_notes, "status_or_notes")
        )
        object.__setattr__(
            self,
            "tags",
            _clean_str_tuple(self.tags, "tags")
        )
        object.__setattr__(self, "priority_weight", cleaned_priority_weight)
    
    def date_range_label(self) -> str:
        if self.start_date and self.end_date:
            return f"{self.start_date} - {self.end_date}"
        return self.start_date or self.end_date
            
    def has_tag(self, tag: str) -> bool:
        target = tag.strip().lower()
        
        if not target:
            return False
        
        return any(existing.lower() == target for existing in self.tags)    
    
@dataclass(frozen=True)
class Certification:
    cert_id: str
    credential_title: str
    issuing_organization: str
    issue_date: str = ""
    credential_type_or_id: str = ""
    verification_url: str = ""
    relevant_skills_summary: str = ""
    tags: tuple[str, ...] = ()
    priority_weight: int = 1

    def __post_init__(self) -> None:
        cleaned_cert_id = _clean_required_text(self.cert_id, "cert_id")
        cleaned_credential_title = _clean_required_text(self.credential_title, "credential_title")
        cleaned_issuing_organization = _clean_required_text(self.issuing_organization, "issuing_organization")
        cleaned_priority_weight = _clean_priority_weight(self.priority_weight, "priority_weight", 1, 5)
        
        object.__setattr__(self, "cert_id", cleaned_cert_id)
        object.__setattr__(self, "credential_title", cleaned_credential_title)
        object.__setattr__(self, "issuing_organization", cleaned_issuing_organization)
        object.__setattr__(
            self,
            "issue_date",
            _clean_optional_text(self.issue_date, "issue_date")
        )
        object.__setattr__(
            self,
            "credential_type_or_id",
            _clean_optional_text(self.credential_type_or_id, "credential_type_or_id")
        )
        object.__setattr__(
            self,
            "verification_url",
            _clean_optional_text(self.verification_url, "verification_url")
        )
        object.__setattr__(
            self,
            "relevant_skills_summary",
            _clean_optional_text(self.relevant_skills_summary, "relevant_skills_summary")
        )
        object.__setattr__(
            self,
            "tags",
            _clean_str_tuple(self.tags, "tags")
        )
        object.__setattr__(
            self,
            "priority_weight",
            cleaned_priority_weight
        )
    
    def has_tag(self, tag: str) -> bool:
        target = tag.strip().lower()
        if not target:
            return False
        
        return any(existing.lower() == target for existing in self.tags)

@dataclass(frozen=True)
class Project:
    project_id: str
    project_name: str
    role_or_type: str = ""
    tech_stack: tuple[str, ...] = ()
    summary: str = ""
    repo_or_url: str = ""
    tags: tuple[str, ...] = ()
    priority_weight: int = 1
    
    def __post_init__(self) -> None:
        cleaned_project_id = _clean_required_text(self.project_id, "project_id")
        cleaned_project_name = _clean_required_text(self.project_name, "project_name")
        cleaned_priority_weight = _clean_priority_weight(self.priority_weight, "priority_weight", 1, 5)

        object.__setattr__(self, "project_id", cleaned_project_id)
        object.__setattr__(self, "project_name", cleaned_project_name)
        object.__setattr__(
            self,
            "role_or_type",
            _clean_optional_text(self.role_or_type, "role_or_type")
        )
        object.__setattr__(
            self,
            "tech_stack",
            _clean_str_tuple(self.tech_stack, "tech_stack")
        )
        object.__setattr__(
            self,
            "summary",
            _clean_optional_text(self.summary, "summary")
        )
        object.__setattr__(
            self,
            "repo_or_url",
            _clean_optional_text(self.repo_or_url, "repo_or_url")
        )
        object.__setattr__(
            self,
            "tags",
            _clean_str_tuple(self.tags, "tags")
        )
        object.__setattr__(
            self,
            "priority_weight",
            cleaned_priority_weight
        )
        
    def has_tag(self, tag: str) -> bool:
        target = tag.strip().lower()
        if not target:
            return False
        
        return any(existing.lower() == target for existing in self.tags)
    

