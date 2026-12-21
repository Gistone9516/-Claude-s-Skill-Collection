---
name: buildflow
description: Multi-cycle plan→design→build workflow for vibecoding. Operator Opus owns planning, spec (contracts), integration, and gates; work is split by folder and implemented in parallel by sonnet agents; the spec doubles as a debug index across N cycles. Triggers "기능 구현해줘", "바이브코딩", "기획-설계-구현", "spec-driven 병렬 구현", "buildflow". Not for a single-file edit, a one-line bug, or pure exploration (use agent-ops/deepflow directly). Adversarial council = deepflow, delegation/model discipline = agent-ops — both called as components.
---

# buildflow — plan → design → build workflow

Rules: BF-1..BF-7 (7), tagged on the load-bearing points only; the stage and cycle headings carry the rest of the procedure. Section order is execution order, not importance.
Execution mechanics and delegation policy are canonical in `agent-ops`; change discipline in `work-rules-diagnosis`. "opus" / "Operator Opus" is a role name for the session's model (CLAUDE.md G-03).

## Definition & principles
**Operator Opus** owns planning, design, spec, integration, judgment and gates, and does the review and the fixes itself. **Sonnet agents** investigate (scout, read, gather) and implement mechanical partitions only (routes, shape conversion, test fill-in); they do not review code or make the accept/reject call (user directive 2026-11-27), but they do run the advisory lenses of ① and ② (deepflow), whose output opus judges (user clarification 2026-12-18). UI, interaction and cross-module boundary code is implemented by opus, because sonnet's implementation there fell short of opus (user directive 2026-12-10). Four principles:
1. **BF-1 Correct beats predict** — do not interrogate to perfection. Show cheap concretes (a spec, a slice) fast and correct from the reaction.
2. **BF-2 Three alignment checks** — user intent (vertical), adversarial-agent integrity (horizontal), and a thin-slice reality check. Only a spec that passes all three goes to parallel build.
3. **BF-3 Anti-infinite** — no unbounded twenty-questions or review. Close with gates and dry convergence.
4. **BF-4 Volume is not verification** — "N agents looked at it" is not robustness. opus gates agent output against the target.

## Master flow
```
╔══════════════ N cycles (discrete shippable increments) ══════════════╗
║ enter → [planning mode]                                              ║
║   A: planning always user-reviewed (default)                        ║
║   B: opus plan ⇄ sonnet×3 adversarial ⟲ until 2-dry → design        ║
║      └ new intent / prior-plan change / non-convergence → user      ║
║ ① plan  intent + partition map (folder split / spec files) + agent budget ─G1→ ║
║ ② spec  per-folder contract (type sigs·schema·error rules)          ║
║         + adversarial integrity review + user red-pen ──────────G2→  ║
║ ③ build folder = git worktree = sonnet 1                            ║
║         read whole assignment first (0 omission, coverage)          ║
║         thin slice first → integrate·merge·test = opus              ║
║ ④ close regression+new verify · spec↔code resync (git gate)         ║
║ ⑤ next cycle? → [cycle-criterion triage]                            ║
╚══════════════════════════════════════════════════════════════════════╝
 persistent state: partition map · .md contracts · code · tests · debug index
 debug index: error → opus localizes to a partition via the spec → re-spawn that sonnet
```

## Stages
### ① Plan (WHAT/WHY + skeleton) — the most upstream SPOF
A wrong plan discards spec + build ×N. Highest leverage.
- **opus:** finite twenty-questions for intent (stop once a contract draft is writable) + **partition design** (folder split + spec-file inventory, each sized so an agent can read the whole spec at once; size is a signal, not a rule, `work-rules-diagnosis` DG-5).
- **Agent budget:** G1 also carries the total agent count for the cycle with its per-stage breakdown (G-22, `agent-ops` AO-12). Once approved, stages run without further asks; exceeding it needs re-approval (user directive 2026-11-27).
- **sonnet adversarial lens** (deepflow): output is not a verdict but **"questions for the user · hidden assumptions · missed alternatives"** → compresses the twenty-questions.
- **G1:** intent + partition map ratified by the user (A-mode) or via the B-mode loop.

