from __future__ import annotations

import pytest

from draftordeal.application.matcher import (
    JobTarget,
    MatchResult,
    ScoredExperienceFact,
    ScoredProject,
    ScoredSkill,
    match_profile
)
from draftordeal.application.tailor import (
    SelectionConfig,
    build_tailored_selection,
    group_selected_facts_by_role,
    TailoredSelection,
    build_tailored_resume,    
    tailor_resume_from_profile
)
from draftordeal.domain.models import (
    ExperienceFact,
    ExperienceRole,
    Identity,
    Project,
    Skill,
    Education,
    Certification,
    
)

from draftordeal.infrastructure.excel_loader import MasterProfile


def test_build_tailored_selection_applies_limits_and_rejects_negative_config() -> None:
    with pytest.raises(ValueError):
        SelectionConfig(max_skills=-1)

    target = JobTarget(
        job_title="Python Backend Engineer",
        job_description="Python and automation role.",
    )
    identity = Identity(
        full_name="John Ronald Santos",
        email="ron@dreamplanfix.com",
    )

    match_result = MatchResult(
        job_target=target,
        extracted_keywords=("python", "automation"),
        scored_skills=[
            ScoredSkill(Skill(skill_id="s1", skill_name="Python"), score=25, matched_terms=("python",)),
            ScoredSkill(Skill(skill_id="s2", skill_name="SQL"), score=12, matched_terms=("sql",)),
        ],
        scored_projects=[
            ScoredProject(
                Project(project_id="p1", project_name="DraftorDeal"),
                score=25,
                matched_terms=("python",),
            ),
            ScoredProject(
                Project(project_id="p2", project_name="QuickChat"),
                score=15,
                matched_terms=("automation",),
            ),
        ],
        scored_experience_facts=[
            ScoredExperienceFact(
                ExperienceFact(fact_id="f1", experience_id="e1", action="Built Python tool"),
                score=24,
                matched_terms=("python",),
            ),
        ],
    )

    selection = build_tailored_selection(
        identity=identity,
        match_result=match_result,
        config=SelectionConfig(max_skills=1, max_projects=1, max_experience_facts=1),
    )

    assert selection.identity == identity
    assert selection.job_target == target
    assert [s.skill.skill_id for s in selection.selected_skills] == ["s1"]
    assert [p.project.project_id for p in selection.selected_projects] == ["p1"]
    assert [f.fact.fact_id for f in selection.selected_experience_facts] == ["f1"]


def test_group_selected_facts_by_role_applies_recent_cutoff_and_fallback_bullets() -> None:
    recent_current_role = ExperienceRole(
        id="exp_recent",
        job_title="Customer Service Representative",
        company="Foundever",
        start_date="2025-11",
        end_date="Present",
    )
    matched_mid_role = ExperienceRole(
        id="exp_bi",
        job_title="Business Intelligence Analyst",
        company="Teleperformance",
        start_date="2023-09",
        end_date="2025-06",
    )
    old_unmatched_role = ExperienceRole(
        id="exp_old",
        job_title="Parts Consultant",
        company="Chevrolet Alabang",
        start_date="2015-08",
        end_date="2018-12",
    )

    all_facts = [
        ExperienceFact(
            fact_id="f_recent_low",
            experience_id="exp_recent",
            action="Resolved customer inquiries",
            priority_weight=2,
        ),
        ExperienceFact(
            fact_id="f_recent_high",
            experience_id="exp_recent",
            action="Maintained high CSAT score",
            priority_weight=5,
        ),
        ExperienceFact(
            fact_id="f_bi_1",
            experience_id="exp_bi",
            action="Built Excel reporting dashboards",
            priority_weight=4,
        ),
        ExperienceFact(
            fact_id="f_old_1",
            experience_id="exp_old",
            action="Managed automotive parts inventory",
            priority_weight=5,
        ),
    ]

    selected_facts = [
        ScoredExperienceFact(
            fact=all_facts[2],
            score=24,
            matched_terms=("reporting", "excel"),
        ),
    ]

    grouped = group_selected_facts_by_role(
        [recent_current_role, matched_mid_role, old_unmatched_role],
        selected_facts,
        all_facts=all_facts,
        config=SelectionConfig(
            recent_role_cutoff_years=7,
            fallback_bullets_per_recent_role=1,
        ),
        reference_year=2026,
    )

    assert [g.role.id for g in grouped] == ["exp_recent", "exp_bi"]
    assert [f.fact.fact_id for f in grouped[0].facts] == ["f_recent_high"]
    assert grouped[0].facts[0].matched_terms == ()
    assert [f.fact.fact_id for f in grouped[1].facts] == ["f_bi_1"]

