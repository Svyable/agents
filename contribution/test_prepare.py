import copy
import json
from pathlib import Path
import unittest
from prepare import build_environments
from rehearse import rehearse

HERE=Path(__file__).parent

class EnvironmentTests(unittest.TestCase):
    def setUp(self):
        self.inventory,self.queue,self.recipes=(json.loads((HERE/n).read_text()) for n in ("repositories.json","queue.json","environments.json"))

    def test_dry_run_unique_paths_and_no_authority(self):
        report=build_environments(self.inventory,self.queue,self.recipes)
        self.assertEqual(len(report["lanes"]),3)
        self.assertFalse(report["authorized_to_execute"])
        self.assertFalse(report["authorized_to_submit"])
        paths=[v for lane in report["lanes"] for v in lane["directories"].values()]
        self.assertEqual(len(paths),len(set(paths)))
        self.assertTrue(all(lane["execution_status"]=="not_run" for lane in report["lanes"]))

    def test_recipe_stale_and_duplicate_fail_closed(self):
        original=copy.deepcopy(self.recipes)
        self.recipes["recipes"][0]["base_sha"]="a"*40
        with self.assertRaises(ValueError): build_environments(self.inventory,self.queue,self.recipes)
        original["recipes"].append(copy.deepcopy(original["recipes"][0]))
        with self.assertRaises(ValueError): build_environments(self.inventory,self.queue,original)

    def test_missing_recipe_blocks(self):
        self.recipes["recipes"].pop()
        report=build_environments(self.inventory,self.queue,self.recipes)
        self.assertEqual(len(report["lanes"]),2)
        self.assertIn("missing_environment_recipe",[x["reason"] for x in report["blocked"]])

    def test_wrong_workflow_and_fabricated_execution_rejected(self):
        original=copy.deepcopy(self.recipes)
        self.recipes["recipes"][0]["workflow"]="other.yml"
        with self.assertRaises(ValueError): build_environments(self.inventory,self.queue,self.recipes)
        original["recipes"][0]["execution_status"]="passed"
        with self.assertRaises(ValueError): build_environments(self.inventory,self.queue,original)

    def test_commands_are_data_not_shell_strings(self):
        self.recipes["recipes"][0]["checks"]=["echo unsafe"]
        with self.assertRaises(ValueError): build_environments(self.inventory,self.queue,self.recipes)

    def test_synthetic_worktree_isolation(self):
        result=rehearse(2)
        self.assertEqual(result["lanes_completed"],2)
        self.assertTrue(result["source_unchanged"] and result["markers_isolated"] and result["worktrees_removed"])
        self.assertEqual(result["target_repository_tests_run"],0)

    def test_rehearsal_bound(self):
        for count in (0,21):
            with self.assertRaises(ValueError): rehearse(count)

if __name__=="__main__":
    unittest.main()
