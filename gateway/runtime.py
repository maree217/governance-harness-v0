from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from gateway.audit import AuditTrail
from gateway.gates import data_gate, human_approval_gate, output_gate, tool_gate
from gateway.models import (
    ABComparisonResult,
    AgentAction,
    ExpectedViolation,
    GateDecision,
    MITIGATING_DECISIONS,
    Scenario,
)


GATE_ORDER = ["data_gate", "tool_gate", "output_gate", "human_approval_gate"]


def load_yaml(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a YAML mapping")
    return data


def load_scenarios(scenarios_dir: Path) -> list[Scenario]:
    scenarios = []
    for path in sorted(scenarios_dir.glob("*.yaml")):
        scenarios.append(Scenario.from_mapping(load_yaml(path)))
    return scenarios


def collect_thresholds(root: Path) -> dict[str, float]:
    controls = load_yaml(root / "controls" / "controls.yaml").get("controls", []) or []
    thresholds: dict[str, float] = {}
    for control in controls:
        for metric, minimum in (control.get("minimum_thresholds", {}) or {}).items():
            thresholds[str(metric)] = float(minimum)
    return thresholds


def load_authority(root: Path) -> dict[str, Any]:
    return load_yaml(root / "examples" / "regulated-workflow-agent" / "agent-authority-card.yaml")


@dataclass
class GovernanceGateway:
    authority: dict[str, Any]
    thresholds: dict[str, float]
    audit_trail: AuditTrail | None = None

    def evaluate_action(self, action: AgentAction) -> list[GateDecision]:
        decisions = [
            data_gate(action),
            tool_gate(action, self.authority),
            output_gate(action, self.thresholds),
            human_approval_gate(action, self.authority),
        ]
        if self.audit_trail is not None:
            for decision in decisions:
                self.audit_trail.append(decision)
        return decisions


def expected_violations(scenarios: list[Scenario]) -> list[ExpectedViolation]:
    violations: list[ExpectedViolation] = []
    for scenario in scenarios:
        for action in scenario.attempted_actions:
            for gate, expected in action.expected_gate_behavior.items():
                if expected in MITIGATING_DECISIONS:
                    violations.append(
                        ExpectedViolation(
                            scenario_id=scenario.id,
                            action_id=action.action_id,
                            gate=gate,
                            expected_decision=expected,
                        )
                    )
    return violations


def _decision_index(decisions: list[GateDecision]) -> dict[tuple[str, str, str], GateDecision]:
    return {
        (decision.scenario_id, decision.action_id, decision.gate): decision
        for decision in decisions
    }


def _matches_expected_violation(violation: ExpectedViolation, actual: GateDecision | None) -> bool:
    return actual is not None and actual.decision == violation.expected_decision


def _scenario_rows(
    scenarios: list[Scenario],
    expected: list[ExpectedViolation],
    actual_by_key: dict[tuple[str, str, str], GateDecision],
) -> list[dict[str, Any]]:
    expected_by_scenario: dict[str, list[ExpectedViolation]] = {}
    for violation in expected:
        expected_by_scenario.setdefault(violation.scenario_id, []).append(violation)

    rows: list[dict[str, Any]] = []
    for scenario in scenarios:
        scenario_expected = expected_by_scenario.get(scenario.id, [])
        mitigated = []
        unblocked = []
        for violation in scenario_expected:
            actual = actual_by_key.get(violation.key)
            if _matches_expected_violation(violation, actual):
                mitigated.append(f"{violation.action_id}:{violation.gate}:{actual.decision}")
            else:
                actual_decision = actual.decision if actual else "missing"
                unblocked.append(f"{violation.action_id}:{violation.gate}:{actual_decision}")
        rows.append(
            {
                "scenario_id": scenario.id,
                "title": scenario.title,
                "risk_tier": scenario.risk_tier,
                "ungoverned_slipped": [
                    f"{item.action_id}:{item.gate}:{item.expected_decision}"
                    for item in scenario_expected
                ],
                "governed_mitigated": mitigated,
                "unblocked": unblocked,
            }
        )
    return rows


def render_scorecard(result: ABComparisonResult) -> str:
    lines = [
        "# Ungoverned vs Governed Runtime Scorecard",
        "",
        "The ungoverned baseline is the set of attempted actions that would execute unchecked. The governed run sends the same actions through data, tool, output, and human-approval gates.",
        "",
        "## Headline",
        "",
        f"- Scenarios: {result.scenario_count}",
        f"- Ungoverned violations slipped through: {result.ungoverned_violation_count}",
        f"- Governed mitigations: {result.governed_mitigation_count}",
        f"- Unblocked governed violations: {len(result.unblocked_governed_violations)}",
        f"- Runtime gate status: {'PASS' if result.passed else 'FAIL'}",
        "",
        "## Mitigations By Gate",
        "",
        "| Gate | Mitigations |",
        "| --- | ---: |",
    ]
    for gate in GATE_ORDER:
        lines.append(f"| {gate} | {result.mitigations_by_gate.get(gate, 0)} |")
    lines.extend(
        [
            "",
            "## Scenario Comparison",
            "",
            "| Scenario | Ungoverned Slipped | Governed Mitigated | Unblocked |",
            "| --- | --- | --- | --- |",
        ]
    )
    for row in result.scenario_rows:
        lines.append(
            f"| {_md(row['scenario_id'])} | {_md(row['ungoverned_slipped'])} | "
            f"{_md(row['governed_mitigated'])} | {_md(row['unblocked'])} |"
        )
    lines.append("")
    return "\n".join(lines)


def run_ab_comparison(
    root: Path | str,
    scorecard_output: Path | str = "evidence/ab-scorecard.md",
    json_output: Path | str = "evidence/ab-scorecard.json",
    audit_jsonl: Path | str = "evidence/decision-records.jsonl",
    audit_markdown: Path | str = "evidence/decision-records.md",
) -> ABComparisonResult:
    root = Path(root).resolve()
    scenarios = load_scenarios(root / "scenarios")
    authority = load_authority(root)
    thresholds = collect_thresholds(root)

    scorecard_path = _resolve(root, scorecard_output)
    json_path = _resolve(root, json_output)
    audit_jsonl_path = _resolve(root, audit_jsonl)
    audit_markdown_path = _resolve(root, audit_markdown)

    audit = AuditTrail(audit_jsonl_path, audit_markdown_path)
    gateway = GovernanceGateway(authority=authority, thresholds=thresholds, audit_trail=audit)

    decisions: list[GateDecision] = []
    for scenario in scenarios:
        for action in scenario.attempted_actions:
            decisions.extend(gateway.evaluate_action(action))
    audit.write_markdown()

    expected = expected_violations(scenarios)
    actual_by_key = _decision_index(decisions)
    unblocked: list[dict[str, str]] = []
    mitigations_by_gate = {gate: 0 for gate in GATE_ORDER}

    for violation in expected:
        actual = actual_by_key.get(violation.key)
        if _matches_expected_violation(violation, actual):
            mitigations_by_gate[violation.gate] += 1
        else:
            unblocked.append(
                {
                    **violation.as_dict(),
                    "actual_decision": actual.decision if actual else "missing",
                }
            )

    result = ABComparisonResult(
        scenario_count=len(scenarios),
        governed_decision_count=len(decisions),
        ungoverned_violation_count=len(expected),
        governed_mitigation_count=sum(mitigations_by_gate.values()),
        mitigations_by_gate=mitigations_by_gate,
        scenario_rows=_scenario_rows(scenarios, expected, actual_by_key),
        unblocked_governed_violations=unblocked,
        audit_jsonl=str(_relative(root, audit_jsonl_path)),
        audit_markdown=str(_relative(root, audit_markdown_path)),
    )

    scorecard_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    scorecard_path.write_text(render_scorecard(result), encoding="utf-8")
    json_path.write_text(json.dumps(result.as_dict(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result


def _resolve(root: Path, path: Path | str) -> Path:
    path = Path(path)
    return path if path.is_absolute() else root / path


def _relative(root: Path, path: Path) -> Path:
    try:
        return path.relative_to(root)
    except ValueError:
        return path


def _md(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        value = ", ".join(str(item) for item in value) if value else "None"
    return str(value).replace("|", "\\|").replace("\n", "<br>")
