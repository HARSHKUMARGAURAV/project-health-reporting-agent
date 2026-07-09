class RAGEngine:
    
    def evaluate(self, features):

        score = 0

        # ----------------------------
        # Completion Score (30)
        # ----------------------------
        completion = features.get("completion_percent", 0)

        if completion >= 80:
            score += 30
        elif completion >= 50:
            score += 20
        else:
            score += 10

        # ----------------------------
        # Schedule Health (25)
        # ----------------------------
        schedule = str(
            features.get("average_schedule_health", "")
        ).strip().upper()

        if schedule == "GREEN":
            score += 25
        elif schedule == "AMBER":
            score += 15
        else:
            score += 5

        # ----------------------------
        # Critical Tasks (15)
        # ----------------------------
        critical = features.get("critical_tasks", 0)

        if critical <= 5:
            score += 15
        elif critical <= 15:
            score += 10
        else:
            score += 5

        # ----------------------------
        # At Risk Tasks (15)
        # ----------------------------
        risk = features.get("at_risk_tasks", 0)

        if risk == 0:
            score += 15
        elif risk <= 3:
            score += 10
        else:
            score += 5

        # ----------------------------
        # High Priority Tasks (15)
        # ----------------------------
        priority = features.get("high_priority_tasks", 0)

        if priority <= 2:
            score += 15
        elif priority <= 5:
            score += 10
        else:
            score += 5

        # ----------------------------
        # Final Decision
        # ----------------------------
        if score >= 80:
            rag = "GREEN"
        elif score >= 60:
            rag = "AMBER"
        else:
            rag = "RED"

        return {
            "score": score,
            "rag": rag
        }