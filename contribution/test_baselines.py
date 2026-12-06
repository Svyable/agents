"""Check the static pilot's scope; not a YAML parser or a runner."""
import json
from pathlib import Path
import re
import unittest

ROOT=Path(__file__).resolve().parents[1]
class BaselineContractTests(unittest.TestCase):
    def setUp(self):
        self.workflow=(ROOT/".github/workflows/pinned-baselines.yml").read_text()
        self.inventory=json.loads((ROOT/"contribution/repositories.json").read_text())
        self.evidence=json.loads((ROOT/"contribution/baselines/native-ci.json").read_text())

    def test_only_manual_main_dispatch(self):
        self.assertIn("on:\n  workflow_dispatch:\npermissions:",self.workflow)
        self.assertIn("if: github.ref == 'refs/heads/main'",self.workflow)
        self.assertNotIn("pull_request",self.workflow)
        self.assertNotIn("schedule:",self.workflow)
        self.assertNotIn("inputs:",self.workflow)

    def test_static_matrix_matches_public_inventory_pins(self):
        actual=re.findall(r"^          - target: ([^\n]+)\n            revision: ([a-f0-9]{40})$",self.workflow,re.M)
        expected=[(r["target"],r["base_sha"]) for r in self.inventory["repositories"]]
        self.assertEqual(sorted(actual),sorted(expected))
        self.assertEqual(len(actual),3)

    def test_all_test_containers_have_no_network_or_host_mount(self):
        commands=[l.strip() for l in self.workflow.splitlines() if l.strip().startswith("docker run ")]
        self.assertEqual(len(commands),3)
        for command in commands:
            self.assertIn("--network none",command)
            self.assertIn("--pids-limit=512",command)
            self.assertIn("--memory=5g",command)
            self.assertIn("--cpus=2",command)
            for prohibited in ("--privileged","--volume","--mount"," -v ","--env","--network host","--ipc=host"):
                self.assertNotIn(prohibited,command)

    def test_checkout_and_build_context_boundaries(self):
        self.assertEqual(self.workflow.count("persist-credentials: false"),2)
        self.assertIn("git -C target archive",self.workflow)
        self.assertIn('test "$(git -C target rev-parse HEAD)" = "$EXPECTED_REVISION"',self.workflow)
        self.assertNotIn("secrets.",self.workflow)
        self.assertIn("contents: read",self.workflow)
        self.assertIn("max-parallel: 3",self.workflow)
        self.assertIn("timeout-minutes: 25",self.workflow)

    def test_native_observations_are_not_central_execution(self):
        self.assertEqual(self.evidence["central_replay_status"],"not_run")
        expected={(r["target"],r["base_sha"]) for r in self.inventory["repositories"]}
        self.assertEqual({(r["target"],r["revision"]) for r in self.evidence["repositories"]},expected)
        for row in self.evidence["repositories"]:
            self.assertTrue(row["runs"])
            self.assertTrue(all(type(run["id"]) is int and run["id"]>0 and run["conclusion"]=="success" for run in row["runs"]))

    def test_dockerfiles_keep_dependency_pins(self):
        directory=ROOT/"contribution/baselines"
        node=(directory/"node.Dockerfile").read_text()
        python=(directory/"python.Dockerfile").read_text()
        self.assertIn("playwright:v1.65.2-noble",node)
        self.assertIn("playwright@1.65.2",node)
        self.assertIn("python:3.13-bookworm",python)
        self.assertIn("playwright==1.65.3",python)

if __name__=="__main__":
    unittest.main()
