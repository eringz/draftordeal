import pytest

from draftordeal.domain.models import (
    Identity,
    ExperienceRole, 
    ExperienceFact,
    Skill,
    Education,
    Certification,
    Project
)


def test_identity_valid_and_cleans_fields() -> None:
    identity = Identity(
        full_name="John Ronald Santos",
        email="  ron@dreamplanfix.com  ",
        phone="  09156755167 ",
        city=" Makati City ",
        region=" Metro Manila ",
        country=" Philippines ",
        work_setup_preferences=("remote", "hybrid"),
        portfolio_url=" https://ron.dreamplanfix.com ",
    )

    assert identity.full_name == "John Ronald Santos"
    assert identity.work_setup_preferences == ("remote", "hybrid")
    assert identity.portfolio_url == "https://ron.dreamplanfix.com"


@pytest.mark.parametrize(
    ("full_name", "email"),
    [
        ("", "ron@dreamplanfix.com"),
        ("   ", "ron@dreamplanfix.com"),
        ("John Ronald", ""),
        ("John Ronald", "invalid-email"),
    ],
)
def test_identity_invalid_required_or_email_raises(full_name: str, email: str) -> None:
    with pytest.raises(ValueError):
        Identity(full_name=full_name, email=email)


def test_identity_formatted_location_skips_empty_parts() -> None:
    identity = Identity(
        full_name="John Ronald",
        email="ron@dreamplanfix.com",
        city="Makati City",
        region="Metro Manila",
        country="Philippines",
    )

    assert identity.formatted_location() == "Makati City, Metro Manila, Philippines"
    
def test_experience_role_valid_normalizes_and_computes_current() -> None:
    role = ExperienceRole(
        id="  exp_foundever  ",
        company="  Foundever Asia, Inc  ",
        job_title="  Customer Service Representative Inbound 1  ",
        start_date="  2025-11  ",
        company_group_id="  grp_foundever  ",
        end_date="  present  ",
        role_progression_note="  ",
        location="  Makati City  ",
        employment_type="  full_time  ",
    )

    assert role.id == "exp_foundever"
    assert role.company == "Foundever Asia, Inc"
    assert role.job_title == "Customer Service Representative Inbound 1"
    assert role.start_date == "2025-11"
    assert role.company_group_id == "grp_foundever"
    assert role.end_date == "Present"
    assert role.role_progression_note == ""
    assert role.location == "Makati City"
    assert role.employment_type == "full_time"
    assert role.is_current is True
    assert role.date_range_label() == "2025-11 - Present"


def test_experience_role_past_and_open_end_date_labels() -> None:
    past_role = ExperienceRole(
        id="exp_tp_bia",
        company="Teleperformance Philippines",
        job_title="Business Intelligence Analyst I",
        start_date="2025-03",
        end_date="2025-06",
    )
    open_role = ExperienceRole(
        id="exp_cits",
        company="CITS IT Solutions",
        job_title="Freelance IT & Automation Support",
        start_date="2025-07",
    )

    assert past_role.is_current is False
    assert past_role.date_range_label() == "2025-03 - 2025-06"
    assert open_role.is_current is False
    assert open_role.date_range_label() == "2025-07"


@pytest.mark.parametrize(
    ("role_id", "company", "job_title", "start_date", "end_date"),
    [
        ("", "Foundever", "CSR", "2025-11", "Present"),
        ("exp_01", "   ", "CSR", "2025-11", "Present"),
        ("exp_01", "Foundever", "", "2025-11", "Present"),
        ("exp_01", "Foundever", "CSR", "2025-13", "Present"),
        ("exp_01", "Foundever", "CSR", "Nov 2025", "Present"),
        ("exp_01", "Foundever", "CSR", "2025-06", "2025-13"),
        ("exp_01", "Foundever", "CSR", "2025-06", "2025-03"),
    ],
)
def test_experience_role_invalid_fields_or_dates_raise(
    role_id: str,
    company: str,
    job_title: str,
    start_date: str,
    end_date: str,
) -> None:
    with pytest.raises(ValueError):
        ExperienceRole(
            id=role_id,
            company=company,
            job_title=job_title,
            start_date=start_date,
            end_date=end_date,
        )


def test_experience_role_is_immutable() -> None:
    role = ExperienceRole(
        id="exp_01",
        company="Foundever",
        job_title="CSR",
        start_date="2025-11",
    )

    with pytest.raises(AttributeError):
        role.job_title = "Team Lead"  
        

