---
name: retrospective
description: Improve the harness from evidence of what went wrong. Use after a bug escaped, after repeated corrections from the human, or at the end of a milestone.
---

# retrospective

1. Gather evidence: recent `PROGRESS.md` entries, surprises recorded in task cards, reverted
   commits, review comments, failures the quality gate did not catch.
2. For each recurring problem, classify the cause:
   - hallucination: the agent invented an API, file, requirement or fact
   - reasoning error: the logic was wrong even though the facts were right
   - missing context: the information existed but the agent was not pointed to it
   - missing gate: a tool could have caught it and did not run
3. Propose the smallest fix for each: a line in AGENTS.md, a guide, a new check in CI, a new
   permission rule, an example in the code. Prefer a tool over prose.
4. Present the proposals to the human. Apply only what is approved, and log it in PROGRESS.md.
