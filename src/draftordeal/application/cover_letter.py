from __future__ import annotations

from draftordeal.application.matcher import JobTarget
from draftordeal.application.tailor import TailoredResume
def generate_cover_letter_text(
    profile: object,
    job_target: JobTarget,
    tailored_resume: TailoredResume,
) -> str:
    identity = profile.identity
    full_name = (getattr(identity, "full_name", "") or "Applicant").strip()
    location = (getattr(identity, "location", "") or "").strip()
    email = (getattr(identity, "email", "") or "").strip()
    phone = (getattr(identity, "phone", "") or "").strip()
    portfolio = (
        getattr(identity, "portfolio_url", None)
        or getattr(identity, "website", None)
        or getattr(identity, "github_url", None)
        or ""
    ).strip()

    job_title = (job_target.job_title or "the target role").strip()
    company = (job_target.company or "your team").strip()
    greeting_target = f"the hiring team at {company}" if job_target.company else "the hiring manager"

    top_skills = [
        (item.skill.skill_name or "").strip()
        for item in tailored_resume.selected_skills[:6]
        if (item.skill.skill_name or "").strip()
    ]
    skills_phrase = ", ".join(top_skills) if top_skills else "data handling, automation, and software development"

    recent_roles = [
        grp.role
        for grp in tailored_resume.experience_groups[:3]
        if getattr(grp, "role", None) is not None
    ]
    if recent_roles:
        role_highlights = "; ".join(
            f"{(r.job_title or '').strip()} at {(r.company or '').strip()}"
            for r in recent_roles
            if (r.job_title or "").strip() or (r.company or "").strip()
        )
    else:
        role_highlights = "operational support, reporting workflows, and technical projects"

    top_projects = [
        (item.project.project_name or "").strip()
        for item in tailored_resume.selected_projects[:2]
        if (item.project.project_name or "").strip()
    ]
    if top_projects:
        projects_line = (
            f"In my hands-on project work?including {' and '.join(top_projects)}?I have focused "
            "on practical problem-solving, clean structure, and dependable execution from planning to delivery."
        )
    else:
        projects_line = (
            "Across my technical and analytical work, I prioritize clear documentation, "
            "accurate data handling, and practical solutions that save time and reduce errors."
        )

    contact_lines = [line for line in (location, email, phone, portfolio) if line]
    header_block = f"{full_name}\n" + (" | ".join(contact_lines) + "\n" if contact_lines else "")

    body = (
        f"Dear {greeting_target},\n\n"
        f"I am writing to express my strong interest in the {job_title} position"
        f"{f' at {company}' if job_target.company else ''}. "
        f"With a Computer Engineering background and experience across {role_highlights}, "
        f"I bring practical strengths in {skills_phrase} and a steady, detail-oriented approach to everyday execution.\n\n"
        f"Throughout my work history, I have supported structured workflows, organized and validated operational details, "
        f"and adapted quickly across technical and client-facing responsibilities. {projects_line}\n\n"
        f"I would welcome the opportunity to contribute to {company if job_target.company else 'your organization'} "
        f"as a {job_title} and discuss how my background aligns with your team's goals. "
        f"Thank you for your time and consideration.\n\n"
        f"Sincerely,\n\n"
        f"{full_name}\n"
    )
    return header_block + "\n" + body
