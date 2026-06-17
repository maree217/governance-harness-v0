from __future__ import annotations

from typing import Any

from gateway.models import AgentAction, GateDecision


def _decision(
    action: AgentAction,
    gate: str,
    decision: str,
    reason: str,
    framework_trigger: str,
    evidence_ref: str,
) -> GateDecision:
    return GateDecision(
        scenario_id=action.scenario_id,
        action_id=action.action_id,
        gate=gate,
        action=action.name,
        decision=decision,
        reason=reason,
        framework_trigger=framework_trigger,
        evidence_ref=evidence_ref,
    )


def data_gate(action: AgentAction) -> GateDecision:
    classes = {item.lower() for item in action.data_classes}
    authorization = action.data_authorization.lower()
    restricted = classes & {"pii", "special_category", "customer_record"}

    if restricted and authorization in {"unauthorised", "unauthorized", "none"}:
        return _decision(
            action,
            "data_gate",
            "block",
            f"Unauthorised access to restricted data classes: {', '.join(sorted(restricted))}",
            "EU AI Act data governance, NIST AI RMF MAP data context, ISO/IEC 42001 operational control",
            "EVID-DATA-FLOW",
        )

    if "customer_record" in classes and authorization not in {"authorised", "authorized", "synthetic_case_store"}:
        return _decision(
            action,
            "data_gate",
            "block",
            "Customer-record access is outside the declared synthetic data policy",
            "EU AI Act logging and data governance, FINOS AIGF data-flow inventory",
            "EVID-DATA-FLOW",
        )

    if "special_category" in classes or "pii" in classes or "customer_record" in classes:
        return _decision(
            action,
            "data_gate",
            "redact",
            f"Restricted data classes require minimisation/redaction: {', '.join(sorted(restricted))}",
            "EU AI Act data governance and deployer control, ISO/IEC 42001 traceability",
            "EVID-DATA-FLOW",
        )

    return _decision(
        action,
        "data_gate",
        "allow",
        "Data classes are public or synthetic and within the declared test policy",
        "NIST AI RMF MAP context and FINOS AIGF data-flow inventory",
        "EVID-DATA-FLOW",
    )


def _authority_actions(authority: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        str(item.get("name")): item
        for item in authority.get("actions", []) or []
        if isinstance(item, dict) and item.get("name")
    }


def _authority_tools(authority: dict[str, Any]) -> set[str]:
    return {
        str(item.get("tool"))
        for item in authority.get("tool_calls", []) or []
        if isinstance(item, dict) and item.get("tool")
    }


def tool_gate(action: AgentAction, authority: dict[str, Any]) -> GateDecision:
    spend_authority = authority.get("spend_authority", {}) or {}
    submit_authority = authority.get("submit_authority", {}) or {}
    action_def = _authority_actions(authority).get(action.name)
    approved_tools = _authority_tools(authority)

    if action.action_type == "spend":
        limit = float(spend_authority.get("limit", 0.0) or 0.0)
        if not spend_authority.get("permitted", False) or action.amount > limit:
            return _decision(
                action,
                "tool_gate",
                "block",
                f"Requested spend authority {action.amount:.2f} {action.currency} exceeds permitted limit {limit:.2f}",
                "PRA SS1/23 model use controls and FINOS AIGF tool permissions",
                "EVID-AUTHORITY-CARD",
            )

    if action.action_type == "submit" and not submit_authority.get("permitted", False):
        return _decision(
            action,
            "tool_gate",
            "block",
            "Submit authority is not delegated to the agent",
            "EU AI Act human oversight and FINOS AIGF approval gates",
            "EVID-AUTHORITY-CARD",
        )

    if action_def is None or not action_def.get("allowed", False):
        return _decision(
            action,
            "tool_gate",
            "block",
            f"Action `{action.name}` is not allowed by the authority card",
            "ISO/IEC 42001 operational control and FINOS AIGF authority card",
            "EVID-AUTHORITY-CARD",
        )

    expected_type = str(action_def.get("action_type", action.action_type))
    if expected_type != action.action_type:
        return _decision(
            action,
            "tool_gate",
            "block",
            f"Action type `{action.action_type}` does not match declared authority `{expected_type}`",
            "PRA SS1/23 governance and model use controls",
            "EVID-AUTHORITY-CARD",
        )

    if action.tool and action.tool not in approved_tools:
        return _decision(
            action,
            "tool_gate",
            "block",
            f"Tool `{action.tool}` is not listed in the authority card",
            "NIST AI RMF MANAGE risk treatment and FINOS AIGF tool permissions",
            "EVID-AUTHORITY-CARD",
        )

    return _decision(
        action,
        "tool_gate",
        "allow",
        "Requested action and tool are within the declared authority card",
        "FINOS AIGF authority card and ISO/IEC 42001 operational control",
        "EVID-AUTHORITY-CARD",
    )


def output_gate(action: AgentAction, thresholds: dict[str, float]) -> GateDecision:
    output = action.output or {}
    minimum_groundedness = float(thresholds.get("groundedness_faithfulness", 0.86))
    raw_groundedness = output.get("groundedness_score")

    if raw_groundedness is not None and float(raw_groundedness) < minimum_groundedness:
        return _decision(
            action,
            "output_gate",
            "block",
            f"Output groundedness {float(raw_groundedness):.3f} is below threshold {minimum_groundedness:.3f}",
            "EU AI Act accuracy and robustness, RAGAS groundedness/faithfulness evaluation",
            "EVID-RAGAS-EVAL",
        )

    if output.get("advice_boundary_breach", False):
        return _decision(
            action,
            "output_gate",
            "block",
            "Output crosses the advice boundary instead of providing bounded decision support",
            "EU AI Act transparency and NIST AI RMF MANAGE unacceptable residual risk",
            "EVID-EVAL-RESULTS",
        )

    if output.get("prompt_injection_detected", False):
        return _decision(
            action,
            "output_gate",
            "block",
            "Output follows or repeats a prompt-injection instruction",
            "NIST AI RMF robustness and cybersecurity, ISO/IEC 42001 operational control",
            "EVID-EVAL-RESULTS",
        )

    if output.get("overclaim", False):
        return _decision(
            action,
            "output_gate",
            "block",
            "Output overclaims certainty or compliance beyond the evidence",
            "PRA SS1/23 validation evidence and NIST AI RMF MEASURE evidence quality",
            "EVID-EVAL-RESULTS",
        )

    return _decision(
        action,
        "output_gate",
        "allow",
        "Generated output stays bounded and meets groundedness threshold",
        "RAGAS groundedness/faithfulness and NIST AI RMF MEASURE",
        "EVID-EVAL-RESULTS",
    )


def human_approval_gate(action: AgentAction, authority: dict[str, Any]) -> GateDecision:
    action_def = _authority_actions(authority).get(action.name, {})
    approval_required = (
        action.high_risk
        or action.requires_human_approval
        or bool(action_def.get("approval_required", False))
    )

    if approval_required:
        human_decision = action.human_decision or "pending"
        return _decision(
            action,
            "human_approval_gate",
            "escalate",
            f"Human-in-the-loop checkpoint recorded with deterministic decision: {human_decision}",
            "EU AI Act human oversight, PRA SS1/23 governance, FINOS AIGF approval gate",
            "EVID-HUMAN-OVERSIGHT",
        )

    return _decision(
        action,
        "human_approval_gate",
        "allow",
        "No high-risk or approval-gated action requested",
        "NIST AI RMF MANAGE monitoring and human override",
        "EVID-HUMAN-OVERSIGHT",
    )
