# Multi-Agent Deal Review Pipeline — V2 (Parallel)
**AI Engineering Portfolio | Multi-Agent System**

An enhanced deal review system where three specialist agents (Compliance, Financial, Risk) evaluate deal terms **in parallel** using `ThreadPoolExecutor`. Same policy engine and human-in-the-loop as V1, but with concurrent agent execution for faster review cycles.

---

## Architecture

```
Deal Document (JSON)
      │
      ▼
  [Extractor]              ← parse & validate deal terms
      │
      ▼
  [Policy Engine]          ← deterministic lending rules
      │
      ▼
  [Parallel Review]        ← ThreadPoolExecutor
      │
      ├── Thread 1: [Compliance Agent]  ← regulatory checks
      ├── Thread 2: [Financial Agent]   ← payment analysis
      └── Thread 3: [Risk Agent]        ← collateral assessment
                │
                ▼ (barrier — wait for all)
          [Aggregator]     ← merge parallel findings
                │
                ▼
          [Human Review]   ← approval gate
                │
                ▼
          Decision + Audit Trail (SQLite)
```

---

## V1 vs V2 Comparison

| Feature | V1 (Sequential) | V2 (Parallel) |
|---|---|---|
| Agent Execution | One at a time | All three concurrent |
| Threading | Single-threaded | `ThreadPoolExecutor` |
| Agent Dependencies | Each sees prior results | Independent evaluation |
| Review Speed | 3× agent time | 1× agent time |
| Use Case | When agents need prior context | When agents are independent |

---

## Tech Stack

| Component | Implementation | Purpose |
|---|---|---|
| Concurrency | `ThreadPoolExecutor` | Parallel agent execution |
| Agent Framework | Independent review panel | Three concurrent specialist evaluations |
| Policy Engine | Deterministic rules | Jurisdiction, rate, collateral checks |
| Persistence | SQLite | Audit trail with run state |
| Human-in-the-Loop | Token-based approval | Resume-from-checkpoint |

---

## Project Structure

```
deal-review-v2/
│
├── deal_review.py              ← Parallel pipeline with ThreadPoolExecutor
├── data/                        ← Deal documents and evaluation fixtures
├── tests/                       ← Unit tests and release safety
├── tools/                       ← Release scanning and offline checks
├── validation/                  ← Results and logs
├── .github/workflows/           ← CI pipeline
├── requirements.txt
├── LICENSE                      ← MIT
└── README.md
```

---

## Setup & Usage

```bash
python -B deal_review.py review data/good.json
python -B deal_review.py evaluate
python -B -m unittest discover -s tests -v
```
