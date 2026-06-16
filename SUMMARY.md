# FCA-Sandbox Governance Harness v0 Summary

## What Was Built

Built a local, public-only, synthetic governance harness for a fictional FCA compliance triage agent. The harness turns declarative YAML/JSON inputs into a deterministic evidence pack and CI-ready governance gate.

Included:

- Synthetic use-case intake, authority card, action inventory, and eval results under `examples/fca-compliance-agent/`.
- Control thresholds and public-framework crosswalk under `controls/`.
- Python generator at `src/generate_evidence.py`.
- Generated sample output at `evidence/evidence-pack.md`.
- CI gate at `.github/workflows/governance-gate.yml`.
- Standard-library tests under `tests/`.
- Public framing and source anchors in `README.md`.

## How To Run

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 src/generate_evidence.py
python3 -m unittest discover -s tests
```

The generator exits non-zero when required evidence is missing, any minimum eval score is below threshold, or no minimum eval thresholds are declared.

## Test Results

Captured local verification:

```text
python3 src/generate_evidence.py --output evidence/evidence-pack.md
Wrote evidence/evidence-pack.md
Gate result: PASS

python3 -m unittest discover -s tests
......
Result: 6 tests OK
```

## FINOS #313 Feed

FINOS issue #313 asks whether the "AI Agents Under EU Law" paper has actionable content for the framework. This harness contributes the actionable shape: an external-action inventory that records each action, data touched, connected system, affected person, framework trigger, authority boundary, and required evidence.

The directly portable artifact is `examples/fca-compliance-agent/action-inventory.yaml`, plus the related control mapping in `controls/crosswalk.yaml`.

## Microsoft #69 Feed

Microsoft issue #69 asks for customer-defined minimum evaluation scores that fail CI when an agent falls below threshold. This harness implements that primitive locally: `controls/controls.yaml` declares minimum eval thresholds, `src/generate_evidence.py` enforces them, and `.github/workflows/governance-gate.yml` fails the job when the gate fails.

The directly portable artifact is the eval-gate pattern: declared thresholds, generated evidence, and CI failure on below-threshold results.

## Publish Command For Ram

Run from this directory when ready:

```bash
gh repo create maree217/governance-harness-v0 --public --source=. --push
```

This command has not been run.
