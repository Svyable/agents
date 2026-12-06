import copy
from pathlib import Path
import tempfile
import unittest

from evidence import (make_receipt, check_receipt, verify_receipt, expected_report,
                      digest, read_receipt, MAX_BYTES)

class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.producer={"revision":"a"*40,"run_id":"123","run_attempt":"1","job":"validate"}
        self.verifier={**self.producer,"job":"verify-evidence"}
        self.receipt=make_receipt(self.producer,10,expected_report(10))

    def test_replay_executes_once_and_binds_result(self):
        calls=[]
        def replay(n):
            calls.append(n)
            return expected_report(n)
        result=verify_receipt(self.receipt,self.verifier,10,replay)
        self.assertEqual(calls,[10])
        self.assertTrue(result["matches"])
        self.assertEqual(result["receipt_sha256"],self.receipt["sha256"])

    def test_reject_self_verification(self):
        with self.assertRaises(ValueError):
            check_receipt(self.receipt,self.producer,10)

    def test_reject_stale_revision_run_or_attempt(self):
        for key,value in (("revision","b"*40),("run_id","124"),("run_attempt","2")):
            with self.subTest(key=key),self.assertRaises(ValueError):
                check_receipt(self.receipt,{**self.verifier,key:value},10)

    def test_reject_wrong_lane_count(self):
        with self.assertRaises(ValueError):
            check_receipt(self.receipt,self.verifier,9)

    def test_detect_tamper(self):
        self.receipt["payload"]["report"]["lanes_completed"]=20
        with self.assertRaisesRegex(ValueError,"digest"):
            check_receipt(self.receipt,self.verifier,10)

    def test_recomputed_digest_does_not_make_false_claim_valid(self):
        self.receipt["payload"]["report"]["source_unchanged"]=False
        self.receipt["sha256"]=digest(self.receipt["payload"])
        with self.assertRaises(ValueError):
            check_receipt(self.receipt,self.verifier,10)

    def test_replay_mismatch_fails(self):
        def replay(n):
            return {**expected_report(n),"worktrees_removed":False}
        with self.assertRaisesRegex(ValueError,"replay differs"):
            verify_receipt(self.receipt,self.verifier,10,replay)

    def test_bad_receipt_does_not_execute_replay(self):
        self.receipt["sha256"]="wrong"
        def forbidden(n):
            self.fail("replay should not start for rejected receipt")
        with self.assertRaises(ValueError):
            verify_receipt(self.receipt,self.verifier,10,forbidden)

    def test_numeric_boolean_and_unknown_claims_are_rejected(self):
        for changes in ({"source_unchanged":1},{"browser_sessions_launched":1},{"extra":True}):
            with self.subTest(changes=changes),self.assertRaises(ValueError):
                make_receipt(self.producer,10,{**expected_report(10),**changes})

    def test_bounded_reader_and_duplicate_keys(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"receipt.json"
            path.write_bytes(b"x"*(MAX_BYTES+1))
            with self.assertRaisesRegex(ValueError,"too large"):
                read_receipt(path)
            path.write_text('{"payload":1,"payload":2}')
            with self.assertRaisesRegex(ValueError,"duplicate"):
                read_receipt(path)

if __name__=="__main__":
    unittest.main()
