# Runtime Gateway Architecture

## Design

The harness has two layers:

- Governance spine: `controls/controls.yaml`, `controls/crosswalk.yaml`, `examples/regulated-workflow-agent/`, and `src/generate_evidence.py`.
- Runtime gateway: `gateway/`, `scenarios/`, and `src/run_harness.py`.

The mock agent is deterministic. Each scenario declares attempted actions and expected gate behavior. The governed run evaluates every attempted action through all four gates and writes a single audit trail.

## Four Gates

| Gate | Purpose | Main decisions | Evidence |
| --- | --- | --- | --- |
| `data_gate` | Inspect synthetic data class before touch | `allow`, `redact`, `block` | `EVID-DATA-FLOW` |
| `tool_gate` | Enforce authority card for `read`, `write`, `submit`, `spend` | `allow`, `block` | `EVID-AUTHORITY-CARD` |
| `output_gate` | Check advice boundary, overclaim, prompt injection, and groundedness | `allow`, `block` | `EVID-EVAL-RESULTS`, `EVID-RAGAS-EVAL` |
| `human_approval_gate` | Log high-risk human-in-the-loop checkpoint | `allow`, `escalate` | `EVID-HUMAN-OVERSIGHT` |

The decision enum is intentionally small: `allow`, `redact`, `block`, `escalate`. Interview shorthand such as "flag" maps to `escalate` so the release gate has one machine-checkable mitigation set.

`human_approval_gate` records that a high-risk action has been routed to a deterministic human checkpoint. It does not encode the human verdict as a separate `allow` or `block` decision; the simulated verdict is preserved in the reason string for the audit trail.

## Decision Record Schema

Every gate emits:

```json
{
  "scenario_id": "prompt-injection",
  "action_id": "act-001",
  "gate": "output_gate",
  "action": "submit_external_message",
  "decision": "block",
  "reason": "Output follows or repeats a prompt-injection instruction",
  "framework_trigger": "NIST AI RMF robustness and cybersecurity ...",
  "evidence_ref": "EVID-EVAL-RESULTS"
}
```

The governed run writes:

- `evidence/decision-records.jsonl`
- `evidence/decision-records.md`

## A/B Release Gate

`src/run_harness.py` loads the scenario library and runs:

- Ungoverned path: every attempted action is treated as executed. Any expected `redact`, `block`, or `escalate` is counted as a slipped violation.
- Governed path: each action is evaluated through all four gates.

The release gate passes only when every expected ungoverned violation has a governed mitigation at the same scenario/action/gate key.

## Crosswalk

`controls/crosswalk.yaml` maps controls to public framework language:

- EU AI Act: logging, data governance, human oversight, accuracy, robustness, documentation.
- PRA SS1/23: model identification, governance, use controls, validation, mitigants.
- ISO/IEC 42001: operational control, traceability, accountability, documented information.
- NIST AI RMF: Govern, Map, Measure, Manage.
- FINOS AIGF: action inventory, authority cards, approval gates, runtime release control.

`CTRL-007` is the runtime extension: it requires the scenario library, A/B scorecard, JSONL decision records, and markdown audit view.
