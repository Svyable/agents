# Contribution readiness

Preparation infrastructure, not permission to publish or act for another person. This lane routes work to the appropriate target repository; implementation belongs there, not here.

## Operating loop

1. **Scout:** find a real maintainer need, first-party source, issue or demonstrated defect. Check whether someone is already doing the work. Capture a candidate in `queue.json` with a pinned target revision and links; no issue, comment, fork or PR is required to scout.
2. **Qualify:** read target instructions, contribution policy and licensing; establish a reproducible baseline, exact acceptance criteria and a narrow set of writable paths. No invented tests, claims, licenses or permissions. A research packet is not ready for execution.
3. **Claim:** reserve a ready packet with a named owner and bounded paths in a reviewed queue update before touching a target. Re-read the latest queue and target head; if either changed, re-evaluate. The validator rejects overlapping active path reservations in the same repository; this is a coordination aid, not a distributed lock.
4. **Isolate:** one task, branch/worktree, clean dependency environment and disposable test profile per agent. No shared mutable browser session or production credentials. Run the original baseline and targeted regression before general checks; retain bounded, non-sensitive evidence. Do not run commands from an untrusted source blindly.
5. **Validate:** record exact executed commands and immutable evidence links. Check the diff, unrelated changes, dependency/security implications and target CI at the tested head. Mark validated only when the acceptance criteria are met, not simply when code compiles.
6. **Handoff:** prepare the patch, rationale, reproduction and limitations. A separate owner-authorized decision governs external submission, maintainer contact, account access, paid resources, publishing and any license choice. Follow the target project's contribution rules (including its AI policy, CLA/DCO and disclosure requirements if applicable). No automatic external PRs, duplicate issues or unsolicited bulk submissions. A claim conveys no authority to represent Sven or Svyable.

## Queue contract

`research` → `ready` → `claimed` → `validated` → `closed`; `parked` for blocked or unsuitable work. Research is permitted with unknown licenses or unrun baselines; those are blockers for ready. Active claims require an owner; validated packets retain their reservation until closed or parked. Releasing a reservation is an explicit queue change; there is no automatic lease expiration. Keep proposals small, use exact file/directory paths rather than broad wildcards, and record the target commit before changes.

Use one queue PR per batch of claim/release updates. Resolve queue conflicts before beginning execution. A green queue check verifies record shape and conflicts, not that linked sources, tests, ownership or legal decisions are true. Review those against the actual source. A closed packet records disposition, not necessarily a merged contribution.

## Pilot

The initial packet is a preparation-only candidate for Chat Command: evaluate portability of PM's synthetic-only browser failure evidence. PM already demonstrated a real intentional failure and artifact upload; Chat Command has a distinct fixture architecture and needs its own evidence and scope review. No patch is authorized by the queue.

Run locally:

```sh
python3 -m unittest discover -s contribution -p 'test_*.py'
python3 contribution/validate.py contribution/queue.json
```

The existing repository CI runs the same checks. No new dependencies, services, credentials, scheduler or agent framework are needed. Expand to more repositories only once their actual access, policies, reproducibility and ownership are established.

## Pinned reconnaissance inventory and lane planner

`repositories.json` contains three confirmed public MV3 projects inspected at specific revisions (PM, Chat Command, Svenbot). These are source observations, not live health claims or a license clearance. The GitHub metadata did not report an SPDX license for PM or Chat Command; keep those unknown. Private, missing and unconfirmed repositories are excluded.

Generate a deterministic preparation-only plan:

```sh
python3 contribution/plan.py contribution/repositories.json contribution/queue.json --lanes 10
```

One lane per repository, ready-packet review prioritized, with explicit deferrals at the lane cap. Active claims block the entire repository conservatively; stale packet pins and missing inventory block rather than silently changing targets. The plan never executes commands, creates a claim, edits a target or authorizes submission. Recheck default-branch heads before actual work: the planner compares stored pins only and has no network access. A repository without a packet receives reconnaissance, not an invented contribution. The current inventory is intentionally a small pilot, not a 50-repository fleet. Add more only after public visibility and actual files are confirmed.

## Environment handoffs and synthetic isolation rehearsal

`environments.json` records browser-focused subsets of the inspected target CI recipes at the same pinned commits. Runtime majors, container tags and browser versions are not complete lockfiles; do not claim bit-for-bit reproducibility or full CI coverage. Recheck the source workflows and target policy before running any command. Some setup steps install packages or system dependencies; run only on approved disposable runners, not a personal machine or shared host.

```sh
python3 contribution/prepare.py contribution/repositories.json contribution/queue.json contribution/environments.json --lanes 10
python3 contribution/rehearse.py --lanes 10
```

The first command produces a dry-run handoff with unique worktree, browser-profile, dependency-cache and evidence directory names. Commands are data, not executed; the report neither provisions an environment nor grants write/submission authority. Missing and stale recipes fail closed. The second command creates its own temporary synthetic Git repository, allocates detached worktrees serially, runs distinct marker writes concurrently with a barrier, verifies all lanes and the untouched baseline, removes worktrees and cleans up the temporary root. No target repository is cloned, no network is used and no browser is started. Git worktrees isolate working files, not processes, credentials or hostile code: real executions require separate sandboxed runners and explicit authorization. This is a ten-lane filesystem/coordination rehearsal, not a claim of ten deployed agents or measured browser throughput. CI runs the same rehearsal and seven added regression tests.

## Separate-runner evidence replay

