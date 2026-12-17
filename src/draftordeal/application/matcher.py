from __future__ import annotations

from dataclasses import dataclass
import re

from draftordeal.domain.models import (
    ExperienceFact,
    Project,
    Skill,
    _clean_optional_text,
    _clean_required_text,
)
from draftordeal.infrastructure.excel_loader import MasterProfile
from draftordeal.infrastructure.synonym_loader import resolve_synonym

_TOKEN_PATTERN = re.compile(r"[a-z0-9+#.]+")

_STOPWORDS = {
    "a",
    "an",
    "the",
    "and",
    "or",
    "of",
    "on",
    "in",
    "at",
    "to",
    "for",
    "with",
    "by",
    "from",
    "as",
    "is",
    "are",
    "was",
    "were",
    "be",
    "been",
    "being",
    "have",
    "has",
    "had",
    "do",
    "does",
    "did",
    "using",
    "use",
    "used",
    "etc",
}


def extract_normalized_keywords(
    text: str,
    synonym_map: dict[str, str] | None = None,
) -> tuple[str, ...]:
    if not text or not text.strip():
        return ()

    active_map = synonym_map or {}
    seen: set[str] = set()
    keywords: list[str] = []

    for match in _TOKEN_PATTERN.findall(text.lower()):
        cleaned = match.strip(".")
        if not cleaned:
            continue

        resolved = resolve_synonym(cleaned, active_map)
        if resolved and resolved not in _STOPWORDS and resolved not in seen:
            seen.add(resolved)
            keywords.append(resolved)

    return tuple(keywords)


@dataclass(frozen=True)
class JobTarget:
    job_title: str
    job_description: str
    company: str = ""

    def __post_init__(self) -> None:
        cleaned_job_title = _clean_required_text(self.job_title, "job_title")
        cleaned_job_description = _clean_required_text(self.job_description, "job_description")
        cleaned_company = _clean_optional_text(self.company, "company")

        object.__setattr__(self, "job_title", cleaned_job_title)
        object.__setattr__(self, "job_description", cleaned_job_description)
        object.__setattr__(self, "company", cleaned_company)


@dataclass(frozen=True)
class ScoredSkill:
    skill: Skill
    score: int
    matched_terms: tuple[str, ...]


_PROGRAMMER_ROLE_KEYWORDS = {
    "programmer",
    "developer",
    "software",
    "coding",
    "code",
    "debug",
    "debugging",
    "application",
    "app",
    "web",
    "backend",
    "frontend",
    "fullstack",
    "full-stack",
    "api",
    "database",
    "sql",
    "programming",
}

_DEV_SKILL_HINTS = {
    "programming",
    "developer",
    "development",
    "software",
    "web",
    "code",
    "python",
    "java",
    "javascript",
    "typescript",
    "html",
    "css",
    "sql",
    "database",
    "git",
    "api",
    "react",
    "node",
    "kotlin",
    "c#",
    "dotnet",
    "automation",
}

_ANALYTICS_ROLE_KEYWORDS = {
    "analyst",
    "analytics",
    "analysis",
    "data",
    "bi",
    "business",
    "intelligence",
    "reporting",
    "report",
    "reports",
    "dashboard",
    "dashboards",
    "metrics",
    "kpi",
    "excel",
    "spreadsheet",
    "spreadsheets",
    "tableau",
    "powerbi",
    "qlik",
    "statistics",
    "modelling",
    "modeling",
    "storytelling",
}

_ANALYTICS_SKILL_HINTS = {
    "analyst",
    "analytics",
    "analysis",
    "data",
    "bi",
    "business",
    "intelligence",
    "reporting",
    "report",
    "reports",
    "dashboard",
    "dashboards",
    "metrics",
    "kpi",
    "excel",
    "spreadsheet",
    "spreadsheets",
    "tableau",
    "powerbi",
    "qlik",
    "sql",
    "database",
    "automation",
    "python",
}


def score_skills(
    skills: list[Skill],
    job_target: JobTarget,
    synonym_map: dict[str, str] | None = None,
) -> list[ScoredSkill]:
    active_map = synonym_map or {}
    job_keywords = set(
        extract_normalized_keywords(
            f"{job_target.job_title} {job_target.job_description}",
            synonym_map=active_map,
        )
    )

    if not job_keywords:
        return []

    is_programmer_target = bool(job_keywords & _PROGRAMMER_ROLE_KEYWORDS)
    is_analytics_target = bool(job_keywords & _ANALYTICS_ROLE_KEYWORDS)

    scored: list[ScoredSkill] = []
    for skill in skills:
        candidate_terms = set(extract_normalized_keywords(skill.skill_name, synonym_map=active_map))
        cat_terms = set(extract_normalized_keywords(skill.category or "", synonym_map=active_map))

        for tag in skill.tags:
            resolved_tag = resolve_synonym(tag, active_map)
            if resolved_tag:
                candidate_terms.add(resolved_tag)

        matched = tuple(sorted(candidate_terms & job_keywords))
        has_dev_affinity = bool((candidate_terms | cat_terms) & _DEV_SKILL_HINTS)
        has_analytics_affinity = bool((candidate_terms | cat_terms) & _ANALYTICS_SKILL_HINTS)

        if (
            not matched
            and not (is_programmer_target and has_dev_affinity)
            and not (is_analytics_target and has_analytics_affinity)
        ):
            continue

        dev_boost = 15 if (is_programmer_target and has_dev_affinity) else 0
        analytics_boost = 15 if (is_analytics_target and has_analytics_affinity) else 0
        total_score = (len(matched) * 10) + dev_boost + analytics_boost + skill.priority_weight
        scored.append(
            ScoredSkill(
                skill=skill,
                score=total_score,
                matched_terms=matched,
            )
        )

    scored.sort(
        key=lambda item: (-item.score, -item.skill.priority_weight, item.skill.skill_name.lower())
    )

    return scored


