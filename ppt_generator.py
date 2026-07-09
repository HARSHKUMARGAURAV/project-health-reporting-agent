# src/ppt_generator.py

import os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.oxml.ns import qn
from datetime import datetime


# ---------------------------------------------------------------
# Palette: "Midnight Executive"
# ---------------------------------------------------------------
NAVY = RGBColor(0x1E, 0x27, 0x61)
NAVY_LIGHT = RGBColor(0x26, 0x30, 0x7A)
ICE = RGBColor(0xCA, 0xDC, 0xFC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
AMBER = RGBColor(0xF3, 0xA1, 0x1F)
GREEN = RGBColor(0x2F, 0xA3, 0x6B)
RED = RGBColor(0xD5, 0x45, 0x3A)
SLATE = RGBColor(0x4B, 0x55, 0x63)
LIGHT_BG = RGBColor(0xF7, 0xF8, 0xFC)
AMBER_BG = RGBColor(0xFF, 0xF8, 0xEC)
GRID_GREY = RGBColor(0xE2, 0xE8, 0xF0)

RAG_COLORS = {"GREEN": GREEN, "AMBER": AMBER, "RED": RED, "UNKNOWN": RGBColor(0xAA, 0xAA, 0xAA)}

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)


# ---------------------------------------------------------------
# Trend Analyzer — real cross-project synthesis, not per-project listing
# ---------------------------------------------------------------
class TrendAnalyzer:

    def __init__(self, all_projects):
        self.projects = all_projects
        self.n = len(all_projects) or 1

    def rag_distribution(self):
        dist = {"GREEN": 0, "AMBER": 0, "RED": 0, "UNKNOWN": 0}
        for p in self.projects:
            rag = p["rag_result"].get("rag", "UNKNOWN")
            dist[rag] = dist.get(rag, 0) + 1
        return dist

    def avg_completion(self):
        vals = [p["features"].get("completion_percent", 0) or 0 for p in self.projects]
        return sum(vals) / self.n if vals else 0

    def dominant_risk_driver(self):
        non_green = [p for p in self.projects if p["rag_result"].get("rag") != "GREEN"]
        if not non_green:
            return None
        critical_heavy = sum(
            1 for p in non_green
            if p["features"].get("critical_tasks", 0) > 0.10 * max(p["features"].get("total_tasks", 1), 1)
        )
        at_risk_heavy = sum(1 for p in non_green if p["features"].get("at_risk_tasks", 0) > 0)
        not_started_heavy = sum(
            1 for p in non_green
            if p["features"].get("not_started", 0) > 0.4 * max(p["features"].get("total_tasks", 1), 1)
        )
        candidates = {
            "unresolved critical-path tasks": critical_heavy,
            "explicitly flagged at-risk tasks": at_risk_heavy,
            "a large share of not-yet-started work": not_started_heavy,
        }
        driver = max(candidates, key=candidates.get)
        return driver, candidates[driver], len(non_green)

    def short_trend_bullets(self):
        """Short, slide-ready bullet points (not full paragraphs)."""
        dist = self.rag_distribution()
        total_flagged = dist["AMBER"] + dist["RED"]
        bullets = []

        if total_flagged == 0:
            bullets.append(f"All {self.n} projects currently Green.")
        else:
            pct = (total_flagged / self.n) * 100
            bullets.append(f"{total_flagged} of {self.n} projects Amber/Red ({pct:.0f}%).")

        driver_info = self.dominant_risk_driver()
        if driver_info:
            driver, share, non_green_count = driver_info
            bullets.append(f"Top driver: {driver}.")
            bullets.append("Pattern is portfolio-wide, not isolated." if share > 1 or non_green_count == 1
                            else "Concentrated in a single project.")
        else:
            bullets.append("No systemic risk pattern detected.")

        return bullets


