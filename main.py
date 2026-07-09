import os

from src.parser import ExcelParser
from src.feature_extractor import FeatureExtractor
from src.rag_engine import RAGEngine
from src.ai_agent import AIAgent
from src.report_generator import ReportGenerator
from src.ppt_generator import PPTGenerator
from src.milestone_analyzer import MilestoneAnalyzer
from src.blocker_analyzer import BlockerAnalyzer
from src.sentiment_analyzer import SentimentAnalyzer


def main():

    # ---------------------------------------------------------
    # Initialize Components
    # ---------------------------------------------------------
    parser = ExcelParser()
    extractor = FeatureExtractor()
    rag_engine = RAGEngine()
    agent = AIAgent()
    report_gen = ReportGenerator(output_dir="reports")
    milestone_analyzer = MilestoneAnalyzer()
    blocker_analyzer = BlockerAnalyzer()
    sentiment_analyzer = SentimentAnalyzer()

    # ---------------------------------------------------------
    # Read all Excel files
    # ---------------------------------------------------------
    projects = parser.read_all_files()

    print("\n")
    print("=" * 90)
    print("PROJECT HEALTH REPORTING AGENT")
    print("=" * 90)

    # ---------------------------------------------------------
    # Collect all project results for the portfolio summary
    # ---------------------------------------------------------
    all_projects = []

    # ---------------------------------------------------------
    # Process Each Excel File
    # ---------------------------------------------------------
    for file, sheets in projects.items():

        print("\n")
        print("=" * 90)
        print(f"FILE : {os.path.basename(file)}")
        print("=" * 90)

        # -----------------------------------------------------
        # Process Each Sheet
        # -----------------------------------------------------
        for sheet, df in sheets.items():

            # Skip unnecessary sheets
            if sheet.lower() in ["summary", "comments"]:
                continue

            # Skip empty sheets
            if df.empty:
                continue

            print(f"\nProcessing Sheet : {sheet}")
            print("-" * 90)

            # -------------------------------------------------
            # Extract Features (with graceful failure handling)
            # -------------------------------------------------
            try:
                features = extractor.extract(df)
            except Exception as e:
                print(f"⚠️  Skipping sheet '{sheet}' in {os.path.basename(file)} "
                      f"— feature extraction failed: {e}")
                continue

            # Use filename if project name missing, blank, or None
            if not features.get("project_name") or features.get("project_name") == "Unknown":

                project_name = os.path.basename(file)
                project_name = project_name.replace(".xlsx", "")

                features["project_name"] = project_name

            # -------------------------------------------------
            # Additional Signal Analysis: Milestone, Blockers, Sentiment
            # -------------------------------------------------
            try:
                milestone_info = milestone_analyzer.analyze(df)
            except Exception as e:
                milestone_info = {"milestone_health_note": f"Milestone analysis failed: {e}"}

            try:
                blocker_info = blocker_analyzer.analyze(df)
            except Exception as e:
                blocker_info = {"blocker_note": f"Blocker analysis failed: {e}"}

            comments_df = sheets.get("Comments")
            try:
                sentiment_info = sentiment_analyzer.analyze(comments_df)
            except Exception as e:
                sentiment_info = {"sentiment_label": "Error", "sentiment_summary": str(e)}

            features["milestone_health_note"] = milestone_info.get("milestone_health_note")
            features["blocker_note"] = blocker_info.get("blocker_note")
            features["sentiment_label"] = sentiment_info.get("sentiment_label")
            features["sentiment_summary"] = sentiment_info.get("sentiment_summary")
            features["budget_burn"] = "Not Available — no budget data in source file"

            # -------------------------------------------------
            # Evaluate Project Health (with graceful failure handling)
            # -------------------------------------------------
            try:
                rag_result = rag_engine.evaluate(features)
            except Exception as e:
                print(f"⚠️  RAG evaluation failed for '{features.get('project_name')}': {e}")
                rag_result = {"score": 0, "rag": "UNKNOWN"}

            # -------------------------------------------------
            # AI Analysis (with graceful failure handling)
            # -------------------------------------------------
            try:
                ai_report = agent.explain(features, rag_result)
            except Exception as e:
                print(f"⚠️  AI reasoning failed for '{features.get('project_name')}': {e}")
                ai_report = (
                    "AI analysis unavailable for this project due to a data or "
                    "connectivity issue. Please review the metrics above manually."
                )

            # -------------------------------------------------
            # Display Features
            # -------------------------------------------------
            print("\nPROJECT METRICS")
            print("-" * 90)

            for key, value in features.items():
                print(f"{key:30} : {value}")

            # -------------------------------------------------
            # Display RAG Result
            # -------------------------------------------------
            print("\nPROJECT HEALTH")
            print("-" * 90)

            print(f"{'RAG Score':30} : {rag_result.get('score')}")
            print(f"{'Overall RAG':30} : {rag_result.get('rag')}")

            # -------------------------------------------------
            # AI Executive Analysis
            # -------------------------------------------------
            print("\n")
            print("=" * 90)
            print("AI PROJECT ANALYSIS")
            print("=" * 90)

            print(ai_report)

            print("=" * 90)

            # -------------------------------------------------
            # Generate Markdown Report File
            # -------------------------------------------------
            try:
                report_path = report_gen.generate_project_report(
                    features, rag_result, ai_report
                )
                print(f"\n📄 Report saved: {report_path}")
            except Exception as e:
                print(f"⚠️  Could not save report for '{features.get('project_name')}': {e}")

            # -------------------------------------------------
            # Track for Portfolio Summary
            # -------------------------------------------------
            all_projects.append({
                "features": features,
                "rag_result": rag_result,
            })

    # ---------------------------------------------------------
    # Generate Portfolio Summary (all projects combined)
    # ---------------------------------------------------------
    if all_projects:
        summary_path = report_gen.generate_portfolio_summary(all_projects)
        print(f"\n📊 Portfolio summary saved: {summary_path}")

        # -------------------------------------------------
        # Generate Monthly Executive PPT
        # -------------------------------------------------
        ppt_gen = PPTGenerator(output_dir="reports")
        ppt_path = ppt_gen.build(all_projects)
        print(f"📽️ Monthly PPT saved: {ppt_path}")
    else:
        print("\n⚠️  No valid projects were processed — no reports or PPT generated this run.")


if __name__ == "__main__":
    main()