---
name: fusionflow
description: One independent cross-family planning review by GPT (through the installed Codex CLI) per planning batch, on top of the Claude pipeline. Opus plans, orchestrates, adjudicates and executes; Sonnet researches and runs lenses; GPT reviews the integrated plan once - premises, objectives, causal reasoning, alternatives, high-leverage design choices - and Opus closes without a second call. GPT usage is scarce, so the call is budgeted (2 per session without asking). Composes with buildflow (one boundary, usually before G1) and deepflow (after the §6 decision). Triggers - fusionflow, GPT 컨펌, GPT 검토, Claude GPT 협업, 교차 검토, cross-model review; also self-activated inside buildflow or deepflow when an independent judgment could change a consequential planning decision. Not for facts, routine edits, mechanical checks or summaries; buildflow alone is the path when GPT is not wanted.
---

# fusionflow — one GPT review per planning batch

Rules: FF-1..FF-6 (6). Packet fields, the GPT brief and the return shape: `reference/packet.md`. Launcher: `scripts/gpt_review.py`. Design record: `reference/handoff-2026-12-18.md` (a GPT-written proposal; adopted with the user decisions below, and where the two differ this file wins).

User decisions 2026-12-18: buildflow stays as the GPT-less path ("gpt 가 없을 때 서브로 계속 쓸거야"); GPT (ChatGPT Plus shared allowance) is the scarce resource and Claude is not; self-activation within budget; **2 GPT calls per Claude session without asking**. The user's premise for this skill: Claude orchestrates and executes well but turns ambiguous, conceptual planning into rules and procedures too early, so an outside planner's judgment is worth one call. That is their experience, not a benchmark.

Roles: opus owns the plan, adjudication, edits and execution. Sonnet does research and lenses per `agent-ops`. GPT is an external adviser; its report is evidence for opus, never a decision.

## Rules

**FF-1 Call only where a different judgment could change the outcome, within budget.** Worth a call: a premise, objective, causal assumption, alternative or architecture choice that would redirect the work if wrong. Never for facts, routine edits, mechanical checks, summarizing Sonnet output, or confirming that advice was applied. Batch related questions into one call at a natural boundary. Budget: 2 per session, kept by the launcher's ledger (`--status`); a third call needs an AskUserQuestion with the decision it would change, then `--user-approved-extra`. When the budget is gone, park the questions and keep working with Claude. Announce each call in one line before making it (model, effort, calls used). GPT calls are counted apart from G-22 agent counts. Why: the user's scarce allowance; VF-23.

**FF-2 Send one self-contained packet, after Claude has done the work.** Sonnet research and opus synthesis and self-review come first; fill any hole Claude can fill before calling. The packet carries original user intent, criteria, numbered decision questions, compact verbatim evidence with pointers and grades, the candidate, rejected alternatives and real dissent (`reference/packet.md`). Intent and evidence come before the candidate, so GPT forms its own view before seeing ours. No transcript replay, raw report dumps or secrets. Still embed every excerpt a decision needs: on 2026-12-18 the first review could open no source (see FF-5), and a packet that stands alone survives that. Why: DF-1 and AI-4 (independence is the value), AI-6 and AI-10 (gaps get filled with invention, relays lose findings).

**FF-3 GPT advises, opus adjudicates.** Read the report whole. Check each consequential finding against the source and the user's intent; record adopt, reject, verify, defer or user per issue (table in `reference/packet.md`). A correct objection changes the plan rather than being diluted; a confident wrong one is rejected on evidence. Agreement between Claude and GPT is not proof. Facts go to evidence, value or direction changes go to the user, with their original intent shown as an equal option (DF-4). Why: AO-2, DF-3, DF-8.

**FF-4 One consultation, then Claude closes.** The revised plan is the expected output of the single review; it never triggers a re-review, a confirmation request or a stronger-model replay. GPT is never inside a deepflow-auto or B-mode loop. A second call in the same batch needs a new decision-changing question that evidence and opus cannot settle, and counts against the budget. Why: the user's one-input, one-output constraint; AI-5 (a loop rewards convergence, not truth).

**FF-5 Only through the launcher, and no false confirmation.** `scripts/gpt_review.py` runs Codex once: read-only sandbox, `--ephemeral`, sub-agents off, explicit model and effort, Standard speed (no `service_tier` in `~/.codex/config.toml`), UTF-8 bytes on stdin. It never retries; a timeout, error or empty answer counts as a used call unless the process never started. Without a review file that the launcher reported as `done`, say GPT review was not obtained, and never present a Claude opinion under GPT's name. Do not change Codex login, plan, credits or the global sandbox settings. On this PC the launcher passes `windows.sandbox=unelevated` per run, because the configured `elevated` sandbox failed every command ("timed out after 15000ms connecting runner pipe-in") and `unelevated` measured read allowed, write blocked (2026-12-18, user asked to let GPT read the repository). Reads still failed in one of three runs that day (shell init failed, access denied), so FF-2's self-contained packet stays the rule. Why: AU-8 (completion is proven by execution), SH-29, the user's allowance.

**FF-6 Judge the result, not the ritual.** Success is a better-grounded decision, a repaired premise, a defensible alternative, or a sound plan surviving a real challenge; a short "support" verdict is a valid outcome. No issue quotas, no new rules added only because GPT suggested structure. After about five real reviews, compare the ledger's calls and usage with the useful changes and revisit the model defaults. Why: AI-15, AI-17.

## Model choice (choose before the call)

| Batch | Model, effort |
|---|---|
| Not worth a call | none |
| Narrow, clear question | `gpt-6.2-sol` `low` |
| Normal well-prepared batch | `gpt-6.2-sol` `medium` (default) |
| Interdependent ambiguities, a Medium answer risks a second call | `gpt-6.2-sol` `high` |
| Rare reframing where the strongest model matters | `gpt-6.3-astra` `low`, `medium` only with a stated reason |

Astra costs several times Sol per token (exact rates: the design record, one document). No automatic xhigh, max or Sol-to-Astra ladder. Model ids measured in `~/.codex/models_cache.json` on 2026-12-18; recheck if the launcher rejects one.

## Flow

1. **Frame.** Decision statement, scope, what the user fixed, what success means (`work-rules-collab`). Decide whether any question is FF-1 worthy; if none, run the parent skill without GPT.
2. **Claude pipeline.** Sonnet research and lenses, opus synthesis and self-review, per `agent-ops`, `deepflow`, `verify-fanout`.
3. **Packet.** Write `request.md` in the project's planning folder, e.g. `<project>/planning/fusionflow/<yyyymmdd>-<slug>/`, using `reference/packet.md`. Run its preflight.
4. **Call.** `python ~/.claude/skills/fusionflow/scripts/gpt_review.py --request <dir>/request.md --out-dir <dir> --model <m> --effort <e> --cd <folder holding allowed sources>`. Timeout default 15 min.
5. **Adjudicate.** FF-3 table, revise the plan in place (VF-15, VF-16), re-verify the affected parts with Claude.
6. **Report in Korean.** Recommendation, what GPT changed, what was rejected and why, open disagreement and what would settle it, model and effort, calls used this session, usage if the run recorded it.

**Where it attaches.** buildflow: one boundary per cycle, normally the integrated plan before G1; at G2 instead only when the real uncertainty is a contract choice; never both by default. deepflow: after §6, when the decision is high-stakes and the panel shared one framing. Standalone: when the user hands over a finished plan for GPT review, start at step 3.

A lesson revises the rule it belongs to in one or two lines with its measured date (AI-17).