@dataclass(frozen=True)
class ScoredProject:
    project: Project
    score: int
    matched_terms: tuple[str, ...]


def score_projects(
    projects: list[Project],
    job_target: JobTarget,
    synonym_map: dict[str, str] | None = None,
) -> list[ScoredProject]:
    active_map = synonym_map or {}
    job_keywords = set(
        extract_normalized_keywords(
            f"{job_target.job_title} {job_target.job_description}",
            synonym_map=active_map,
        )
    )

    if not job_keywords:
        return []

    scored: list[ScoredProject] = []
    for project in projects:
        candidate_terms = set(
            extract_normalized_keywords(project.project_name, synonym_map=active_map)
        )

        for item in (*project.tech_stack, *project.tags):
            for kw in extract_normalized_keywords(item, synonym_map=active_map):
                candidate_terms.add(kw)

        matched = tuple(sorted(candidate_terms & job_keywords))
        if not matched:
            continue

        total_score = (len(matched) * 10) + project.priority_weight
        scored.append(
            ScoredProject(
                project=project,
                score=total_score,
                matched_terms=matched,
            )
        )

    scored.sort(
        key=lambda item: (-item.score, -item.project.priority_weight, item.project.project_name.lower())
    )

    return scored


@dataclass(frozen=True)
class ScoredExperienceFact:
    fact: ExperienceFact
    score: int
    matched_terms: tuple[str, ...]


def score_experience_facts(
    facts: list[ExperienceFact],
    job_target: JobTarget,
    synonym_map: dict[str, str] | None = None,
) -> list[ScoredExperienceFact]:
    active_map = synonym_map or {}
    job_keywords = set(
        extract_normalized_keywords(
            f"{job_target.job_title} {job_target.job_description}",
            synonym_map=active_map,
        )
    )

    if not job_keywords:
        return []

    is_analytics_target = bool(job_keywords & _ANALYTICS_ROLE_KEYWORDS)
    analytics_fact_hints = {
        "data",
        "dataset",
        "datasets",
        "report",
        "reports",
        "reporting",
        "dashboard",
        "dashboards",
        "analytics",
        "analysis",
        "metric",
        "metrics",
        "kpi",
        "excel",
        "spreadsheet",
        "spreadsheets",
        "sql",
        "database",
        "query",
        "queries",
        "clean",
        "cleaning",
        "validate",
        "validation",
        "reconcile",
        "forecast",
        "modeling",
        "modelling",
    }
    scored: list[ScoredExperienceFact] = []

    for fact in facts:
        candidate_terms: set[str] = set()
        text_sources = (
            fact.action,
            fact.method,
            fact.result,
            *fact.tools_used,
            *fact.tags,
        )

        for source in text_sources:
            for kw in extract_normalized_keywords(source, synonym_map=active_map):
                candidate_terms.add(kw)

        matched = tuple(sorted(candidate_terms & job_keywords))
        if not matched:
            continue

        has_analytics_affinity = bool(candidate_terms & analytics_fact_hints)
        analytics_boost = 15 if (is_analytics_target and has_analytics_affinity) else 0
        total_score = (len(matched) * 10) + analytics_boost + fact.priority_weight
        scored.append(
            ScoredExperienceFact(
                fact=fact,
                score=total_score,
                matched_terms=matched,
            )
        )

    scored.sort(
        key=lambda item: (-item.score, -item.fact.priority_weight, item.fact.fact_id)
    )
    return scored


@dataclass(frozen=True)
class MatchResult:
    job_target: JobTarget
    extracted_keywords: tuple[str, ...]
    scored_skills: list[ScoredSkill]
    scored_projects: list[ScoredProject]
    scored_experience_facts: list[ScoredExperienceFact]


def match_profile(
    profile: MasterProfile,
    job_target: JobTarget,
    synonym_map: dict[str, str] | None = None,
) -> MatchResult:
    active_map = synonym_map or {}
    extracted = extract_normalized_keywords(
        f"{job_target.job_title} {job_target.job_description}",
        synonym_map=active_map,
    )

    return MatchResult(
        job_target=job_target,
        extracted_keywords=extracted,
        scored_skills=score_skills(profile.skills, job_target, synonym_map=active_map),
        scored_projects=score_projects(profile.projects, job_target, synonym_map=active_map),
        scored_experience_facts=score_experience_facts(
            profile.experience_facts, job_target, synonym_map=active_map
        ),
    )

