# Live Demo Script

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

Interview point: the ungoverned baseline shows the actions that would execute unchecked, while the governed path proves the gateway redacts, blocks, or escalates the expected violations.

## 2. Show the Evidence Pack

```bash
python3 src/generate_evidence.py --output evidence/evidence-pack.md
```

Open:

- `evidence/evidence-pack.md`

Interview point: the evidence pack joins runtime decisions, A/B comparison, control mapping, eval thresholds, human oversight, exceptions, missing evidence, and go/no-go.

## 3. Show Tests

```bash
python3 -m unittest discover -s tests
```

Expected:

```text
Ran 20 tests
OK
```

Interview point: tests cover gate allow/block paths, human escalation, A/B mitigation, and pass/fail release-control behavior.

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

## 5. Hostile Questions To Be Ready For

Why is this public-safe?

Because every scenario, action, score, and record is synthetic. There is no private client data, no telemetry, no submitted proposal material, no production integration, and no network call.

Why is it more than documentation?

Because `src/run_harness.py` and CI fail when governed mitigations do not match expected runtime violations.

Where is human oversight?

`human_approval_gate` emits `escalate` records with deterministic human decisions, and `evidence/evidence-pack.md` includes a human oversight log.

Where does Microsoft #69 appear?

`controls/controls.yaml` declares minimum eval scores. `src/generate_evidence.py` fails below threshold. The workflow comments call out the same release-control primitive.

Where does FINOS #313 appear?

The action inventory and decision records provide an actionable AI-agent inventory: external action, data class, connected tool/system, affected person, gate decision, framework trigger, and evidence reference.
