"""Run a bounded local subprocess rehearsal, never repository-supplied commands."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Lock
import time

MODES=("pass","transient","permanent","timeout","exhausted")
RETRYABLE=75
FIXTURE=("pass",)*6+("transient","permanent","timeout","exhausted")

def child(mode, attempt):
    # No network, external commands, or target code; output is fixed synthetic data.
    if mode=="timeout":
        time.sleep(30)
    if mode=="permanent":
        return 2
    if mode=="exhausted" or (mode=="transient" and attempt==1):
        return RETRYABLE
    Path("success.txt").write_text(f"{mode}:{attempt}\n", encoding="ascii")
    return 0

def run_lane(mode, invoke, max_attempts):
    history=[]
    for attempt in range(1,max_attempts+1):
        status=invoke(mode,attempt)
        history.append(status)
        if status!="retryable":
            break
    final=history[-1]
    if final=="retryable":
        final="retry_exhausted"
    return {"mode":mode,"attempts":history,"status":final}

def run_rehearsal(modes=FIXTURE, workers=4, timeout=2.0, max_attempts=2):
    if not isinstance(modes,(tuple,list)) or not 1<=len(modes)<=20 or any(m not in MODES for m in modes):
        raise ValueError("invalid built-in fixture modes")
    if type(workers) is not int or not 1<=workers<=min(len(modes),10):
        raise ValueError("workers must be 1..10 and no more than lane count")
    if type(max_attempts) is not int or not 1<=max_attempts<=3:
        raise ValueError("attempt budget must be 1..3")
    if type(timeout) not in (int,float) or not 0.25<=timeout<=10:
        raise ValueError("timeout must be 0.25..10 seconds")
    start=time.monotonic()
    lock=Lock()
    active=peak=attempt_count=0
    with tempfile.TemporaryDirectory(prefix="contribution-processes-") as temp:
        root=Path(temp)
        def execute(item):
            nonlocal active,peak,attempt_count
            number,mode=item
            lane=root/f"lane-{number:02d}"
            lane.mkdir()
            def invoke(mode,attempt):
                nonlocal active,peak,attempt_count
                directory=lane/f"attempt-{attempt}"
                directory.mkdir()
                home=directory/"home"
                home.mkdir()
                env={"PATH":os.defpath,"HOME":str(home),"TMPDIR":str(directory),
                     "LC_ALL":"C","PYTHONNOUSERSITE":"1"}
                with lock:
                    active+=1
                    peak=max(peak,active)
                    attempt_count+=1
                try:
                    try:
                        completed=subprocess.run([sys.executable,"-I",str(Path(__file__).resolve()),
                            "--child",mode,str(attempt)],cwd=directory,env=env,
                            stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                            timeout=timeout,check=False)
                    except subprocess.TimeoutExpired:
                        return "timed_out"
                    except OSError:
                        return "launch_failed"
                    proof=directory/"success.txt"
                    if completed.returncode==0:
                        if proof.is_file() and proof.read_bytes()==f"{mode}:{attempt}\n".encode("ascii"):
                            return "passed"
                        return "invalid_evidence"
                    if completed.returncode==RETRYABLE and not proof.exists():
                        return "retryable"
                    return "failed"
                finally:
                    with lock:
                        active-=1
            return {"lane":number,**run_lane(mode,invoke,max_attempts)}
        with ThreadPoolExecutor(max_workers=workers) as pool:
            rows=list(pool.map(execute,enumerate(modes,1)))
        if active!=0 or peak>workers or attempt_count>len(modes)*max_attempts:
            raise RuntimeError("execution budget exceeded")
        report={"kind":"synthetic-subprocess-rehearsal","lanes":len(modes),
                "worker_limit":workers,"peak_in_flight_attempts":peak,
                "attempt_limit_per_lane":max_attempts,"timeout_seconds_per_attempt":timeout,
                "attempts_started":attempt_count,"results":rows,
                "elapsed_seconds":round(time.monotonic()-start,3),
                "target_repository_tests_run":0,"browser_sessions_launched":0,"external_submissions":0}
    report["temporary_root_removed"]=not root.exists()
    return report

def verify_fixture(report):
    expected=[
        ("passed",["passed"])]*6+[
        ("passed",["retryable","passed"]),
        ("failed",["failed"]),
        ("timed_out",["timed_out"]),
        ("retry_exhausted",["retryable","retryable"])]
    observed=[(r["status"],r["attempts"]) for r in report["results"]]
    if observed!=expected or report["attempts_started"]!=12 or not report["temporary_root_removed"]:
        raise RuntimeError("unexpected synthetic failure/recovery outcome")
    if not 1<=report["peak_in_flight_attempts"]<=report["worker_limit"]:
        raise RuntimeError("worker budget violated")

def main():
    if len(sys.argv)==4 and sys.argv[1]=="--child":
        mode,attempt=sys.argv[2:]
        if mode not in MODES or attempt not in ("1","2","3"):
            raise SystemExit(2)
        raise SystemExit(child(mode,int(attempt)))
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers",type=int,default=4)
    parser.add_argument("--timeout",type=float,default=2.0)
    args=parser.parse_args()
    report=run_rehearsal(workers=args.workers,timeout=args.timeout)
    verify_fixture(report)
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    main()
