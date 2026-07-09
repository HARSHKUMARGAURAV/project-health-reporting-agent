# src/ppt_generator.py

import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from datetime import datetime


RAG_COLORS = {
    "GREEN": RGBColor(0x2E, 0xCC, 0x71),
    "AMBER": RGBColor(0xF3, 0x9C, 0x12),
    "RED": RGBColor(0xE7, 0x4C, 0x3C),
}


class PPTGenerator:

    def __init__(self, output_dir="reports"):
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)
        self.prs = Presentation()
        self.prs.slide_width = Inches(13.33)
        self.prs.slide_height = Inches(7.5)

    def _add_title_slide(self, title, subtitle=""):
        layout = self.prs.slide_layouts[0]
        slide = self.prs.slides.add_slide(layout)
        slide.shapes.title.text = title
        if subtitle and len(slide.placeholders) > 1:
            slide.placeholders[1].text = subtitle
        return slide

    def _add_content_slide(self, title):
        layout = self.prs.slide_layouts[5]  # Title Only
        slide = self.prs.slides.add_slide(layout)
        slide.shapes.title.text = title
        return slide

    def _add_textbox(self, slide, text, left, top, width, height,
                      font_size=16, bold=False, color=None, align=PP_ALIGN.LEFT):
        box = slide.shapes.add_textbox(left, top, width, height)
        tf = box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = text
        p.font.size = Pt(font_size)
        p.font.bold = bold
        p.alignment = align
        if color:
            p.font.color.rgb = color
        return box

    # ------------------------------------------------------------
    # Slide 1: Portfolio Overview
    # ------------------------------------------------------------
    def add_portfolio_overview(self, all_projects):
        slide = self._add_title_slide(
            "Monthly Executive Report",
            f"Portfolio Overview — {datetime.now().strftime('%B %Y')}"
        )

        total_projects = len(all_projects)
        green = sum(1 for p in all_projects if p["rag_result"]["rag"] == "GREEN")
        amber = sum(1 for p in all_projects if p["rag_result"]["rag"] == "AMBER")
        red = sum(1 for p in all_projects if p["rag_result"]["rag"] == "RED")

        summary = (
            f"Total Projects: {total_projects}\n"
            f"Green: {green}   Amber: {amber}   Red: {red}"
        )

        self._add_textbox(
            slide, summary, Inches(1), Inches(4.5), Inches(11), Inches(1.5),
            font_size=20, align=PP_ALIGN.CENTER
        )

    # ------------------------------------------------------------
    # Slide 2: Portfolio Health (table)
    # ------------------------------------------------------------
    def add_portfolio_health(self, all_projects):
        slide = self._add_content_slide("Portfolio Health")

        rows = len(all_projects) + 1
        cols = 4
        left, top, width, height = Inches(0.7), Inches(1.5), Inches(12), Inches(0.5 * rows)

        table_shape = slide.shapes.add_table(rows, cols, left, top, width, height)
        table = table_shape.table

        headers = ["Project", "Manager", "Completion %", "RAG"]
        for i, h in enumerate(headers):
            table.cell(0, i).text = h

        for r, p in enumerate(all_projects, start=1):
            f = p["features"]
            rag = p["rag_result"]
            table.cell(r, 0).text = str(f.get("project_name"))
            table.cell(r, 1).text = str(f.get("project_manager"))
            table.cell(r, 2).text = f"{f.get('completion_percent')}%"
            cell = table.cell(r, 3)
            cell.text = rag.get("rag")
            cell.fill.solid()
            cell.fill.fore_color.rgb = RAG_COLORS.get(rag.get("rag"), RGBColor(0xCC, 0xCC, 0xCC))

    # ------------------------------------------------------------
    # Slide 3: Risk Trend (basic bar-style using shapes/text)
    # ------------------------------------------------------------
    def add_risk_trend(self, all_projects):
        slide = self._add_content_slide("Risk Trend")

        text_lines = []
        for p in all_projects:
            f = p["features"]
            text_lines.append(
                f"{f.get('project_name')}: {f.get('at_risk_tasks')} at-risk tasks, "
                f"{f.get('critical_tasks')} critical tasks"
            )

        self._add_textbox(
            slide, "\n".join(text_lines), Inches(0.7), Inches(1.5), Inches(12), Inches(4),
            font_size=18
        )

    # ------------------------------------------------------------
    # Slide 4: Executive Recommendations
    # ------------------------------------------------------------
    def add_recommendations(self, all_projects):
        slide = self._add_content_slide("Executive Recommendations")

        lines = []
        for p in all_projects:
            f = p["features"]
            rag = p["rag_result"]["rag"]
            if rag == "RED":
                lines.append(f"• {f.get('project_name')}: Immediate escalation required.")
            elif rag == "AMBER":
                lines.append(f"• {f.get('project_name')}: Prioritize critical tasks, review schedule weekly.")
            else:
                lines.append(f"• {f.get('project_name')}: Maintain current pace, monitor risks.")

        self._add_textbox(
            slide, "\n".join(lines), Inches(0.7), Inches(1.5), Inches(12), Inches(4),
            font_size=18
        )

    # ------------------------------------------------------------
    # Slide 5: Projects Requiring Attention
    # ------------------------------------------------------------
    def add_projects_requiring_attention(self, all_projects):
        slide = self._add_content_slide("Projects Requiring Attention")

        flagged = [
            p for p in all_projects
            if p["rag_result"]["rag"] in ("AMBER", "RED")
        ]

        if not flagged:
            text = "No projects currently require escalation."
        else:
            text = "\n".join(
                f"• {p['features'].get('project_name')} — {p['rag_result']['rag']}"
                for p in flagged
            )

        self._add_textbox(
            slide, text, Inches(0.7), Inches(1.5), Inches(12), Inches(4),
            font_size=20
        )

    # ------------------------------------------------------------
    # Slide 6: Overall KPIs
    # ------------------------------------------------------------
    def add_kpis(self, all_projects):
        slide = self._add_content_slide("Overall KPIs")

        total_tasks = sum(p["features"].get("total_tasks", 0) for p in all_projects)
        completed = sum(p["features"].get("completed_tasks", 0) for p in all_projects)
        avg_completion = (
            sum(p["features"].get("completion_percent", 0) for p in all_projects)
            / len(all_projects)
        ) if all_projects else 0

        text = (
            f"Total Tasks Across Portfolio: {total_tasks}\n"
            f"Total Completed: {completed}\n"
            f"Average Completion: {avg_completion:.1f}%"
        )

        self._add_textbox(
            slide, text, Inches(0.7), Inches(1.5), Inches(12), Inches(3),
            font_size=20
        )

    # ------------------------------------------------------------
    # Slide 7: Next Month Action Plan
    # ------------------------------------------------------------
    def add_action_plan(self, all_projects):
        slide = self._add_content_slide("Next Month Action Plan")

        lines = [
            "• Close out overdue critical tasks across all amber/red projects.",
            "• Conduct weekly stakeholder reviews for at-risk projects.",
            "• Reassess resource allocation for delayed work packages.",
            "• Re-evaluate RAG thresholds if trend continues next cycle.",
        ]

        self._add_textbox(
            slide, "\n".join(lines), Inches(0.7), Inches(1.5), Inches(12), Inches(4),
            font_size=18
        )

    # ------------------------------------------------------------
    # Build & Save
    # ------------------------------------------------------------
    def build(self, all_projects, filename="monthly_health_report.pptx"):
        self.add_portfolio_overview(all_projects)
        self.add_portfolio_health(all_projects)
        self.add_risk_trend(all_projects)
        self.add_recommendations(all_projects)
        self.add_projects_requiring_attention(all_projects)
        self.add_kpis(all_projects)
        self.add_action_plan(all_projects)

        filepath = os.path.join(self.output_dir, filename)
        self.prs.save(filepath)
        return filepath