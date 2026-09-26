# Project Health Reporting Agent

An automated system that reads real project-plan exports, computes a Red/Amber/Green (RAG) health status through a **deterministic scoring engine**, explains the reasoning in **plain English**, and rolls multiple projects up into a **client-ready executive presentation** — without a Project Manager having to manually self-report a status every week.

Built for Professional Services teams who currently chase PMs weekly for status updates.

---

## Table of contents

- [Why this exists](#why-this-exists)
- [How it works — architecture](#how-it-works--architecture)
- [Core design principle](#core-design-principle)
- [Phase 1 — RAG methodology](#phase-1--rag-methodology)
- [Phase 2 — the agent](#phase-2--the-agent)
- [Phase 3 — executive synthesis](#phase-3--executive-synthesis)
- [Installation](#installation)
- [Usage](#usage)
- [Repository structure](#repository-structure)
- [Sample output](#sample-output)
- [Design decisions](#design-decisions)
- [Assumptions & known limitations](#assumptions--known-limitations)
- [Roadmap / what I'd do next](#roadmap--what-id-do-next)

---

## Why this exists

Leadership wants visibility into project health without manually chasing PMs every week. This project answers that with three things:

1. A **one-page, defensible methodology** for how a status is decided (not vibes, not a self-report).
2. A **working agent** that reads a project plan and produces the status plus the reasoning behind it, gracefully handling missing or messy data.
3. An **automated monthly synthesis** — a 5-to-7-slide deck that finds trends across projects instead of just repeating per-project summaries.

---

## How it works — architecture

```mermaid
flowchart TD
    A["Project plan (.xlsx)<br/><sub>PM tool export, task-level WBS</sub>"] --> B
    B["run_report.py<br/><sub>CLI entry point, orchestrates the run</sub>"] --> C
    C["engine.py<br/><sub>Deterministic RAG scoring — no LLM, no network call</sub>"] --> D
    D["narrative.py<br/><sub>Explains the decision — LLM call with template fallback</sub>"] --> E
    E["Weekly report (.md + .json)<br/><sub>One pair per project, per run</sub>"] --> F
    F["build_deck.js<br/><sub>Reads every JSON output</sub>"] --> G
    G["Portfolio deck (.pptx)<br/><sub>Phase 3 — cross-project trends & recommendations</sub>"]

    style A fill:#F1EFE8,stroke:#888780
    style B fill:#E1F5EE,stroke:#0F6E56
    style C fill:#E6F1FB,stroke:#185FA5
    style D fill:#EEEDFE,stroke:#534AB7
    style E fill:#F1EFE8,stroke:#888780
    style F fill:#FAECE7,stroke:#993C1D
    style G fill:#FAECE7,stroke:#993C1D
```

**Reading the diagram left to right / top to bottom:**

| Stage | What it does |
|---|---|
| `.xlsx` input | Real PM-tool export — hundreds of task rows, a Summary sheet, and (sometimes) a Comments sheet |
| `run_report.py` | The only file you actually run. Loads the file, calls the engine, calls the narrative layer, writes the output files |
| `engine.py` | **The core.** Computes five signals, applies the RAG combination rule. 100% deterministic — same input always produces the same output |
| `narrative.py` | Turns the engine's already-decided output into 3–5 plain-English sentences. Uses Claude if `ANTHROPIC_API_KEY` is set; otherwise falls back to a dependency-free template automatically |
| Weekly report | One `.md` (human-readable) + one `.json` (structured, for aggregation) per project |
| `build_deck.js` | Reads every JSON report and finds the cross-project pattern |
| Portfolio deck | The Phase 3 deliverable — a `.pptx` a VP could present with minimal edits |

---

## Core design principle

> **The decision and the explanation are two separate steps, on purpose.**

`engine.py` never calls an LLM. It's pure Python, rule-based, and reproducible — if someone asks "why is this project Red," there is a traceable, deterministic answer. `narrative.py` is only ever handed a decision that's already been made; its job is to explain it in natural language, never to override or invent it.

This is the single most important architectural choice in the repo. An LLM deciding a RAG color isn't auditable — ask twice, get two different answers. A rule engine deciding it, with an LLM only narrating, is something you can actually defend in front of a client.

---

## Phase 1 — RAG methodology

Full detail: [`RAG_Methodology.md`](./RAG_Methodology.md). Summary:

| Signal | What it measures | Type |
|---|---|---|
| **Schedule Pace** | Expected % complete by today vs. actual % complete | Hard |
| **Task Health Rollup** | % of currently-due tasks already flagged unhealthy by the source data | Hard |
| **Milestone/Phase Health** | % of due milestones/phases not yet complete | Hard |
| **Blockers** *(proxy)* | Stalled critical-path tasks + open Red-flagged tasks, scored by severity × age | Hard |
| **Stakeholder Sentiment** | Keyword tone of PM comments, when logged | Soft — modifier only |

**How they combine — "worst signal wins," not an average:**

- Status = the **worst** of the four hard signals. One severely broken dimension (e.g. a blocker stalled 100+ days) is never diluted by three healthy ones.
- **Sentiment can only escalate** Green → Amber. It can never independently create a Red, and can never soften a Red/Amber the hard signals already produced — it's the least quantifiable signal, so it doesn't get equal authority.
- **Staleness is a floor**: data untouched for 10+ days floors the status at Amber; 21+ days floors it at Red, regardless of what the (stale) numbers say.
- **Insufficient Data guardrail**: if fewer than 2 of the 4 hard signals have usable data, the engine returns `"Insufficient Data"` rather than guessing.

---

## Phase 2 — the agent

### What "handles messy data gracefully" actually means here

The two sample files this was built and tested against are **real PM-tool exports**, not synthetic data, and they're genuinely incomplete:

- **Neither file has any budget/cost fields.** Budget burn is excluded from scoring entirely and flagged in every report's Data Quality Notes — never silently defaulted to "healthy."
- **Neither file has a formal issues/risk log.** Blockers are a documented **proxy**: critical-path tasks with zero float that are overdue, plus tasks already tagged Red by the source tool.
- **One project has zero logged PM comments.** Sentiment is marked `unavailable` for that project — not assumed neutral.

Every report includes a dedicated **Data Quality Notes** section listing exactly which signals were excluded and why.

### Files

| File | Role |
|---|---|
| `engine.py` | Signal extraction + RAG combination logic. Zero network/LLM calls. |
| `narrative.py` | LLM-based explanation with automatic template fallback. |
| `run_report.py` | CLI orchestrator — the file you run. |

---

## Phase 3 — executive synthesis

`build_deck.js` reads the structured JSON output from every project run and builds a 7-slide deck:

1. **Title**
2. **Portfolio Snapshot** — status, PM, stage, % complete per project
3. **Cross-Project Pattern** — the actual trend found (not a per-project recap)
4. **Emerging Risks** — specific, named items with real task names and durations
5. **Root-Cause Insight** — the structural pattern behind the individual risks
6. **Recommendations** — actions a VP could act on directly
7. **Appendix** — methodology + data limitations, for anyone who wants to check the work

**What it actually found on the sample data:** both real projects came out Red — but for opposite reasons. One was visibly behind schedule. The other looked ahead of pace on the headline number, but had risk hiding underneath: a couple of integration tasks stalled 100+ days, surfaced only by the task-health and blocker signals. That contrast, not a summary of either project alone, is what the deck is built around.

---

## Installation

```bash
git clone <this-repo>
cd <this-repo>
pip install -r requirements.txt
```

`requirements.txt`:
```
pandas>=2.0
openpyxl>=3.1
anthropic>=0.30.0   # optional — only needed for the LLM narrative path
```

Node.js is only needed if you want to regenerate the deck:
```bash
npm install -g pptxgenjs
```

---

## Usage

```bash
# Run a single project
python run_report.py --file Project_Plan_B.xlsx

# Run every .xlsx in a folder
python run_report.py --dir . --out reports

# Force the dependency-free template narrative (skip the LLM call entirely)
python run_report.py --dir . --no-llm
```

To use the LLM narrative layer, set your API key first:

```bash
export ANTHROPIC_API_KEY=your_key_here     # macOS / Linux
$env:ANTHROPIC_API_KEY="your_key_here"     # Windows PowerShell
```

If the key isn't set, or the API call fails for any reason, the agent **automatically falls back** to the deterministic template — the pipeline never breaks just because it couldn't reach the network.

To regenerate the deck after new report runs:
```bash
node build_deck.js
```

---

## Repository structure

```
.
├── RAG_Methodology.md          # Phase 1 — one-page scoring framework
├── engine.py                   # Phase 2 — deterministic RAG scoring engine
├── narrative.py                # Phase 2 — plain-English explanation layer
├── run_report.py               # Phase 2 — CLI entry point
├── build_deck.js               # Phase 3 — executive deck generator
├── requirements.txt
├── LOOM_SCRIPT.md              # Design-decisions talk track
├── Project_Plan_B.xlsx         # Sample input — UniSan S2P Implementation
├── S2P_Project.xlsx            # Sample input — Titan S2P Implementation
├── Portfolio_Health_Review.pptx  # Phase 3 output
└── reports/
    ├── <project>_<date>.md     # Human-readable weekly report
    └── <project>_<date>.json   # Structured output, feeds Phase 3
```

---

## Sample output

```
[   RED] Zycus - UniSan S2P Implementation  ->  reports/Zycus_-_UniSan_S2P_Implementation_2026-07-08.md
[   RED] Zycus - Titan S2P Implementation  ->  reports/Zycus_-_Titan_S2P_Implementation_2026-07-08.md
```

Excerpt from a generated report:

> **Status:** RED
> Project is 12.6 percentage points behind expected pace (44% complete vs 57% expected by today). Of 29 due/active tasks, 27 are flagged Red and 1 Yellow/Amber in the plan's own health tags (96.6% not Green). 1 blocker-proxy task detected; most severe: 'Admin Training' (critical, overdue 40 days).
> **Data Quality Notes:** Missing budget/spend/% complete numeric fields; budget signal excluded. No entries in the Comments sheet for this project; sentiment signal excluded.

---

## Design decisions

- **Deterministic core, optional LLM shell.** The RAG color never depends on a model call. This is the difference between "an AI guessed" and "a rule fired, and here's the rule."
- **Worst-signal-wins over averaging.** Averaging hides a single catastrophic problem behind three fine ones. See Phase 1 above.
- **Never default missing data to "healthy."** Every excluded signal is named explicitly in the output, not silently ignored.
- **Fail-soft narrative generation.** No API key, no network, or an API error all degrade to a template — never a crash, never a blank report.
- **Built against real data, not an idealized schema.** The parser was written to match what the actual sample `.xlsx` files contain, including their gaps, rather than assuming a cleaner input.

For the full talk-through, see [`LOOM_SCRIPT.md`](./LOOM_SCRIPT.md).

---

## Assumptions & known limitations

- **Single snapshot per project**, not a time series. The Phase 3 deck shows a genuine cross-project pattern from one point-in-time run each; a true trend-over-time view needs multiple weekly runs accumulated (the JSON output format already supports this — see Roadmap).
- **Budget burn is not scored anywhere in this submission** — neither source file contains cost data. This is flagged in every report and in the deck's appendix, not hidden.
- **Blockers are a proxy**, not a real issue/risk register, since none exists in the source data. If one is added upstream, it should replace the proxy logic directly in `engine.py`.
- Thresholds in `engine.py`'s `THRESHOLDS` dict are sensible starting defaults, not organization-validated cutoffs — they're the single place to tune the model as historical outcomes accumulate.

---

## Roadmap / what I'd do next

- [ ] Persist JSON outputs across runs and add a true week-over-week trend view to the deck
- [ ] Replace the blocker proxy with a real issues/risk log once one exists in the source tool
- [ ] Add budget/cost fields to the plan template so budget burn can finally be scored
- [ ] Wrap `run_report.py` in a scheduler (cron / GitHub Actions) for genuine weekly automation
- [ ] Calibrate `THRESHOLDS` against historical projects with known outcomes