def test_experience_fact_valid_cleans_fields_and_checks_tags() -> None:
    fact = ExperienceFact(
        fact_id="  fact_foundever_01  ",
        experience_id="  exp_foundever  ",
        action="  Resolve inbound travel support inquiries  ",
        method="  Structured chat workflows  ",
        tools_used=("  Onedesk ", "", " EverAssist  "),
        result="  Maintained accurate case resolution  ",
        tags=("  Customer_Support ", "", " Automation  "),
        priority_weight=4,
    )

    assert fact.fact_id == "fact_foundever_01"
    assert fact.experience_id == "exp_foundever"
    assert fact.action == "Resolve inbound travel support inquiries"
    assert fact.method == "Structured chat workflows"
    assert fact.tools_used == ("Onedesk", "EverAssist")
    assert fact.result == "Maintained accurate case resolution"
    assert fact.tags == ("Customer_Support", "Automation")
    assert fact.priority_weight == 4
    assert fact.has_tag("customer_support") is True
    assert fact.has_tag("  AUTOMATION ") is True
    assert fact.has_tag("python") is False
    assert fact.has_tag("   ") is False


def test_experience_fact_defaults() -> None:
    fact = ExperienceFact(
        fact_id="fact_cits_01",
        experience_id="exp_cits",
        action="Automate MikroTik PPP monitoring",
    )

    assert fact.method == ""
    assert fact.tools_used == ()
    assert fact.result == ""
    assert fact.tags == ()
    assert fact.priority_weight == 1


@pytest.mark.parametrize(
    ("fact_id", "experience_id", "action", "priority_weight"),
    [
        ("", "exp_01", "Did task", 3),
        ("fact_01", "   ", "Did task", 3),
        ("fact_01", "exp_01", "", 3),
        ("fact_01", "exp_01", "Did task", 0),
        ("fact_01", "exp_01", "Did task", 6),
        ("fact_01", "exp_01", "Did task", True),
    ],
)

def test_experience_fact_invalid_fields_or_priority_raise(
    fact_id: str,
    experience_id: str,
    action: str,
    priority_weight: int,
) -> None:
    with pytest.raises(ValueError):
        ExperienceFact(
            fact_id=fact_id,
            experience_id=experience_id,
            action=action,
            priority_weight=priority_weight,
        )


def test_experience_fact_is_immutable() -> None:
    fact = ExperienceFact(
        fact_id="fact_01",
        experience_id="exp_01",
        action="Did task",
    )

    with pytest.raises(AttributeError):
        fact.priority_weight = 5 

def test_skill_valid_cleans_fields_and_checks_tags() -> None:
    skill = Skill(
        skill_id="  sk_python  ",
        skill_name="  Python  ",
        category="  Programming & Scripting  ",
        proficiency_level="  Intermediate  ",
        evidence_note="  Automated MikroTik PPP monitoring script  ",
        tags=("  Python ", "", " Automation  "),
        priority_weight=5,
    )

    assert skill.skill_id == "sk_python"
    assert skill.skill_name == "Python"
    assert skill.category == "Programming & Scripting"
    assert skill.proficiency_level == "Intermediate"
    assert skill.evidence_note == "Automated MikroTik PPP monitoring script"
    assert skill.tags == ("Python", "Automation")
    assert skill.priority_weight == 5
    assert skill.has_tag("python") is True
    assert skill.has_tag("  AUTOMATION ") is True
    assert skill.has_tag("java") is False
    assert skill.has_tag("   ") is False


def test_skill_defaults() -> None:
    skill = Skill(
        skill_id="sk_git",
        skill_name="Git & Bitbucket",
    )

    assert skill.category == ""
    assert skill.proficiency_level == ""
    assert skill.evidence_note == ""
    assert skill.tags == ()
    assert skill.priority_weight == 1


@pytest.mark.parametrize(
    ("skill_id", "skill_name", "priority_weight"),
    [
        ("", "Python", 4),
        ("sk_01", "   ", 4),
        ("sk_01", "Python", 0),
        ("sk_01", "Python", 6),
        ("sk_01", "Python", True),
    ],
)
def test_skill_invalid_fields_or_priority_raise(
    skill_id: str,
    skill_name: str,
    priority_weight: int,
) -> None:
    with pytest.raises(ValueError):
        Skill(
            skill_id=skill_id,
            skill_name=skill_name,
            priority_weight=priority_weight,
        )


