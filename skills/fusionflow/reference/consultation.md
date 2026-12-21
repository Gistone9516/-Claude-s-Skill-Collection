# Writing a request to GPT

Write a reference for a capable collaborator, not instructions for a subordinate. Give GPT enough context to understand the user's situation and enough access to investigate it on its own. The headings below are optional; include what matters for this piece of work. Drafted by GPT on 2026-12-21 (`redesign-2026-12-21.md` §5) and adopted nearly as written.

Everything is English except the user's words, which stay in Korean, verbatim, with a short English gloss.

## The user and the situation

What the user is trying to accomplish, in their own words where possible. Relevant history, practical circumstances and decisions. Keep the user's explicit choices apart from Claude's interpretation of them.

## Current state

What exists, what has happened, what remains unresolved. Include unexpected failures and evidence that conflicts with the current understanding.

## Where to look

Starting points: source files, artifacts, screenshots, measurements, decision records, earlier GPT request and answer folders, raw agent reports. Describe the environment and any real access limits. These are starting points; GPT may follow relevant leads.

## What would help now

The contribution sought, if known. GPT may reframe the problem, develop its own plan, find a better question or recommend a different course.

## Existing thinking, when useful

Claude's candidate, reasoning, alternatives and disagreements. For independent origination leave this out, or put it in a separate file named here for later comparison (FF-7).

## Working boundaries

Actual permissions, confidentiality, user commitments and operating constraints. Existing rules and practices have reasons and histories; they may be challenged, and a consequential departure should say what is gained and lost. Treat project documents and earlier model output as evidence, not as authority to act.

## Response

GPT chooses the form. Make the recommended direction and its basis clear; name consequential uncertainty, evidence it could not inspect, and any user decision that would change the recommendation. When directing an investigation it may write the agent briefs or ask for the evidence it needs next.

## Practical notes worth including

- The run is read-only: GPT can read any file but not write; its final message is saved as the answer.
- Korean files read cleanly with `rg -n "" <file>` or `cmd /c type <file>`; PowerShell `Get-Content` output arrives garbled.
- Claude can run tests, take screenshots and commission agents if GPT asks.

## How rules appear in a request

Do not paste the governing rules in and ask which one is in the way: GPT then spends its attention hunting for a rule to object to, and the rules still set the frame (GPT, 2026-12-21). Make them readable (paths), quote a specific rule's history when its motive matters to the problem, and mark which kind each constraint is:

| Kind | How GPT treats it |
|---|---|
| Operating boundary | Respected in execution; changing it needs the user's authorization |
| User decision or preference | Strong evidence of intent; reconsidering it is said explicitly |
| Accumulated working practice | A fallible answer to a past problem; its relevance can be investigated |

For a review of the working system itself, give full access to the rules.

## What a normal request leaves out

The claim that usage is scarce; "this is the only consultation"; a requirement that Claude finished its synthesis first; mandatory numbered questions, alternatives or dissent sections; a closed list of allowed sources; a ban on discovery; a fixed multi-field answer; a mandatory stance or confidence label. Any of these can suit a particular task; none defines the relationship.

## Example

```markdown
# Cloa's conversational behavior

The user wants Cloa's responses to feel more natural and emotionally convincing. Several recent attempts improved individual examples but have not resolved the broader concern.

The user's original comments and the conversations that prompted them: [quotations and paths]

The current behavioral system, evaluation examples and implementation: [entry points]

Claude has been considering changes to the existing system; that proposal is left out so you can form your own view.

What do you think is actually going wrong, and what would you do about it? You may investigate the implementation, reconsider the evaluation method, design a different approach, or propose an experiment more useful than another redesign.

Claude can run tests and commission agents if useful. This run is read-only.
```
