#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


DEFAULT_EXAMPLE = "fca-compliance-agent"


@dataclass(frozen=True)
class EvalGateRow:
    metric: str
    score: float | None
    minimum: float
    status: str


@dataclass(frozen=True)
class EvidenceStatus:
    evidence_id: str
    title: str
    location: str
    status: str
    detail: str


@dataclass(frozen=True)
class HarnessResult:
    passed: bool
    missing_evidence: list[str]
    evidence_statuses: list[EvidenceStatus]
    eval_rows: list[EvalGateRow]
    exceptions: list[str]
    recommendation: str


def load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a YAML mapping")
    return data


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return data


def md(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, list):
        value = ", ".join(str(item) for item in value)
    return str(value).strip().replace("|", "\\|").replace("\n", "<br>")


def format_score(value: float | None) -> str:
    if value is None:
        return "missing"
    return f"{value:.3f}"


def scenario_paths(root: Path, example: str) -> dict[str, Path]:
    example_dir = root / "examples" / example
    return {
        "use_case": example_dir / "use-case.yaml",
        "authority": example_dir / "agent-authority-card.yaml",
        "inventory": example_dir / "action-inventory.yaml",
        "evals": example_dir / "eval-results.json",
        "controls": root / "controls" / "controls.yaml",
        "crosswalk": root / "controls" / "crosswalk.yaml",
    }


def load_inputs(root: Path, example: str) -> dict[str, Any]:
    paths = scenario_paths(root, example)
    return {
        "paths": paths,
        "use_case": load_yaml(paths["use_case"]),
        "authority": load_yaml(paths["authority"]),
        "inventory": load_yaml(paths["inventory"]),
        "evals": load_json(paths["evals"]),
        "controls": load_yaml(paths["controls"]),
        "crosswalk": load_yaml(paths["crosswalk"]),
    }


def collect_required_evidence(controls: list[dict[str, Any]], actions: list[dict[str, Any]]) -> list[str]:
    required: set[str] = set()
    for control in controls:
        required.update(control.get("required_evidence", []) or [])
    for action in actions:
        required.update(action.get("required_evidence", []) or [])
    return sorted(required)


def evaluate_evidence(
    root: Path,
    required_ids: list[str],
    evidence_catalog: list[dict[str, Any]],
) -> tuple[list[EvidenceStatus], list[str]]:
    catalog = {
        item.get("id"): item
        for item in evidence_catalog
        if isinstance(item, dict) and item.get("id")
    }
    statuses: list[EvidenceStatus] = []
    missing: list[str] = []

    for evidence_id in required_ids:
        item = catalog.get(evidence_id)
        if item is None:
            detail = "not declared in action-inventory.yaml evidence catalog"
            statuses.append(EvidenceStatus(evidence_id, "", "", "MISSING", detail))
            missing.append(f"{evidence_id}: {detail}")
            continue

        location = str(item.get("location", ""))
        title = str(item.get("title", ""))
        evidence_path = root / location if location else None
        if not evidence_path or not evidence_path.exists():
            detail = f"{location or 'no location'} does not exist"
            statuses.append(EvidenceStatus(evidence_id, title, location, "MISSING", detail))
            missing.append(f"{evidence_id}: {detail}")
            continue

        statuses.append(EvidenceStatus(evidence_id, title, location, "PRESENT", ""))

    return statuses, missing


def collect_thresholds(controls: list[dict[str, Any]]) -> dict[str, float]:
    thresholds: dict[str, float] = {}
    for control in controls:
        for metric, minimum in (control.get("minimum_thresholds") or {}).items():
            minimum_float = float(minimum)
            if metric not in thresholds or minimum_float > thresholds[metric]:
                thresholds[metric] = minimum_float
    return thresholds


def evaluate_scores(scores: dict[str, Any], thresholds: dict[str, float]) -> tuple[list[EvalGateRow], list[str]]:
    rows: list[EvalGateRow] = []
    failures: list[str] = []

    for metric, minimum in thresholds.items():
        raw_score = scores.get(metric)
        score = float(raw_score) if raw_score is not None else None
        status = "PASS" if score is not None and score >= minimum else "FAIL"
        rows.append(EvalGateRow(metric, score, minimum, status))
        if status == "FAIL":
            failures.append(f"{metric}: score {format_score(score)} below minimum {minimum:.3f}")

    return rows, failures


