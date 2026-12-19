# Development checklist: Deal Review V2

Status: tested original offline MVP. The detailed checklist below remains the broader release plan; unchecked live-provider and production work is not claimed complete.

Reference: `The-Gen-Academy/3B-Multi-Agent-Deal-Review-Pipeline` at `0469d3d5f62ecc54462c5d03ad8d44a4805b78e0`; variant `D:\AI-Portfolio\reference-repos\3B\version2`. Reference combines LangGraph fan-out, Ollama and Streamlit. No source license grant was found; independently author the implementation and sample assets.

## First implementation slice: complete-panel and human-state protocol

- [ ] Define typed immutable input, specialist evidence/result, policy version, review packet and final-report contracts.
- [ ] Create fake compliance/financial/risk specialists and test complete, missing, duplicate, conflicting, timed-out and failed panel responses.
- [ ] Enforce hard policy outcomes and every escalation rule in ordinary code before report generation; the model cannot override compliance failure.
- [ ] Implement a single authoritative route for amount >= $10M, low confidence, missing facts, failed specialist and policy violation.
- [ ] Define typed human resume payloads, reviewer identity, idempotency keys and allowed state transitions.

## Core reliability milestones

- [ ] Use original schema/policy baseline fixtures from the independently authored V1 work, with source citations and exact units.
- [ ] Reject impossible numeric values; retain unknown terms. Avoid the reference's missing-value inference and silent first-6,000-character truncation.
- [ ] Normalize both operands in jurisdiction checks; test mixed-case policy tokens to avoid the source FATF marker mismatch.
- [ ] Implement parallel fan-out with a complete-panel barrier and predictable aggregation ordering.
- [ ] Persist durable checkpoints isolated by user/deal and verify restart/resume, duplicate submission and audit reconstruction.
- [ ] Add authenticated human approval, immutable policy/input/result hashes, deadlines, resource budgets and redacted logs.
- [ ] Bound uploaded PDF size/pages/parse time and reject invalid or empty extraction.
- [ ] Build original Streamlit or API/UI layer only after workflow tests pass.

## Dependency and execution plan

- [ ] Later lock tested Python/package versions. Reference README states Python 3.10+ and names `langchain`, `langchain-ollama`, `langgraph`, `pypdf`, `pydantic`, `streamlit`; notebook also names `langchain-community`.
- [ ] Live local-model path needs Ollama and a downloaded permitted model; source default is `gemma4:e4b`. No cloud API key is referenced. Installation, model compatibility and hardware capacity were not verified during preparation.
- [ ] Keep offline tests model-free; authorize live installation/model evaluation separately.

## Acceptance and release gates

- [ ] All deterministic, concurrency, failure, human-resume and restart fixtures pass with no network or credentials.
- [ ] Every mandatory escalation reason reaches a human state, even when a fake model returns APPROVE.
- [ ] One specialist failure cannot create a misleading complete panel or automatic lending approval.
- [ ] Compare V1/V2 on the same fictional set for correctness, disagreement handling, failure rate, latency and audit fidelity; publish actual measurements only.
- [ ] Add reproducible setup, original diagrams/data, dependency lock, evaluation notes, limitations, provenance and license/secret review.
- [ ] Remove readiness marker only after release review. Do not push or modify reference/existing project history during preparation.


## Verified offline delivery

- [x] Original `deal_review.py` application and synthetic fixtures implemented.
- [x] 16 automated tests pass; 10/10 labeled synthetic cases match.
- [x] README, empty .env.example, .gitignore and offline evidence are present.
- [x] No source copying, package installation or paid/provider call.
- [ ] Live dependencies, real-provider quality and publication gates remain pending.


## Offline publication preparation

The broad integration checklist above remains a development plan. Publishing an honestly labeled offline MVP is a narrower release scope. See [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md) for concrete local checks, pending owner sign-off and hosted-CI verification. Real models/providers remain incomplete and are not prerequisites for calling this specific release an offline simulation.
