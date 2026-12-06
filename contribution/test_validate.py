import copy
import json
import unittest
from pathlib import Path
from validate import validate

class ReadinessTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path(__file__).with_name("queue.json").read_text())
        self.packet = self.data["packets"][0]

    def qualified(self):
        self.packet.update(state="claimed", owner="agent-a")
        self.packet["policy"]["status"] = "read"
        self.packet["license"] = {"status": "verified", "evidence": ["https://example.org/license"]}
        self.packet["baseline"] = {"status": "passed", "commands": ["test"], "evidence": ["https://example.org/ci"]}

    def test_research_can_have_unknowns(self):
        self.assertEqual(validate(self.data), [])

    def test_ready_requires_verified_policy_license_baseline(self):
        self.packet["state"] = "ready"
        errors = validate(self.data)
        for word in ("policy", "license", "baseline"):
            self.assertTrue(any(word in error for error in errors))

    def test_active_claim_requires_owner(self):
        self.qualified()
        self.packet["owner"] = None
        self.assertTrue(any("owner" in e for e in validate(self.data)))

    def test_overlap_in_same_repository(self):
        self.qualified()
        other = copy.deepcopy(self.packet)
        other.update(id="second", owner="agent-b", write_paths=["tests"])
        self.data["packets"].append(other)
        self.assertTrue(any("overlapping" in e for e in validate(self.data)))
        other["target"] = "Svyable/other"
        self.assertEqual(validate(self.data), [])

    def test_nonoverlapping_reservations(self):
        self.qualified()
        other = copy.deepcopy(self.packet)
        other.update(id="second", owner="agent-b", write_paths=["src/other.js"])
        self.data["packets"].append(other)
        self.assertEqual(validate(self.data), [])

    def test_validated_requires_test_evidence(self):
        self.qualified()
        self.packet["state"] = "validated"
        self.assertTrue(any("passing evidence" in e for e in validate(self.data)))
        self.packet["validation"] = {"status": "passed", "commands": ["test"], "evidence": ["https://example.org/test"]}
        self.assertEqual(validate(self.data), [])

    def test_path_traversal_and_wildcard(self):
        for path in ("../outside", "tests/*", "/tmp", "tests//file"):
            self.packet["write_paths"] = [path]
            self.assertTrue(any("write paths" in e for e in validate(self.data)))

    def test_duplicate_ids_and_bad_links(self):
        self.packet["sources"] = ["http://example.org"]
        self.data["packets"].append(copy.deepcopy(self.packet))
        errors = validate(self.data)
        self.assertTrue(any("duplicate id" in e for e in errors))
        self.assertTrue(any("HTTPS" in e for e in errors))

    def test_malformed_states_and_records(self):
        self.packet["state"] = []
        self.packet["baseline"] = None
        self.assertTrue(validate(self.data))

if __name__ == "__main__":
    unittest.main()