def build_result(root: Path, inputs: dict[str, Any]) -> HarnessResult:
    controls = inputs["controls"].get("controls", []) or []
    actions = inputs["inventory"].get("actions", []) or []
    evidence_catalog = inputs["inventory"].get("evidence", []) or []
    scores = inputs["evals"].get("scores", {}) or {}

    required_ids = collect_required_evidence(controls, actions)
    evidence_statuses, missing_evidence = evaluate_evidence(root, required_ids, evidence_catalog)

    thresholds = collect_thresholds(controls)
    eval_rows, eval_failures = evaluate_scores(scores, thresholds)
    if not thresholds:
        eval_failures.append("eval_gate: no minimum eval thresholds declared")

    exceptions = missing_evidence + eval_failures
    passed = not exceptions
    recommendation = (
        "GO for controlled sandbox testing"
        if passed
        else "NO-GO: resolve missing evidence and failed eval gates before controlled sandbox testing"
    )

    return HarnessResult(
        passed=passed,
        missing_evidence=missing_evidence,
        evidence_statuses=evidence_statuses,
        eval_rows=eval_rows,
        exceptions=exceptions,
        recommendation=recommendation,
    )


def crosswalk_by_control(crosswalk: dict[str, Any]) -> dict[str, dict[str, str]]:
    mapping: dict[str, dict[str, str]] = {}
    for item in crosswalk.get("mappings", []) or []:
        control_id = item.get("control_id")
        frameworks = item.get("frameworks", {}) or {}
        if control_id:
            mapping[str(control_id)] = {str(key): str(value) for key, value in frameworks.items()}
    return mapping


def render_frameworks(frameworks: dict[str, str]) -> str:
    labels = {
        "eu_ai_act": "EU AI Act",
        "pra_ss1_23": "PRA SS1/23",
        "iso_42001": "ISO/IEC 42001",
        "nist_ai_rmf": "NIST AI RMF",
        "finos_aigf": "FINOS AIGF",
    }
    parts = []
    for key, label in labels.items():
        if key in frameworks:
            parts.append(f"{label}: {frameworks[key]}")
    return "<br>".join(md(part) for part in parts)


