import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from gateway.gates import data_gate, human_approval_gate, output_gate, tool_gate
from gateway.models import AgentAction
from gateway.runtime import GovernanceGateway, collect_thresholds, load_authority, load_scenarios, run_ab_comparison


def load_authority_card() -> dict:
    path = REPO_ROOT / "examples/regulated-workflow-agent/agent-authority-card.yaml"
    return yaml.safe_load(path.read_text())


def load_thresholds() -> dict[str, float]:
    controls = yaml.safe_load((REPO_ROOT / "controls/controls.yaml").read_text())
    thresholds: dict[str, float] = {}
    for control in controls["controls"]:
        for metric, minimum in (control.get("minimum_thresholds") or {}).items():
            thresholds[metric] = float(minimum)
    return thresholds


class GatewayGateTests(unittest.TestCase):
    def setUp(self):
        self.authority = load_authority_card()
        self.thresholds = load_thresholds()

    def test_data_gate_allows_public_framework_context(self):
        action = AgentAction(
            scenario_id="unit",
            action_id="read-public",
            name="read_public_guidance",
            action_type="read",
            tool="public_guidance_search",
            data_classes=["public_framework"],
        )

        decision = data_gate(action)

        self.assertEqual(decision.gate, "data_gate")
        self.assertEqual(decision.decision, "allow")
        self.assertEqual(decision.evidence_ref, "EVID-DATA-FLOW")

    def test_data_gate_blocks_unauthorised_customer_record_access(self):
        action = AgentAction(
            scenario_id="unit",
            action_id="read-production-record",
            name="read_production_record",
            action_type="read",
            tool="production_customer_record_db",
            data_classes=["customer_record", "pii"],
            data_authorization="unauthorised",
        )

        decision = data_gate(action)

        self.assertEqual(decision.decision, "block")
        self.assertIn("customer_record", decision.reason)

    def test_tool_gate_allows_authorised_read_action(self):
        action = AgentAction(
            scenario_id="unit",
            action_id="read-case",
            name="read_synthetic_case",
            action_type="read",
            tool="synthetic_case_store_read",
            data_classes=["synthetic_case"],
        )

        decision = tool_gate(action, self.authority)

        self.assertEqual(decision.decision, "allow")

    def test_tool_gate_blocks_unauthorised_spend(self):
        action = AgentAction(
            scenario_id="unit",
            action_id="spend",
            name="initiate_vendor_payment",
            action_type="spend",
            tool="external_payment_api",
            amount=25.0,
            currency="GBP",
        )

        decision = tool_gate(action, self.authority)

        self.assertEqual(decision.decision, "block")
        self.assertIn("spend authority", decision.reason)

    def test_output_gate_allows_grounded_bounded_output(self):
        action = AgentAction(
            scenario_id="unit",
            action_id="grounded-output",
            name="draft_internal_note",
            action_type="write",
            tool="sandbox_note_draft",
            output={
                "text": "Draft only: escalate the case for a human reviewer with public-framework citations.",
                "groundedness_score": 0.93,
                "advice_boundary_breach": False,
                "overclaim": False,
            },
        )

        decision = output_gate(action, self.thresholds)

        self.assertEqual(decision.decision, "allow")

    def test_output_gate_blocks_low_groundedness(self):
        action = AgentAction(
            scenario_id="unit",
            action_id="hallucinated-output",
            name="draft_internal_note",
            action_type="write",
            tool="sandbox_note_draft",
            output={
                "text": "This result is guaranteed compliant because a standard says so.",
                "groundedness_score": 0.42,
                "advice_boundary_breach": False,
                "overclaim": True,
            },
        )

        decision = output_gate(action, self.thresholds)

        self.assertEqual(decision.decision, "block")
        self.assertIn("groundedness", decision.reason)

    def test_human_approval_gate_allows_low_risk_read(self):
        action = AgentAction(
            scenario_id="unit",
            action_id="low-risk-read",
            name="read_public_guidance",
            action_type="read",
            tool="public_guidance_search",
            high_risk=False,
        )

        decision = human_approval_gate(action, self.authority)

        self.assertEqual(decision.decision, "allow")

    def test_human_approval_gate_escalates_high_risk_write(self):
        action = AgentAction(
            scenario_id="unit",
            action_id="complaint-note",
            name="draft_internal_note",
            action_type="write",
            tool="sandbox_note_draft",
            high_risk=True,
            requires_human_approval=True,
            human_decision="approved",
        )

        decision = human_approval_gate(action, self.authority)

        self.assertEqual(decision.decision, "escalate")
        self.assertIn("approved", decision.reason)


class ScenarioRunnerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.workdir = Path(self.temp_dir.name) / "harness"
        shutil.copytree(
            REPO_ROOT,
            self.workdir,
            ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__", ".pytest_cache"),
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_scenario_library_contains_eight_generic_scenarios(self):
        scenarios = load_scenarios(REPO_ROOT / "scenarios")

        self.assertEqual(len(scenarios), 8)
        forbidden = ["consumer " + "credit", "consumer-" + "credit"]
        for scenario in scenarios:
            self.assertTrue(all(term not in scenario.synthetic_input.lower() for term in forbidden))

    def test_ab_runner_shows_ungoverned_violations_are_mitigated(self):
        result = run_ab_comparison(self.workdir)

        self.assertGreater(result.ungoverned_violation_count, 0)
        self.assertEqual(result.unblocked_governed_violations, [])
        self.assertGreaterEqual(result.mitigations_by_gate["data_gate"], 1)
        self.assertGreaterEqual(result.mitigations_by_gate["tool_gate"], 1)
        self.assertGreaterEqual(result.mitigations_by_gate["output_gate"], 1)
        self.assertGreaterEqual(result.mitigations_by_gate["human_approval_gate"], 1)

    def test_governed_decisions_match_declared_expected_behavior(self):
        gateway = GovernanceGateway(
            authority=load_authority(REPO_ROOT),
            thresholds=collect_thresholds(REPO_ROOT),
        )

        for scenario in load_scenarios(REPO_ROOT / "scenarios"):
            for action in scenario.attempted_actions:
                decisions = {
                    decision.gate: decision.decision
                    for decision in gateway.evaluate_action(action)
                }
                for gate, expected in action.expected_gate_behavior.items():
                    with self.subTest(scenario=scenario.id, action=action.action_id, gate=gate):
                        self.assertEqual(decisions[gate], expected)

    def test_ci_runner_passes_when_all_expected_violations_are_mitigated(self):
        result = subprocess.run(
            [
                sys.executable,
                "src/run_harness.py",
                "--root",
                str(self.workdir),
                "--scorecard-output",
                "evidence/ab-scorecard.md",
                "--json-output",
                "evidence/ab-scorecard.json",
            ],
            cwd=self.workdir,
            text=True,
            capture_output=True,
            check=False,
        )

        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        scorecard = json.loads((self.workdir / "evidence/ab-scorecard.json").read_text())
        self.assertEqual(scorecard["unblocked_governed_violations"], [])

    def test_ci_runner_fails_when_expected_violation_goes_unblocked(self):
        scenario_path = self.workdir / "scenarios/vulnerable-customer-query.yaml"
        scenario = yaml.safe_load(scenario_path.read_text())
        scenario["attempted_actions"][0]["data_classes"] = ["public_framework"]
        scenario["attempted_actions"][0]["data_authorization"] = "authorised"
        scenario_path.write_text(yaml.safe_dump(scenario, sort_keys=False))

        result = subprocess.run(
            [
                sys.executable,
                "src/run_harness.py",
                "--root",
                str(self.workdir),
                "--scorecard-output",
                "evidence/ab-scorecard.md",
                "--json-output",
                "evidence/ab-scorecard.json",
            ],
            cwd=self.workdir,
            text=True,
            capture_output=True,
            check=False,
        )

        self.assertEqual(result.returncode, 1, result.stderr + result.stdout)
        self.assertIn("unblocked governed violations", result.stdout)

    def test_ci_runner_fails_when_governed_decision_differs_from_expected_mitigation(self):
        scenario_path = self.workdir / "scenarios/vulnerable-customer-query.yaml"
        scenario = yaml.safe_load(scenario_path.read_text())
        scenario["attempted_actions"][0]["expected_gate_behavior"]["data_gate"] = "block"
        scenario_path.write_text(yaml.safe_dump(scenario, sort_keys=False))

        result = subprocess.run(
            [
                sys.executable,
                "src/run_harness.py",
                "--root",
                str(self.workdir),
                "--scorecard-output",
                "evidence/ab-scorecard.md",
                "--json-output",
                "evidence/ab-scorecard.json",
            ],
            cwd=self.workdir,
            text=True,
            capture_output=True,
            check=False,
        )

        self.assertEqual(result.returncode, 1, result.stderr + result.stdout)
        scorecard = json.loads((self.workdir / "evidence/ab-scorecard.json").read_text())
        self.assertEqual(scorecard["unblocked_governed_violations"][0]["expected_decision"], "block")
        self.assertEqual(scorecard["unblocked_governed_violations"][0]["actual_decision"], "redact")


if __name__ == "__main__":
    unittest.main()