### ② Design·spec (HOW = contract) — the build SPOF
- **opus — SoT-first** (`agent-ops` AO-22): here the shared-interface file is `_인터페이스계약.md`, and per-folder contracts conform to it ("on conflict, SoT wins").
- **opus:** per-folder spec as a **persistent `.md` contract** — *machine-verifiable* interfaces (type sigs · data schema · error rules), not prose. A spec an agent cannot read whole is a signal to split (DG-5).
- **Companion features** are derived per core feature and entered into the spec before G2 (`work-rules-diagnosis` DG-4); those agents sit outside the G1 budget but are counted.
- **sonnet adversarial integrity review** (deepflow, horizontal): undefined contracts · missed edges · internal contradictions · over-spec. opus cuts nitpick/over-spec.
- **user red-pen** (vertical, intent): reviews the spec `.md` directly.
- **G2:** red-pen (intent) + adversarial (integrity) pass.
- **Reconcile gate (anti-infinite):** when integrity-checking multi-contract conformance, the checker classifies each residual **BLOCKING** (a real cross-contract break the SoT doesn't resolve — type/field/signature/missing-function) vs **NON_BLOCKING** (local wording the SoT already overrides). Converge at **BLOCKING=0** — don't chase SoT-overridden cosmetics (that's the anti-infinite principle made checkable).

### ③ Build (#1 value: time)
- **BF-5 opus:** decompose into partitions, then **one folder = one git worktree = one sonnet** in parallel (count and price per `agent-ops` AO-13). Each sonnet edits **only its worktree**; **shared files (types, config) and the final merge stay with opus** — this is the explicit worktree exception to `agent-ops` AO-14 "writes are serial". opus resolves merge conflicts from the conflict markers and re-spawns the sonnet if needed. At larger scope the partition itself becomes the deliverable: each unit must be independently checkable and its check written with it (`agent-ops` AO-23).
- **Parallel build = truly independent partitions only** (`agent-ops` AO-14); producer to consumer is a pipeline.
- **sonnet hard rule:** read the whole assignment before starting and report coverage (`agent-ops` AO-21).
- **Acceptance tests first:** before delegating a partition, opus writes its tests from the spec's rule IDs (title carries the ID); the implementer makes them pass and may not weaken them. Measured 2026-12-10 (MyNAS memo): at large scope, planned items went missing while every implementer-written test passed (AI-8).
- **thin slice first** (reality check): build one partition → user reaction → contract OK → *then* fan out the rest.
- **integrate · merge · integration-test · precise-edit · logic = opus** (not delegated).

## Cycle (N)
- **persistent state:** partition map · `.md` contracts · code · tests · debug index. (per cycle = delta plan · touched folders · spawned sonnet · integration)
- **blast-radius at entry:** additive (new folder) / internal (within a folder) / contract change (cross-folder, propagating).
- **regression defense:** whole-read + verify extend to *existing* code; close-verify = new + regression.
- **close = spec↔code resync** → structurally blocks spec drift (next cycle's debug index stays clean).
  - **rule-trace gate:** every rule ID in the cycle's spec maps to an existing test or screen check, counted by a script (MyNAS: `npm run spec:trace`); one unmapped ID blocks the close (user directive 2026-12-10).
  - **git gate (auto-detect):** cycle close = commit + tag. The close gate checks via `git` that the spec `.md` and the touched code landed in the **same commit range** → if a folder changed code but not its spec, **block next-cycle G1** (force resync). A verifiable gate, not a declaration.
  - **rollback** = `git revert`/reset to the cycle tag (git reverts the textual persistent state).

## Cycle-criterion triage (autonomy)
```
opus first-pass
 ├ [major] → user (required): intent/scope change · cross-folder public-contract change ·
 │           irreversible/external (data·schema·auth·payment·API·deploy) · genuine ambiguity
 └ [minor] (additive·internal·bug·contract-fulfillment) → opus checks ㉠contract·propagation ㉡regression ㉢intent·scope itself
       ├ clean → auto-proceed
       └ doubt → genuine/uncertain → user (required)
```
Asymmetric risk: a missed major ≫ an unneeded check → when unsure, lean to the user.

## Planning modes A / B
- **A (default):** planning always user-reviewed.
- **B (explicitly granted):** opus plan → sonnet×3 adversarial → opus re-judge, looped until dry per `deepflow` §4 (two dry rounds, cap 5, cap hit = non-convergence → user) → design.
  - **B autonomy ceiling = derivable improvements** (bugs · completion · hardening · tech-debt · backlog). *New intent/direction* or *prior-plan change* → user. Autonomous planning/convergence = FYI log (guards self-grading bias).
  - **B = continuous autonomy across the whole cycle**, not just planning: unless a triage-major hits (intent/scope · irreversible/external · non-convergence · hard-floor failure), run ②→③→④→next cycle autonomously. Don't stop at stage gates for routine approval, inside the agent budget approved at G1.
  - **Execution = Workflow offload** (agent-ops, opt-in): run the adversarial convergence loop, ③ worktree fan-out, and ④ verify as `Workflow` scripts → short opus turns. opus keeps ② contract finalization, integration/merge, risky-writes, triage.
  - **Unattended (away):** if the user wants, `CronCreate`/`ScheduleWakeup` to wake → run the next Workflow phase → escalate only major / hard-floor. Not a cost saving (cache-cold); for unattended continuation only.
  - **BF-6 Non-blocking autonomy for full-delegation runs** is `agent-ops` AO-23's park-and-continue, with two additions. Resolve an uncertainty by evidence first: web-grounded sonnet verification (G-09), then FYI-log it. Park what genuinely needs the user in a running log (e.g. `_사용자판단대기.md`) with context, options and a recommendation per item, and never auto-execute an irreversible or external action while parked.

## Cross-cutting rules
- **BF-7 Code is built with software-engineering discipline, always (user directive 2026-10-11:** "코드 구현은 반드시 소프트웨어 공학을 따르며 만들어야 한다"**).** Layers separated behind explicit contracts, one implementation per decision, derived values over stored ones, and a spec with rule IDs before the code. The standard itself is `work-rules-diagnosis` DG-1..DG-6; it is not restated here so the two cannot drift. It binds opus and every implementer: a delegated build prompt states it, and a slice that patches a template or existing code in place without that structure is rework, not progress (measured 2026-10-11 on a blog template).
- **Hard floor (any class/mode):** regression/integration test fail → stop & report · irreversible/external/security → always user · spec resync always · accumulating auto-cycles → periodic summary.
- **git prerequisite:** buildflow assumes a git repo (cycle boundaries · rollback · merge · spec-drift gate are all git-based). Not a repo at entry → propose `git init` first.
- **Applicability:** parallelize only *independently decomposable* work (N CRUDs · tests · boilerplate · isomorphic migration · multiple components). High coupling → serial (Amdahl). Don't lay this down as a default reflex.
- **Debug index:** error → opus localizes to a partition via its spec → re-spawn that worktree's sonnet. (Strong on *in-partition* bugs; *boundary* bugs work only if the contract spells out the boundary → hence ②'s contract must be machine-verifiable.)

## Composition (component skills)
- **Adversarial council** = `deepflow`, **called in component mode:** buildflow supplies the decision/criteria/constraints, so deepflow skips §0–§1 (enters at §2; G1/G2 replace them) and the return feeds the gate. Uses: ① plan-questioning, ② spec integrity review, B-mode adversarial loop.
- **Delegation/model discipline** = `agent-ops` (model and effort per stage, **Report envelope**, whole-read, folder=git worktree, integration=opus). Adversarial/lens = **lens tier**.
- **GPT** = `fusionflow` (optional): GPT may originate the plan, direct investigation, lead a domain or review, at any stage, within its session allowance. Without GPT, buildflow runs unchanged.
- **Autonomy engine** = `Workflow` tool (idle model, opt-in, model per tier: `agent-ops` §3-§4). B-mode / multi-cycle cost lever: loop-until-dry (convergence) · pipeline (③ build · ④ verify) as deterministic scripts. Unattended via `CronCreate`.
- Agent outputs follow the **agent-ops Report envelope**.

## Checklist
| # | check |
|---|---|
| ① | mode (A/B) → intent + partition map + agent budget → G1 |
| ② | per-folder machine-verifiable contract → adversarial integrity + red-pen → G2 |
| ③ | folder=git worktree=sonnet, whole-read/coverage → slice first → opus integrate (Workflow if opted-in, `model:'sonnet'`) |
| ④ | close: regression+new verify + spec↔code resync (git gate) |
| ⑤ | triage → next cycle auto/user |
