---
name: adapt-harness
description: Tailor this repository's agent harness to its actual stack. Use right after `pctto init`, when a new technology enters the project, or when the agents keep making the same kind of mistake.
---

# adapt-harness

Goal: turn the generic harness into one that knows this project's stack, with every rule traceable
to a source. You propose; a human approves.

## Steps

1. **Detect.** Run `npx pctto detect` and read the manifests it found (package.json, *.csproj,
   pyproject.toml, go.mod, compose.yaml and similar). List languages, frameworks, versions, test
   runner, linter, formatter and build tool. Write down what you could not determine.
2. **Research.** For each framework, read its official documentation for the installed major
   version. Collect only what changes how an agent should work here: the quality-gate commands,
   lint and type-check settings, testing conventions, common pitfalls, security advice. Keep the
   URL of every source. If you cannot confirm something, mark it `[SOURCE REQUIRED]`; never fill
   the gap from memory.
3. **Propose.** Write a draft ADR in `docs/adr/` (use the template) containing:
   - the quality gate: one command that runs format check, lint, type check and tests
   - stack rules to add to AGENTS.md (at most ten lines; everything longer goes to
     `docs/guides/<stack>.md`)
   - permissions to add to `.claude/settings.json` (commands the agent may run without asking)
   - checks that should be enforced by tools instead of by prose, and which tool
4. **Ask.** Show the ADR to the human and stop. Do not change AGENTS.md, settings or CI before
   approval.
5. **Apply.** After approval: update AGENTS.md (Context: Stack; Output: quality gate), write the
   guide, adjust settings, mark the ADR as Accepted, log the change in PROGRESS.md, and run
   `npx pctto doctor`.
6. **Share (optional).** If the result is reusable beyond this project, offer to export it as a
   stack pack for the pctto repository (see CONTRIBUTING.md there).

## Quality bar

- Every rule has a reason and a source.
- A rule that a tool can enforce is enforced by the tool; the prose only says which tool.
- AGENTS.md stays under 150 lines.
