# src/report_generator.py

import os
import math
from datetime import datetime


class ReportGenerator:
    def __init__(self, output_dir="reports"):
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)

    @staticmethod
    def _clean(value, default="N/A"):
        """
        Normalizes messy/missing values for display in reports.
        Converts None and NaN (float('nan')) into a readable placeholder
        instead of printing 'None' or 'nan' in a client-facing report.
        """
        if value is None:
            return default
        if isinstance(value, float) and math.isnan(value):
            return default
        return value

    def generate_project_report(self, features, rag, ai_analysis):
        """
        Creates a single Markdown report for one project.
        """
        project_name = self._clean(features.get("project_name"), "Unknown Project")
        safe_name = str(project_name).replace(" ", "_").replace("(", "").replace(")", "")
        filename = f"{safe_name}_health_report.md"
        filepath = os.path.join(self.output_dir, filename)

        completion = self._clean(features.get("completion_percent"))
        completion_display = f"{completion}%" if completion != "N/A" else "N/A"

        content = f"""# Project Health Report — {project_name}

**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}
**Project Manager:** {self._clean(features.get('project_manager'))}

---

## Project Metrics

| Metric | Value |
|---|---|
| Total Tasks | {self._clean(features.get('total_tasks'))} |
| Completed Tasks | {self._clean(features.get('completed_tasks'))} |
| In Progress | {self._clean(features.get('in_progress'))} |
| Not Started | {self._clean(features.get('not_started'))} |
| Completion % | {completion_display} |
| Critical Tasks | {self._clean(features.get('critical_tasks'))} |
| At Risk Tasks | {self._clean(features.get('at_risk_tasks'))} |
| High Priority Tasks | {self._clean(features.get('high_priority_tasks'))} |
| Schedule Health | {self._clean(features.get('average_schedule_health'))} |

## Overall Status

**RAG Score:** {self._clean(rag.get('rag_score', rag.get('score')))}
**Overall RAG:** **{self._clean(rag.get('rag'), 'UNKNOWN')}**

---

## AI Project Analysis

{ai_analysis}

---
"""

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)

        return filepath

    def generate_portfolio_summary(self, all_projects):
        """
        all_projects: list of dicts, each like:
            {"features": features, "rag_result": rag_result}
        """
        filepath = os.path.join(self.output_dir, "portfolio_summary.md")

        lines = [
            "# Portfolio Health Summary",
            f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            "",
            "| Project | Manager | Completion % | RAG |",
            "|---|---|---|---|",
        ]

        for p in all_projects:
            f = p["features"]
            r = p["rag_result"]

            project_name = self._clean(f.get("project_name"))
            manager = self._clean(f.get("project_manager"))
            completion = self._clean(f.get("completion_percent"))
            completion_display = f"{completion}%" if completion != "N/A" else "N/A"
            rag_status = self._clean(r.get("rag"), "UNKNOWN")

            lines.append(
                f"| {project_name} | {manager} | "
                f"{completion_display} | {rag_status} |"
            )

        with open(filepath, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        return filepath