def test_skill_is_immutable() -> None:
    skill = Skill(
        skill_id="sk_01",
        skill_name="Python",
    )

    with pytest.raises(AttributeError):
        skill.skill_name = "TypeScript"  

def test_education_valid_cleans_fields_labels_and_tags() -> None:
    edu = Education(
        education_id="  edu_bscpe  ",
        degree_or_program="  Bachelor of Science in Computer Engineering  ",
        institution="  Colegio de Montalban  ",
        start_date="  2019-09  ",
        end_date="  2024-06  ",
        status_or_notes="  Completed degree program  ",
        tags=("  Computer_Engineering ", "", " Degree  "),
        priority_weight=5,
    )

    assert edu.education_id == "edu_bscpe"
    assert edu.degree_or_program == "Bachelor of Science in Computer Engineering"
    assert edu.institution == "Colegio de Montalban"
    assert edu.start_date == "2019-09"
    assert edu.end_date == "2024-06"
    assert edu.status_or_notes == "Completed degree program"
    assert edu.tags == ("Computer_Engineering", "Degree")
    assert edu.priority_weight == 5
    assert edu.date_range_label() == "2019-09 - 2024-06"
    assert edu.has_tag("computer_engineering") is True
    assert edu.has_tag("  DEGREE ") is True
    assert edu.has_tag("automotive") is False
    assert edu.has_tag("   ") is False


def test_education_present_single_date_and_defaults() -> None:
    present_edu = Education(
        education_id="edu_tesda",
        degree_or_program="Java Web Development NC III",
        institution="TESDA Partner Center",
        start_date="2026-09",
        end_date="  present  ",
    )
    minimal_edu = Education(
        education_id="edu_min",
        degree_or_program="Short Course",
        institution="Online Academy",
    )

    assert present_edu.end_date == "Present"
    assert present_edu.date_range_label() == "2026-09 - Present"
    assert minimal_edu.start_date == ""
    assert minimal_edu.end_date == ""
    assert minimal_edu.status_or_notes == ""
    assert minimal_edu.tags == ()
    assert minimal_edu.priority_weight == 1
    assert minimal_edu.date_range_label() == ""


@pytest.mark.parametrize(
    ("education_id", "degree_or_program", "institution", "start_date", "end_date", "priority_weight"),
    [
        ("", "BS CpE", "CdM", "2019-09", "2024-06", 5),
        ("edu_01", "   ", "CdM", "2019-09", "2024-06", 5),
        ("edu_01", "BS CpE", "", "2019-09", "2024-06", 5),
        ("edu_01", "BS CpE", "CdM", "2019-13", "2024-06", 5),
        ("edu_01", "BS CpE", "CdM", "2019-09", "2024-13", 5),
        ("edu_01", "BS CpE", "CdM", "2024-06", "2019-09", 5),
        ("edu_01", "BS CpE", "CdM", "2019-09", "2024-06", 0),
        ("edu_01", "BS CpE", "CdM", "2019-09", "2024-06", 6),
        ("edu_01", "BS CpE", "CdM", "2019-09", "2024-06", True),
    ],
)
def test_education_invalid_fields_dates_or_priority_raise(
    education_id: str,
    degree_or_program: str,
    institution: str,
    start_date: str,
    end_date: str,
    priority_weight: int,
) -> None:
    with pytest.raises(ValueError):
        Education(
            education_id=education_id,
            degree_or_program=degree_or_program,
            institution=institution,
            start_date=start_date,
            end_date=end_date,
            priority_weight=priority_weight,
        )


def test_education_is_immutable() -> None:
    edu = Education(
        education_id="edu_01",
        degree_or_program="BS CpE",
        institution="CdM",
    )

    with pytest.raises(AttributeError):
        edu.institution = "Other School"  

def test_certification_valid_cleans_fields_and_checks_tags() -> None:
    cert = Certification(
        cert_id="  cert_da_occ  ",
        credential_title="  Data Analytics Fundamentals  ",
        issuing_organization="  One Code Camp Academy  ",
        issue_date="  12/2/2024  ",
        credential_type_or_id="  Certificate of Completion  ",
        verification_url="  https://drive.google.com/file/d/sample  ",
        relevant_skills_summary="  Foundational data analytics concepts and workflows  ",
        tags=("  Data_Analytics ", "", " Analytics  "),
        priority_weight=5,
    )

    assert cert.cert_id == "cert_da_occ"
    assert cert.credential_title == "Data Analytics Fundamentals"
    assert cert.issuing_organization == "One Code Camp Academy"
    assert cert.issue_date == "12/2/2024"
    assert cert.credential_type_or_id == "Certificate of Completion"
    assert cert.verification_url == "https://drive.google.com/file/d/sample"
    assert cert.relevant_skills_summary == "Foundational data analytics concepts and workflows"
    assert cert.tags == ("Data_Analytics", "Analytics")
    assert cert.priority_weight == 5
    assert cert.has_tag("data_analytics") is True
    assert cert.has_tag("  ANALYTICS ") is True
    assert cert.has_tag("aws") is False
    assert cert.has_tag("   ") is False


