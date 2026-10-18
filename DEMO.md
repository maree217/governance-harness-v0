# Live Demo Script

> **Note (2026-10-18):** the "slipped through" and "mitigations" figures below count the scenario files' own declared expectations; they are not measured detection results. See the README ("Results on the fixtures" and "Status and known limitations").

Run from this directory.

## 1. Show the Runtime Contrast

```bash
python3 src/run_harness.py
```

Expected:

```text
Scenarios: 8
Ungoverned violations slipped through: 14
Governed mitigations: 14
Unblocked governed violations: 0
Runtime gate result: PASS
```

Open:

- `evidence/ab-scorecard.md`
- `evidence/decision-records.md`
- `evidence/decision-records.jsonl`

What this shows: the ungoverned baseline lists the expected violations the scenario files declare, while the governed path shows the decision table returning the declared redact, block, or escalate decision for each pre-labelled scenario. It does not show detection.

## 2. Show the Evidence Pack

```bash
python3 src/generate_evidence.py --output evidence/evidence-pack.md
```

Open:

- `evidence/evidence-pack.md`

What this shows: the evidence pack joins runtime decisions, A/B comparison, control mapping, eval thresholds, human oversight, exceptions, missing evidence, and go/no-go.

## 3. Show Tests

```bash
python3 -m unittest discover -s tests
```

Expected:

```text
Ran 20 tests
OK
```

What this shows: tests cover gate allow/block paths, human escalation, A/B mitigation, and pass/fail release-control behavior.

## 4. Show CI Failure Behavior

The test suite includes a deterministic fail case:

```bash
python3 -m unittest tests.test_gateway_runtime.ScenarioRunnerTests.test_ci_runner_fails_when_expected_violation_goes_unblocked
```

It mutates a copied scenario so an expected violation is no longer blocked by the governed run. `src/run_harness.py` exits `1` and reports the unblocked violation.

The workflow enforces the same primitive:

```bash
python3 src/run_harness.py --scorecard-output evidence/ab-scorecard.md --json-output evidence/ab-scorecard.json
python3 src/generate_evidence.py --output evidence/evidence-pack.md
python3 -m unittest discover -s tests
```
