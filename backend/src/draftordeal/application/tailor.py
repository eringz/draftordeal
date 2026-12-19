from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from draftordeal.application.matcher import (
    JobTarget,
    MatchResult,
    ScoredExperienceFact,
    ScoredProject,
    ScoredSkill,
    match_profile
)
from draftordeal.domain.models import Identity, ExperienceRole, ExperienceFact, Education, Certification
from draftordeal.infrastructure.excel_loader import MasterProfile


@dataclass(frozen=True)
class SelectionConfig:
    max_skills: int = 12
    max_projects: int = 4
    max_experience_facts: int = 10
    max_education: int = 3
    max_certifications: int = 4
    recent_role_cutoff_years: int = 7
    fallback_bullets_per_recent_role: int = 2
    
    def __post_init__(self) -> None:
        for field_name in (
            "max_skills", 
            "max_projects", 
            "max_experience_facts",
            "max_education",
            "max_certifications",
            "recent_role_cutoff_years",
            "fallback_bullets_per_recent_role"
        ):
            value = getattr(self, field_name)
            if value < 0:
                raise ValueError(f"{field_name} must be non-negative")
            

@dataclass(frozen=True)
class TailoredSelection:
    identity: Identity | None
    job_target: JobTarget
    selected_skills: list[ScoredSkill]
    selected_projects: list[ScoredProject]
    selected_experience_facts: list[ScoredExperienceFact]
    
@dataclass(frozen=True)
class TailoredExperienceGroup:
    role: ExperienceRole
    facts: list[ScoredExperienceFact]


def build_tailored_selection(
    identity: Identity | None,
    match_result: MatchResult,
    config: SelectionConfig = SelectionConfig(),
    all_skills: list | None = None,
    all_projects: list | None = None,
) -> TailoredSelection:
    selected_skills = list(match_result.scored_skills[: config.max_skills])
    if len(selected_skills) < config.max_skills and all_skills:
        seen_names = {s.skill.skill_name.strip().lower() for s in selected_skills}
        remaining = [
            sk for sk in all_skills
            if sk.skill_name.strip().lower() not in seen_names
        ]
        remaining.sort(key=lambda sk: (-sk.priority_weight, sk.skill_name.lower()))
        needed = config.max_skills - len(selected_skills)
        for sk in remaining[:needed]:
            selected_skills.append(ScoredSkill(skill=sk, score=sk.priority_weight, matched_terms=()))

    selected_projects = list(match_result.scored_projects[: config.max_projects])
    if len(selected_projects) < config.max_projects and all_projects:
        seen_proj_ids = {id(p.project) for p in selected_projects}
        seen_proj_names = {
            (p.project.project_name or "").strip().lower() for p in selected_projects
        }
        remaining_projects = [
            proj
            for proj in all_projects
            if id(proj) not in seen_proj_ids
            and (proj.project_name or "").strip().lower() not in seen_proj_names
        ]
        remaining_projects.sort(
            key=lambda proj: (
                -getattr(proj, "priority_weight", 0),
                (proj.project_name or "").lower(),
            )
        )
        needed_projects = config.max_projects - len(selected_projects)
        for proj in remaining_projects[:needed_projects]:
            selected_projects.append(
                ScoredProject(
                    project=proj,
                    score=getattr(proj, "priority_weight", 0),
                    matched_terms=(),
                )
            )

    return TailoredSelection(
        identity=identity,
        job_target=match_result.job_target,
        selected_skills=selected_skills,
        selected_projects=selected_projects,
        selected_experience_facts=match_result.scored_experience_facts[
            : config.max_experience_facts
        ],
    )
    
def _extract_year(date_text: str) -> int | None:
    cleaned = date_text.strip()
    if len(cleaned) < 4:
        return None
    
    year_prefix = cleaned[:4]
    if not year_prefix.isdigit():
        return None
    
    return int(year_prefix)      


def _is_recent_role(
    role: ExperienceRole,
    *,
    cutoff_years: int,
    reference_year: int
) -> bool:
    if role.is_current:
        return True
    
    end_year = _extract_year(role.end_date)
    if end_year is None:
        end_year = _extract_year(role.start_date)
    if end_year is None: 
        return True

    return end_year >= (reference_year - cutoff_years)

def _build_fallback_facts_for_role(
    role_id: str,
    all_facts: list[ExperienceFact],
    limit: int,
) -> list[ScoredExperienceFact]:
    if limit <= 0:
        return []
    
    role_facts = [fact for fact in all_facts if fact.experience_id == role_id]
    role_facts.sort(key=lambda fact: (-fact.priority_weight, fact.fact_id))
    
    return [
        ScoredExperienceFact(
            fact=fact,
            score=fact.priority_weight,
            matched_terms=(),
        )
        for fact in role_facts[:limit]
    ]
    
