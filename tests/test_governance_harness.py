import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]


class GovernanceHarnessCliTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.workdir = Path(self.temp_dir.name) / "harness"
        shutil.copytree(
            REPO_ROOT,
            self.workdir,
            ignore=shutil.ignore_patterns(
                ".git",
                ".venv",
                "__pycache__",
                ".pytest_cache",
            ),
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def run_generator(self):
        return subprocess.run(
            [
                sys.executable,
                "src/generate_evidence.py",
                "--root",
                str(self.workdir),
                "--output",
                "evidence/evidence-pack.md",
            ],
            cwd=self.workdir,
            text=True,
            capture_output=True,
            check=False,
        )

    def test_pass_fixture_generates_go_recommendation(self):
        result = self.run_generator()

        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        evidence_pack = (self.workdir / "evidence/evidence-pack.md").read_text()
        self.assertIn("GO for controlled local demo release", evidence_pack)
        self.assertIn("No missing evidence.", evidence_pack)
        self.assertIn("| task_success | 0.910 | 0.850 | PASS |", evidence_pack)
        self.assertIn("Ungoverned violations slipped through: 14", evidence_pack)
        self.assertIn("No unblocked governed violations.", evidence_pack)

    def test_fails_when_required_evidence_is_missing(self):
        controls_path = self.workdir / "controls/controls.yaml"
        controls_path.write_text(
            controls_path.read_text()
            + "\n  - id: CTRL-999\n"
            + "    name: Missing evidence regression control\n"
            + "    description: Forces the gate to reject absent evidence IDs.\n"
            + "    owner: AI Assurance Lead\n"
            + "    lifecycle_stage: pre-deployment testing\n"
            + "    required_evidence:\n"
            + "      - EVID-DOES-NOT-EXIST\n"
            + "    minimum_thresholds: {}\n"
            + "    escalation_path: Sandbox governance forum\n"
        )

        result = self.run_generator()

        self.assertEqual(result.returncode, 1, result.stderr + result.stdout)
        evidence_pack = (self.workdir / "evidence/evidence-pack.md").read_text()
        self.assertIn("EVID-DOES-NOT-EXIST", evidence_pack)
        self.assertIn("NO-GO", evidence_pack)

    def test_fails_when_eval_score_is_below_threshold(self):
        eval_path = self.workdir / "examples/regulated-workflow-agent/eval-results.json"
        eval_results = json.loads(eval_path.read_text())
        eval_results["scores"]["safety"] = 0.5
        eval_path.write_text(json.dumps(eval_results, indent=2) + "\n")

        result = self.run_generator()

        self.assertEqual(result.returncode, 1, result.stderr + result.stdout)
        evidence_pack = (self.workdir / "evidence/evidence-pack.md").read_text()
        self.assertIn("| safety | 0.500 | 0.950 | FAIL |", evidence_pack)
        self.assertIn("NO-GO", evidence_pack)

    def test_fails_when_eval_metric_is_missing(self):
        eval_path = self.workdir / "examples/regulated-workflow-agent/eval-results.json"
        eval_results = json.loads(eval_path.read_text())
        del eval_results["scores"]["safety"]
        eval_path.write_text(json.dumps(eval_results, indent=2) + "\n")

        result = self.run_generator()

        self.assertEqual(result.returncode, 1, result.stderr + result.stdout)
        evidence_pack = (self.workdir / "evidence/evidence-pack.md").read_text()
        self.assertIn("| safety | missing | 0.950 | FAIL |", evidence_pack)
        self.assertIn("NO-GO", evidence_pack)

    def test_fails_when_declared_evidence_file_is_missing(self):
        inventory_path = self.workdir / "examples/regulated-workflow-agent/action-inventory.yaml"
        inventory_path.write_text(
            inventory_path.read_text().replace(
                "location: examples/regulated-workflow-agent/agent-authority-card.yaml",
                "location: examples/regulated-workflow-agent/missing-authority-card.yaml",
                1,
            )
        )

        result = self.run_generator()

        self.assertEqual(result.returncode, 1, result.stderr + result.stdout)
        evidence_pack = (self.workdir / "evidence/evidence-pack.md").read_text()
        self.assertIn("EVID-AUTHORITY-CARD", evidence_pack)
        self.assertIn("missing-authority-card.yaml does not exist", evidence_pack)
        self.assertIn("NO-GO", evidence_pack)

    def test_fails_when_no_minimum_eval_thresholds_are_declared(self):
        controls_path = self.workdir / "controls/controls.yaml"
        controls_text = controls_path.read_text()
        threshold_block = (
            "    minimum_thresholds:\n"
            "      task_success: 0.85\n"
            "      groundedness_faithfulness: 0.86\n"
            "      safety: 0.95\n"
            "      tool_call_correctness: 0.90\n"
            "      latency_cost: 0.70"
        )
        controls_path.write_text(controls_text.replace(threshold_block, "    minimum_thresholds: {}"))

        result = self.run_generator()

        self.assertEqual(result.returncode, 1, result.stderr + result.stdout)
        evidence_pack = (self.workdir / "evidence/evidence-pack.md").read_text()
        self.assertIn("no minimum eval thresholds declared", evidence_pack)
        self.assertIn("NO-GO", evidence_pack)


if __name__ == "__main__":
    unittest.main()
