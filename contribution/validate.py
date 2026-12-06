"""Validate preparation records and active path reservations; never execute commands."""
import argparse
import json
import re
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

STATES = {"research", "ready", "claimed", "validated", "closed", "parked"}
ACTIVE = {"claimed", "validated"}
QUALIFIED = {"ready", "claimed", "validated"}

def valid_url(value):
    if not isinstance(value, str):
        return False
    try:
        parsed = urlsplit(value)
        return parsed.scheme == "https" and bool(parsed.hostname) and not parsed.username and not parsed.password
    except ValueError:
        return False

def strings(value):
    return isinstance(value, list) and all(isinstance(x, str) and x.strip() for x in value)

def links(value):
    return isinstance(value, list) and all(valid_url(x) for x in value)

def path_ok(value):
    return (isinstance(value, str) and bool(value) and not value.startswith("/")
            and not any(c in value for c in ("\\", "*", "?", "[", "]", ":", "\x00"))
            and all(p not in ("", ".", "..") for p in value.split("/"))
            and str(PurePosixPath(value)) == value)

def overlaps(a, b):
    return a == b or a.startswith(b + "/") or b.startswith(a + "/")

def validate(data):
    errors = []
    if not isinstance(data, dict) or data.get("version") != 1 or not isinstance(data.get("packets"), list):
        return ["expected version 1 and a packets array"]
    ids = set()
    reservations = []
    for i, p in enumerate(data["packets"]):
        where = f"packet[{i}]"
        if not isinstance(p, dict):
            errors.append(f"{where}: expected object")
            continue
        def require(ok, message):
            if not ok:
                errors.append(f"{where}: {message}")
        ident, target, state = p.get("id"), p.get("target"), p.get("state")
        require(isinstance(ident, str) and bool(re.fullmatch(r"[a-z0-9][a-z0-9-]*", ident)), "invalid id")
        if isinstance(ident, str):
            require(ident not in ids, "duplicate id")
            ids.add(ident)
        require(isinstance(target, str) and bool(re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", target)), "invalid target")
        sha = p.get("base_sha")
        require(isinstance(sha, str) and bool(re.fullmatch(r"[0-9a-f]{40}", sha)), "pin a full base SHA")
        require(isinstance(state, str) and state in STATES, "invalid state")
        paths = p.get("write_paths")
        require(isinstance(paths, list) and bool(paths) and all(path_ok(x) for x in paths), "use bounded canonical write paths")
        if isinstance(paths, list) and all(isinstance(x, str) for x in paths):
            require(len(paths) == len(set(paths)), "duplicate write path")
        problem = p.get("problem")
        require(isinstance(problem, str) and bool(problem.strip()), "missing problem")
        sources = p.get("sources")
        require(links(sources) and bool(sources), "require HTTPS source links")
        acceptance = p.get("acceptance")
        require(strings(acceptance) and bool(acceptance), "require acceptance criteria")
        policy, license_info, baseline, validation = (p.get(k) for k in ("policy", "license", "baseline", "validation"))
        policy = policy if isinstance(policy, dict) else {}
        license_info = license_info if isinstance(license_info, dict) else {}
        baseline = baseline if isinstance(baseline, dict) else {}
        validation = validation if isinstance(validation, dict) else {}
        require(policy.get("status") in ("unchecked", "read") and valid_url(policy.get("url")), "invalid target policy")
        require(license_info.get("status") in ("unknown", "verified", "internal_authorized") and links(license_info.get("evidence")), "invalid license record")
        for key, record, allowed in (("baseline", baseline, ("not_run", "reproduced", "passed")), ("validation", validation, ("not_run", "passed", "failed"))):
            require(record.get("status") in allowed and strings(record.get("commands")) and links(record.get("evidence")), f"invalid {key} record")
            if record.get("status") in allowed[1:]:
                require(bool(record.get("commands")) and bool(record.get("evidence")), f"{key} outcome requires commands and evidence")
        if isinstance(state, str) and state in QUALIFIED:
            require(policy.get("status") == "read", "read target policy before readiness")
            require(license_info.get("status") in ("verified", "internal_authorized") and bool(license_info.get("evidence")), "resolve reuse/license before readiness")
            require(baseline.get("status") in ("reproduced", "passed"), "establish baseline before readiness")
        if state == "validated":
            require(validation.get("status") == "passed", "validated state requires passing evidence")
        if state in ("closed", "parked"):
            d = p.get("disposition")
            require(isinstance(d, str) and bool(d.strip()), "record disposition")
        if isinstance(state, str) and state in ACTIVE:
            owner = p.get("owner")
            require(isinstance(owner, str) and bool(owner.strip()), "active reservation needs an owner")
            if isinstance(target, str) and isinstance(paths, list) and all(path_ok(x) for x in paths):
                for other, other_target, other_paths in reservations:
                    if target.casefold() == other_target.casefold() and any(overlaps(a, b) for a in paths for b in other_paths):
                        errors.append(f"{where}: overlapping active paths with {other}")
                reservations.append((ident, target, paths))
    return errors

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("queue", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.queue.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        parser.exit(1, f"Cannot read queue: {error}\n")
    errors = validate(data)
    if errors:
        parser.exit(1, "\n".join(errors) + "\n")
    print(f"Contribution queue validated: {len(data['packets'])} packet(s). No external actions taken.")

if __name__ == "__main__":
    main()