def group_selected_facts_by_role(
    experience_roles: list[ExperienceRole],
    selected_facts: list[ScoredExperienceFact],
    *,
    all_facts: list[ExperienceFact] | None = None,
    config: SelectionConfig = SelectionConfig(),
    reference_year: int | None = None,
    include_empty_roles: bool = False
) -> list[TailoredExperienceGroup]:
    active_year = reference_year if reference_year is not None else date.today().year
    
    facts_by_role: dict[str, list[ScoredExperienceFact]] = {}
    for scored_fact in selected_facts:
        role_id = scored_fact.fact.experience_id
        facts_by_role.setdefault(role_id, []).append(scored_fact)
    
    grouped: list[TailoredExperienceGroup] = []
    
    for role in experience_roles:
        is_recent = _is_recent_role(
            role,
            cutoff_years=config.recent_role_cutoff_years,
            reference_year=active_year,
        )
        matched_facts = facts_by_role.get(role.id, [])
        company_l = (role.company or "").lower()
        title_l = (role.job_title or "").lower()
        is_pinned_role = ("chevrolet alabang" in company_l and "parts consultant" in title_l and "warehouse" not in title_l)

        if not is_recent and not is_pinned_role and not include_empty_roles:
            continue

        if matched_facts:
            grouped.append(TailoredExperienceGroup(role=role, facts=matched_facts))
            continue

        if is_recent or is_pinned_role:
            fallback_facts = (
                _build_fallback_facts_for_role(
                    role.id,
                    all_facts,
                    config.fallback_bullets_per_recent_role,
                )
                if all_facts
                else []
            )
            if fallback_facts or include_empty_roles:
                grouped.append(TailoredExperienceGroup(role=role, facts=fallback_facts))
                continue

        if include_empty_roles:
            grouped.append(TailoredExperienceGroup(role=role, facts=[]))
            
    if not grouped and experience_roles:
        latest_role = experience_roles[0]
        fallback_facts = (
            _build_fallback_facts_for_role(
                latest_role.id,
                all_facts,
                config.fallback_bullets_per_recent_role,
            )
            if all_facts
            else []
        )
        grouped.append(TailoredExperienceGroup(role=latest_role, facts=fallback_facts))

    return grouped
def select_education(
    education_items: list[Education],
    limit: int,
) -> list[Education]:
    if limit <= 0:
        return []
    
    ordered = sorted(
        education_items,
        key=lambda item: (-item.priority_weight, -(_extract_year(item.end_date) or 0), item.education_id)
    )
    
    return ordered[:limit]

def select_certifications(
    certifications: list[Certification],
    limit: int,
) -> list[Certification]:
    if limit <= 0:
        return []
    
    ordered = sorted(
        certifications,
        key=lambda item: (-item.priority_weight, -( _extract_year(item.issue_date) or 0), item.cert_id)
    )
    
    return ordered[:limit]
    
@dataclass(frozen=True)
class TailoredResume:
    identity: Identity | None
    job_target: JobTarget
    experience_groups: list[TailoredExperienceGroup]
    selected_projects: list[ScoredProject]
    selected_skills: list[ScoredSkill]
    selected_education: list[Education] = field(default_factory=list)
    selected_certifications: list[Certification] = field(default_factory=list)
    summary: str | None = None
    
    
def build_tailored_resume(
    selection: TailoredSelection,
    experience_roles: list[ExperienceRole],
    *,
    all_facts: list[ExperienceFact] | None = None,
    education: list[Education] | None = None,
    certifications: list[Certification] | None = None,
    summary: str | None = None,
    config: SelectionConfig = SelectionConfig(),
    reference_year: int | None = None,
    include_empty_roles: bool = False
) -> TailoredResume:
    groups = group_selected_facts_by_role(
        experience_roles=experience_roles,
        selected_facts=selection.selected_experience_facts,
        all_facts=all_facts,
        config=config,
        reference_year=reference_year,
        include_empty_roles=include_empty_roles,
    )
    return TailoredResume(
        identity=selection.identity,
        job_target=selection.job_target,
        experience_groups=groups,
        selected_projects=selection.selected_projects,
        selected_skills=selection.selected_skills,
        selected_education=select_education(education or [], config.max_education),
        selected_certifications=select_certifications(certifications or [], config.max_certifications),
        summary=summary,
    )
    

def tailor_resume_from_profile(
    profile: MasterProfile,
    job_target: JobTarget,
    *,
    synonym_map: dict[str, str] | None = None,
    summary: str | None = None,
    config: SelectionConfig = SelectionConfig(),
    reference_year: int | None = None,
    include_empty_roles: bool = False,
) -> TailoredResume:
    match_result = match_profile(
        profile=profile,
        job_target=job_target,
        synonym_map=synonym_map,
    )
    selection = build_tailored_selection(
        identity=profile.identity,
        match_result=match_result,
        config=config,
        all_skills=profile.skills,
        all_projects=profile.projects,
    )
    return build_tailored_resume(
        selection=selection,
        experience_roles=profile.experience_roles,
        all_facts=profile.experience_facts,
        education=profile.education,
        certifications=profile.certifications,
        summary=summary,
        config=config,
        reference_year=reference_year,
        include_empty_roles=include_empty_roles,
    )

         
