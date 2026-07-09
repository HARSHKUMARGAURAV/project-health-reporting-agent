import pandas as pd


class FeatureExtractor:

    def extract(self, df):

        features = {}

        # ----------------------------
        # Project Name
        # ----------------------------
        if "Project Name" in df.columns:
            project = df["Project Name"].dropna()

            if len(project):
                features["project_name"] = project.iloc[0]
            else:
                features["project_name"] = "Unknown"

        # ----------------------------
        # Project Manager
        # ----------------------------
        if "Project Manager" in df.columns:
            manager = df["Project Manager"].dropna()

            if len(manager):
                features["project_manager"] = manager.iloc[0]
            else:
                features["project_manager"] = "Unknown"

        # ----------------------------
        # Total Tasks
        # ----------------------------
        features["total_tasks"] = len(df)

        # ----------------------------
        # Status Counts
        # ----------------------------
        if "Status" in df.columns:

            status_counts = df["Status"].value_counts()

            features["completed_tasks"] = status_counts.get("Completed", 0)

            features["in_progress"] = status_counts.get("In Progress", 0)

            features["not_started"] = status_counts.get("Not Started", 0)

        # ----------------------------
        # Average Completion
        # ----------------------------
        if "% Complete" in df.columns:
            completion = df["% Complete"].mean()
            if completion<=1:
                completion=completion*100
    
            features["completion_percent"] = round(completion, 2)

        # ----------------------------
        # Critical Tasks
        # ----------------------------
        if "Critical ?" in df.columns:
    
               features["critical_tasks"] = (
        df["Critical ?"].notna().sum()
        )

        # ----------------------------
        # At Risk Tasks
        # ----------------------------
        if "At Risk?" in df.columns:

           if "At Risk?" in df.columns:
                features["at_risk_tasks"] = (
                    df["At Risk?"].notna().sum()
                    )
        # ----------------------------
        # High Priority
        # ----------------------------
        if "Priority" in df.columns:

             priority_values = (
        df["Priority"]
        .astype(str)
        .str.strip()
        .str.upper()
    )
             features["high_priority_tasks"] = priority_values.isin(
                 ["HIGH", "P1", "CRITICAL", "HIGH PRIORITY"]
                 ).sum()
            
        # ----------------------------
        # Schedule Health
        # ----------------------------
        if "Schedule Health" in df.columns:
    
            health = df["Schedule Health"].dropna()

            if len(health):

                features["average_schedule_health"] = (
                    health.mode().iloc[0]
                )

        return features