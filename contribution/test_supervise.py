import unittest
from supervise import run_lane,run_rehearsal,verify_fixture

class SupervisorTests(unittest.TestCase):
    def test_retry_only_explicit_retryable_failure(self):
        calls=[]
        def invoke(mode,attempt):
            calls.append(attempt)
            return "retryable" if attempt==1 else "passed"
        self.assertEqual(run_lane("transient",invoke,2)["status"],"passed")
        self.assertEqual(calls,[1,2])

    def test_ambiguous_or_permanent_outcomes_never_retry(self):
        for outcome in ("timed_out","failed","launch_failed","invalid_evidence"):
            with self.subTest(outcome=outcome):
                calls=[]
                def invoke(mode,attempt):
                    calls.append(attempt)
                    return outcome
                self.assertEqual(run_lane("pass",invoke,3)["status"],outcome)
                self.assertEqual(calls,[1])

    def test_retry_budget_exhausted(self):
        result=run_lane("exhausted",lambda m,a:"retryable",2)
        self.assertEqual(result["status"],"retry_exhausted")
        self.assertEqual(len(result["attempts"]),2)

    def test_real_subprocesses_and_cleanup(self):
        report=run_rehearsal(("pass","transient","permanent"),workers=2)
        self.assertEqual([r["status"] for r in report["results"]],["passed","passed","failed"])
        self.assertEqual(report["attempts_started"],4)
        self.assertLessEqual(report["peak_in_flight_attempts"],2)
        self.assertTrue(report["temporary_root_removed"])

    def test_invalid_budgets_rejected_before_launch(self):
        for options in ({"workers":0},{"workers":11},{"timeout":0},{"timeout":float("nan")},{"max_attempts":4},{"modes":["arbitrary command"]}):
            with self.subTest(options=options),self.assertRaises(ValueError):
                run_rehearsal(**options)

    def test_incomplete_fixture_report_cannot_pass(self):
        with self.assertRaises(RuntimeError):
            verify_fixture({"results":[],"attempts_started":0,"temporary_root_removed":True})

if __name__=="__main__":
    unittest.main()
