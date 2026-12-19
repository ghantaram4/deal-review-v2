# Deal Review V2

**Original offline MVP. Not yet published. Real model/provider integrations remain incomplete.**

An original fictional deal-document review application with parallel (three trusted stdlib worker threads, complete-panel barrier, fixed aggregation order) specialists, source-line term evidence, authoritative deterministic policy rules and durable local report receipts. It cannot approve or fund a loan.

## Run locally

Requires Python 3.11+ (verified 3.11.9); the offline application and tests use only the Python standard library. No installation, model download, API key or account is needed. From this project directory:

```powershell
python -B deal_review.py review
python -B deal_review.py evaluate
python -B -m unittest discover -s tests -v
```

The CLI locates bundled data relative to its own file. Input is bounded local JSON; invalid input returns a sanitized failure and a nonzero exit code. Evaluation returns nonzero if an expected fixture result fails. Nothing sends messages, submits tickets, modifies remote data or installs packages.

## Architecture and features

1. Parse bounded original labeled plain-text terms from JSON documents. Preserve missing values, exact decimals, input hashes and source line/quote evidence; reject impossible values and repeated labels.
2. Apply a clearly fictional policy: amount >= 10M USD, rate outside 2-20%, tenor > 84 months, collateral <1.1, missing terms or restricted/unknown jurisdiction require human review. Jurisdiction comparisons normalize both operands.
3. Execute parallel (three trusted stdlib worker threads, complete-panel barrier, fixed aggregation order) compliance/financial/risk fake specialists. Validate exact role names, bounded confidence and the complete set of actual term evidence fields.
4. OR every upstream reason with low specialist confidence, explicit panel review/rejection and unavailable/invalid specialists. A model output cannot remove a policy reason.
5. Compute an indicative amortization amount with Decimal; this is a mathematical fixture calculation, not a quote or credit decision.
6. In the Jev edition only, default missing integration to human review. An explicit vendor fixture may request GENERATE_REPORT or HUMAN_REVIEW; malformed/low-confidence output requires review, and all upstream reasons survive.
7. Optionally save the complete immutable packet to an isolated SQLite store. Local human accept_report/reject_report receipts bind exact input/packet identities; duplicate identical events are idempotent, conflicting events fail, and resume never reruns panel/vendor work.
8. All editions share independently authored schema/policy/store code vendored into each isolated workspace. V1 is the sequential baseline; V2 adds actual parallel fan-out; Jev adds the separate fail-closed routing contract.

Data flow: validated input -> bounded deterministic workflow -> evidence/decision checks -> structured JSON. Source text is data and has no execution or tool authority. Synthetic examples are fictional and reproducible; no Academy documents or datasets are bundled. `data/` contains original fixtures and independently specified expected outcomes. No live model is used to produce the saved measurements.

## Demonstrated results

- Implementation-baseline automated tests: **16 run, 0 failures, 0 errors, 0 skips**.
- Evaluation: **10/10 original synthetic cases matched expected outcomes**.
- Guarded run: source files unchanged; zero network, child-process, outside-write or secret-file events.
- Interpreter: `3.11.9`. Exact corpus/dataset hashes, outcomes and backend labels are in [validation/results.json](validation/results.json); individual test names are in [validation/tests.log](validation/tests.log).

These are mechanical and fixture-level results for the named offline backend, not measured live AI accuracy, a security guarantee or a production reliability estimate. Test-case facts/versions/citations or decision outcomes are asserted; a nonempty answer alone is not a passing evaluation.

## Dependencies, safety and limitations

No real loan approval, lender integration or external action is implemented. Policies, jurisdictions and borrowers are fictional and are not legal/compliance advice. These deterministic rules do not establish creditworthiness. The parser accepts labeled synthetic text, not arbitrary PDF/OCR; a bounded PDF adapter remains outstanding. Specialists are finite JSON-scripted offline fakes, NOT Ollama/LLM agents. No LangGraph, Streamlit, real Jev/TypeSafe client or model is installed or called. Fake confidence is an input signal and is not calibrated accuracy. Real transport timeouts/cancellation and model evaluation remain unverified. Thread result waits have a 2-second bound, but executor shutdown joins the trusted finite workers; this is not a hard-kill sandbox for arbitrary live callbacks. SQLite checkpoints begin after a complete local packet, not midway through external side effects. The store is single-user/unencrypted. Reviewer IDs are locally declared labels, not authenticated users; tokens protect packet consistency, not identity. Human receipts authorize only local report acknowledgment and never erase mandatory reasons or enable financing. Resume/replay tests cover this local boundary, not exactly-once remote execution.

`.env.example` lists empty future configuration names. The offline app does not load `.env` or read credentials. `.gitignore` excludes private configuration, caches and generated local databases. The `NOT_READY_FOR_PUBLICATION` file is retained as an owner publication hold. An honestly labeled offline MVP can be published after [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md) review; this does not complete the broader real-model integration plan. There is no supported live mode that silently falls back to fixtures.

## Attribution

See [PROJECT_BRIEF.md](PROJECT_BRIEF.md) and [REFERENCE_PROVENANCE.md](REFERENCE_PROVENANCE.md) for The Gen Academy reference and exact inspected revision. The reference was studied read-only for architectural context. Application code, tests and synthetic data here were independently developed; no Academy source, datasets, diagrams or saved outputs were copied. Public reference access is not a reuse license.

## Release verification and demonstration

Run the same application checks configured in GitHub Actions:

```powershell
python -I -S -B tools/release_scan.py
python -I -S -B tools/offline_check.py
```

The first command scans current publishable files and every reachable Git blob for credential patterns, private/generated paths and unsafe file modes. Findings expose paths/rule names, never secret values. It is a bounded custom scan, not gitleaks or a guarantee of secret absence.

The second command runs the implementation tests plus release-safety tests, the labeled fixture evaluation, and the README demo under Python process guards. It denies network/child execution and limits test writes to disposable storage. Its generated `artifacts/` output is ignored. Fresh local evidence is in [validation/release_results.json](validation/release_results.json); the actual synthetic demo output is in [examples/demo-output.json](examples/demo-output.json). Historical implementation evidence remains unchanged in `validation/results.json`.

GitHub Actions is configured for Python 3.11 on Ubuntu and Windows, with read-only repository permissions, no application secrets, full history scanning and immutable action SHAs. Actions checkout/Python provisioning uses GitHub infrastructure; the guarded application tests themselves need no provider/network access. Hosted jobs have **not run** and no passing CI badge is claimed. Windows/Python 3.11 is the locally verified environment; Linux compatibility awaits the first hosted run.

## License, data and authorship

[LICENSE](LICENSE) prepares an MIT license for the independently developed code, tests, synthetic fixtures and documentation. Review this choice before first publication. It grants no rights over external Academy repositories or future third-party models/data. [AUTHORS.md](AUTHORS.md) records AI-assisted development and shared original portfolio code; [DATA_PROVENANCE.md](DATA_PROVENANCE.md) identifies the synthetic inputs and their hashes. No third-party package/model code or real customer dataset is bundled. Future dependencies/models need their own license review.
