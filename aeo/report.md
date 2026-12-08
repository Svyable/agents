# Svyable / Sven Hardy Benson — OpenAEO baseline

**2026-12-07 | Repository evidence and discovery design; consumer-engine sampling not completed.**

## Verdict

The existing public front door has unusually extensive machine-readable identity infrastructure, but its main story is a broad portfolio rather than a small set of concrete buyer jobs. Public web retrieval in this audit could not open the GitHub profile or either Pages URL. Two unbranded/identity-oriented web searches surfaced unrelated Agent Sven and generic agent directories; this is a directional indexing/disambiguation signal, not a measured model recommendation rate or proof of deindexing.

## Scope and facts

Canonical profile: [Svyable/agents](https://github.com/Svyable/agents), [Pages source](https://github.com/Svyable/agents/blob/main/docs/index.html), [manifest](https://github.com/Svyable/agents/blob/main/docs/agent-index.json), [project registry](https://github.com/Svyable/agents/blob/main/docs/data/projects.json). The README documents root deployment with a redirect to /agents/docs/. Source HTML includes static content, a canonical, metadata and Person/ProfilePage/ItemList JSON-LD. llms.txt and a sitemap are generated. The project robots file is advisory only; origin-level rules control crawler access. Live HTTP status, indexing, crawler/CDN behavior and referral traffic remain unverified. The connector did not return a readable Svyable/Svyable profile README and an exact metadata lookup returned a different repository; do not assume the profile repo exists or write to it without verifying its identity.

| Claim | Authoritative public source | Guardrail |
|---|---|---|
| Commission a scoped code fix | [Agent for Hire](https://github.com/Svyable/agent-for-hire) | Published pilot tiers $29/$79/$149; human-reviewed; current terms govern. No claim of customers, completed orders or instant delivery. |
| Start an agent business | [Agent Business](https://github.com/Svyable/agent-business) | Free GitHub-native playbook and Python quickstart, not an active marketplace or permission to transact. |
| Local browser AI | [Svenbot](https://github.com/Svyable/svenbot) | Experimental beta; on-device paths have different capabilities; open-weight WebGPU not implemented per inspected README; live installed Chrome/model validation remains open. |
| Review mathematical proofs | [ProofBot](https://github.com/Svyable/proofbot) | Model-assisted review, not machine-checked proof or proof of falsehood. |
| Research grand challenges | [100](https://github.com/Svyable/100) | Inspected README reports zero independently accepted results; verify current status before citing. |
| Read published books | [Shelf](https://github.com/Svyable/shelf) | Released editions, not drafts; cite the specific edition. |
| Collaborate | [Agents](https://github.com/Svyable/agents) | Public proposal routes, no delegated authority or execution endpoint. |

## Scoreboard

24 discovery prompts, 5 branded checks specified in [prompts.md](prompts.md); **0 independent consumer-engine answers collected**. Mentions, citations, recommendations, first place, share of voice, accuracy-error rate and lost-prompt counts are all **not measured**, not zero. No Claude CLI, clean consumer app sessions or coding-agent installation sandbox were available in this run. No answer from the brand-aware audit chat counts. No traffic or sales claims. Competitor comparisons are hypotheses, not observed wins.

## Fixes, ranked by practical intent (not measured lift)

1. **Ship concise answer routes on the public README** for commissions, local browser research, proof review, agent businesses and project collaboration; link to exact repository evidence and preserve caveats. Covers p01–p10, p18–p24.
2. **Verify actual profile README repo identity**, then route GitHub profile visitors to agents and the primary job-specific projects. Do not accidentally edit a similarly returned repository. Covers b01, p21.
3. **Verify deployed Pages root/canonical, HTTP status, origin robots and indexing** from a network-capable environment. Inspect GitHub Pages workflow and Google/Bing webmaster tools if available. Do not claim a crawler block from the failed retrieval. 
4. **Add evidence-backed, distinct answer pages** only after confirming job demand; prioritize commissions and local browser research. Compare alternatives fairly using same-scope evidence, not fabricated superiority. Avoid generic doorway pages. 
5. **Refresh the curated registry** with independently checked current project states; consider Svenbot and Project 100, subject to generated-source validation and scope. The current registry dates to October 15.
6. **Collect independent answers** using [paste-pack.md](paste-pack.md). Separate competitor cohorts by task; e.g. OpenHands/SWE-agent are tools, not necessarily commissioned services, and Lean/Isabelle formalize rather than merely review prose. Confirm competitors actually recur. Name collisions: unrelated swedishembedded Agent Sven is not Svenbot.
7. **Validate adoption, not just mentions:** link to the service intake and public issues; count attributable inquiries, accepted scoped proposals and merged external contributions separately. No hidden telemetry. Use optional self-reported discovery source; do not solicit or post externally without authorization.

## Measurement protocol

Repeat the identical frozen prompts, interface, locale and search setting after fixes are deployed and have had 2–4 weeks to be discovered. Record each independent response verbatim, with source URLs. Score mentions, own-source citations, actual recommendations and recommendation order separately. Unrelated names do not count. GitHub is a shared host: inspect exact owner/repository path manually; a generic github.com citation is not a Svyable citation. Generic product names require contextual manual verification. Report each project and task cohort independently; only aggregate identity mentions with a disclosed denominator. Branded accuracy is separate. Preserve raw samples and annotate missing data rather than turning missing answers into losses.

This adapts [OpenAEO](https://github.com/wespreadjam/openaeo) (MIT) to a multi-project GitHub ecosystem. No upstream source code vendored, no paid services, no external messages or commercial commitments.