# ---------------------------------------------------------------
# Low-level slide-building helpers
# ---------------------------------------------------------------
class SlideBuilder:

    def __init__(self, prs):
        self.prs = prs

    def add_blank_slide(self, bg_color=WHITE):
        layout = self.prs.slide_layouts[6]  # blank
        slide = self.prs.slides.add_slide(layout)
        bg = slide.background
        bg.fill.solid()
        bg.fill.fore_color.rgb = bg_color
        return slide

    def add_text(self, slide, text, left, top, width, height,
                  size=14, bold=False, italic=False, color=SLATE,
                  align=PP_ALIGN.LEFT, font="Calibri", anchor=None):
        box = slide.shapes.add_textbox(left, top, width, height)
        tf = box.text_frame
        tf.word_wrap = True
        if anchor:
            tf.vertical_anchor = anchor
        p = tf.paragraphs[0]
        p.alignment = align
        run = p.add_run()
        run.text = text
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = color
        run.font.name = font
        return box

    def add_bullets(self, slide, items, left, top, width, height,
                     size=14, color=SLATE, font="Calibri", space_after=8):
        box = slide.shapes.add_textbox(left, top, width, height)
        tf = box.text_frame
        tf.word_wrap = True
        for i, item in enumerate(items):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = PP_ALIGN.LEFT
            p.space_after = Pt(space_after)
            run = p.add_run()
            run.text = f"•  {item}"
            run.font.size = Pt(size)
            run.font.color.rgb = color
            run.font.name = font
        return box

    def add_rounded_card(self, slide, left, top, width, height, fill_color, shadow=True):
        shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill_color
        shape.line.fill.background()
        try:
            shape.adjustments[0] = 0.08
        except Exception:
            pass
        if shadow:
            shape.shadow.inherit = False
            el = shape._element.spPr
            effect_lst = el.makeelement(qn("a:effectLst"), {})
            outer_shdw = el.makeelement(qn("a:outerShdw"), {
                "blurRad": "60000", "dist": "20000", "dir": "5400000", "rotWithShape": "0"
            })
            clr = el.makeelement(qn("a:srgbClr"), {"val": "000000"})
            alpha = el.makeelement(qn("a:alpha"), {"val": "15000"})
            clr.append(alpha)
            outer_shdw.append(clr)
            effect_lst.append(outer_shdw)
            el.append(effect_lst)
        else:
            shape.shadow.inherit = False
        return shape

    def add_icon_circle(self, slide, left, top, diameter, bg_color, symbol, symbol_color=WHITE, size=18):
        circle = slide.shapes.add_shape(MSO_SHAPE.OVAL, left, top, diameter, diameter)
        circle.fill.solid()
        circle.fill.fore_color.rgb = bg_color
        circle.line.fill.background()
        circle.shadow.inherit = False
        tf = circle.text_frame
        tf.word_wrap = False
        tf.margin_left = 0
        tf.margin_right = 0
        tf.margin_top = 0
        tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        run = p.add_run()
        run.text = symbol
        run.font.size = Pt(size)
        run.font.bold = True
        run.font.color.rgb = symbol_color
        run.font.name = "Calibri"
        return circle

    def style_chart_text(self, chart, color=SLATE, size=11):
        try:
            chart.category_axis.tick_labels.font.size = Pt(size)
            chart.category_axis.tick_labels.font.color.rgb = color
            chart.value_axis.tick_labels.font.size = Pt(size)
            chart.value_axis.tick_labels.font.color.rgb = color
            chart.category_axis.format.line.color.rgb = GRID_GREY
            chart.value_axis.format.line.color.rgb = GRID_GREY
            chart.value_axis.major_gridlines.format.line.color.rgb = GRID_GREY
        except Exception:
            pass


