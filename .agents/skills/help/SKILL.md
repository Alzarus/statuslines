---
name: help
description: Orient the user. Use when they ask for help, seem lost, ask "where are we", "what now", "what can you do", or are new to the project or to coding agents.
---

# help

The user may not be a developer. Answer in their language, in plain words, without jargon you do
not explain. Keep the whole answer short enough to read in a minute.

## 1. Find out where things stand

Read, without changing anything:

- `PROGRESS.md`: the current task (Now), what comes next (Next), the last log entries
- `git status` and `git log --oneline -5`: unsaved work and recent changes
- `npx pctto doctor`: whether the harness itself is healthy

## 2. Answer in four short parts

1. **Where we are**: the project in one sentence, the current task, and whether anything is
   broken or half done.
2. **What you can do next**: two or three concrete options, the recommended one first, each as a
   sentence the user can copy and send to you (for example: "Continue the login task").
3. **What I can do for you**: the skills below, one line each, only those that fit the moment.
4. **Where to look**: the file to open for more detail (`PROGRESS.md`, a task card, an ADR).

If something is wrong (failing doctor check, uncommitted work, a task with no card), say it
first and offer the fix.

## Skills in this project

| Ask for | When |
| ------- | ---- |
| `resume` | Starting a session; picks up where the last one stopped |
| `new-task` | Starting new work; writes a task card with acceptance criteria |
| `log-progress` | Finishing work; records what was done and how it was checked |
| `new-decision` | Making a choice that is hard to undo; writes an ADR |
| `adapt-harness` | After setup or when the technology changes; tailors the rules to the stack |
| `retrospective` | After something went wrong; improves the rules so it does not repeat |
| `help` | Any time you are unsure what to do |

## Commands

| Command | What it does |
| ------- | ------------ |
| `npx pctto doctor` | Checks the harness and says how to fix each problem |
| `npx pctto sync` | Updates the agent copies after a skill in `.agents/` changes |
| `npx pctto detect` | Shows which technologies and agents the project uses |

Do not start any work from this skill. Wait for the user to choose.
