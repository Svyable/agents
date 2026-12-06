import json
from pathlib import Path
import unittest
from upstream import validate_targets

class UpstreamTests(unittest.TestCase):
    def setUp(self):
        self.data=json.loads(Path(__file__).with_name("upstream-targets.json").read_text())
        self.row=self.data["targets"][0]

    def test_real_registry(self):
        self.assertEqual(validate_targets(self.data),{"targets":6,"research":3,"watch_existing":3,"authorized_submissions":0,"baselines_run":0})

    def test_existing_pr_cannot_be_research_lane(self):
        self.row["disposition"]="research"
        with self.assertRaises(ValueError): validate_targets(self.data)

    def test_assigned_issue_cannot_be_research_lane(self):
        row=next(r for r in self.data["targets"] if r["disposition"]=="research")
        row["issue"]["assignees"]=1
        with self.assertRaises(ValueError): validate_targets(self.data)

    def test_no_execution_or_submission_claims(self):
        for key,value in (("baseline","passed"),("authorized_to_submit",True)):
            old=self.row[key]
            self.row[key]=value
            with self.assertRaises(ValueError): validate_targets(self.data)
            self.row[key]=old

    def test_duplicate_or_unpinned_target_fails(self):
        self.data["targets"].append(self.row.copy())
        with self.assertRaises(ValueError): validate_targets(self.data)
        self.data["targets"].pop()
        self.row["revision"]="main"
        with self.assertRaises(ValueError): validate_targets(self.data)

    def test_issue_and_duplicate_search_scope(self):
        self.row["duplicate_check"]["query"]="is:pr is:open"
        with self.assertRaises(ValueError): validate_targets(self.data)

    def test_future_revision_rejected(self):
        self.row["revision_date"]="2099-01-01"
        with self.assertRaises(ValueError): validate_targets(self.data)

if __name__=="__main__":
    unittest.main()
