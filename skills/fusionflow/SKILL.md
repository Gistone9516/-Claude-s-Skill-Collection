---
name: fusionflow
description: How Claude works with GPT (gpt-6.3-astra through the installed Codex CLI) as an independent partner - GPT may originate the plan, direct investigation and sub-agent briefs, lead a domain the user hands it, or review; Claude keeps operations and execution. Requests to GPT are written as a reference, not instructions. Up to 10 calls per session without asking. Triggers - fusionflow, GPT, GPT 컨펌, GPT 검토, GPT랑 상의, Claude GPT 협업, 교차 검토, cross-model; also self-activated at the start of planning, design direction, root-cause analysis or any consequential direction choice, and whenever the user names GPT lead. Not for facts, routine edits or deterministic checks; buildflow alone is the path when GPT is not wanted.
---

# fusionflow — working with GPT

Rules: FF-7..FF-12 (6). FF-1..FF-6 (v1, "one review per planning batch, budget 2") were retired on 2026-12-21 and are not reused. Writing a request: `reference/consultation.md`. Launcher: `scripts/gpt_review.py`. Design record: `reference/redesign-2026-12-21.md` (GPT's proposal, adopted as direction C) and `reference/handoff-2026-12-18.md` (v1, history only).

User decisions 2026-12-21: GPT usage is roomier than expected, so use it more strategically and intervene in judgment more often; default `gpt-6.3-astra` `medium`; 10 calls per session before asking. Requests are a work reference, not work instructions: "자율 탐색, 자율 기획, 자율 판단을 보장해줘야 해. 사용자 기반 규칙을 모티베이션 하고 있지만, 언제나 그 규칙이 옳다는 위험한 전제를 깔면 안돼." What they want from GPT: "기존의 시스템을 개선하는 것에서 그치는게 아니라, 규칙을 벗어난 훨씬 더 나은 방향을 제시하는 것". buildflow stays the GPT-less path (2026-12-18).

| Who | Owns |
|---|---|
| User | What is worth doing, which trade-offs, which direction |
| Opus | Continuity, the environment, running investigations, integration, execution |
| GPT | Interpreting the problem, originating plans, directing investigation, judgment; may hold intellectual lead |
| Sonnet | Reach for both: focused investigation, experiments, competing interpretations |

## Rules

**FF-7 GPT meets the problem before Claude's solution.** Independence depends on what arrives when: a candidate, numbered questions and selected evidence anchor a reader no matter what the brief says (GPT, 2026-12-21). For originating or direction work, give GPT the user's words, the history and access to the material, and keep Claude's candidate out or in a separate file to compare after both views exist. For reviewing a finished artifact, give the artifact and its reasons directly; withholding them weakens the review. Why: AI-4 (one model's framing is a shared blind spot), the user's premise that Claude turns open planning into procedure too early.

**FF-8 Call where GPT's own judgment helps most right now; call again while it keeps paying.** Four arrangements, chosen, not staged: independent origination (ambiguous problem, project start, an approach that keeps disappointing), joint investigation (GPT forms hypotheses and asks for measurements, Claude runs them), domain lead (the user names GPT lead, as for design on 2026-12-19), independent review. Call again when the artifact changed materially, new evidence arrived, a different problem surfaced, or a disagreement became answerable; stop when the next call would repeat the same opinion on the same evidence, or what remains needs execution or a user preference. GPT's approval or consensus is never the stop signal (AI-5 holds for GPT too). In a long collaboration, return now and then to the user's original purpose: in the 2026-12-19 audit GPT poured effort into security until the user said "어차피 개인 용이야. 보안보다 사용성 패치를 얼른 하라고". Allowance: 10 calls per session (`--status`); announce each call in one line, e.g. `GPT 4/10 · astra medium · 모바일 조작 구현 검토`; above 10, one AskUserQuestion, then `--extend N --approval "<their words>"`. A general "use it more" is not a number. Calls are counted apart from G-22 agent counts. Why: the user's 2026-12-21 decisions; the 18-round audit found two severe defects that a single consultation could not have, because the evidence did not exist yet.

**FF-9 Claude keeps operations; GPT may hold the intellectual lead.** Opus executes, integrates and checks claims against evidence, and corrects a factual error with that evidence. It does not overrule GPT on taste, priority, architecture or working method alone. When GPT proposes departing from an existing rule, skill or user-approved practice, Opus does not dismiss it: the user gets GPT's proposal as written, Opus's assessment, and the choices, with equal weight (DF-4 applies to both sides). Under a domain lead GPT sets direction and priorities there; Opus raises conflicts with feasibility, other domains, the user's intent or verified facts, and unresolved ones go to the user. Actual operating boundaries do not move on GPT's say: permissions, G-22 approval, irreversible or outward-facing actions, secrets. Why: the user named Opus's rule-following as the limit; AO-2's exclusivity is relaxed for GPT-engaged work (see "Scope").