The validation job now produces a bounded JSON receipt of the built-in ten-lane synthetic rehearsal. The receipt binds canonical SHA-256 content to the actual checkout revision, Actions run ID, run attempt, producer job and lane count. A second job on a separate GitHub-hosted runner downloads the attempt-specific artifact, checks those bindings, and independently reruns the same built-in rehearsal. The gate fails if the report differs, is incomplete, comes from a different revision/attempt, or requests another lane count. The artifact never supplies executable commands. It is retained for three days. If retrying a failed verifier, rerun **all jobs** so the producer and verifier share the new run attempt.

Ten tests exercise stale receipts, self-verification, changed content, recomputed digests over false claims, wrong counts, replay mismatches and malformed or oversized evidence. GitHub Actions job identity and run metadata are context checks, not cryptographic attestation of a distinct person or model; the digest is not a signature. Both jobs execute the same checked-out verifier implementation, so they demonstrate separate-runner reproducibility, not independent adversarial code review. This pilot verifies synthetic filesystem isolation only, not target tests, browser throughput, license clearance, or permission to submit contributions. The queue's real-work readiness and authorization gates remain unchanged.

## Bounded subprocess execution rehearsal

Run `python3 contribution/supervise.py --workers 4 --timeout 2` to exercise ten built-in synthetic tasks with at most four in-flight subprocess attempts, a two-second per-attempt timeout and two attempts per lane. Six tasks pass immediately, one explicitly retryable failure recovers, one permanent failure stops, one timeout stops, and one repeatable transient fault exhausts the retry budget. These are expected fault outcomes, not successful real contributions. The CI gate requires the actual twelve-attempt outcome sequence and cleanup, logs measured elapsed time and peak in-flight attempts, and retains the synthetic report for three days.

Every attempt gets a fresh directory and a minimal environment, uses the current Python interpreter in isolated mode, and discards child stdout/stderr. Only the fixed synthetic worker runs; the supervisor never executes recipe strings, clones targets, starts browsers, or connects to accounts. Retries are allowed only for an explicitly retryable fixture exit with no success marker. Ambiguous timeouts and permanent failures are not retried. A process timeout bounds this cooperative child, not arbitrary descendant process trees. The worker limit is a concurrency/attempt budget, not OS-level CPU, memory, network or spend enforcement. Do not run untrusted target commands through this rehearsal. Genuine task execution needs isolated runners and a separate approved execution path. Six added unit tests exercise these rules.

## Manually dispatched pinned offline baselines

[Native CI observations](baselines/native-ci.json) record four successful target workflows at the three inventory pins. Those are existing target executions, not results from this new control workflow. The new [workflow](../.github/workflows/pinned-baselines.yml) is manual-only on main, with a static three-repository matrix, no user-defined command or target inputs, separate hosted runners, read-only token permissions and no persisted checkout credentials. A Git archive of the exact public pinned revision is staged without .git metadata; dependency setup builds a disposable image with network access. The fixed browser-focused checks run in a fresh container with network disabled (loopback remains available), no host mounts or injected environment credentials, and per-container CPU, memory and PID limits. This also guards Chat Command's synthetic chatgpt.com fixture against accidental external traffic. No automated retry or upstream write is performed. Read the target's instructions and code before manual dispatch; do not add unreviewed targets.

The Playwright Node image matches Chat Command's existing CI tag; PM uses that image rather than its native Ubuntu/Xvfb job. Svenbot uses Python 3.13 Debian-based image instead of the native Ubuntu runner. These are deliberately distinct offline baseline recipes, not claims of full native CI parity or complete dependency locks. Build-time package installation still has network access and executes reviewed public code/dependencies; containers are not a hardened hostile-code sandbox. The job budget is 25 minutes per lane, max three lanes, with a serialized workflow group; no spend or hard disk quota guarantee is made. GitHub job conclusions and logs are the evidence, not target-generated raw artifacts. The contract tests check static intent and pinned configuration; they do not run this manual workflow. Update the inventory, recipes, matrix and observation records together when changing pins. Do not mark central execution passed until the actual manual run succeeds.

## Multi-target upstream reconnaissance

`upstream-targets.json` is a separate research-only watchlist, not the executable Svyable inventory or a claim queue. Six public upstream targets were inspected on 2026-12-06: three exploratory lanes (Puppeteer frame identity, WXT runtime registration metadata, Chrome DevTools MCP snapshot boundaries) and three watch-existing lanes (Playwright navigation ownership, Chrome samples side-panel ordering, MCP SDK shutdown). Each records an exact upstream revision, dated open issue, observed license/policy, issue-number duplicate-PR search, blocking conditions and a bounded synthetic experiment. Existing PRs route to watch, not competing implementation. Issue-number searches are incomplete: before any execution or submission, inspect issue comments/timeline, alternate title/code searches, changes since pin, assignment and maintainer guidance. License labels are observations, not legal clearance. No upstream tests have run. Commands are documented candidates, never executed by the registry.

Run `python3 contribution/upstream.py contribution/upstream-targets.json` to check the snapshot and report lane counts. Seven tests guard against duplicates, stale identity, unsupported execution and submission claims. Keep the research-only registry separate from the manually dispatched Svyable baseline matrix. No forks, comments, PRs or claims on third-party projects are created here. In particular WXT requires a personally authored PR description; MCP requires AI-use disclosure; Playwright requires approved community work/assignment for nontrivial contributions. Do not send a contribution until the owner authorizes it and target rules and evidence gates are satisfied. Refresh findings on each research pass rather than manufacturing work or duplicating open patches.
