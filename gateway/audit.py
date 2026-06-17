from __future__ import annotations

import json
from pathlib import Path

from gateway.models import GateDecision


class AuditTrail:
    def __init__(self, jsonl_path: Path, markdown_path: Path) -> None:
        self.jsonl_path = jsonl_path
        self.markdown_path = markdown_path
        self.records: list[GateDecision] = []
        self.jsonl_path.parent.mkdir(parents=True, exist_ok=True)
        self.markdown_path.parent.mkdir(parents=True, exist_ok=True)
        self.jsonl_path.write_text("", encoding="utf-8")

    def append(self, decision: GateDecision) -> None:
        self.records.append(decision)
        with self.jsonl_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(decision.as_dict(), sort_keys=True) + "\n")

    def write_markdown(self) -> None:
        lines = [
            "# Gateway Decision Records",
            "",
            "Deterministic audit trail for the governed scenario run.",
            "",
            "| Scenario | Action | Gate | Decision | Reason | Evidence |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
        for record in self.records:
            lines.append(
                "| "
                + " | ".join(
                    [
                        _md(record.scenario_id),
                        _md(record.action_id),
                        _md(record.gate),
                        _md(record.decision),
                        _md(record.reason),
                        _md(record.evidence_ref),
                    ]
                )
                + " |"
            )
        lines.append("")
        self.markdown_path.write_text("\n".join(lines), encoding="utf-8")


def _md(value: str) -> str:
    return str(value).replace("|", "\\|").replace("\n", "<br>")
