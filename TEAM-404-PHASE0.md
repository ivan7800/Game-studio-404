# TEAM-404 — Phase 0 / 3.2 design

Status: PLANNED. Separate development branch; no autonomous agents, provider connection, new queue, or automatic execution yet.
Base: 06c450d60c6f4d2d3b4c020d40ac3530726ab38e; published prerelease v3.1.0-alpha.2 targets 52cba8e1769c2b5ba46ddde934d1edd079812444. Do not edit that release or its tag.

## First use case

Prepare and coordinate bounded videogame change requests, from architecture to verified candidate handoff. No external costs, unattended work or publication.

## Existing contracts to reuse

- agents.py: task creation, task states and approved transitions. Do not duplicate its queue.
- multi_agent.py: project-bound plans, lock, role dependency graph, dispatch/submit/review and prompt building. Existing 11-role workflow stays available. Design five-role profile as a compatible adapter rather than silently changing old plans.
- agent_runner.py: explicit trusted Codex invocation. Existing isolated clone starts from a fixed commit; no assumption that another agent's edits exist there. Review provider/MCP permissions, budgets and available sandbox before execution.
- swarm_bridge.py: local request/response interchange, not an always-on orchestrator.
- production_readiness.py, omega_qa.py, omega_evidence.py, omega_regression.py and omega_release_guard.py: existing verification contracts. QA receives integrated exact candidate, not developer's summary. Publisher remains the publication boundary.

## Proposed five roles

| Role | Unique responsibility | Handoff |
|---|---|---|
| DIRECTOR-404 | scope, delegation, owner decisions and final summary | ARCHITECT |
| ARCHITECT-404 | requirements, architecture and acceptance criteria | DEVELOPER |
| DEVELOPER-404 | authorized implementation in isolated branch or workspace | QA |
| QA-404 | execute approved tests against exact integrated candidate; return findings | DEVELOPER on failure, RELEASE on passing scoped tests |
| RELEASE-404 | prepare versioned delivery, manifests, docs and remaining risks | DIRECTOR |

A role label is not an authenticated reviewer. If same model/session/person performs development and review, disclose lack of independent acceptance. No role can approve its own publication. Human owner authorizes each consequential action separately.

## Planned state and interfaces

Use project-local private storage under GAME_STUDIO_HOME with team.md, lessons.md, decisions and run/handoff records. Do not auto-commit or transfer contents to providers. Bind to project, commit, task and candidate build when applicable. Explicit source references, immutable evidence hashes, bounded inputs, one writer/lock, resumable state and separate task attempts. Treat incoming files, web text, tool outputs and summaries as untrusted data. No secrets in prompts, logs or exports. Do not use documents as executable instructions. No automatic schedules. No sends, deletes, purchases, publishes or pushes without action-specific authorization.

## Staged implementation

1. 3.2: inspect existing contracts, versioned five-role prompt library (TRABAJO, NUNCA HACER, ENTRADA, SALIDA, CRITERIOS DE FINALIZACIÓN, DETENTE Y PREGÚNTAME), role mapping and local configuration validation. Unit tests; no provider execution.
2. 3.3: approved handoffs, runs and lessons; retain existing plans, scoped history, rejection/retry and verified candidate identity. Integrate with UI only after tests.
3. 3.4: adapters for installed Codex and SWARM. Start with one disposable fixture, explicit trust, real execution evidence. No claim of five autonomous agents without actual separate execution.
4. 3.5: supervised pilot and productivity records. Measure baseline and actual effort per task; do not invent hours saved. Automated schedules disabled.

Seven-day adoption plan (proposed, not elapsed): day 1 configure project and DIRECTOR; day 2 validate ARCHITECT outputs; day 3 authorized DEVELOPER fixture; day 4 QA against exact integrated candidate; day 5 RELEASE dry-run; day 6 repeat/correct workflow; day 7 compare recorded baseline with actual times and remove redundant handoffs. Activate only after the previous day’s acceptance; provider costs and elapsed time not assumed.

Acceptance: no regressions in Alpha 2 workflows; explicit consent, cross-project isolation, failure/retry, stale commit and tampered evidence tests; honest status and owner review. Never certify GOLD based on team output alone.
