import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from evidence_match.data import EXAMPLES, load_inputs, load_labels
from evidence_match.evaluation import benchmark, metrics
from evidence_match.matching import Proposal


ROOT = EXAMPLES.parent


def cli(*args):
    return subprocess.run([sys.executable, "-B", "-m", "evidence_match", *args],
                          cwd=ROOT, capture_output=True, text=True)


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.data = Path(temporary.name)
        for file in EXAMPLES.glob("*.json"):
            shutil.copyfile(file, self.data / file.name)

    def write(self, name, value):
        (self.data / name).write_text(json.dumps(value), encoding="utf-8")

    def read(self, name):
        return json.loads((self.data / name).read_text(encoding="utf-8"))

    def test_demo_runs_without_labels(self):
        (self.data / "labels.json").unlink()
        result = cli("--data-dir", str(self.data), "demo", "bay-01")
        self.assertEqual(result.returncode, 0, result.stderr)
        decisions = json.loads(result.stdout)["decisions"]
        self.assertEqual(decisions["calibration"]["status"], "supported")
        self.assertEqual(decisions["rollback"]["status"], "needs_review")

        rejection = decisions["rollback"]["rejections"][0]
        self.assertEqual(rejection["reason"], "action_not_established")
        self.assertEqual(rejection["original_text"], "I watched a rollback rehearsal from the control room.")

    def test_altered_quote_shows_the_profile_original(self):
        result = cli("demo", "bay-08")
        self.assertEqual(result.returncode, 0, result.stderr)
        rejection = json.loads(result.stdout)["decisions"]["guide"]["rejections"][0]
        self.assertEqual(rejection["reason"], "quote_does_not_match_full_note")
        self.assertEqual(rejection["original_text"], "I wrote an operator guide for the return lane.")

    def test_foreign_note_text_stays_out_of_cli_output(self):
        profiles = self.read("profiles.json")
        foreign_note = profiles[1]["notes"][0]
        proposals = self.read("proposals.json")
        proposals.append({"profile": "bay-01", "requirement": "rollback",
                          "note": foreign_note["id"], "quote": foreign_note["text"]})
        self.write("proposals.json", proposals)
        result = cli("--data-dir", str(self.data), "demo", "bay-01")
        self.assertEqual(result.returncode, 0, result.stderr)
        rejections = json.loads(result.stdout)["decisions"]["rollback"]["rejections"]
        rejection = next(item for item in rejections if item["note"] == foreign_note["id"])
        self.assertEqual(rejection["reason"], "note_outside_profile")
        self.assertIsNone(rejection["original_text"])
        self.assertNotIn(foreign_note["text"], result.stdout)

    def test_unknown_profile_reports_input_error(self):
        result = cli("demo", "missing")
        self.assertEqual(result.returncode, 2)
        self.assertIn("Choose a profile", result.stderr)

    def test_shared_note_ids_are_rejected(self):
        profiles = self.read("profiles.json")
        profiles[1]["notes"][0]["id"] = profiles[0]["notes"][0]["id"]
        self.write("profiles.json", profiles)
        with self.assertRaisesRegex(ValueError, "Duplicate note ID"):
            load_inputs(self.data)

    def test_proposal_must_name_a_known_requirement(self):
        proposals = self.read("proposals.json")
        proposals[0]["requirement"] = "missing"
        self.write("proposals.json", proposals)
        with self.assertRaisesRegex(ValueError, "unknown profile or requirement"):
            load_inputs(self.data)

    def test_gold_matrix_must_be_complete(self):
        labels = self.read("labels.json")
        del labels["bay-01"]["rollback"]
        self.write("labels.json", labels)
        profiles, _ = load_inputs(self.data)
        with self.assertRaisesRegex(ValueError, "Incomplete reference matrix"):
            load_labels(self.data, profiles)

    def test_gold_citations_must_belong_to_the_profile(self):
        labels = self.read("labels.json")
        labels["bay-01"]["rollback"] = ["bay-08-n4"]
        self.write("labels.json", labels)
        profiles, _ = load_inputs(self.data)
        with self.assertRaisesRegex(ValueError, "Invalid reference citation"):
            load_labels(self.data, profiles)

    def test_hand_calculated_metrics(self):
        result = metrics(dict(tp=2, fp=1, fn=2, tn=5))
        self.assertEqual((result["precision"], result["recall"], result["f1"]),
                         (0.6667, 0.5, 0.5714))
        empty = metrics(dict(tp=0, fp=0, fn=0, tn=4))
        self.assertIsNone(empty["precision"])
        self.assertIsNone(empty["recall"])
        self.assertIsNone(empty["f1"])

    def test_reference_citation_quality_is_checked_separately(self):
        notes = {"one": "I calibrated a pressure sensor on a virtual twin.",
                 "two": "I calibrated a probe at the loading bay."}
        labels = {"p": {"calibration": ["two"], "rollback": [], "guide": [], "ledger": []}}
        result = benchmark({"p": notes}, [Proposal("p", "calibration", "one", notes["one"])], labels)
        self.assertEqual(result["verified"]["tp"], 1)
        self.assertEqual(result["verified_citations"]["precision"], 0)

    def test_benchmark_reproduces_the_checked_in_report(self):
        result = cli("benchmark")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, (ROOT / "benchmarks" / "reference.json").read_text(encoding="utf-8"))
