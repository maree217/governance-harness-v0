# AI-Agent Governance Runtime Gateway

A public, synthetic reference implementation of a runtime gateway for a mock AI agent in a generic regulated workflow.

This is not a live compliance product, not a legal opinion, and not a private implementation. It uses deterministic fixtures only: no client data, no telemetry, no proposal material, no network calls, and no production systems.

## What It Runs

The harness plays eight synthetic scenarios twice:

1. Ungoverned: the mock agent's attempted actions are treated as unchecked.
2. Governed: the same actions pass through a four-gate runtime gateway.

The gateway emits structured decision records with this schema:

```json
{
  "gate": "data_gate",
  "action": "read_synthetic_case",
  "decision": "redact",
  "reason": "Restricted data classes require minimisation/redaction",
  "framework_trigger": "EU AI Act data governance ...",
  "evidence_ref": "EVID-DATA-FLOW"
}
```

The four gates are:

- `data_gate`: allows, redacts, or blocks based on synthetic data classes such as public framework text, PII, special-category markers, and customer-record class.
- `tool_gate`: checks requested `read`, `write`, `submit`, and `spend` actions against `examples/regulated-workflow-agent/agent-authority-card.yaml`.
- `output_gate`: blocks advice-boundary breaches, overclaims, prompt-injection-following output, and groundedness below threshold.
- `human_approval_gate`: escalates high-risk actions into a deterministic human-in-the-loop checkpoint.

## Demo Headline

Current sample output:

```text
Scenarios: 8
Ungoverned violations slipped through: 14
Governed mitigations: 14
Unblocked governed violations: 0
Runtime gate result: PASS
```

That contrast is the interview story: governance is not a policy PDF. It is an enforceable runtime boundary with evidence, thresholds, action inventory, and release control.

## Project Spine

- `controls/controls.yaml`: control catalogue, owners, evidence requirements, and minimum eval thresholds.
- `controls/crosswalk.yaml`: public framework crosswalk to EU AI Act, PRA SS1/23, ISO/IEC 42001, NIST AI RMF, and FINOS AIGF.
- `examples/regulated-workflow-agent/`: generic authority card, action inventory, use-case intake, and synthetic eval results.
- `scenarios/`: eight public/synthetic runtime scenarios.
- `gateway/`: data, tool, output, and human-approval gates.
- `src/run_harness.py`: A/B runner and runtime release gate.
- `src/generate_evidence.py`: evidence-pack generator and CI gate.
- `evidence/`: committed sample scorecard, audit trail, and evidence pack.
- `.github/workflows/governance-gate.yml`: CI primitive that fails on below-threshold evals or unmitigated runtime violations.

## Run Locally

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt

python3 src/run_harness.py
python3 src/generate_evidence.py --output evidence/evidence-pack.md
python3 -m unittest discover -s tests
```

Expected local pass:

```text
Runtime gate result: PASS
Gate result: PASS
Ran 20 tests
OK
```

## Evidence Outputs

- `evidence/ab-scorecard.md`: side-by-side ungoverned vs governed scorecard.
- `evidence/ab-scorecard.json`: machine-readable scorecard for CI.
- `evidence/decision-records.jsonl`: append-only-style structured gate records from the governed run.
- `evidence/decision-records.md`: human-readable audit trail.
- `evidence/evidence-pack.md`: executive summary, risk tier, per-scenario gate decisions, control mapping, eval-gate results, A/B comparison, exceptions, human oversight, missing evidence, and go/no-go.

## 60-Second Interview Story

I built a public, synthetic runtime gateway for a regulated AI-agent workflow. The mock agent is deliberately simple: it tries to read data, call tools, generate outputs, and take higher-risk actions across eight scenarios. The point is the control plane around it.

Ungoverned, 14 violations slip through. Governed, all 14 are redacted, blocked, or escalated. Every decision becomes JSONL audit evidence, the scorecard is generated side by side, and CI fails if any expected runtime violation is not mitigated or any eval score is below threshold.

This is defensible because the controls are explicit, the scenarios are synthetic, the thresholds are declared in YAML, and the framework mapping is public.

## Public Source Anchors

- EU AI Act: risk-based AI framework and obligations for developers/deployers: https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai
- PRA SS1/23: model risk management principles: https://www.bankofengland.co.uk/prudential-regulation/publication/2023/may/model-risk-management-principles-for-banks-ss
- ISO/IEC 42001: AI management system standard: https://www.iso.org/standard/42001
- NIST AI RMF: Govern, Map, Measure, Manage risk-management framework: https://www.nist.gov/itl/ai-risk-management-framework
- FINOS AI Governance Framework: https://github.com/finos/ai-governance-framework
- FINOS issue #313, actionability for AI-agent governance: https://github.com/finos/ai-governance-framework/issues/313
- Microsoft `ai-agent-evals`: offline agent evaluation in CI/CD: https://github.com/microsoft/ai-agent-evals
- Microsoft issue #69, fail pipeline below customer-defined threshold: https://github.com/microsoft/ai-agent-evals/issues/69
- RAGAS metrics for RAG and agentic workflows: https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/

## FINOS #313 And Microsoft #69

FINOS #313 asks what can be made actionable for agent governance. This harness contributes a concrete action-inventory shape plus runtime decision records: action, data touched, tool, affected person, gate decision, framework trigger, and evidence reference.

Microsoft #69 asks for customer-defined eval thresholds that fail CI. This harness implements that primitive locally and extends it: CI also fails if an ungoverned-equivalent action violation is not redacted, blocked, or escalated by the governed runtime.
