"""Rehearse lane isolation using only a disposable synthetic local Git repository."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import tempfile
from threading import Barrier

def rehearse(count=10):
    if type(count) is not int or not 1 <= count <= 20:
        raise ValueError("rehearsal lane count must be 1..20")
    with tempfile.TemporaryDirectory(prefix="contribution-rehearsal-") as temp:
        root=Path(temp)
        home=root/"home"
        home.mkdir()
        source=root/"source"
        source.mkdir()
        env={"PATH":os.environ["PATH"],"HOME":str(home),"GIT_CONFIG_NOSYSTEM":"1",
             "GIT_CONFIG_GLOBAL":os.devnull,"GIT_TERMINAL_PROMPT":"0","LC_ALL":"C"}
        def git(*args,cwd=source):
            return subprocess.run(["git","-c",f"core.hooksPath={os.devnull}",
                                   "-c","core.fsmonitor=false",*args],cwd=cwd,env=env,
                                  check=True,capture_output=True,text=True,timeout=30).stdout.strip()
        git("init","-q")
        git("config","user.name","Synthetic rehearsal")
        git("config","user.email","rehearsal@example.invalid")
        (source/"fixture.txt").write_text("baseline\n")
        git("add","fixture.txt")
        git("commit","-qm","synthetic baseline")
        sha=git("rev-parse","HEAD")
        lanes=[]
        # Allocate serially to avoid shared Git metadata contention. The
        # actual per-lane fixture work below is concurrent and local-only.
        for i in range(count):
            lane=root/f"lane-{i+1:02d}"
            lane.mkdir()
            for name in ("profile","cache","evidence"):
                (lane/name).mkdir()
            git("worktree","add","--detach",str(lane/"worktree"),sha)
            lanes.append(lane)
        barrier=Barrier(count,timeout=30)
        def exercise(lane):
            tree=lane/"worktree"
            if git("rev-parse","HEAD",cwd=tree)!=sha or (tree/"fixture.txt").read_text()!="baseline\n":
                raise RuntimeError("incorrect starting revision")
            marker=lane.name+"\n"
            for name in ("profile","cache","evidence"):
                (lane/name/"marker.txt").write_text(marker)
            (tree/"fixture.txt").write_text(marker)
            barrier.wait()
            for name in ("profile","cache","evidence"):
                if (lane/name/"marker.txt").read_text()!=marker:
                    raise RuntimeError("lane marker collision")
            if (tree/"fixture.txt").read_text()!=marker:
                raise RuntimeError("worktree collision")
            return lane.name
        with ThreadPoolExecutor(max_workers=count) as pool:
            completed=list(pool.map(exercise,lanes))
        if len(set(completed))!=count or (source/"fixture.txt").read_text()!="baseline\n" or git("status","--porcelain") or git("rev-parse","HEAD")!=sha:
            raise RuntimeError("source or lane state changed unexpectedly")
        # Check all tracked modifications and all marker locations after
        # concurrent work, not just each worker's own view.
        for lane in lanes:
            expected=lane.name+"\n"
            for location in ("worktree/fixture.txt","profile/marker.txt","cache/marker.txt","evidence/marker.txt"):
                if (lane/location).read_text()!=expected:
                    raise RuntimeError("cross-lane contamination")
            git("worktree","remove","--force",str(lane/"worktree"))
        if len(git("worktree","list","--porcelain").split("worktree "))!=2:
            raise RuntimeError("worktree cleanup incomplete")
        return {"kind":"synthetic-local-isolation-rehearsal","lanes_completed":count,
                "source_unchanged":True,"markers_isolated":True,"worktrees_removed":True,
                "target_repository_tests_run":0,"browser_sessions_launched":0,"external_submissions":0}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lanes",type=int,default=10)
    args=p.parse_args()
    print(json.dumps(rehearse(args.lanes),indent=2))

if __name__=="__main__":
    main()
