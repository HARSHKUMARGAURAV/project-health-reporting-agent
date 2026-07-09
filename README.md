# Project Health Reporting Agent

An AI-powered automation tool that reads project plans from Excel, evaluates project health using a RAG (Red/Amber/Green) scoring engine, generates plain-English executive reasoning using an LLM (Groq), and produces weekly Markdown reports and a monthly executive PowerPoint — all on an automated weekly schedule.

## What This Solves

Project managers traditionally spend hours each week manually reviewing Excel trackers to determine project health and write status updates. This tool automates that entire process: it reads the raw data, scores each project's health, explains *why* in plain English (not just a color), and produces a client-ready executive presentation — automatically, every week.

## Features

- **Excel Parsing** — reads multiple `.xlsx` project plan files and sheets automatically
- **Data Cleaning & Feature Extraction** — computes completion %, critical/at-risk task counts, schedule health, and more
- **RAG Scoring Engine** — assigns a Red/Amber/Green health status per project based on task metrics
- **Milestone Health Analysis** — flags any project phase/milestone significantly behind the plan's own average
- **Blocker Detection** — identifies explicitly on-hold tasks and tasks with negative schedule float (already delaying dependent work)
- **Stakeholder Sentiment Analysis** — uses the Groq LLM to classify the tone of PM comments (Positive / Neutral / Negative / Mixed)
- **AI Reasoning Agent** — generates an executive summary, reason for RAG, key risks, and recommendations in plain English, incorporating all of the above signals
- **Graceful Handling of Messy Data** — missing columns, blank cells, or malformed values are caught and handled without crashing the pipeline
- **Automated Reporting** — generates per-project Markdown reports plus a portfolio-wide summary
- **Executive PowerPoint Generator** — builds a 7-slide monthly report with genuine cross-project trend synthesis (not just per-project summaries)
- **Scheduler** — runs the entire pipeline automatically every Monday at 8:00 AM

## Project Structure

```
Project_Health_Reporting_Agent/
├── src/
│   ├── parser.py               # Reads and parses Excel project plans
│   ├── cleaner.py               # Cleans and normalizes raw data
│   ├── feature_extractor.py     # Extracts core project health metrics
│   ├── rag_engine.py            # Computes RAG score and status
│   ├── milestone_analyzer.py    # Milestone-level health checks
│   ├── blocker_analyzer.py      # Detects on-hold / negative-float blockers
│   ├── sentiment_analyzer.py    # LLM-based stakeholder sentiment analysis
│   ├── ai_agent.py              # Generates AI reasoning via Groq LLM
│   ├── report_generator.py      # Builds Markdown reports
│   ├── ppt_generator.py         # Builds the monthly executive PPTX
│   └── scheduler.py             # Automates weekly pipeline runs
├── data/                        # Input Excel project plans
├── reports/                     # Generated Markdown reports & PPTX output
├── main.py                      # Pipeline entry point
├── requirements.txt
├── .env                          # API keys (not committed to version control)
├── .gitignore
└── README.md
```

## How It Works (Pipeline Overview)

```
Excel Files (data/)
   ↓
parser.py               → reads every sheet in every file
   ↓
feature_extractor.py    → computes completion %, task counts, etc.
   ↓
milestone_analyzer.py   → checks for lagging milestones
blocker_analyzer.py     → checks for stuck/blocked tasks
sentiment_analyzer.py   → analyzes tone of PM comments
   ↓
rag_engine.py            → assigns Red / Amber / Green status
   ↓
ai_agent.py               → writes plain-English reasoning (Groq LLM)
   ↓
report_generator.py       → saves per-project + portfolio Markdown reports
   ↓
ppt_generator.py           → builds the 7-slide executive PowerPoint
```

`main.py` runs this entire chain in order. `scheduler.py` re-runs it automatically every Monday.

## Setup

### 1. Clone the repository
```bash
git clone <your-repo-url>
cd Project_Health_Reporting_Agent
```

### 2. Create a virtual environment
```bash
python -m venv venv
venv\Scripts\activate      # Windows
source venv/bin/activate   # macOS/Linux
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment variables
Create a `.env` file in the project root:
```
GROQ_API_KEY=your_groq_api_key_here
```
Get a free API key at [console.groq.com](https://console.groq.com/keys).

**Never commit your `.env` file or share your API key.**

### 5. Add your project plans
Place your Excel project plan files (`.xlsx`) inside the `data/` folder.

## Usage

### Run the pipeline once
```bash
python main.py
```
This parses all Excel files in `data/`, evaluates project health, generates AI reasoning, and produces:
- Individual project reports in `reports/*.md`
- A portfolio summary at `reports/portfolio_summary.md`
- A monthly executive presentation at `reports/monthly_health_report.pptx`

### Run on an automated weekly schedule
```bash
python src/scheduler.py
```
Runs the full pipeline automatically every **Monday at 8:00 AM**. Keep the terminal open, or configure it as a background service / Windows Task Scheduler entry for production use.

## RAG Framework

The methodology for how RAG status is determined is documented separately in `Phase1_RAG_Framework.docx`, covering:
- Signals considered (completion %, critical tasks, at-risk tasks, schedule health, milestones, blockers, sentiment)
- Scoring model and thresholds
- Assumptions and data-quality handling (e.g., budget burn is explicitly excluded and labeled "Not Available" since no budget data exists in the source files, rather than being estimated or fabricated)

## Tech Stack
- Python 3
- pandas — Excel parsing & data manipulation
- Groq API — AI reasoning & sentiment classification (LLM inference)
- python-pptx — PowerPoint generation
- python-dotenv — environment variable management
- schedule — task scheduling

## Roadmap
- [x] Excel parsing & data cleaning
- [x] Feature extraction & RAG scoring
- [x] AI reasoning agent
- [x] Milestone, blocker, and sentiment analysis
- [x] Weekly report generation
- [x] Monthly executive PPT with cross-project trend synthesis
- [x] Automated scheduler
- [ ] Budget burn tracking (pending access to budget data source)
- [ ] Email delivery to stakeholders
- [ ] Web dashboard for report history

Harsh Kumar Gaurav