# ---------------------------------------------------------------
# Main PPT Generator
# ---------------------------------------------------------------
class PPTGenerator:

    def __init__(self, output_dir="reports"):
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)
        self.prs = Presentation()
        self.prs.slide_width = SLIDE_W
        self.prs.slide_height = SLIDE_H
        self.sb = SlideBuilder(self.prs)

    # -------------------------------------------------------
    # Slide 1: Title / Portfolio Overview
    # -------------------------------------------------------
    def add_title_slide(self, all_projects, trend):
        slide = self.sb.add_blank_slide(bg_color=NAVY)
        sb = self.sb

        sb.add_text(slide, "Monthly Executive Report", Inches(0.7), Inches(0.6), Inches(11.9), Inches(0.9),
                    size=34, bold=True, color=WHITE, font="Cambria")
        sb.add_text(slide, f"Portfolio Health Overview — {datetime.now().strftime('%B %Y')}",
                    Inches(0.7), Inches(1.4), Inches(11.9), Inches(0.5), size=16, color=ICE)

        dist = trend.rag_distribution()
        stats = [
            ("Total Projects", str(len(all_projects)), WHITE),
            ("Green", str(dist["GREEN"]), GREEN),
            ("Amber", str(dist["AMBER"]), AMBER),
            ("Red", str(dist["RED"]), RED),
        ]
        card_w, gap, start_x, y = Inches(2.7), Inches(0.35), Inches(0.7), Inches(2.6)
        for i, (label, value, color) in enumerate(stats):
            x = start_x + i * (card_w + gap)
            sb.add_rounded_card(slide, x, y, card_w, Inches(2.1), NAVY_LIGHT)
            sb.add_text(slide, value, x, y + Inches(0.25), card_w, Inches(1.0),
                        size=44, bold=True, color=color, align=PP_ALIGN.CENTER, font="Cambria")
            sb.add_text(slide, label, x, y + Inches(1.35), card_w, Inches(0.5),
                        size=14, color=ICE, align=PP_ALIGN.CENTER)

        sb.add_text(slide, "AI-generated portfolio health report — auto-produced weekly from live project data.",
                    Inches(0.7), Inches(5.1), Inches(11.9), Inches(0.5), size=12, italic=True, color=ICE)

    # -------------------------------------------------------
    # Slide 2: Portfolio Health — table + completion bar chart
    # -------------------------------------------------------
    def add_portfolio_health(self, all_projects):
        slide = self.sb.add_blank_slide()
        sb = self.sb

        sb.add_text(slide, "Portfolio Health", Inches(0.7), Inches(0.4), Inches(11.9), Inches(0.7),
                    size=30, bold=True, color=NAVY, font="Cambria")

        # Table
        rows = len(all_projects) + 1
        cols = 3
        table_shape = slide.shapes.add_table(rows, cols, Inches(0.7), Inches(1.4), Inches(5.6), Inches(0.5 * rows))
        table = table_shape.table
        table.columns[0].width = Inches(2.4)
        table.columns[1].width = Inches(2.2)
        table.columns[2].width = Inches(1.0)

        headers = ["Project", "Manager", "RAG"]
        for i, h in enumerate(headers):
            cell = table.cell(0, i)
            cell.text = h
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY
            run = cell.text_frame.paragraphs[0].runs[0]
            run.font.bold = True
            run.font.color.rgb = WHITE
            run.font.size = Pt(12)

        for r, p in enumerate(all_projects, start=1):
            f = p["features"]
            rag = p["rag_result"]
            table.cell(r, 0).text = str(f.get("project_name", "Unknown"))
            table.cell(r, 1).text = str(f.get("project_manager", "Unknown"))
            rag_cell = table.cell(r, 2)
            rag_cell.text = rag.get("rag", "UNKNOWN")
            for c in range(3):
                cell = table.cell(r, c)
                run = cell.text_frame.paragraphs[0].runs[0]
                run.font.size = Pt(12)
                if c == 2:
                    run.font.bold = True
                    run.font.color.rgb = RAG_COLORS.get(rag.get("rag"), RAG_COLORS["UNKNOWN"])

        # Bar chart: completion % by project
        chart_data = CategoryChartData()
        chart_data.categories = [p["features"].get("project_name", "Unknown") for p in all_projects]
        chart_data.add_series("Completion %", [p["features"].get("completion_percent", 0) or 0 for p in all_projects])

        gframe = slide.shapes.add_chart(
            XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(6.6), Inches(1.3), Inches(6.0), Inches(3.0), chart_data
        )
        chart = gframe.chart
        chart.has_title = True
        chart.chart_title.text_frame.text = "Completion % by Project"
        chart.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(13)
        chart.chart_title.text_frame.paragraphs[0].runs[0].font.color.rgb = NAVY
        chart.has_legend = False

        plot = chart.plots[0]
        plot.has_data_labels = True
        plot.data_labels.number_format = '0"%"'
        plot.data_labels.number_format_is_linked = False
        plot.data_labels.font.size = Pt(11)
        plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END

        series = plot.series[0]
        for i, p in enumerate(all_projects):
            rag = p["rag_result"].get("rag", "UNKNOWN")
            pt = series.points[i]
            pt.format.fill.solid()
            pt.format.fill.fore_color.rgb = RAG_COLORS.get(rag, RAG_COLORS["UNKNOWN"])

        self.sb.style_chart_text(chart)

        # Short bullet takeaways
        dist_amber = sum(1 for p in all_projects if p["rag_result"].get("rag") == "AMBER")
        dist_red = sum(1 for p in all_projects if p["rag_result"].get("rag") == "RED")
        bullets = [
            f"{len(all_projects)} projects tracked this cycle.",
            f"{dist_amber} Amber, {dist_red} Red this period." if (dist_amber or dist_red) else "All projects currently Green.",
        ]
        sb.add_bullets(slide, bullets, Inches(0.7), Inches(4.5), Inches(11.9), Inches(1.2), size=14)

    # -------------------------------------------------------
    # Slide 3: Risk Trend — clustered bar chart + insight card
    # -------------------------------------------------------
    def add_risk_trend(self, all_projects, trend):
        slide = self.sb.add_blank_slide()
        sb = self.sb

        sb.add_text(slide, "Risk Trend Across the Portfolio", Inches(0.7), Inches(0.4), Inches(11.9), Inches(0.7),
                    size=30, bold=True, color=NAVY, font="Cambria")

        chart_data = CategoryChartData()
        chart_data.categories = [p["features"].get("project_name", "Unknown") for p in all_projects]
        chart_data.add_series("Critical Tasks", [p["features"].get("critical_tasks", 0) or 0 for p in all_projects])
        chart_data.add_series("At-Risk Tasks", [p["features"].get("at_risk_tasks", 0) or 0 for p in all_projects])

        gframe = slide.shapes.add_chart(
            XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.7), Inches(1.3), Inches(7.2), Inches(3.3), chart_data
        )
        chart = gframe.chart
        chart.has_title = True
        chart.chart_title.text_frame.text = "Critical vs At-Risk Tasks"
        chart.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(13)
        chart.chart_title.text_frame.paragraphs[0].runs[0].font.color.rgb = NAVY
        chart.has_legend = True
        chart.legend.position = XL_LEGEND_POSITION.BOTTOM
        chart.legend.include_in_layout = False

        plot = chart.plots[0]
        plot.has_data_labels = True
        plot.data_labels.font.size = Pt(10)
        plot.series[0].format.fill.solid()
        plot.series[0].format.fill.fore_color.rgb = NAVY
        plot.series[1].format.fill.solid()
        plot.series[1].format.fill.fore_color.rgb = AMBER

        self.sb.style_chart_text(chart)

        # Insight card
        card = sb.add_rounded_card(slide, Inches(8.2), Inches(1.3), Inches(4.4), Inches(3.3), LIGHT_BG)
        sb.add_icon_circle(slide, Inches(8.5), Inches(1.55), Inches(0.45), AMBER, "!", size=20)
        sb.add_text(slide, "Key Pattern", Inches(9.1), Inches(1.55), Inches(3.3), Inches(0.4),
                    size=15, bold=True, color=NAVY, font="Cambria")
        bullets = trend.short_trend_bullets()
        sb.add_bullets(slide, bullets, Inches(8.5), Inches(2.15), Inches(3.8), Inches(2.2), size=12.5, space_after=6)

    # -------------------------------------------------------
    # Slide 4: Executive Recommendations — icon cards
    # -------------------------------------------------------
    def add_recommendations(self, all_projects, trend):
        slide = self.sb.add_blank_slide()
        sb = self.sb

        sb.add_text(slide, "Executive Recommendations", Inches(0.7), Inches(0.4), Inches(11.9), Inches(0.7),
                    size=30, bold=True, color=NAVY, font="Cambria")

        dist = trend.rag_distribution()
        driver_info = trend.dominant_risk_driver()

        recs = []
        if dist["RED"] > 0:
            recs.append(("!", RED, "Escalate Red Projects", f"{dist['RED']} project(s) need immediate recovery review."))
        if driver_info:
            driver, _, count = driver_info
            recs.append((">", NAVY, "Fix the Root Cause", f"Address {driver} portfolio-wide, not per-project."))
        recs.append(("o", NAVY, "Weekly Check-ins", "Maintain close monitoring on Amber/Red projects."))
        recs.append(("v", GREEN, "Protect the Green", "Continue current cadence on healthy projects."))
        recs = recs[:4]
        while len(recs) < 4:
            recs.append(("^", NAVY, "Re-Measure Next Cycle", "Re-run this report to confirm trend direction."))

        col_w, row_h, gap_x, gap_y = Inches(5.7), Inches(1.5), Inches(0.5), Inches(0.35)
        start_x, start_y = Inches(0.7), Inches(1.5)
        for i, (symbol, color, title, text) in enumerate(recs):
            col, row = i % 2, i // 2
            x = start_x + col * (col_w + gap_x)
            y = start_y + row * (row_h + gap_y)
            sb.add_rounded_card(slide, x, y, col_w, row_h, LIGHT_BG)
            sb.add_icon_circle(slide, x + Inches(0.25), y + Inches(0.25), Inches(0.6), NAVY, symbol, size=20)
            sb.add_text(slide, title, x + Inches(1.05), y + Inches(0.18), col_w - Inches(1.25), Inches(0.4),
                        size=15, bold=True, color=NAVY, font="Cambria")
            sb.add_text(slide, text, x + Inches(1.05), y + Inches(0.58), col_w - Inches(1.25), Inches(0.85),
                        size=12.5, color=SLATE)

    # -------------------------------------------------------
    # Slide 5: Projects Requiring Attention — attention cards
    # -------------------------------------------------------
    def add_projects_requiring_attention(self, all_projects):
        slide = self.sb.add_blank_slide()
        sb = self.sb

        sb.add_text(slide, "Projects Requiring Attention", Inches(0.7), Inches(0.4), Inches(11.9), Inches(0.7),
                    size=30, bold=True, color=NAVY, font="Cambria")

        flagged = [p for p in all_projects if p["rag_result"].get("rag") in ("AMBER", "RED")]

        if not flagged:
            sb.add_text(slide, "No projects currently require escalation.",
                        Inches(0.7), Inches(1.6), Inches(11.9), Inches(0.5), size=16, color=SLATE)
            return

        for i, p in enumerate(flagged):
            f = p["features"]
            rag = p["rag_result"].get("rag", "UNKNOWN")
            y = Inches(1.5 + i * 1.9)
            bg = AMBER_BG if rag == "AMBER" else RGBColor(0xFD, 0xEC, 0xEA)
            badge_color = AMBER if rag == "AMBER" else RED

            sb.add_rounded_card(slide, Inches(0.7), y, Inches(11.9), Inches(1.6), bg)
            sb.add_icon_circle(slide, Inches(1.0), y + Inches(0.5), Inches(0.6), badge_color, "!", size=22)

            sb.add_text(slide, str(f.get("project_name", "Unknown")), Inches(1.8), y + Inches(0.15),
                        Inches(5.5), Inches(0.4), size=17, bold=True, color=NAVY, font="Cambria")
            sb.add_text(slide, f"Manager: {f.get('project_manager', 'Unknown')}", Inches(1.8), y + Inches(0.6),
                        Inches(5.5), Inches(0.35), size=12.5, color=SLATE)
            sb.add_bullets(
                slide,
                [f"{f.get('completion_percent', 0)}% complete", f"{f.get('critical_tasks', 0)} critical tasks open"],
                Inches(1.8), y + Inches(0.95), Inches(5.5), Inches(0.55), size=11.5, space_after=2
            )
            sb.add_text(slide, rag, Inches(9.8), y + Inches(0.5), Inches(2.4), Inches(0.5),
                        size=20, bold=True, color=badge_color, align=PP_ALIGN.CENTER, font="Cambria")

    # -------------------------------------------------------
    # Slide 6: Overall KPIs — stat cards + donut chart
    # -------------------------------------------------------
    def add_kpis(self, all_projects, trend):
        slide = self.sb.add_blank_slide()
        sb = self.sb

        sb.add_text(slide, "Overall KPIs", Inches(0.7), Inches(0.4), Inches(11.9), Inches(0.7),
                    size=30, bold=True, color=NAVY, font="Cambria")

        total_tasks = sum(p["features"].get("total_tasks", 0) or 0 for p in all_projects)
        total_completed = sum(p["features"].get("completed_tasks", 0) or 0 for p in all_projects)
        avg_completion = trend.avg_completion()

        kpis = [
            ("Total Tasks", f"{total_tasks:,}"),
            ("Completed", f"{total_completed:,}"),
            ("Avg. Completion", f"{avg_completion:.1f}%"),
        ]
        for i, (label, value) in enumerate(kpis):
            y = Inches(1.5 + i * 1.3)
            sb.add_rounded_card(slide, Inches(0.7), y, Inches(4.6), Inches(1.05), LIGHT_BG)
            sb.add_text(slide, value, Inches(0.9), y + Inches(0.1), Inches(2.0), Inches(0.85),
                        size=30, bold=True, color=NAVY, font="Cambria", anchor=MSO_ANCHOR.MIDDLE)
            sb.add_text(slide, label, Inches(2.9), y + Inches(0.1), Inches(2.3), Inches(0.85),
                        size=13, color=SLATE, anchor=MSO_ANCHOR.MIDDLE)

        # Donut chart
        remaining = max(total_tasks - total_completed, 0)
        chart_data = CategoryChartData()
        chart_data.categories = ["Completed", "Remaining"]
        chart_data.add_series("Tasks", (total_completed, remaining))

        gframe = slide.shapes.add_chart(
            XL_CHART_TYPE.DOUGHNUT, Inches(5.8), Inches(1.4), Inches(6.5), Inches(4.0), chart_data
        )
        chart = gframe.chart
        chart.has_title = True
        chart.chart_title.text_frame.text = "Portfolio Task Completion"
        chart.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(13)
        chart.chart_title.text_frame.paragraphs[0].runs[0].font.color.rgb = NAVY
        chart.has_legend = True
        chart.legend.position = XL_LEGEND_POSITION.BOTTOM
        chart.legend.include_in_layout = False

        plot = chart.plots[0]
        plot.has_data_labels = True
        plot.data_labels.show_percentage = True
        plot.data_labels.show_value = False
        plot.data_labels.font.size = Pt(12)

        points = plot.series[0].points
        colors = [GREEN, RGBColor(0xD9, 0xDE, 0xEB)]
        for pt, c in zip(points, colors):
            pt.format.fill.solid()
            pt.format.fill.fore_color.rgb = c

    # -------------------------------------------------------
    # Slide 7: Next Month Action Plan — numbered list
    # -------------------------------------------------------
    def add_action_plan(self, all_projects, trend):
        slide = self.sb.add_blank_slide(bg_color=NAVY)
        sb = self.sb

        sb.add_text(slide, "Next Month Action Plan", Inches(0.7), Inches(0.5), Inches(11.9), Inches(0.8),
                    size=30, bold=True, color=WHITE, font="Cambria")

        driver_info = trend.dominant_risk_driver()
        actions = []
        if driver_info:
            driver, _, _ = driver_info
            actions.append(f"Address portfolio-wide pattern: {driver}.")
        actions += [
            "Close overdue critical tasks on Amber/Red projects.",
            "Weekly stakeholder reviews for at-risk projects.",
            "Reassess resource allocation for delayed work.",
            "Re-run report next cycle to confirm trend.",
        ]
        actions = actions[:5]

        for i, action in enumerate(actions):
            y = Inches(1.7 + i * 0.95)
            sb.add_icon_circle(slide, Inches(0.8), y, Inches(0.55), ICE, str(i + 1), symbol_color=NAVY, size=18)
            sb.add_text(slide, action, Inches(1.6), y, Inches(10.6), Inches(0.6),
                        size=16, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)

        sb.add_text(slide, "Generated automatically by the Project Health Reporting Agent.",
                    Inches(0.7), Inches(6.8), Inches(11.9), Inches(0.4), size=11, italic=True, color=ICE)

    # -------------------------------------------------------
    # Build & Save
    # -------------------------------------------------------
    def build(self, all_projects, filename="monthly_health_report.pptx"):
        trend = TrendAnalyzer(all_projects)

        self.add_title_slide(all_projects, trend)
        self.add_portfolio_health(all_projects)
        self.add_risk_trend(all_projects, trend)
        self.add_recommendations(all_projects, trend)
        self.add_projects_requiring_attention(all_projects)
        self.add_kpis(all_projects, trend)
        self.add_action_plan(all_projects, trend)

        filepath = os.path.join(self.output_dir, filename)
        self.prs.save(filepath)
        return filepath
