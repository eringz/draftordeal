from __future__ import annotations

from pathlib import Path
import pytest

from draftordeal.application.matcher import (
    JobTarget,
    ScoredExperienceFact,
    ScoredProject,
    ScoredSkill,
)
from draftordeal.application.renderer import render_resume_markdown, render_resume_html, write_resume_output

from draftordeal.application.tailor import TailoredExperienceGroup, TailoredResume
from draftordeal.domain.models import (
    Certification,
    Education,
    ExperienceFact,
    ExperienceRole,
    Identity,
    Project,
    Skill,
)


def test_render_resume_markdown_includes_populated_sections_and_skips_empty_ones() -> None:
    resume = TailoredResume(
        identity=Identity(
            full_name="John Ronald Santos",
            email="ron@dreamplanfix.com",
            city="Makati",
            country="Philippines",
            github_url="https://github.com/eringz",
        ),
        job_target=JobTarget(
            job_title="Python Backend Engineer",
            job_description="Automation and backend role.",
        ),
        experience_groups=[
            TailoredExperienceGroup(
                role=ExperienceRole(
                    id="exp_01",
                    company="Foundever",
                    job_title="Customer Service Representative",
                    start_date="2025-11",
                    end_date="Present",
                ),
                facts=[
                    ScoredExperienceFact(
                        fact=ExperienceFact(
                            fact_id="f_01",
                            experience_id="exp_01",
                            action="Automated daily reporting checks with Python",
                            result="Saved 3 hours weekly",
                            priority_weight=5,
                        ),
                        score=25,
                        matched_terms=("python",),
                    )
                ],
            )
        ],
        selected_projects=[
            ScoredProject(
                project=Project(
                    project_id="p_01",
                    project_name="DraftorDeal",
                    tech_stack=("Python", "pytest"),
                    summary="Resume tailoring pipeline from Excel master profile.",
                    priority_weight=5,
                ),
                score=25,
                matched_terms=("python",),
            )
        ],
        selected_skills=[
            ScoredSkill(
                skill=Skill(skill_id="s_01", skill_name="Python", priority_weight=5),
                score=25,
                matched_terms=("python",),
            )
        ],
        selected_education=[
            Education(
                education_id="edu_01",
                degree_or_program="BS in Computer Engineering",
                institution="Colegio de Montalban",
                start_date="2019-09",
                end_date="2024-06",
            )
        ],
        selected_certifications=[
            Certification(
                cert_id="cert_01",
                credential_title="Programming (Java) NC III",
                issuing_organization="TESDA",
                issue_date="2026-11",
            )
        ],
    )

    markdown = render_resume_markdown(resume)

    assert "# John Ronald Santos" in markdown
    assert "Makati, Philippines | ron@dreamplanfix.com" in markdown
    assert "https://github.com/eringz" in markdown
    assert "## Experience" in markdown
    assert "### Customer Service Representative — Foundever (2025-11 - Present)" in markdown
    assert "- Automated daily reporting checks with Python — Saved 3 hours weekly" in markdown
    assert "## Projects" in markdown
    assert "### DraftorDeal" in markdown
    assert "*Stack:* Python, pytest" in markdown
    assert "## Skills\nPython" in markdown
    assert "## Education" in markdown
    assert "## Certifications" in markdown

def test_render_resume_html_renders_sections_and_escapes_special_characters() -> None:
    resume = TailoredResume(
        identity=Identity(
            full_name="John Ronald Santos",
            email="ron@dreamplanfix.com",
            city="Makati",
            country="Philippines",
            github_url="https://github.com/eringz",
        ),
        job_target=JobTarget(
            job_title="Data & Automation Engineer",
            job_description="ETL and scripting.",
        ),
        experience_groups=[
            TailoredExperienceGroup(
                role=ExperienceRole(
                    id="exp_01",
                    company="Acme & Co",
                    job_title="Automation Engineer",
                    start_date="2024-01",
                    end_date="Present",
                ),
                facts=[
                    ScoredExperienceFact(
                        fact=ExperienceFact(
                            fact_id="f_01",
                            experience_id="exp_01",
                            action="Built ETL & <script> alert(1)</script> checks",
                            priority_weight=5,
                        ),
                        score=25,
                        matched_terms=("etl",),
                    )
                ],
            )
        ],
        selected_projects=[
            ScoredProject(
                project=Project(
                    project_id="p_01",
                    project_name="DraftorDeal",
                    tech_stack=("Python", "pytest"),
                    summary="Tailors resumes from Excel.",
                    priority_weight=5,
                ),
                score=25,
                matched_terms=("python",),
            )
        ],
        selected_skills=[
            ScoredSkill(
                skill=Skill(skill_id="s_01", skill_name="Python", priority_weight=5),
                score=25,
                matched_terms=("python",),
            )
        ],
        selected_education=[
            Education(
                education_id="edu_01",
                degree_or_program="BS in Computer Engineering",
                institution="Colegio de Montalban",
                start_date="2019-09",
                end_date="2024-06",
            )
        ],
        selected_certifications=[
            Certification(
                cert_id="cert_01",
                credential_title="Programming (Java) NC III",
                issuing_organization="TESDA",
                issue_date="2026-11",
            )
        ],
    )

    html_output = render_resume_html(resume)

    assert "<h1>JOHN RONALD SANTOS</h1>" in html_output
    assert "<h2>EXPERIENCE</h2>" in html_output
    assert "<h2>PROJECTS</h2>" in html_output
    assert "<h2>SKILLS</h2>" in html_output
    assert "<h2>EDUCATION</h2>" in html_output
    assert "<h2>CERTIFICATIONS</h2>" in html_output
    assert "<script> alert(1)</script>" not in html_output
    assert "&lt;script&gt;" in html_output

def test_write_resume_output_creates_parent_dirs_and_writes_utf8(tmp_path: Path) -> None:
    target_file = tmp_path / "nested" / "dir" / "resume.md"
    content = "# John Ronald Santos\n\n## Skills\nPython\n"

    written_path = write_resume_output(content, target_file)

    assert written_path == target_file
    assert written_path.exists()
    assert written_path.read_text(encoding="utf-8") == content