def test_certification_defaults() -> None:
    cert = Certification(
        cert_id="cert_min",
        credential_title="Basic Workshop",
        issuing_organization="Tech Org",
    )

    assert cert.issue_date == ""
    assert cert.credential_type_or_id == ""
    assert cert.verification_url == ""
    assert cert.relevant_skills_summary == ""
    assert cert.tags == ()
    assert cert.priority_weight == 1


@pytest.mark.parametrize(
    ("cert_id", "credential_title", "issuing_organization", "priority_weight"),
    [
        ("", "Cert Title", "Org", 3),
        ("cert_01", "   ", "Org", 3),
        ("cert_01", "Cert Title", "", 3),
        ("cert_01", "Cert Title", "Org", 0),
        ("cert_01", "Cert Title", "Org", 6),
        ("cert_01", "Cert Title", "Org", True),
    ],
)
def test_certification_invalid_fields_or_priority_raise(
    cert_id: str,
    credential_title: str,
    issuing_organization: str,
    priority_weight: int,
) -> None:
    with pytest.raises(ValueError):
        Certification(
            cert_id=cert_id,
            credential_title=credential_title,
            issuing_organization=issuing_organization,
            priority_weight=priority_weight,
        )


def test_certification_is_immutable() -> None:
    cert = Certification(
        cert_id="cert_01",
        credential_title="Cert Title",
        issuing_organization="Org",
    )

    with pytest.raises(AttributeError):
        cert.credential_title = "New Title"  


def test_project_valid_cleans_fields_and_checks_tags() -> None:
    project = Project(
        project_id="  proj_timeless  ",
        project_name="  Timeless Media Studio Web Platform  ",
        role_or_type="  Co-Developed Web Application  ",
        tech_stack=("  Next.js ", "", " TypeScript  "),
        summary="  Photography booking and media gallery web app  ",
        repo_or_url="  https://timeless.dreamplanfix.com  ",
        tags=("  Web_Development ", "", " TypeScript  "),
        priority_weight=4,
    )

    assert project.project_id == "proj_timeless"
    assert project.project_name == "Timeless Media Studio Web Platform"
    assert project.role_or_type == "Co-Developed Web Application"
    assert project.tech_stack == ("Next.js", "TypeScript")
    assert project.summary == "Photography booking and media gallery web app"
    assert project.repo_or_url == "https://timeless.dreamplanfix.com"
    assert project.tags == ("Web_Development", "TypeScript")
    assert project.priority_weight == 4
    assert project.has_tag("web_development") is True
    assert project.has_tag("  TYPESCRIPT ") is True
    assert project.has_tag("kotlin") is False
    assert project.has_tag("   ") is False


def test_project_defaults() -> None:
    project = Project(
        project_id="proj_min",
        project_name="Minimal Project",
    )

    assert project.role_or_type == ""
    assert project.tech_stack == ()
    assert project.summary == ""
    assert project.repo_or_url == ""
    assert project.tags == ()
    assert project.priority_weight == 1


@pytest.mark.parametrize(
    ("project_id", "project_name", "priority_weight"),
    [
        ("", "Project Name", 3),
        ("proj_01", "   ", 3),
        ("proj_01", "Project Name", 0),
        ("proj_01", "Project Name", 6),
        ("proj_01", "Project Name", True),
    ],
)
def test_project_invalid_fields_or_priority_raise(
    project_id: str,
    project_name: str,
    priority_weight: int,
) -> None:
    with pytest.raises(ValueError):
        Project(
            project_id=project_id,
            project_name=project_name,
            priority_weight=priority_weight,
        )


def test_project_is_immutable() -> None:
    project = Project(
        project_id="proj_01",
        project_name="Project Name",
    )

    with pytest.raises(AttributeError):
        project.project_name = "Updated Name"  
