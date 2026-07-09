# src/scheduler.py

import schedule
import time
from datetime import datetime

# Import your existing pipeline entry point
import sys
import os

# Ensure project root is on the path so "main" can be imported
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from main import main as run_pipeline

# ------------------------------------------------------------
# Optional: Email sending (disabled by default)
# ------------------------------------------------------------
SEND_EMAIL = False  # Set to True once SMTP is configured

def send_email_report():
    import smtplib
    from email.message import EmailMessage

    EMAIL_FROM = os.getenv("REPORT_EMAIL_FROM")
    EMAIL_TO = os.getenv("REPORT_EMAIL_TO")
    EMAIL_PASSWORD = os.getenv("REPORT_EMAIL_PASSWORD")
    SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    SMTP_PORT = int(os.getenv("SMTP_PORT", 587))

    if not all([EMAIL_FROM, EMAIL_TO, EMAIL_PASSWORD]):
        print("⚠️ Email credentials missing in .env — skipping email send.")
        return

    msg = EmailMessage()
    msg["Subject"] = f"Monthly Project Health Report — {datetime.now().strftime('%B %Y')}"
    msg["From"] = EMAIL_FROM
    msg["To"] = EMAIL_TO
    msg.set_content("Please find attached the latest project health report and PPT.")

    ppt_path = os.path.join("reports", "monthly_health_report.pptx")
    if os.path.exists(ppt_path):
        with open(ppt_path, "rb") as f:
            msg.add_attachment(
                f.read(),
                maintype="application",
                subtype="vnd.openxmlformats-officedocument.presentationml.presentation",
                filename="monthly_health_report.pptx",
            )

    with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
        server.starttls()
        server.login(EMAIL_FROM, EMAIL_PASSWORD)
        server.send_message(msg)

    print("📧 Email sent successfully.")


# ------------------------------------------------------------
# Job Definition
# ------------------------------------------------------------
def job():
    print(f"\n🕒 Running scheduled pipeline at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    try:
        run_pipeline()
        if SEND_EMAIL:
            send_email_report()
    except Exception as e:
        print(f"❌ Scheduled run failed: {e}")


# ------------------------------------------------------------
# Schedule: Every Monday at 8:00 AM (PRODUCTION)
# ------------------------------------------------------------
schedule.every().monday.at("08:00").do(job)

print("📅 Scheduler started. Waiting for next run (Mondays at 08:00)...")
print("Press Ctrl+C to stop.")

if __name__ == "__main__":
    while True:
        schedule.run_pending()
        time.sleep(60)  # check every minute 