# src/blocker_analyzer.py

import pandas as pd


class BlockerAnalyzer:
    """
    Detects likely blockers using columns already present in the source plans:
      - 'On Hold?'    -> explicit PM-flagged blocked tasks
      - 'Total Float' -> negative float means the task is already delaying
                          downstream dependent work (a schedule blocker)
    """

    def _is_truthy_flag(self, value) -> bool:
        if pd.isna(value):
            return False
        return str(value).strip().lower() in ("yes", "y", "true", "1")

    def analyze(self, df: pd.DataFrame) -> dict:
        if df.empty:
            return {
                "blocker_data_available": False,
                "on_hold_tasks": 0,
                "negative_float_tasks": 0,
                "blocker_task_names": [],
                "blocker_note": "No task data available to assess blockers.",
            }

        on_hold_col = "On Hold?" if "On Hold?" in df.columns else None
        float_col = "Total Float" if "Total Float" in df.columns else None
        name_col = "Task Name" if "Task Name" in df.columns else None

        on_hold_count = 0
        negative_float_count = 0
        blocker_names = []

        if on_hold_col:
            mask = df[on_hold_col].apply(self._is_truthy_flag)
            on_hold_count = int(mask.sum())
            if name_col:
                blocker_names.extend(df.loc[mask, name_col].dropna().astype(str).tolist())

        if float_col:
            float_numeric = pd.to_numeric(df[float_col], errors="coerce")
            mask = float_numeric < 0
            negative_float_count = int(mask.sum())
            if name_col:
                blocker_names.extend(df.loc[mask, name_col].dropna().astype(str).tolist())

        blocker_names = list(dict.fromkeys(blocker_names))  # dedupe, preserve order

        total_blockers = on_hold_count + negative_float_count

        if total_blockers == 0:
            note = "No active blockers detected (no on-hold tasks or negative-float tasks)."
        else:
            note = (
                f"{on_hold_count} task(s) explicitly on hold and "
                f"{negative_float_count} task(s) with negative schedule float "
                f"(already delaying dependent work)."
            )

        return {
            "blocker_data_available": bool(on_hold_col or float_col),
            "on_hold_tasks": on_hold_count,
            "negative_float_tasks": negative_float_count,
            "blocker_task_names": blocker_names[:10],
            "blocker_note": note,
        }