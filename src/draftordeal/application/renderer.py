from __future__ import annotations

import html
from pathlib import Path
from fpdf import FPDF

from draftordeal.application.tailor import TailoredResume

def _pdf_safe_text(text: str) -> str:
    replacements = {
        "\u2014": "-",
        "\u2013": "-",
        "\u2022": "|",
        "\u00b7": "|",
        "\u2019": "'",
        "\u2018": "'",
        "\u201c": '"',
        "\u201d": '"',
    }

    cleaned = text
    for src_char, dst_char in replacements.items():
        cleaned = cleaned.replace(src_char, dst_char)
        return cleaned.encode("latin-1", errors="replace").decode("latin-1")

def render_resume_pdf(resume: TailoredResume) -> bytes:
    pdf = FPDF(oritentation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_margins(left=15, top=15, right=15)
    
    def section_heading(title: str) -> None:
        pdf.ln(3)
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(30, 58, 138)
        pdf.cell(0, 6, _pdf_safe_text(title.upper()), ln=True)
        pdf.set_draw_color(203, 213, 225)
        y = pdf.get_y()
        pdf.line(15, y, 195, y)
        pdf.ln(2)
        pdf.set_text_color(31, 41, 55)
        
    if resume.identity is not None:
        identity = resume.identity
        pdf.set_font("Helvetica", "B", 16)
        pdf.set_text_color(30, 58, 138)
        pdf.cell(0, 8, _pdf_safe_text(identity.full_name.upper()), ln=True, align="C")
        
        contact_parts: list[str] = []
        location = identity.formatted_location()
        if location:
            contact_parts.append(location)
        if identity.email:
            contact_parts.append(identity.email)
        if identity.phone:
            contact_parts.append(identity.phone)
        if contact_parts:
            pdf.set_font("Helvetica", "", 9.5)
            pdf.set_text_color(75, 89, 99)
            pdf.cell(0, 5, _pdf_safe_text(" | ".join(contact_parts)), ln=True, align="C")
            
        link_parts: list[str] = []
        if identity.portfolio_url:
            link_parts.append(identity.portfolio_url)
        if identity.github_url:
            link_parts.append(identity.github_url)
        if identity.linkedin_url:
            link_parts.append(identity.linkedin_url)
        if link_parts:
            pdf.set_font("Helvetica", "", 9)
            pdf.set_text_color(75, 85, 99)
            pdf.cell(0, 5, _pdf_safe_text(" | ".join(link_parts)), ln=True, align="C")
        
        pdf.ln(2)
        pdf.set_draw_color(30, 58, 138)
        y = pdf.get_y()
        pdf.line(15, y, 195, y)
        pdf.ln(2)
        
    if resume.selected_skills:
        section_heading("Skills")
        pdf.set_font("Helvetica", "", 10)
        skill_names = ", ".join(s.skill.skill_name for s in resume.selected_skills)
        pdf.multi_cell(0, 5, _pdf_safe_text(skill_names))
        
    # if resume.experience_groups:
        

def render_resume_markdown(resume: TailoredResume) -> str:
    lines: list[str] = []

    if resume.identity is not None:
        identity = resume.identity
        lines.append(f"# {identity.full_name}")

        contact_parts: list[str] = []
        location = identity.formatted_location()
        if location:
            contact_parts.append(location)
        if identity.email:
            contact_parts.append(identity.email)
        if identity.phone:
            contact_parts.append(identity.phone)
        if contact_parts:
            lines.append(" | ".join(contact_parts))

        link_parts: list[str] = []
        if identity.portfolio_url:
            link_parts.append(identity.portfolio_url)
        if identity.github_url:
            link_parts.append(identity.github_url)
        if identity.linkedin_url:
            link_parts.append(identity.linkedin_url)
        if link_parts:
            lines.append(" | ".join(link_parts))

    if resume.experience_groups:
        lines.append("")
        lines.append("## Experience")
        for group in resume.experience_groups:
            role = group.role
            date_label = role.date_range_label()
            header = f"### {role.job_title} — {role.company}"
            if date_label:
                header = f"{header} ({date_label})"
            lines.append(header)
            if role.location:
                lines.append(f"*{role.location}*")
            for scored_fact in group.facts:
                fact_line = f"- {scored_fact.fact.action}"
                if scored_fact.fact.result:
                    fact_line = f"{fact_line} — {scored_fact.fact.result}"
                lines.append(fact_line)

    if resume.selected_projects:
        lines.append("")
        lines.append("## Projects")
        for scored_project in resume.selected_projects:
            project = scored_project.project
            proj_header = f"### {project.project_name}"
            if project.role_or_type:
                proj_header = f"{proj_header} — {project.role_or_type}"
            lines.append(proj_header)
            if project.tech_stack:
                lines.append(f"*Stack:* {', '.join(project.tech_stack)}")
            if project.summary:
                lines.append(f"- {project.summary}")

    if resume.selected_skills:
        lines.append("")
        lines.append("## Skills")
        skill_names = [scored_skill.skill.skill_name for scored_skill in resume.selected_skills]
        lines.append(", ".join(skill_names))

    if resume.selected_education:
        lines.append("")
        lines.append("## Education")
        for edu in resume.selected_education:
            edu_line = f"- **{edu.degree_or_program}** — {edu.institution}"
            date_label = edu.date_range_label()
            if date_label:
                edu_line = f"{edu_line} ({date_label})"
            lines.append(edu_line)

    if resume.selected_certifications:
        lines.append("")
        lines.append("## Certifications")
        for cert in resume.selected_certifications:
            cert_line = f"- **{cert.credential_title}** — {cert.issuing_organization}"
            if cert.issue_date:
                cert_line = f"{cert_line} ({cert.issue_date})"
            lines.append(cert_line)

    return "\n".join(lines).strip() + "\n"

def render_resume_html(resume: TailoredResume) -> str:
    esc = html.escape
    sections: list[str] = []

    if resume.identity is not None:
        identity = resume.identity
        contact_items: list[str] = []
        location = identity.formatted_location()
        if location:
            contact_items.append(esc(location))
        if identity.email:
            contact_items.append(esc(identity.email))
        if identity.phone:
            contact_items.append(esc(identity.phone))

        link_items: list[str] = []
        if identity.portfolio_url:
            link_items.append(
                f'<a href="{esc(identity.portfolio_url)}">Website</a>'
            )
        if identity.github_url:
            link_items.append(f'<a href="{esc(identity.github_url)}">GitHub</a>')
        if identity.linkedin_url:
            link_items.append(
                f'<a href="{esc(identity.linkedin_url)}">LinkedIn</a>'
            )

        header_parts = [f"<h1>{esc(identity.full_name.upper())}</h1>"]
        if contact_items:
            header_parts.append(
                f'<div class="contact-line">{" &bull; ".join(contact_items)}</div>'
            )
        if link_items:
            header_parts.append(
                f'<div class="links-line">{" &bull; ".join(link_items)}</div>'
            )
        sections.append(f'<header class="resume-header">\n  ' + "\n  ".join(header_parts) + "\n</header>")

    if resume.selected_skills:
        skill_names = ", ".join(
            esc(scored_skill.skill.skill_name) for scored_skill in resume.selected_skills
        )
        sections.append(
            f'<section class="resume-section">\n'
            f'  <h2>SKILLS</h2>\n'
            f'  <p class="skills-list">{skill_names}</p>\n'
            f"</section>"
        )

    if resume.experience_groups:
        exp_blocks: list[str] = []
        for group in resume.experience_groups:
            role = group.role
            date_label = esc(role.date_range_label())
            role_title_html = (
                f'<strong>{esc(role.company)}</strong> | '
                f'<span class="role-title">{esc(role.job_title)}</span>'
            )
            bullets_html = ""
            if group.facts:
                bullet_items = []
                for scored_fact in group.facts:
                    text = esc(scored_fact.fact.action)
                    if scored_fact.fact.result:
                        text = f"{text} &mdash; {esc(scored_fact.fact.result)}"
                    bullet_items.append(f"      <li>{text}</li>")
                bullets_html = "\n    <ul>\n" + "\n".join(bullet_items) + "\n    </ul>"

            exp_blocks.append(
                f'  <article class="entry-block">\n'
                f'    <div class="entry-header">\n'
                f'      <div>{role_title_html}</div>\n'
                f'      <div class="entry-date">{date_label}</div>\n'
                f"    </div>"
                f"{bullets_html}\n"
                f"  </article>"
            )
        sections.append(
            '<section class="resume-section">\n'
            "  <h2>EXPERIENCE</h2>\n"
            + "\n".join(exp_blocks)
            + "\n</section>"
        )

    if resume.selected_projects:
        proj_blocks: list[str] = []
        for scored_project in resume.selected_projects:
            project = scored_project.project
            meta_parts: list[str] = []
            if project.role_or_type:
                meta_parts.append(esc(project.role_or_type))
            if project.tech_stack:
                meta_parts.append(
                    "Stack: " + ", ".join(esc(item) for item in project.tech_stack)
                )
            meta_html = (
                f'<div class="entry-meta">{" &bull; ".join(meta_parts)}</div>'
                if meta_parts
                else ""
            )
            summary_html = (
                f"\n    <ul>\n      <li>{esc(project.summary)}</li>\n    </ul>"
                if project.summary
                else ""
            )
            proj_blocks.append(
                f'  <article class="entry-block">\n'
                f'    <div class="entry-header">\n'
                f'      <div><strong>{esc(project.project_name)}</strong></div>\n'
                f"    </div>\n"
                f"    {meta_html}".rstrip()
                + f"{summary_html}\n"
                f"  </article>"
            )
        sections.append(
            '<section class="resume-section">\n'
            "  <h2>PROJECTS</h2>\n"
            + "\n".join(proj_blocks)
            + "\n</section>"
        )

    if resume.selected_education:
        edu_items: list[str] = []
        for edu in resume.selected_education:
            date_label = esc(edu.date_range_label())
            edu_items.append(
                f'  <div class="entry-header compact-row">\n'
                f'    <div><strong>{esc(edu.degree_or_program)}</strong> &bull; '
                f'<em>{esc(edu.institution)}</em></div>\n'
                f'    <div class="entry-date">{date_label}</div>\n'
                f"  </div>"
            )
        sections.append(
            '<section class="resume-section">\n'
            "  <h2>EDUCATION</h2>\n"
            + "\n".join(edu_items)
            + "\n</section>"
        )

    if resume.selected_certifications:
        cert_items: list[str] = []
        for cert in resume.selected_certifications:
            date_label = esc(cert.issue_date)
            cert_items.append(
                f'  <div class="entry-header compact-row">\n'
                f'    <div><strong>{esc(cert.credential_title)}</strong> &ndash; '
                f"{esc(cert.issuing_organization)}</div>\n"
                f'    <div class="entry-date">{date_label}</div>\n'
                f"  </div>"
            )
        sections.append(
            '<section class="resume-section">\n'
            "  <h2>CERTIFICATIONS</h2>\n"
            + "\n".join(cert_items)
            + "\n</section>"
        )

    body_content = "\n".join(sections)
    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '  <meta charset="utf-8" />\n'
        f"  <title>{esc(resume.identity.full_name) if resume.identity else 'Resume'}</title>\n"
        "  <style>\n"
        "    body { font-family: Arial, Helvetica, sans-serif; color: #1f2937; margin: 32px; line-height: 1.45; }\n"
        "    .resume-header { text-align: center; border-bottom: 2px solid #1e3a8a; padding-bottom: 12px; margin-bottom: 18px; }\n"
        "    .resume-header h1 { margin: 0 0 6px 0; font-size: 24px; color: #1e3a8a; letter-spacing: 0.5px; }\n"
        "    .contact-line, .links-line { font-size: 13px; color: #4b5563; margin-top: 4px; }\n"
        "    .resume-section { margin-bottom: 16px; }\n"
        "    .resume-section h2 { font-size: 14px; color: #1e3a8a; border-bottom: 1px solid #cbd5e1; padding-bottom: 4px; margin: 0 0 10px 0; }\n"
        "    .entry-block { margin-bottom: 10px; }\n"
        "    .entry-header { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; }\n"
        "    .entry-date { font-size: 12px; color: #374151; font-weight: 600; white-space: nowrap; }\n"
        "    .role-title { color: #1e3a8a; font-weight: 600; }\n"
        "    .entry-meta { font-size: 12px; color: #4b5563; margin-top: 2px; }\n"
        "    .compact-row { margin-bottom: 6px; }\n"
        "    ul { margin: 4px 0 0 0; padding-left: 20px; }\n"
        "    li { margin-bottom: 3px; }\n"
        "    @media print { body { margin: 16px; } }\n"
        "  </style>\n"
        "</head>\n"
        "<body>\n"
        f"{body_content}\n"
        "</body>\n"
        "</html>\n"
    )

def write_resume_output(content: str, output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")
    return output_path
