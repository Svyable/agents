"""Produce non-executing environment handoffs from the validated inventory and plan."""
import argparse
import json
from pathlib import Path
from plan import build_plan

def build_environments(inventory, queue, recipes, limit=10):
    plan = build_plan(inventory, queue, limit)
    if not isinstance(recipes, dict) or recipes.get("version") != 1 or not isinstance(recipes.get("recipes"), list):
        raise ValueError("expected recipe version 1")
    repos = {r["target"].casefold(): r for r in inventory["repositories"]}
    by_target = {}
    for recipe in recipes["recipes"]:
        if not isinstance(recipe, dict) or not isinstance(recipe.get("target"), str):
            raise ValueError("invalid recipe")
        key = recipe["target"].casefold()
        r = repos.get(key)
        if key in by_target or not r or recipe.get("base_sha") != r["base_sha"]:
            raise ValueError("duplicate, unknown or stale recipe")
        workflow = recipe.get("workflow")
        if workflow not in r["workflows"] or recipe.get("source") != f"https://github.com/{r['target']}/blob/{r['base_sha']}/{workflow}":
            raise ValueError("recipe must cite pinned inventory workflow")
        for field in ("runtime","platform","browser","limitations"):
            if not isinstance(recipe.get(field), str) or not recipe[field].strip():
                raise ValueError("missing recipe " + field)
        if recipe.get("execution_status") != "not_run_by_this_tool":
            raise ValueError("recipes cannot assert execution")
        for field in ("setup","checks"):
            commands = recipe.get(field)
            if not isinstance(commands, list) or not commands or not all(isinstance(cmd,list) and cmd and all(isinstance(arg,str) and arg.strip() and "\x00" not in arg for arg in cmd) for cmd in commands):
                raise ValueError("expected nonempty argv records")
        by_target[key] = recipe
    lanes = []
    blocked = list(plan["blocked"])
    for i, lane in enumerate(plan["lanes"], 1):
        recipe = by_target.get(lane["target"].casefold())
        if not recipe:
            blocked.append({"target":lane["target"],"reason":"missing_environment_recipe"})
            continue
        # Ordinal directories cannot be path-injected via repository names.
        root = f"lane-{i:02d}"
        lanes.append({**lane, "directories":{k:f"{root}/{k}" for k in ("worktree","profile","cache","evidence")},
                      "recipe":recipe, "execution_status":"not_run",
                      "requires":["fresh disposable runner","verified local clone at exact base SHA",
                                  "reviewed target policy and commands","no production credentials",
                                  "separate dependency cache and browser profile",
                                  "explicit approval before any target changes"]})
    return {"version":1,"mode":"dry-run","lanes":lanes,"deferred":plan["deferred"],"blocked":blocked,
            "authorized_to_execute":False,"authorized_to_submit":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("inventory","queue","recipes"):
        p.add_argument(name,type=Path)
    p.add_argument("--lanes",type=int,default=10)
    args=p.parse_args()
    try:
        report=build_environments(*(json.loads(getattr(args,n).read_text()) for n in ("inventory","queue","recipes")),args.lanes)
    except (OSError,ValueError) as e:
        p.exit(1,str(e)+"\n")
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    main()