**FF-10 GPT may direct the investigation and write the sub-agent briefs.** For a broad investigation, Claude and GPT each propose lines of inquiry without seeing the other's first, then merge, dropping true duplicates and keeping different approaches; neither model monopolises the spectrum (AI-4 at the next level up). GPT's briefs need not be critics: a constructive alternative, a reconstruction of the user's experience, a search for evidence the work is unnecessary, an attempt with far less machinery, an experiment separating explanations. Claude adds the mechanics (files, tools, paths, return size, evidence tags per AO-16) and does not change the substance except for infeasibility; a substantive change keeps GPT's original next to the executed version. GPT gets the paths to the raw agent reports, not only Claude's summary, so it can see what Claude discarded. Codex sub-agents stay off unless a GPT-family investigation adds something (`--agents`), and then count under G-22. Why: user 2026-12-21; AI-10 (relay drops the finding).

**FF-11 Only through the launcher; evidence access is part of the result.** `scripts/gpt_review.py` runs Codex read-only, `--ephemeral`, with explicit model and effort, UTF-8 bytes on stdin (SH-29), never retries, and counts every call that may have reached the model. From an elevated parent it relaunches itself as a `/rl LIMITED` task, because the sandbox otherwise kills powershell, git and node with 0xC0000142 (2026-12-19). It records how many commands GPT ran and how many failed; an `evidence_warning` means a "done" may rest on files GPT never opened (audit rounds 1-2, 2026-12-19), so check what the answer could not see and supply it (screenshots via `--image`, command output, an excerpt) rather than accept the verdict. Without a review the launcher reported `done`, say GPT was not consulted; never present Claude's view under GPT's name. Do not change Codex login, plan or global sandbox settings. Keep a project's request and answer folders together (`<project>/planning/fusionflow/<yyyymmdd>-<slug>/`) so a later call can read its history, and give an occasional fresh pass without prior verdicts when accumulated assumptions are the worry. Why: AI-8 (a success signal is not verification).

**FF-12 Judge the collaboration by what it changed.** After each meaningful collaboration, one line in the project's record: new defect or insight, avoided rework, direction changed, unsupported recommendation, needless investigation. An adopted recommendation is weak evidence by itself, because Claude is predisposed for or against kinds of advice. GPT designed part of its own expanded role (2026-12-21 review), so this record is what revisits the arrangement. Why: AI-15, AI-17; GPT's own conflict-of-interest note.

## Model

`gpt-6.3-astra` `medium` by default, verification included. `high` for a hard, consequential judgment, with the reason stated. `gpt-6.2-sol` only when the user asks for economy or Sol has proved adequate on that recurring kind of task. Ids measured in `~/.codex/models_cache.json` on 2026-12-18; recheck if the launcher rejects one.

## Scope of the relaxed rules

Only in work GPT is engaged in (user decision 2026-12-21); sessions without GPT, and buildflow, keep the rules unchanged:
- `agent-ops` AO-2: GPT may own synthesis, design judgment, investigative direction and plans; execution stays Claude's.
- `agent-ops` AO-24: a GPT design lead may replace part or all of the design pair.
- `verify-fanout` VF-21 and CLAUDE.md G-10: GPT-designed investigation or direct reading that covers both lenses may replace the brief pair.
- `deepflow` §2-§3: GPT or joint lens composition; the fixed six-field answer only for deliberately adversarial panels. No timing limit on calling GPT from deepflow or buildflow.
Unchanged: G-22, the evidence discipline of `verify-fanout`, buildflow itself.

## Running a call

1. Write `request.md` from `reference/consultation.md` in the project's planning folder.
2. `python ~/.claude/skills/fusionflow/scripts/gpt_review.py --request <dir>/request.md --out-dir <dir> --cd <where GPT should start>` (add `--image`, `--effort high`, `--model` as needed). Long runs go in the background; default timeout 25 min.
3. Read the answer whole and its `evidence_warning`; act under FF-9; report to the user in Korean: what GPT proposed, what Claude did with it and why, open disagreements, calls used and tokens.

A lesson revises the rule it belongs to in one or two lines with its measured date (AI-17).
