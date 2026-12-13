from __future__ import annotations
import pytest

from draftordeal.application.matcher import extract_normalized_keywords, JobTarget, Skill, score_skills, Project, score_projects, ExperienceFact, score_experience_facts, MasterProfile, match_profile

def test_extract_normalized_keywords_deduplicates_and_resolves_synonyms() -> None:
    syn_map = {
        "py": "python",
        "postgres": "postgresql",
    }
    
    jd_text = "Looking for backend dev with PY, python and Postgres experience"
    
    result = extract_normalized_keywords(jd_text, synonym_map=syn_map)
    
    assert result == (
        "looking",
        "for",
        "backend",
        "dev",
        "with",
        "python",
        "and",
        "postgresql",
        "experience",
    )
    
def test_job_target_cleans_fields_and_rejects_empty_required() -> None:
    target = JobTarget(
        job_title="  Backend Engineer  ",
        job_description="  Needs Python and SQL experience.  ",
        company="  DreamPlanFix  ",
    )

    assert target.job_title == "Backend Engineer"
    assert target.job_description == "Needs Python and SQL experience."
    assert target.company == "DreamPlanFix"

    with pytest.raises(ValueError):
        JobTarget(job_title="   ", job_description="Valid JD")

    with pytest.raises(ValueError):
        JobTarget(job_title="Backend Engineer", job_description="   ")

def test_score_skills_matches_synonyms_and_sorts_by_score_and_priority() -> None:
    syn_map = {"py": "python", "postgres": "postgresql"}
    target = JobTarget(
        job_title="Python Backend Developer",
        job_description="Looking for experience with py, PostgreSQL, and SQL.",
    )
    skills = [
        Skill(skill_id="sk_1", skill_name="SQL", priority_weight=2),
        Skill(skill_id="sk_2", skill_name="Python", tags=("backend",), priority_weight=5),
        Skill(skill_id="sk_3", skill_name="Postgres", priority_weight=4),
        Skill(skill_id="sk_4", skill_name="Figma", priority_weight=5),
    ]

    ranked = score_skills(skills, target, synonym_map=syn_map)

    assert [item.skill.skill_id for item in ranked] == ["sk_2", "sk_3", "sk_1"]
    assert ranked[0].score == 25
    assert ranked[0].matched_terms == ("backend", "python")
    assert ranked[1].score == 14
    assert ranked[1].matched_terms == ("postgresql",)
    assert ranked[2].score == 12
    assert ranked[2].matched_terms == ("sql",)

def test_score_projects_matches_stack_and_tags_and_sorts() -> None:
    syn_map = {"py": "python"}
    target = JobTarget(
        job_title="Python Automation Engineer",
        job_description="Needs py automation and pytest testing.",
    )
    projects = [
        Project(
            project_id="proj_1",
            project_name="DraftorDeal",
            tech_stack=("py", "pytest"),
            tags=("automation",),
            priority_weight=5,
        ),
        Project(
            project_id="proj_2",
            project_name="Expense Tracker",
            tech_stack=("java",),
            priority_weight=3,
        ),
    ]

    ranked = score_projects(projects, target, synonym_map=syn_map)

    assert [item.project.project_id for item in ranked] == ["proj_1"]
    assert ranked[0].score == 35
    assert ranked[0].matched_terms == ("automation", "pytest", "python")


def test_score_experience_facts_matches_fields_and_sorts() -> None:
    syn_map = {"py": "python"}
    target = JobTarget(
        job_title="Python Data Engineer",
        job_description="Looking for py pipeline automation and reporting.",
    )
    facts = [
        ExperienceFact(
            fact_id="fact_01",
            experience_id="exp_01",
            action="Automated py data pipeline",
            tools_used=("py",),
            tags=("automation", "reporting"),
            priority_weight=4,
        ),
        ExperienceFact(
            fact_id="fact_02",
            experience_id="exp_02",
            action="Handled customer chat tickets",
            priority_weight=5,
        ),
    ]

    ranked = score_experience_facts(facts, target, synonym_map=syn_map)

    assert [item.fact.fact_id for item in ranked] == ["fact_01"]
    assert ranked[0].score == 54
    assert ranked[0].matched_terms == (
        "automation",
        "data",
        "pipeline",
        "python",
        "reporting",
    )


def test_match_profile_aggregates_all_scored_sections() -> None:
    syn_map = {"py": "python"}
    profile = MasterProfile(
        identity=None,
        experience_roles=[],
        experience_facts=[
            ExperienceFact(
                fact_id="fact_01",
                experience_id="exp_01",
                action="Built py automation script",
                priority_weight=4,
            )
        ],
        skills=[
            Skill(skill_id="sk_01", skill_name="Python", priority_weight=5),
        ],
        education=[],
        certifications=[],
        projects=[
            Project(
                project_id="proj_01",
                project_name="DraftorDeal",
                tech_stack=("py",),
                priority_weight=5,
            )
        ],
    )
    target = JobTarget(
        job_title="Python Developer",
        job_description="Looking for py automation experience.",
    )

    result = match_profile(profile, target, synonym_map=syn_map)

    assert result.job_target == target
    assert "python" in result.extracted_keywords
    assert [s.skill.skill_id for s in result.scored_skills] == ["sk_01"]
    assert [p.project.project_id for p in result.scored_projects] == ["proj_01"]
    assert [f.fact.fact_id for f in result.scored_experience_facts] == ["fact_01"]