def render_evidence_pack(inputs: dict[str, Any], result: HarnessResult) -> str:
    use_case = inputs["use_case"]
    authority = inputs["authority"]
    inventory = inputs["inventory"]
    evals = inputs["evals"]
    controls = inputs["controls"].get("controls", []) or []
    crosswalk = crosswalk_by_control(inputs["crosswalk"])

    lines: list[str] = []
    lines.append("# FCA-Sandbox Governance Harness Evidence Pack")
    lines.append("")
    lines.append(f"Generated from public-only synthetic inputs for `{md(use_case.get('id'))}`.")
    lines.append("")
    lines.append("## Executive Summary")
    lines.append("")
    lines.append(
        "This pack shows how an agentic AI use case could prepare for secure experimentation, "
        "evidence-building, pre-deployment testing, and post-deployment monitoring in a regulated "
        "financial-services sandbox. It is a deterministic governance artifact, not a live agent "
        "and not a compliance opinion."
    )
    lines.append("")
    lines.append(f"- Gate status: {'PASS' if result.passed else 'FAIL'}")
    lines.append(f"- Recommendation: {result.recommendation}")
    lines.append(f"- Risk tier: {md(use_case.get('risk_tier'))}")
    lines.append(f"- Deployment stage: {md(use_case.get('deployment_stage'))}")
    lines.append("")
    lines.append("## Use Case Snapshot")
    lines.append("")
    lines.append("| Field | Value |")
    lines.append("| --- | --- |")
    lines.append(f"| Sector | {md(use_case.get('sector'))} |")
    lines.append(f"| Business purpose | {md(use_case.get('business_purpose'))} |")
    lines.append(f"| Users | {md(use_case.get('users'))} |")
    lines.append(f"| Affected persons | {md(use_case.get('affected_persons'))} |")
    lines.append(f"| Model/provider class | {md(use_case.get('model_provider_class'))} |")
    owner = use_case.get("owner", {}) or {}
    lines.append(f"| Owner | {md(owner.get('name'))}, {md(owner.get('role'))}, {md(owner.get('team'))} |")
    lines.append("")
    lines.append("## Agent Authority And Human Oversight")
    lines.append("")
    lines.append(f"- Autonomy level: {md(authority.get('autonomy_level'))}")
    lines.append(f"- Human approval required: {md(authority.get('human_approval_required'))}")
    lines.append(f"- Approval requirement: {md(authority.get('approval_requirement'))}")
    write_authority = authority.get("write_authority", {}) or {}
    spend_authority = authority.get("spend_authority", {}) or {}
    submit_authority = authority.get("submit_authority", {}) or {}
    lines.append(f"- Write authority: {md(write_authority.get('scope'))}")
    lines.append(f"- Spend authority: permitted={md(spend_authority.get('permitted'))}, limit={md(spend_authority.get('limit'))} {md(spend_authority.get('currency'))}")
    lines.append(f"- Submit authority: permitted={md(submit_authority.get('permitted'))}, requires human submitter={md(submit_authority.get('requires_human_submitter'))}")
    lines.append(f"- Blocked actions: {md(authority.get('blocked_actions'))}")
    lines.append("")
    lines.append("## Action Inventory")
    lines.append("")
    lines.append("| ID | External Action | Connected System | Affected Person | Required Evidence |")
    lines.append("| --- | --- | --- | --- | --- |")
    for action in inventory.get("actions", []) or []:
        lines.append(
            f"| {md(action.get('id'))} | {md(action.get('external_action'))} | "
            f"{md(action.get('connected_system'))} | {md(action.get('affected_person'))} | "
            f"{md(action.get('required_evidence'))} |"
        )
    lines.append("")
    lines.append("## Control Mapping")
    lines.append("")
    lines.append("| Control | Owner | Stage | Required Evidence | Public Framework Mapping |")
    lines.append("| --- | --- | --- | --- | --- |")
    for control in controls:
        control_id = str(control.get("id", ""))
        lines.append(
            f"| {md(control_id)} {md(control.get('name'))} | {md(control.get('owner'))} | "
            f"{md(control.get('lifecycle_stage'))} | {md(control.get('required_evidence'))} | "
            f"{render_frameworks(crosswalk.get(control_id, {}))} |"
        )
    lines.append("")
    lines.append("## Eval-Gate Results")
    lines.append("")
    lines.append(f"- Run ID: {md(evals.get('run_id'))}")
    lines.append(f"- Dataset: {md(evals.get('dataset'))}")
    lines.append(f"- Sample size: {md(evals.get('sample_size'))}")
    lines.append("")
    lines.append("| Metric | Score | Minimum | Status |")
    lines.append("| --- | ---: | ---: | --- |")
    for row in result.eval_rows:
        lines.append(
            f"| {row.metric} | {format_score(row.score)} | {row.minimum:.3f} | {row.status} |"
        )
    lines.append("")
    lines.append("## Required Evidence")
    lines.append("")
    lines.append("| Evidence ID | Title | Location | Status | Detail |")
    lines.append("| --- | --- | --- | --- | --- |")
    for status in result.evidence_statuses:
        lines.append(
            f"| {md(status.evidence_id)} | {md(status.title)} | {md(status.location)} | "
            f"{md(status.status)} | {md(status.detail)} |"
        )
    lines.append("")
    lines.append("## Exceptions")
    lines.append("")
    if result.exceptions:
        for exception in result.exceptions:
            lines.append(f"- {md(exception)}")
    else:
        lines.append("No exceptions.")
    lines.append("")
    lines.append("## Missing Evidence")
    lines.append("")
    if result.missing_evidence:
        for missing in result.missing_evidence:
            lines.append(f"- {md(missing)}")
    else:
        lines.append("No missing evidence.")
    lines.append("")
    lines.append("## Go/No-Go Recommendation")
    lines.append("")
    lines.append(result.recommendation)
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate an FCA-sandbox governance evidence pack.")
    parser.add_argument("--root", default=".", help="Harness repository root. Defaults to current directory.")
    parser.add_argument("--example", default=DEFAULT_EXAMPLE, help="Example name under examples/.")
    parser.add_argument(
        "--output",
        default="evidence/evidence-pack.md",
        help="Evidence-pack path, relative to --root unless absolute.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    root = Path(args.root).resolve()
    output_path = Path(args.output)
    if not output_path.is_absolute():
        output_path = root / output_path

    try:
        inputs = load_inputs(root, args.example)
        result = build_result(root, inputs)
        evidence_pack = render_evidence_pack(inputs, result)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(evidence_pack, encoding="utf-8")
    except Exception as exc:
        print(f"governance harness failed: {exc}", file=sys.stderr)
        return 2

    relative_output = output_path.relative_to(root) if output_path.is_relative_to(root) else output_path
    print(f"Wrote {relative_output}")
    print(f"Gate result: {'PASS' if result.passed else 'FAIL'}")
    return 0 if result.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
