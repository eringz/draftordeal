from __future__ import annotations

from pathlib import Path
from fpdf import FPDF

from draftordeal.application.tailor import TailoredResume


def _pdf_safe_text(text: str) -> str:
    replacements = {
        "\u2014": "-",
        "\u2013": "-",
        "\u2022": "*",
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


def _clean_date_label(raw_date: str | None) -> str:
    if not raw_date:
        return ""
    cleaned = str(raw_date).strip()
    for suffix in (" 00:00:00", "T00:00:00", " 00:00:00.000000"):
        if cleaned.endswith(suffix):
            cleaned = cleaned[: -len(suffix)]
    return cleaned.strip()


def _extract_summary_text(resume: TailoredResume) -> str:
    candidates: list[object] = [
        getattr(resume, "summary", None),
        getattr(resume, "professional_summary", None),
    ]
    if resume.identity is not None:
        candidates.extend(
            [
                getattr(resume.identity, "summary", None),
                getattr(resume.identity, "professional_summary", None),
            ]
        )

    for item in candidates:
        if isinstance(item, str) and item.strip():
            return " ".join(item.strip().split())
    return ""


def _draw_right_aligned_row(
    pdf: FPDF,
    left_text: str,
    right_text: str,
    left_font: tuple[str, str, float],
    right_font: tuple[str, str, float] = ("Helvetica", "B", 9.2),
    line_height: float = 4.8,
) -> None:
    effective_width = pdf.w - pdf.l_margin - pdf.r_margin
    right_clean = _pdf_safe_text(right_text)
    left_clean = _pdf_safe_text(left_text)

    pdf.set_font(*right_font)
    right_width = pdf.get_string_width(right_clean) + 2.0 if right_clean else 0.0
    gap = 4.0 if right_clean else 0.0
    left_width = max(effective_width - right_width - gap, 40.0)

    if pdf.get_y() + line_height > pdf.h - pdf.b_margin:
        pdf.add_page()
        pdf.set_x(pdf.l_margin)

    start_y = pdf.get_y()
    pdf.set_font(*left_font)
    pdf.set_xy(pdf.l_margin, start_y)
    pdf.multi_cell(left_width, line_height, left_clean)
    end_y = pdf.get_y()

    if right_clean and end_y == start_y + line_height:
        pdf.set_font(*right_font)
        pdf.set_xy(pdf.l_margin + left_width + gap, start_y)
        pdf.cell(effective_width - left_width - gap, line_height, right_clean, align="R")

    pdf.set_x(pdf.l_margin)
    pdf.set_y(max(end_y, start_y + line_height))


def _draw_bullet_line(
    pdf: FPDF,
    text: str,
    effective_width: float,
    charcoal: tuple[int, int, int],
    font_size: float = 9.6,
    line_height: float = 4.7,
    indent_mm: float = 4.0,
) -> None:
    if pdf.get_y() + line_height > pdf.h - pdf.b_margin:
        pdf.add_page()
        pdf.set_x(pdf.l_margin)

    start_y = pdf.get_y()
    bullet_x = pdf.l_margin + indent_mm
    text_x = bullet_x + 3.4
    text_w = max(effective_width - (text_x - pdf.l_margin), 40.0)

    pdf.set_font("Helvetica", "B", font_size)
    pdf.set_text_color(*charcoal)
    pdf.set_xy(bullet_x, start_y)
    pdf.cell(3.4, line_height, "*")

    pdf.set_font("Helvetica", "", font_size)
    pdf.set_xy(text_x, start_y)
    pdf.multi_cell(text_w, line_height, _pdf_safe_text(text))
    pdf.set_x(pdf.l_margin)


def _draw_project_entry(
    pdf: FPDF,
    project,
    navy: tuple[int, int, int],
    charcoal: tuple[int, int, int],
    muted: tuple[int, int, int],
) -> None:
    effective_width = pdf.w - pdf.l_margin - pdf.r_margin
    proj_url = (
        getattr(project, "repo_or_url", None)
        or getattr(project, "url", None)
        or getattr(project, "project_url", None)
        or ""
    ).strip()

    pdf.set_x(pdf.l_margin)
    pdf.set_font("Helvetica", "B", 10.2)
    pdf.set_text_color(*charcoal)
    header = _pdf_safe_text((project.project_name or "").strip())
    role_type = _pdf_safe_text((getattr(project, "role_or_type", "") or "").strip())
    if role_type:
        header = f"{header} | {role_type}"
    pdf.multi_cell(effective_width, 4.8, header)

    stack_items = getattr(project, "tech_stack", None)
    if isinstance(stack_items, (list, tuple)):
        stack_text = ", ".join(str(x).strip() for x in stack_items if str(x).strip())
    else:
        stack_text = str(stack_items or "").strip()

    if stack_text or proj_url:
        pdf.set_x(pdf.l_margin)
        if stack_text:
            pdf.set_font("Helvetica", "I", 9.3)
            pdf.set_text_color(*muted)
            pdf.write(4.5, _pdf_safe_text(f"Stack: {stack_text}"))
        if proj_url:
            if stack_text:
                pdf.set_font("Helvetica", "", 9.3)
                pdf.set_text_color(*muted)
                pdf.write(4.5, "  ")
            pdf.set_font("Helvetica", "U", 9.3)
            pdf.set_text_color(*navy)
            pdf.write(4.5, "Link", link=proj_url)
        pdf.set_x(pdf.l_margin)
        pdf.ln(4.8)

    raw_summary = (getattr(project, "summary", "") or "").strip()
    if raw_summary:
        parts = [p.strip().rstrip(".") for p in raw_summary.split(" | ") if p.strip()]
        for part in parts:
            _draw_bullet_line(
                pdf,
                text=f"{part}.",
                effective_width=effective_width,
                charcoal=charcoal,
                font_size=9.6,
                line_height=4.7,
                indent_mm=4.0,
            )


def _draw_education_row(
    pdf: FPDF,
    degree_or_program: str,
    institution: str,
    right_text: str,
    charcoal: tuple[int, int, int],
    right_font: tuple[str, str, float] = ("Helvetica", "B", 9.2),
    font_size: float = 9.8,
    line_height: float = 4.8,
    notes: str | None = None,
    muted: tuple[int, int, int] | None = None,
) -> None:
    effective_width = pdf.w - pdf.l_margin - pdf.r_margin
    degree_clean = _pdf_safe_text(degree_or_program)
    inst_clean = _pdf_safe_text(institution)
    right_clean = _pdf_safe_text(right_text)
    notes_clean = _pdf_safe_text((notes or "").strip())

    if pdf.get_y() + line_height > pdf.h - pdf.b_margin:
        pdf.add_page()
        pdf.set_x(pdf.l_margin)

    start_y = pdf.get_y()
    pdf.set_font(*right_font)
    right_w = pdf.get_string_width(right_clean) + 2.0 if right_clean else 0.0
    gap = 4.0 if right_clean else 0.0
    left_w = max(effective_width - right_w - gap, 45.0)

    if right_clean:
        pdf.set_text_color(*charcoal)
        pdf.set_xy(pdf.l_margin + left_w + gap, start_y)
        pdf.cell(effective_width - left_w - gap, line_height, right_clean, align="R")

    line_parts: list[str] = []
    if degree_clean:
        line_parts.append(degree_clean)
    if inst_clean:
        line_parts.append(inst_clean)
    combined_left = "   |   ".join(line_parts)

    pdf.set_xy(pdf.l_margin, start_y)
    if degree_clean and inst_clean:
        pdf.set_font("Helvetica", "B", font_size)
        pdf.set_text_color(*charcoal)
        deg_w = pdf.get_string_width(degree_clean)
        sep_inst_text = _pdf_safe_text(f"   |   {inst_clean}")
        pdf.set_font("Helvetica", "", font_size)
        sep_inst_w = pdf.get_string_width(sep_inst_text)

        if deg_w + sep_inst_w <= left_w:
            pdf.set_font("Helvetica", "B", font_size)
            pdf.set_xy(pdf.l_margin, start_y)
            pdf.cell(deg_w, line_height, degree_clean)
            pdf.set_font("Helvetica", "", font_size)
            pdf.set_xy(pdf.l_margin + deg_w, start_y)
            pdf.cell(sep_inst_w, line_height, sep_inst_text)
            end_y = start_y + line_height
        else:
            pdf.set_font("Helvetica", "B", font_size)
            pdf.multi_cell(left_w, line_height, degree_clean)
            after_deg_y = pdf.get_y()
            pdf.set_font("Helvetica", "", font_size)
            pdf.set_xy(pdf.l_margin, after_deg_y)
            pdf.multi_cell(left_w, line_height, inst_clean)
            end_y = pdf.get_y()
    elif combined_left:
        pdf.set_font("Helvetica", "B" if degree_clean else "", font_size)
        pdf.set_text_color(*charcoal)
        pdf.set_xy(pdf.l_margin, start_y)
        pdf.multi_cell(left_w, line_height, combined_left)
        end_y = pdf.get_y()
    else:
        end_y = start_y + line_height

    pdf.set_x(pdf.l_margin)
    pdf.set_y(max(end_y, start_y + line_height))

    if notes_clean:
        note_h = 4.3
        if pdf.get_y() + note_h > pdf.h - pdf.b_margin:
            pdf.add_page()
        pdf.set_font("Helvetica", "I", 8.9)
        pdf.set_text_color(*(muted or charcoal))
        pdf.set_xy(pdf.l_margin, pdf.get_y())
        pdf.multi_cell(max(effective_width, 40.0), note_h, notes_clean)
        pdf.set_x(pdf.l_margin)
        pdf.ln(0.8)


def _draw_cert_row(
    pdf: FPDF,
    title: str,
    org: str,
    date_label: str,
    verification_url: str | None,
    navy: tuple[int, int, int],
    charcoal: tuple[int, int, int],
    muted: tuple[int, int, int],
    font_size: float = 9.7,
    date_font_size: float = 9.2,
    line_height: float = 4.7,
) -> None:
    effective_width = pdf.w - pdf.l_margin - pdf.r_margin
    title_clean = _pdf_safe_text(title.strip())
    org_clean = _pdf_safe_text(org.strip())
    date_clean = _pdf_safe_text(date_label.strip())
    url_clean = (verification_url or "").strip()

    pdf.set_font("Helvetica", "B", date_font_size)
    right_w = pdf.get_string_width(date_clean) + 2.0 if date_clean else 0.0
    gap = 4.0 if date_clean else 0.0
    left_w = max(effective_width - right_w - gap, 45.0)

    if pdf.get_y() + line_height > pdf.h - pdf.b_margin:
        pdf.add_page()
        pdf.set_x(pdf.l_margin)

    start_y = pdf.get_y()

    if date_clean:
        pdf.set_font("Helvetica", "B", date_font_size)
        pdf.set_text_color(*charcoal)
        pdf.set_xy(pdf.l_margin + left_w + gap, start_y)
        pdf.cell(effective_width - left_w - gap, line_height, date_clean, align="R")

    cert_label = title_clean
    if org_clean:
        cert_label = f"{cert_label} - {org_clean}" if cert_label else org_clean

    link_font_size = font_size - 0.2
    pdf.set_xy(pdf.l_margin, start_y)

    if cert_label and url_clean:
        pdf.set_font("Helvetica", "B", font_size)
        label_w = pdf.get_string_width(cert_label)
        pdf.set_font("Helvetica", "", link_font_size)
        space_w = pdf.get_string_width(" ")
        pdf.set_font("Helvetica", "U", link_font_size)
        link_w = pdf.get_string_width("Link") + 1.0

        if label_w + space_w + link_w <= left_w:
            pdf.set_font("Helvetica", "B", font_size)
            pdf.set_text_color(*charcoal)
            pdf.set_xy(pdf.l_margin, start_y)
            pdf.cell(label_w, line_height, cert_label)

            pdf.set_font("Helvetica", "", link_font_size)
            pdf.set_text_color(*muted)
            pdf.set_xy(pdf.l_margin + label_w, start_y)
            pdf.cell(space_w, line_height, " ")

            pdf.set_font("Helvetica", "U", link_font_size)
            pdf.set_text_color(*navy)
            pdf.set_xy(pdf.l_margin + label_w + space_w, start_y)
            pdf.cell(link_w, line_height, "Link", link=url_clean)
            end_y = start_y + line_height
        else:
            pdf.set_font("Helvetica", "B", font_size)
            pdf.set_text_color(*charcoal)
            pdf.multi_cell(left_w, line_height, cert_label)
            end_y = pdf.get_y()

            if end_y + line_height > pdf.h - pdf.b_margin:
                pdf.add_page()
                end_y = pdf.get_y()

            pdf.set_font("Helvetica", "U", link_font_size)
            pdf.set_text_color(*navy)
            pdf.set_xy(pdf.l_margin, end_y)
            pdf.cell(link_w, line_height, "Link", link=url_clean)
            end_y = end_y + line_height
    elif cert_label:
        pdf.set_font("Helvetica", "B", font_size)
        pdf.set_text_color(*charcoal)
        pdf.multi_cell(left_w, line_height, cert_label)
        end_y = pdf.get_y()
    elif url_clean:
        pdf.set_font("Helvetica", "U", link_font_size)
        link_w = pdf.get_string_width("Link") + 1.0
        pdf.set_text_color(*navy)
        pdf.cell(link_w, line_height, "Link", link=url_clean)
        end_y = start_y + line_height
    else:
        end_y = start_y + line_height

    pdf.set_x(pdf.l_margin)
    pdf.set_y(max(end_y, start_y + line_height) + 0.4)


def _cert_sort_key(cert) -> tuple[int, str]:
    raw = _clean_date_label(cert.issue_date or "").strip()

    parts = raw.replace("/", "-").split("-")
    if len(parts) == 3 and len(parts[0]) == 4:
        iso_date = f"{parts[0]}-{parts[1].zfill(2)}-{parts[2].zfill(2)}"
    elif len(parts) == 3 and len(parts[2]) == 4:
        iso_date = f"{parts[2]}-{parts[0].zfill(2)}-{parts[1].zfill(2)}"
    else:
        iso_date = raw

    return (1 if iso_date else 0, iso_date)


def render_resume_pdf(resume: TailoredResume) -> bytes:
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_margins(left=15, top=13, right=15)
    pdf.set_auto_page_break(auto=True, margin=13)
    pdf.add_page()

    navy = (30, 58, 138)
    charcoal = (31, 41, 55)
    muted = (75, 85, 99)
    rule_gray = (203, 213, 225)
    effective_width = pdf.w - pdf.l_margin - pdf.r_margin

    def ensure_space(needed_height: float) -> None:
        if pdf.get_y() + needed_height > pdf.h - pdf.b_margin:
            pdf.add_page()
            pdf.set_x(pdf.l_margin)

    def section_heading(title: str) -> None:
        ensure_space(12.0)
        pdf.ln(2.4)
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Helvetica", "B", 11.2)
        pdf.set_text_color(*navy)
        pdf.cell(
            effective_width,
            6.2,
            _pdf_safe_text(title.upper()),
            new_x="LMARGIN",
            new_y="NEXT",
        )
        pdf.set_draw_color(*rule_gray)
        y = pdf.get_y()
        pdf.line(pdf.l_margin, y, pdf.w - pdf.r_margin, y)
        pdf.ln(1.8)
        pdf.set_text_color(*charcoal)

    if resume.identity is not None:
        identity = resume.identity
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Helvetica", "B", 18.5)
        pdf.set_text_color(*navy)
        pdf.cell(
            effective_width,
            8.4,
            _pdf_safe_text(identity.full_name.upper()),
            new_x="LMARGIN",
            new_y="NEXT",
            align="C",
        )

        contact_parts: list[str] = []
        location = identity.formatted_location()
        if location:
            contact_parts.append(location)
        if identity.email:
            contact_parts.append(identity.email)
        if identity.phone:
            contact_parts.append(identity.phone)
        if contact_parts:
            pdf.set_x(pdf.l_margin)
            pdf.set_font("Helvetica", "", 9.5)
            pdf.set_text_color(*muted)
            pdf.cell(
                effective_width,
                4.8,
                _pdf_safe_text(" | ".join(contact_parts)),
                new_x="LMARGIN",
                new_y="NEXT",
                align="C",
            )

        links: list[tuple[str, str]] = []
        if identity.linkedin_url:
            links.append(("LinkedIn", identity.linkedin_url.strip()))
        if identity.github_url:
            links.append(("Github", identity.github_url.strip()))
        if identity.portfolio_url:
            links.append(("Website", identity.portfolio_url.strip()))

        if links:
            pdf.set_font("Helvetica", "U", 9.5)
            pdf.set_text_color(*navy)

            sep_text = _pdf_safe_text(" | ")
            sep_w = pdf.get_string_width(sep_text)
            labels_clean = [_pdf_safe_text(lbl) for lbl, _ in links]
            total_w = sum(pdf.get_string_width(lbl) for lbl in labels_clean) + sep_w * max(
                len(labels_clean) - 1, 0
            )
            start_x = max(pdf.l_margin, pdf.l_margin + (effective_width - total_w) / 2.0)

            pdf.set_x(start_x)
            for idx, (lbl_clean, (_, url)) in enumerate(zip(labels_clean, links)):
                if idx > 0:
                    pdf.set_font("Helvetica", "", 9.5)
                    pdf.set_text_color(*muted)
                    pdf.write(4.8, sep_text)
                pdf.set_font("Helvetica", "U", 9.5)
                pdf.set_text_color(*navy)
                pdf.write(4.8, lbl_clean, link=url)
            pdf.ln(5.2)

        pdf.ln(1.4)
        pdf.set_draw_color(*navy)
        pdf.set_line_width(0.5)
        y = pdf.get_y()
        pdf.line(pdf.l_margin, y, pdf.w - pdf.r_margin, y)
        pdf.set_line_width(0.2)
        pdf.ln(1.4)

    summary_text = _extract_summary_text(resume)
    if summary_text:
        section_heading("Professional Summary")
        summary_line_h = 4.7
        ensure_space(summary_line_h * 3)
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Helvetica", "", 9.6)
        pdf.set_text_color(*charcoal)
        pdf.multi_cell(effective_width, summary_line_h, _pdf_safe_text(summary_text))
        pdf.ln(1.0)

    if resume.selected_skills:
        section_heading("Technical Skills")
        grouped_skills: dict[str, list[str]] = {}
        ungrouped_skills: list[str] = []
        for scored_skill in resume.selected_skills:
            skill = scored_skill.skill
            category = (skill.category or "").strip()
            if category:
                grouped_skills.setdefault(category, []).append(skill.skill_name)
            else:
                ungrouped_skills.append(skill.skill_name)

        target_role_text = f"{resume.job_target.job_title} {resume.job_target.job_description}".lower()
        is_dev_target = any(
            tok in target_role_text
            for tok in ("programmer", "developer", "software", "coding", "code", "web", "backend", "frontend", "fullstack", "full-stack", "app", "application")
        )
        preferred_order = (
            ("programming & web", "data & databases", "data & spreadsheets", "it & networking")
            if is_dev_target
            else ()
        )
        ordered_categories = sorted(
            grouped_skills.keys(),
            key=lambda cat: (
                preferred_order.index(cat.strip().lower())
                if cat.strip().lower() in preferred_order
                else len(preferred_order),
                cat.lower(),
            ),
        )

        if ordered_categories:
            skill_line_h = 4.6
            skill_gap_y = 1.0

            for category in ordered_categories:
                names = grouped_skills[category]
                ensure_space(skill_line_h + skill_gap_y)
                pdf.set_x(pdf.l_margin)

                label = _pdf_safe_text(f"{category}: ")
                pdf.set_font("Helvetica", "B", 9.6)
                pdf.set_text_color(*charcoal)
                pdf.write(skill_line_h, label)

                skills_text = _pdf_safe_text(", ".join(names))
                pdf.set_font("Helvetica", "", 9.6)
                pdf.set_text_color(*charcoal)
                pdf.write(skill_line_h, skills_text)

                pdf.set_x(pdf.l_margin)
                pdf.ln(skill_line_h + skill_gap_y)

        if ungrouped_skills:
            ensure_space(5.2)
            pdf.set_x(pdf.l_margin)
            pdf.set_font("Helvetica", "", 9.6)
            pdf.set_text_color(*charcoal)
            pdf.multi_cell(
                effective_width,
                4.7,
                _pdf_safe_text(", ".join(ungrouped_skills)),
            )

        if not grouped_skills and not ungrouped_skills:
            ensure_space(5.2)
            pdf.set_x(pdf.l_margin)
            pdf.set_font("Helvetica", "", 9.6)
            pdf.set_text_color(*charcoal)
            skill_names = ", ".join(s.skill.skill_name for s in resume.selected_skills)
            pdf.multi_cell(effective_width, 4.7, _pdf_safe_text(skill_names))

    if resume.experience_groups:
        section_heading("Professional Experience")
        for group in resume.experience_groups:
            role = group.role
            date_label = _clean_date_label(role.date_range_label())
            header_text = f"{role.company} | {role.job_title}"
            ensure_space(10.0)
            pdf.set_text_color(*charcoal)
            _draw_right_aligned_row(
                pdf,
                left_text=header_text,
                right_text=date_label,
                left_font=("Helvetica", "B", 10.2),
                right_font=("Helvetica", "B", 9.2),
                line_height=4.8,
            )

            for scored_fact in group.facts:
                bullet_text = scored_fact.fact.action
                if scored_fact.fact.result:
                    bullet_text = f"{bullet_text}, {scored_fact.fact.result}"
                _draw_bullet_line(
                    pdf,
                    text=bullet_text,
                    effective_width=effective_width,
                    charcoal=charcoal,
                    font_size=9.6,
                    line_height=4.7,
                    indent_mm=4.0,
                )
            pdf.ln(1.2)

    if resume.selected_projects:
        ensure_space(34.0)
        section_heading("Projects")
        for scored_project in resume.selected_projects:
            ensure_space(24.0)
            _draw_project_entry(
                pdf,
                project=scored_project.project,
                navy=navy,
                charcoal=charcoal,
                muted=muted,
            )
            pdf.ln(1.2)

    if resume.selected_education:
        section_heading("Education & Training")
        for edu in resume.selected_education:
            date_label = _clean_date_label(edu.date_range_label())
            _draw_education_row(
                pdf,
                degree_or_program=edu.degree_or_program,
                institution=edu.institution,
                right_text=date_label,
                charcoal=charcoal,
                right_font=("Helvetica", "B", 9.2),
                font_size=9.8,
                line_height=4.8,
                notes=getattr(edu, "status_or_notes", None),
                muted=muted,
            )

    if resume.selected_certifications:
        section_heading("Certifications")

        sorted_certs = sorted(
            resume.selected_certifications,
            key=_cert_sort_key,
            reverse=True,
        )
        for cert in sorted_certs:
            date_label = _clean_date_label(cert.issue_date)
            ver_url = getattr(cert, "verification_url", None) or getattr(cert, "url", None)
            _draw_cert_row(
                pdf,
                title=cert.credential_title,
                org=cert.issuing_organization,
                date_label=date_label,
                verification_url=ver_url,
                navy=navy,
                charcoal=charcoal,
                muted=muted,
                font_size=9.7,
                date_font_size=9.2,
                line_height=4.7,
            )
            cert_summary = _pdf_safe_text((getattr(cert, "relevant_skills_summary", None) or "").strip())
            if cert_summary:
                summary_h = 4.2
                if pdf.get_y() + summary_h > pdf.h - pdf.b_margin:
                    pdf.add_page()
                pdf.set_font("Helvetica", "", 8.8)
                pdf.set_text_color(*muted)
                pdf.set_xy(pdf.l_margin, pdf.get_y())
                pdf.multi_cell(max(effective_width, 40.0), summary_h, cert_summary)
                pdf.set_x(pdf.l_margin)
                pdf.ln(0.8)

    raw_output = pdf.output()
    if isinstance(raw_output, bytearray):
        return bytes(raw_output)
    if isinstance(raw_output, bytes):
        return raw_output
    return str(raw_output).encode("latin-1")


def write_resume_output(content: str | bytes, output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, bytes):
        output_path.write_bytes(content)
    else:
        output_path.write_text(content, encoding="utf-8")
    return output_path
