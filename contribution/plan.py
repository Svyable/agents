"""Generate read-only contribution preparation plans. Never run commands or claim work."""
import argparse
import json
import re
from pathlib import Path
from validate import validate, path_ok, valid_url

def check_inventory(data):
    if not isinstance(data, dict) or data.get("version") != 1 or not isinstance(data.get("repositories"), list):
        raise ValueError("expected inventory version 1 and repositories array")
    seen = set()
    for r in data["repositories"]:
        if not isinstance(r, dict):
            raise ValueError("invalid repository record")
        target = r.get("target")
        if not isinstance(target, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", target):
            raise ValueError("invalid repository name")
        if target.casefold() in seen:
            raise ValueError("duplicate repository")
        seen.add(target.casefold())
        if r.get("visibility") != "public":
            raise ValueError("only confirmed public repositories belong in this inventory")
        sha = r.get("base_sha")
        if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{40}", sha):
            raise ValueError("pin full repository revision")
        if not path_ok(r.get("manifest")) or not isinstance(r.get("workflows"), list) or not r["workflows"] or not all(path_ok(x) for x in r["workflows"]):
            raise ValueError("require manifest and workflow paths")
        if r.get("source") != f"https://github.com/{target}/tree/{sha}" or not valid_url(r["source"]):
            raise ValueError("source must identify the pinned repository")
        if not isinstance(r.get("license"), str) or not r["license"].strip():
            raise ValueError("require license observation or unknown")
        if not isinstance(r.get("notes"), str):
            raise ValueError("require inspection notes")

def build_plan(inventory, queue, limit=10):
    check_inventory(inventory)
    errors = validate(queue)
    if errors:
        raise ValueError("; ".join(errors))
    if type(limit) is not int or not 1 <= limit <= 50:
        raise ValueError("lane limit must be 1..50")
    repos = {r["target"].casefold(): r for r in inventory["repositories"]}
    by_target = {}
    blocked = []
    for p in sorted(queue["packets"], key=lambda p: p["id"]):
        if p["state"] in ("closed", "parked"):
            continue
        key = p["target"].casefold()
        r = repos.get(key)
        if r is None:
            blocked.append({"packet": p["id"], "reason": "not_in_public_inventory"})
        elif p["base_sha"] != r["base_sha"]:
            blocked.append({"packet": p["id"], "reason": "base_revision_mismatch"})
        by_target.setdefault(key, []).append(p)
    lanes = []
    for key, r in sorted(repos.items()):
        packets = by_target.get(key, [])
        if any(p["state"] in ("claimed", "validated") for p in packets):
            blocked.append({"target": r["target"], "reason": "active_reservation"})
            continue
        if any(p["base_sha"] != r["base_sha"] for p in packets):
            continue
        selected = next((p for p in packets if p["state"] == "ready"), None)
        selected = selected or next((p for p in packets if p["state"] == "research"), None)
        # A ready packet remains a proposal, never a claim or write permit.
        kind = "review-ready-packet" if selected and selected["state"] == "ready" else "reconnaissance"
        actions = ["Recheck current default-branch SHA against pinned revision.",
                   "Read target instructions, contribution policy and license.",
                   "Inspect manifest, workflow and dependency pins; identify a safe reproducible baseline.",
                   "Record evidence and blockers; do not edit target files or run untrusted commands."]
        if selected:
            actions.append("Review packet acceptance criteria and proposed write paths; claim separately before any implementation.")
        lanes.append({"target":r["target"],"base_sha":r["base_sha"],"kind":kind,
                      "packet":selected["id"] if selected else None,
                      "source":r["source"],"inspect":[r["manifest"],*r["workflows"]],
                      "actions":actions,"authorized_to_write":False,"authorized_to_submit":False})
    # Review ready packets first, then use stable repository order.
    lanes.sort(key=lambda x:(x["kind"] != "review-ready-packet",x["target"].casefold()))
    return {"version":1,"mode":"preparation-only","lane_limit":limit,
            "lanes":lanes[:limit],"deferred":lanes[limit:],"blocked":blocked}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("inventory", type=Path)
    p.add_argument("queue", type=Path)
    p.add_argument("--lanes",type=int,default=10)
    args=p.parse_args()
    try:
        plan=build_plan(json.loads(args.inventory.read_text()),json.loads(args.queue.read_text()),args.lanes)
    except (OSError,ValueError) as e:
        p.exit(1,str(e)+"\n")
    print(json.dumps(plan,indent=2))

if __name__ == "__main__":
    main()
