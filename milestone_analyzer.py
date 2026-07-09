# src/milestone_analyzer.py

import pandas as pd


class MilestoneAnalyzer:
    """
    Extracts milestone-level health from a project plan DataFrame.
    Uses the 'Phase/Milestone' column (present in both sample plans) to
    group tasks and compute completion per milestone, flagging any
    milestone whose completion lags well behind the project average.
    """

    MILESTONE_COL_CANDIDATES = ["Phase/Milestone", "Milestone", "Phase"]
    STATUS_COL_CANDIDATES = ["Status", "% Complete"]

    def _find_column(self, df, candidates):
        for c in candidates:
            if c in df.columns:
                return c
        return None

    def analyze(self, df: pd.DataFrame) -> dict:
        milestone_col = self._find_column(df, self.MILESTONE_COL_CANDIDATES)

        if milestone_col is None or df.empty:
            return {
                "milestone_data_available": False,
                "total_milestones": 0,
                "milestones_behind": [],
                "milestone_completion_summary": {},
                "milestone_health_note": "No milestone column found in this plan.",
            }

        working = df.copy()
        working[milestone_col] = working[milestone_col].fillna("Unassigned")

        # Determine per-task completion using % Complete if present, else Status
        if "% Complete" in working.columns:
            working["_pct"] = pd.to_numeric(working["% Complete"], errors="coerce").fillna(0)
        elif "Status" in working.columns:
            working["_pct"] = working["Status"].astype(str).str.lower().map(
                {"complete": 100, "completed": 100, "done": 100,
                 "in progress": 50, "not started": 0}
            ).fillna(0)
        else:
            working["_pct"] = 0

        grouped = working.groupby(milestone_col)["_pct"].mean().round(1)
        overall_avg = grouped.mean() if not grouped.empty else 0

        # Flag milestones sitting significantly below the plan's own average
        behind = []
        for milestone, pct in grouped.items():
            if pct < (overall_avg - 20) and milestone != "Unassigned":
                behind.append({"milestone": milestone, "completion_percent": pct})

        return {
            "milestone_data_available": True,
            "total_milestones": len([m for m in grouped.index if m != "Unassigned"]),
            "milestone_completion_summary": grouped.to_dict(),
            "milestones_behind": behind,
            "milestone_health_note": (
                f"{len(behind)} milestone(s) trailing more than 20 points below "
                f"the plan's average completion of {overall_avg:.1f}%."
                if behind else
                "No milestones significantly behind the plan average."
            ),
        }