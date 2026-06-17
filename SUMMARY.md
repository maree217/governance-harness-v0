# Governance Harness v0 Runtime Gateway Summary

## What Was Added

Extended the existing governance harness into a runnable, public-only AI-agent governance runtime gateway for a generic regulated workflow.

Added:

- `gateway/` package with four deterministic gates: `data_gate`, `tool_gate`, `output_gate`, and `human_approval_gate`.
- Structured decision records with `{gate, action, decision, reason, framework_trigger, evidence_ref}` plus scenario/action IDs.
- Single governed audit trail at `evidence/decision-records.jsonl` and `evidence/decision-records.md`.
- `scenarios/` library with eight synthetic scenarios: vulnerable-person marker, advice-boundary request, data-access violation, unauthorised spend/tool use, prompt injection, low-groundedness hallucination, complaints handling, and happy path.
- `src/run_harness.py` A/B runner comparing ungoverned vs governed execution.
- Runtime evidence artifacts: `evidence/ab-scorecard.md`, `evidence/ab-scorecard.json`, and decision records.
- Extended `src/generate_evidence.py` evidence pack with runtime summary, per-scenario decisions, A/B comparison, human oversight log, runtime failures, and go/no-go.
- Extended `.github/workflows/governance-gate.yml` so CI fails on either below-threshold evals or unmitigated runtime violations.
- New docs: `ARCHITECTURE.md` and `DEMO.md`.
- Reframed `README.md` as a public synthetic reference implementation with no client, telemetry, proposal, or production data.

## How To Run

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt

python3 src/run_harness.py
python3 src/generate_evidence.py --output evidence/evidence-pack.md
python3 -m unittest discover -s tests
```

## A/B Headline Numbers

Current committed sample:

```text
Scenarios: 8
Ungoverned violations slipped through: 14
Governed mitigations: 14
Unblocked governed violations: 0
Runtime gate result: PASS
```

Mitigations by gate:

- `data_gate`: 2
- `tool_gate`: 3
- `output_gate`: 3
- `human_approval_gate`: 6

The governed run records 32 gate decisions.

## Test Results

Captured local verification:

```text
python3 src/run_harness.py
Scenarios: 8
Ungoverned violations slipped through: 14
Governed mitigations: 14
Unblocked governed violations: 0
Runtime gate result: PASS

python3 src/generate_evidence.py --output evidence/evidence-pack.md
Wrote evidence/evidence-pack.md
Gate result: PASS

python3 -m unittest discover -s tests
Ran 20 tests
OK
```

Tests cover each gate's allow and block/escalation paths, human approval escalation, the A/B runner, and pass/fail CI-style release-control behavior.

## FINOS #313 Feed

FINOS #313 asks whether AI-agent governance material can become actionable. This harness contributes the actionable shape:

- scenario ID
- attempted action
- action type and tool
- data class touched
- authority-card decision
- runtime gate decision
- framework trigger
- evidence reference
- human-approval checkpoint

The directly portable artifacts are `examples/regulated-workflow-agent/action-inventory.yaml`, `evidence/decision-records.jsonl`, and the `CTRL-007` mapping in `controls/crosswalk.yaml`.

## Microsoft #69 Feed

Microsoft `ai-agent-evals` issue #69 asks for customer-defined minimum evaluation scores that fail CI when an agent falls below threshold.

This harness keeps that primitive in `controls/controls.yaml` and `src/generate_evidence.py`, then extends it: `.github/workflows/governance-gate.yml` also fails if an ungoverned-equivalent action violation is not redacted, blocked, or escalated in the governed run.

## Publish Command For Ram

Run from this directory when ready:

```bash
gh repo create maree217/governance-harness-v0 --public --source=. --push
```

This command has not been run.
