"""Bind a synthetic rehearsal receipt to a CI run and independently replay it.

Only the built-in rehearsal is executed. Receipts are data, never commands.
This is an integrity and separate-runner reproduction check, not a signature.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

from rehearse import rehearse

MAX_BYTES = 16384
PRODUCER_JOB = "validate"
VERIFIER_JOB = "verify-evidence"

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode("ascii")

def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()

def check_context(context):
    if not isinstance(context, dict) or set(context) != {"revision","run_id","run_attempt","job"}:
        raise ValueError("invalid CI context fields")
    if not isinstance(context["revision"], str) or not re.fullmatch(r"[a-f0-9]{40}", context["revision"]):
        raise ValueError("invalid revision")
    for field in ("run_id","run_attempt"):
        if not isinstance(context[field], str) or not re.fullmatch(r"[1-9][0-9]*", context[field]):
            raise ValueError("invalid " + field)
    if context["job"] not in (PRODUCER_JOB, VERIFIER_JOB):
        raise ValueError("unexpected CI job")

def expected_report(lanes):
    if type(lanes) is not int or not 1 <= lanes <= 20:
        raise ValueError("invalid lane count")
    return {"kind":"synthetic-local-isolation-rehearsal","lanes_completed":lanes,
            "source_unchanged":True,"markers_isolated":True,"worktrees_removed":True,
            "target_repository_tests_run":0,"browser_sessions_launched":0,"external_submissions":0}

def make_receipt(context, lanes, report):
    check_context(context)
    if context["job"] != PRODUCER_JOB:
        raise ValueError("receipt must come from producer job")
    if canonical(report) != canonical(expected_report(lanes)):
        raise ValueError("incomplete or unexpected rehearsal report")
    payload={"version":1,"kind":"synthetic-rehearsal-receipt",
             "context":dict(context),"lanes":lanes,"report":report}
    return {"payload":payload,"sha256":digest(payload)}

def check_receipt(receipt, context, lanes):
    check_context(context)
    if context["job"] != VERIFIER_JOB:
        raise ValueError("verification requires separate verifier job")
    if not isinstance(receipt,dict) or set(receipt)!={"payload","sha256"}:
        raise ValueError("unexpected receipt fields")
    payload=receipt["payload"]
    if not isinstance(payload,dict) or set(payload)!={"version","kind","context","lanes","report"}:
        raise ValueError("unexpected payload fields")
    if receipt["sha256"] != digest(payload):
        raise ValueError("receipt digest mismatch")
    producer={**context,"job":PRODUCER_JOB}
    expected=make_receipt(producer,lanes,expected_report(lanes))
    if canonical(receipt)!=canonical(expected):
        raise ValueError("receipt does not match current run, revision, lane count or expected outcome")
    return payload["report"]

def verify_receipt(receipt, context, lanes, replay=rehearse):
    claimed=check_receipt(receipt,context,lanes)
    actual=replay(lanes)
    if canonical(actual)!=canonical(claimed):
        raise ValueError("independent replay differs from producer receipt")
    return {"kind":"synthetic-independent-replay","revision":context["revision"],
            "run_id":context["run_id"],"run_attempt":context["run_attempt"],
            "producer_job":PRODUCER_JOB,"verifier_job":VERIFIER_JOB,
            "receipt_sha256":receipt["sha256"],"lanes_replayed":lanes,
            "matches":True,"target_repository_tests_run":0,"browser_sessions_launched":0,
            "external_submissions":0}

def unique_object(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key]=value
    return result

def read_receipt(path):
    with path.open("rb") as stream:
        data=stream.read(MAX_BYTES+1)
    if len(data)>MAX_BYTES:
        raise ValueError("receipt too large")
    return json.loads(data,object_pairs_hook=unique_object)

def ci_context():
    context={"revision":os.environ.get("GITHUB_SHA",""),"run_id":os.environ.get("GITHUB_RUN_ID",""),
             "run_attempt":os.environ.get("GITHUB_RUN_ATTEMPT",""),"job":os.environ.get("GITHUB_JOB","")}
    check_context(context)
    head=subprocess.run(["git","rev-parse","HEAD"],check=True,capture_output=True,text=True,timeout=10).stdout.strip()
    if head!=context["revision"]:
        raise ValueError("checkout revision differs from CI revision")
    return context

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("produce","verify"))
    parser.add_argument("receipt",type=Path)
    parser.add_argument("--lanes",type=int,default=10)
    args=parser.parse_args()
    try:
        context=ci_context()
        expected_report(args.lanes)
        if args.mode=="produce":
            if context["job"]!=PRODUCER_JOB:
                raise ValueError("wrong producer job")
            receipt=make_receipt(context,args.lanes,rehearse(args.lanes))
            args.receipt.parent.mkdir(parents=True,exist_ok=True)
            with args.receipt.open("xb") as stream:
                stream.write(canonical(receipt)+b"\n")
            print(json.dumps(receipt,indent=2))
        else:
            print(json.dumps(verify_receipt(read_receipt(args.receipt),context,args.lanes),indent=2))
    except (OSError,ValueError,subprocess.SubprocessError) as error:
        parser.exit(1,f"Evidence gate failed: {error}\n")

if __name__=="__main__":
    main()
