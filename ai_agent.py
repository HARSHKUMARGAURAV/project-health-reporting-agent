import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError(
        "GROQ_API_KEY not found. Please check your .env file."
    )

print("✓ Groq API Key Loaded Successfully")

client = Groq(api_key=api_key)


class AIAgent:

    def explain(self, features, rag):

        prompt = f"""
You are a Senior Project Management Consultant.

Project Name: {features.get('project_name')}
Project Manager: {features.get('project_manager')}

Completion: {features.get('completion_percent')}%
Completed Tasks: {features.get('completed_tasks')}
In Progress: {features.get('in_progress')}
Not Started: {features.get('not_started')}
Critical Tasks: {features.get('critical_tasks')}
At Risk Tasks: {features.get('at_risk_tasks')}
High Priority Tasks: {features.get('high_priority_tasks')}
Schedule Health: {features.get('average_schedule_health')}
Milestone Health: {features.get('milestone_health_note')}
Blockers: {features.get('blocker_note')}
Stakeholder Sentiment: {features.get('sentiment_label')} — {features.get('sentiment_summary')}
Budget Burn: {features.get('budget_burn')}

Overall RAG: {rag['rag']}

Generate:

1. Executive Summary
2. Reason for RAG (consider schedule, milestones, blockers, and sentiment where relevant)
3. Key Risks
4. Recommendations

Keep the response professional.
Maximum 200 words.
"""

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "system",
                    "content": "You are an experienced PMO Project Analyst."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.3,
        )

        return response.choices[0].message.content