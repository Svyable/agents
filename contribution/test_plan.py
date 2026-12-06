import copy
import json
import unittest
from pathlib import Path
from plan import build_plan
HERE=Path(__file__).parent

class PlanTests(unittest.TestCase):
    def setUp(self):
        self.inventory=json.loads((HERE/"repositories.json").read_text())
        self.queue=json.loads((HERE/"queue.json").read_text())
        self.packet=self.queue["packets"][0]

    def test_only_read_only_lanes_and_deterministic_order(self):
        plan=build_plan(self.inventory,self.queue)
        self.assertEqual(len(plan["lanes"]),len(self.inventory["repositories"]))
        self.assertTrue(all(not x["authorized_to_write"] and not x["authorized_to_submit"] for x in plan["lanes"]))
        self.inventory["repositories"].reverse()
        self.assertEqual(plan,build_plan(self.inventory,self.queue))

    def test_lane_limit_defers_without_dropping(self):
        plan=build_plan(self.inventory,self.queue,1)
        self.assertEqual(len(plan["lanes"]),1)
        self.assertEqual(len(plan["deferred"]),len(self.inventory["repositories"])-1)

    def test_stale_pin_blocks_target(self):
        self.packet["base_sha"]="a"*40
        plan=build_plan(self.inventory,self.queue)
        self.assertIn("base_revision_mismatch",[x["reason"] for x in plan["blocked"]])
        self.assertNotIn(self.packet["target"],[x["target"] for x in plan["lanes"]])

    def test_missing_inventory_blocks_packet(self):
        self.inventory["repositories"]=[r for r in self.inventory["repositories"] if r["target"]!=self.packet["target"]]
        self.assertIn("not_in_public_inventory",[x["reason"] for x in build_plan(self.inventory,self.queue)["blocked"]])

    def qualify(self):
        self.packet["state"]="ready"
        self.packet["policy"]["status"]="read"
        self.packet["license"]={"status":"verified","evidence":["https://example.org/license"]}
        self.packet["baseline"]={"status":"passed","commands":["test"],"evidence":["https://example.org/ci"]}

    def test_ready_is_priority_not_authorization(self):
        self.qualify()
        plan=build_plan(self.inventory,self.queue,1)
        self.assertEqual(plan["lanes"][0]["kind"],"review-ready-packet")
        self.assertFalse(plan["lanes"][0]["authorized_to_write"])

    def test_active_reservation_blocks_repository(self):
        self.qualify()
        self.packet.update(state="claimed",owner="agent-a")
        plan=build_plan(self.inventory,self.queue)
        self.assertIn("active_reservation",[x["reason"] for x in plan["blocked"]])
        self.assertNotIn(self.packet["target"],[x["target"] for x in plan["lanes"]])

    def test_private_and_duplicate_inventory_fail_closed(self):
        self.inventory["repositories"][0]["visibility"]="private"
        with self.assertRaises(ValueError): build_plan(self.inventory,self.queue)
        self.inventory["repositories"][0]["visibility"]="public"
        self.inventory["repositories"].append(copy.deepcopy(self.inventory["repositories"][0]))
        with self.assertRaises(ValueError): build_plan(self.inventory,self.queue)

    def test_invalid_queue_and_limits(self):
        with self.assertRaises(ValueError): build_plan(self.inventory,self.queue,0)
        self.packet["state"]="unknown"
        with self.assertRaises(ValueError): build_plan(self.inventory,self.queue)

if __name__=="__main__":
    unittest.main()