def test_build_tailored_resume_assembles_groups_projects_and_skills() -> None:
    target = JobTarget(
        job_title="Python Automation Engineer",
        job_description="Python scripting and reporting.",
    )
    identity = Identity(
        full_name="John Ronald Santos",
        email="ron@dreamplanfix.com",
    )
    role = ExperienceRole(
        id="exp_01",
        company="Acme Corp",
        job_title="Automation Engineer",
        start_date="2024-01",
        end_date="Present",
    )
    fact = ExperienceFact(
        fact_id="fact_01",
        experience_id="exp_01",
        action="Built Python automation scripts",
        priority_weight=5,
    )
    skill = Skill(skill_id="sk_01", skill_name="Python", priority_weight=5)
    project = Project(project_id="pr_01", project_name="DraftorDeal", priority_weight=5)

    selection = TailoredSelection(
        identity=identity,
        job_target=target,
        selected_skills=[ScoredSkill(skill=skill, score=25, matched_terms=("python",))],
        selected_projects=[ScoredProject(project=project, score=25, matched_terms=("python",))],
        selected_experience_facts=[
            ScoredExperienceFact(fact=fact, score=25, matched_terms=("python",))
        ],
    )

    resume = build_tailored_resume(
        selection=selection,
        experience_roles=[role],
        all_facts=[fact],
        reference_year=2026,
    )

    assert resume.identity == identity
    assert resume.job_target == target
    assert len(resume.experience_groups) == 1
    assert resume.experience_groups[0].role.id == "exp_01"
    assert [f.fact.fact_id for f in resume.experience_groups[0].facts] == ["fact_01"]
    assert [p.project.project_id for p in resume.selected_projects] == ["pr_01"]
    assert [s.skill.skill_id for s in resume.selected_skills] == ["sk_01"]


def test_build_tailored_resume_selects_and_orders_education_and_certifications() -> None:
    target = JobTarget(
        job_title="Software Engineer",
        job_description="Python and Java backend development.",
    )
    selection = TailoredSelection(
        identity=Identity(full_name="John Ronald Santos", email="ron@dreamplanfix.com"),
        job_target=target,
        selected_skills=[],
        selected_projects=[],
        selected_experience_facts=[],
    )
    edu_older = Education(
        education_id="edu_1",
        degree_or_program="Technical Degree in Automobile Mechanic",
        institution="Don Bosco Makati",
        end_date="2007-09",
        priority_weight=2,
    )
    edu_degree = Education(
        education_id="edu_2",
        degree_or_program="BS in Computer Engineering",
        institution="Colegio de Montalban",
        end_date="2024-06",
        priority_weight=5,
    )
    cert_low = Certification(
        cert_id="cert_1",
        credential_title="Web Fundamentals",
        issuing_organization="Village88",
        issue_date="2023-07",
        priority_weight=3,
    )
    cert_high = Certification(
        cert_id="cert_2",
        credential_title="Programming (Java) NC III",
        issuing_organization="TESDA",
        issue_date="2026-11",
        priority_weight=5,
    )

    resume = build_tailored_resume(
        selection=selection,
        experience_roles=[],
        education=[edu_older, edu_degree],
        certifications=[cert_low, cert_high],
        config=SelectionConfig(max_education=1, max_certifications=1),
    )

    assert [e.education_id for e in resume.selected_education] == ["edu_2"]
    assert [c.cert_id for c in resume.selected_certifications] == ["cert_2"]


def test_tailor_resume_from_profile_runs_end_to_end_pipeline() -> None:
    identity = Identity(full_name="John Ronald Santos", email="ron@dreamplanfix.com")
    role = ExperienceRole(
        id="exp_01",
        company="Foundever",
        job_title="Customer Service Representative",
        start_date="2025-11",
        end_date="Present",
    )
    fact_matched = ExperienceFact(
        fact_id="f_01",
        experience_id="exp_01",
        action="Automated workflow checks using Python scripts",
        priority_weight=5,
    )
    fact_fallback = ExperienceFact(
        fact_id="f_02",
        experience_id="exp_01",
        action="Maintained chat quality standards",
        priority_weight=4,
    )
    skill = Skill(skill_id="s_01", skill_name="Python", priority_weight=5)
    project = Project(
        project_id="p_01",
        project_name="DraftorDeal",
        tech_stack=("Python",),
        summary="Resume tailoring tool.",
        priority_weight=5,
    )
    education = Education(
        education_id="edu_01",
        degree_or_program="BS in Computer Engineering",
        institution="Colegio de Montalban",
        start_date="2019-09",
        end_date="2024-06",
        priority_weight=5,
    )
    cert = Certification(
        cert_id="cert_01",
        credential_title="Programming (Java) NC III",
        issuing_organization="TESDA",
        issue_date="2026-11",
        priority_weight=5,
    )

    profile = MasterProfile(
        identity=identity,
        experience_roles=[role],
        experience_facts=[fact_matched, fact_fallback],
        skills=[skill],
        projects=[project],
        education=[education],
        certifications=[cert],
    )
    target = JobTarget(
        job_title="Python Automation Engineer",
        job_description="Looking for Python scripting and automation skills.",
    )

    resume = tailor_resume_from_profile(
        profile=profile,
        job_target=target,
        synonym_map={},
        config=SelectionConfig(max_skills=1, max_projects=1, max_experience_facts=1),
        reference_year=2026,
    )

    assert resume.identity == identity
    assert [s.skill.skill_id for s in resume.selected_skills] == ["s_01"]
    assert [p.project.project_id for p in resume.selected_projects] == ["p_01"]
    assert len(resume.experience_groups) == 1
    assert [f.fact.fact_id for f in resume.experience_groups[0].facts] == ["f_01"]
    assert [e.education_id for e in resume.selected_education] == ["edu_01"]
    assert [c.cert_id for c in resume.selected_certifications] == ["cert_01"]

