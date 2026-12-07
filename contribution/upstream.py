"""Validate a research-only upstream watchlist. Never contact or execute targets."""
import argparse
from datetime import date
import json
from pathlib import Path
import re
from validate import valid_url

def validate_targets(data):
    if not isinstance(data,dict) or data.get("version")!=1 or data.get("mode")!="research-only" or not isinstance(data.get("targets"),list):
        raise ValueError("expected research-only target registry v1")
    observed=date.fromisoformat(data["observed"])
    seen=set()
    for row in data["targets"]:
        repo=row["target"]
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",repo) or repo.casefold() in seen:
            raise ValueError("invalid or duplicate target")
        seen.add(repo.casefold())
        sha=row["revision"]
        if not re.fullmatch(r"[0-9a-f]{40}",sha):
            raise ValueError("pin exact revision")
        if date.fromisoformat(row["revision_date"])>observed:
            raise ValueError("revision dated after observation")
        if not row["policy"].startswith(f"https://github.com/{repo}/blob/{sha}/") or not valid_url(row["policy"]):
            raise ValueError("policy must be pinned to target")
        if not all(valid_url(u) for u in row["additional_policies"]):
            raise ValueError("invalid additional policy URL")
        issue=row["issue"]
        if type(issue["number"]) is not int or issue["number"]<=0 or issue["source"]!=f"https://github.com/{repo}/issues/{issue['number']}":
            raise ValueError("issue identity mismatch")
        if issue["state"]!="open" or date.fromisoformat(issue["created"])>observed:
            raise ValueError("issue observation must be open and dated")
        dup=row["duplicate_check"]
        if dup["date"]!=data["observed"] or dup["query"]!=f"repo:{repo} is:pr is:open {issue['number']}" or not dup["limitation"]:
            raise ValueError("duplicate search must be dated and scoped")
        prs=dup["matched_pull_requests"]
        if not isinstance(prs,list) or any(not re.fullmatch(re.escape(f"https://github.com/{repo}/pull/")+r"[1-9][0-9]*",u) for u in prs):
            raise ValueError("invalid competing PR links")
        state=row["disposition"]
        if state not in ("research","watch_existing") or (prs and state!="watch_existing"):
            raise ValueError("competing PR must route to watch, not implementation")
        if type(issue["assignees"]) is not int or issue["assignees"]<0 or (issue["assignees"] and state!="watch_existing"):
            raise ValueError("assigned issue must route to watch")
        if row["baseline"]!="not_run" or row["authorized_to_submit"] is not False:
            raise ValueError("research registry cannot certify execution or authorize submission")
        for field in ("license","gate","experiment","portfolio"):
            if not isinstance(row[field],str) or not row[field].strip():
                raise ValueError("missing "+field)
        if not isinstance(row["commands"],list) or not row["commands"] or not all(isinstance(c,str) and c.strip() for c in row["commands"]):
            raise ValueError("missing observed command candidates")
    return {"targets":len(seen),"research":sum(r["disposition"]=="research" for r in data["targets"]),
            "watch_existing":sum(r["disposition"]=="watch_existing" for r in data["targets"]),
            "authorized_submissions":0,"baselines_run":0}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("registry",type=Path)
    args=p.parse_args()
    try:
        print(json.dumps(validate_targets(json.loads(args.registry.read_text())),indent=2))
    except (OSError,ValueError,KeyError,TypeError) as e:
        p.exit(1,f"Target registry invalid: {e}\n")

if __name__=="__main__":
    main()
