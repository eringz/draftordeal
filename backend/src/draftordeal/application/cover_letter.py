from __future__ import annotations

from datetime import date
from pathlib import Path
from fpdf import FPDF

from draftordeal.application.matcher import JobTarget
from draftordeal.application.renderer import _pdf_safe_text
from draftordeal.application.tailor import TailoredResume


def generate_cover_letter_text(
    profile: object,
    job_target: JobTarget,
    tailored_resume: TailoredResume,
) -> str:
    identity = getattr(profile, "identity", None)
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
    company = (job_target.company or "").strip()
    company_clean = company.rstrip(".")
    greeting_target = f"the hiring team at {company_clean}" if company_clean else "the hiring manager"
    date_str = date.today().strftime("%B %d, %Y")

    top_skills = [
        (item.skill.skill_name or "").strip()
        for item in tailored_resume.selected_skills[:5]
        if (item.skill.skill_name or "").strip()
    ]
    skills_phrase = (
        ", ".join(top_skills)
        if top_skills
        else "Python, data cleaning, and workflow automation"
    )

    recent_roles = [
        grp.role
        for grp in tailored_resume.experience_groups[:2]
        if getattr(grp, "role", None) is not None
    ]
    role_names = [
        f"{(r.job_title or '').strip()} ({(r.company or '').strip()})"
        if (r.job_title or "").strip() and (r.company or "").strip()
        else ((r.job_title or "").strip() or (r.company or "").strip())
        for r in recent_roles
    ]
    role_names = [x for x in role_names if x]
    experience_line = (
        f"My background includes hands-on work as {' and '.join(role_names)}, "
        "alongside analytical data handling, reporting, and structured operational support."
        if role_names
        else "My background combines analytical reporting, structured data workflows, and practical technical support."
    )

    top_items = tailored_resume.selected_projects[:2]
    top_projects = [
        (item.project.project_name or "").strip()
        for item in top_items
        if (item.project.project_name or "").strip()
    ]
    if top_projects:
        project_corpus = " ".join(
            " ".join(
                [
                    (item.project.project_name or ""),
                    (getattr(item.project, "role_or_type", "") or ""),
                    " ".join(getattr(item.project, "tech_stack", None) or []),
                    " ".join(getattr(item.project, "tags", None) or []),
                    (getattr(item.project, "summary", "") or ""),
                ]
            )
            for item in top_items
        ).lower()
        automation_terms = ("automation", "bot", "scraper", "crawl", "pipeline", "etl", "cli", "script", "cron")
        app_terms = ("web", "mobile", "android", "ios", "app", "inventory", "platform", "gallery", "ui", "frontend")

        has_automation = any(t in project_corpus for t in automation_terms)
        has_app = any(t in project_corpus for t in app_terms)

        if has_automation and not has_app:
            project_noun = "software and automation tools"
        elif has_app and not has_automation:
            project_noun = "web and mobile applications"
        else:
            project_noun = "software applications"

        projects_line = (
            f"I also build practical {project_noun} - including {' and '.join(top_projects)} - "
            "with attention to clean structure, data reliability, and repeatable execution."
        )
    else:
        projects_line = (
            "I also build practical scripts and applications focused on clean structure, "
            "data reliability, and repeatable execution."
        )

    contact_parts = [p for p in (location, email, phone, portfolio) if p]
    header_lines = [full_name]
    if contact_parts:
        header_lines.append(" | ".join(contact_parts))
    header_lines.append(f"Date: {date_str}")
    header_lines.append(f"Position: {job_title}" + (f" - {company}" if company else ""))

    paragraphs = [
        f"Dear {greeting_target},",
        (
            f"I am excited to apply for the {job_title} role"
            f"{f' at {company_clean}' if company_clean else ''}. "
            f"As a Computer Engineering graduate with practical strengths in {skills_phrase}, "
            "I enjoy turning repetitive tasks and raw operational data into clear, dependable workflows."
        ),
        (
            f"{experience_line} {projects_line} "
            "Whether troubleshooting issues, organizing records, or automating routine steps, "
            "I aim for accuracy, clear documentation, and steady follow-through."
        ),
        (
            f"I would appreciate the chance to contribute to {company_clean if company_clean else 'your team'} "
            f"as a {job_title} and share how my skills can support your day-to-day goals. "
            "Thank you for your time and consideration."
        ),
        f"Sincerely,\n{full_name}",
    ]

    return "\n".join(header_lines) + "\n\n" + "\n\n".join(paragraphs) + "\n"


def render_cover_letter_pdf(cover_letter_text: str) -> bytes:
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()
    pdf.set_margins(18, 16, 18)

    usable_w = pdf.w - pdf.l_margin - pdf.r_margin
    lines = [ln.rstrip() for ln in cover_letter_text.splitlines()]
    non_empty = [ln.strip() for ln in lines if ln.strip()]

    idx = 0
    if non_empty:
        pdf.set_font("Helvetica", "B", 16)
        pdf.set_text_color(30, 58, 138)
        pdf.cell(usable_w, 8, _pdf_safe_text(non_empty[0].upper()), align="C", new_x="LMARGIN", new_y="NEXT")
        idx = 1

    if len(non_empty) > idx and (" | " in non_empty[idx] or "@" in non_empty[idx]):
        pdf.set_font("Helvetica", "", 9.2)
        pdf.set_text_color(71, 85, 105)
        pdf.multi_cell(usable_w, 4.6, _pdf_safe_text(non_empty[idx]), align="C")
        pdf.ln(2)
        idx += 1

    pdf.set_draw_color(30, 58, 138)
    pdf.set_line_width(0.4)
    pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
    pdf.set_line_width(0.2)
    pdf.ln(5)

    meta_lines: list[str] = []
    while idx < len(non_empty) and (
        non_empty[idx].startswith("Date:") or non_empty[idx].startswith("Position:")
    ):
        meta_lines.append(non_empty[idx])
        idx += 1

    if meta_lines:
        pdf.set_font("Helvetica", "B", 9.8)
        pdf.set_text_color(51, 65, 85)
        for m in meta_lines:
            pdf.cell(usable_w, 5.2, _pdf_safe_text(m), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(4)

    pdf.set_font("Helvetica", "", 10.5)
    pdf.set_text_color(30, 41, 59)

    while idx < len(non_empty):
        current = non_empty[idx]
        if current == "Sincerely," and idx + 1 < len(non_empty):
            pdf.ln(2)
            pdf.cell(usable_w, 5.5, _pdf_safe_text(current), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(5)
            pdf.set_font("Helvetica", "B", 10.5)
            pdf.cell(usable_w, 5.5, _pdf_safe_text(non_empty[idx + 1]), new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "", 10.5)
            idx += 2
            continue

        pdf.multi_cell(usable_w, 5.6, _pdf_safe_text(current))
        pdf.ln(3.2)
        idx += 1

    raw_out = pdf.output()
    if isinstance(raw_out, (bytes, bytearray)):
        return bytes(raw_out)
    return raw_out.encode("latin-1")


def write_cover_letter_output(pdf_bytes: bytes, output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(pdf_bytes)
    return output_path
