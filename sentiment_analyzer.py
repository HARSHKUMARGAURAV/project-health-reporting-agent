# src/sentiment_analyzer.py

import os
import json
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")


class SentimentAnalyzer:
    """
    Analyzes stakeholder sentiment from a project's 'Comments' sheet.
    Uses the Groq LLM to classify overall tone, since PM comments are
    unstructured free text and a simple keyword match would be unreliable
    (e.g. sarcasm, mixed sentiment, domain-specific phrasing).
    """

    def __init__(self):
        self.client = Groq(api_key=api_key) if api_key else None

    def analyze(self, comments_df) -> dict:
        if comments_df is None or comments_df.empty:
            return {
                "sentiment_data_available": False,
                "sentiment_label": "No Data",
                "sentiment_summary": "No stakeholder comments were found for this project.",
            }

        if self.client is None:
            return {
                "sentiment_data_available": False,
                "sentiment_label": "Unavailable",
                "sentiment_summary": "GROQ_API_KEY not configured — sentiment analysis skipped.",
            }

        # Flatten all comment text cells into one block for the LLM
        text_blob = comments_df.astype(str).apply(
            lambda row: " | ".join(v for v in row if v and v.lower() != "nan"), axis=1
        )
        combined_text = "\n".join(text_blob.tolist())[:4000]  # cap length

        if not combined_text.strip():
            return {
                "sentiment_data_available": False,
                "sentiment_label": "No Data",
                "sentiment_summary": "Comments sheet exists but contains no usable text.",
            }

        prompt = f"""
You are analyzing raw stakeholder/PM comments from a project status sheet.

Comments:
{combined_text}

Classify the OVERALL stakeholder sentiment as exactly one of: Positive, Neutral, Negative, Mixed.
Then give a one-sentence, plain-English reason for that classification.

Respond ONLY in this exact JSON format, nothing else:
{{"sentiment": "...", "reason": "..."}}
"""

        try:
            response = self.client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {"role": "system", "content": "You are a precise sentiment classifier. Respond only in valid JSON."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
            )
            raw = response.choices[0].message.content.strip()
            raw = raw.replace("```json", "").replace("```", "").strip()
            parsed = json.loads(raw)

            return {
                "sentiment_data_available": True,
                "sentiment_label": parsed.get("sentiment", "Unknown"),
                "sentiment_summary": parsed.get("reason", ""),
            }

        except Exception as e:
            return {
                "sentiment_data_available": False,
                "sentiment_label": "Error",
                "sentiment_summary": f"Sentiment analysis failed: {e}",
            }