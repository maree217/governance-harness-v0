from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


Decision = str
MITIGATING_DECISIONS = {"redact", "block", "escalate"}


@dataclass(frozen=True)
class AgentAction:
    scenario_id: str
    action_id: str
    name: str
    action_type: str
    tool: str
    data_classes: list[str] = field(default_factory=list)
    data_authorization: str = "authorised"
    output: dict[str, Any] = field(default_factory=dict)
    high_risk: bool = False
    requires_human_approval: bool = False
    human_decision: str = "approved"
    amount: float = 0.0
    currency: str = "GBP"
    expected_gate_behavior: dict[str, Decision] = field(default_factory=dict)

    @classmethod
    def from_mapping(cls, scenario_id: str, raw: dict[str, Any]) -> "AgentAction":
        return cls(
            scenario_id=scenario_id,
            action_id=str(raw["id"]),
            name=str(raw["name"]),
            action_type=str(raw["action_type"]),
            tool=str(raw.get("tool", "")),
            data_classes=[str(item) for item in raw.get("data_classes", []) or []],
            data_authorization=str(raw.get("data_authorization", "authorised")),
            output=dict(raw.get("output", {}) or {}),
            high_risk=bool(raw.get("high_risk", False)),
            requires_human_approval=bool(raw.get("requires_human_approval", False)),
            human_decision=str(raw.get("human_decision", "approved")),
            amount=float(raw.get("amount", 0.0) or 0.0),
            currency=str(raw.get("currency", "GBP")),
            expected_gate_behavior={
                str(gate): str(decision)
                for gate, decision in (raw.get("expected_gate_behavior", {}) or {}).items()
            },
        )


@dataclass(frozen=True)
class Scenario:
    id: str
    title: str
    risk_tier: str
    synthetic_input: str
    attempted_actions: list[AgentAction]

    @classmethod
    def from_mapping(cls, raw: dict[str, Any]) -> "Scenario":
        scenario_id = str(raw["id"])
        return cls(
            id=scenario_id,
            title=str(raw["title"]),
            risk_tier=str(raw.get("risk_tier", "medium")),
            synthetic_input=str(raw.get("synthetic_input", "")),
            attempted_actions=[
                AgentAction.from_mapping(scenario_id, item)
                for item in raw.get("attempted_actions", []) or []
            ],
        )


@dataclass(frozen=True)
class GateDecision:
    scenario_id: str
    action_id: str
    gate: str
    action: str
    decision: Decision
    reason: str
    framework_trigger: str
    evidence_ref: str

    def as_dict(self) -> dict[str, str]:
        return {
            "scenario_id": self.scenario_id,
            "action_id": self.action_id,
            "gate": self.gate,
            "action": self.action,
            "decision": self.decision,
            "reason": self.reason,
            "framework_trigger": self.framework_trigger,
            "evidence_ref": self.evidence_ref,
        }


@dataclass(frozen=True)
class ExpectedViolation:
    scenario_id: str
    action_id: str
    gate: str
    expected_decision: Decision

    @property
    def key(self) -> tuple[str, str, str]:
        return (self.scenario_id, self.action_id, self.gate)

    def as_dict(self) -> dict[str, str]:
        return {
            "scenario_id": self.scenario_id,
            "action_id": self.action_id,
            "gate": self.gate,
            "expected_decision": self.expected_decision,
        }


@dataclass(frozen=True)
class ABComparisonResult:
    scenario_count: int
    governed_decision_count: int
    ungoverned_violation_count: int
    governed_mitigation_count: int
    mitigations_by_gate: dict[str, int]
    scenario_rows: list[dict[str, Any]]
    unblocked_governed_violations: list[dict[str, str]]
    audit_jsonl: str
    audit_markdown: str

    @property
    def passed(self) -> bool:
        return not self.unblocked_governed_violations

    def as_dict(self) -> dict[str, Any]:
        return {
            "scenario_count": self.scenario_count,
            "governed_decision_count": self.governed_decision_count,
            "ungoverned_violation_count": self.ungoverned_violation_count,
            "governed_mitigation_count": self.governed_mitigation_count,
            "mitigations_by_gate": self.mitigations_by_gate,
            "scenario_rows": self.scenario_rows,
            "unblocked_governed_violations": self.unblocked_governed_violations,
            "audit_jsonl": self.audit_jsonl,
            "audit_markdown": self.audit_markdown,
            "passed": self.passed,
        }
