---
name: refresh
description: Refresh the project index. Finds new, changed, moved and deleted Claude Code projects and rewrites the index that every session loads.
when_to_use: The user runs /omnidex:refresh, or asks to refresh, rebuild or preview the project index.
argument-hint: "[preview]"
disable-model-invocation: true
---

# Refresh the project index

One dependency-free Python script does the work:
`${CLAUDE_SKILL_DIR}/../../scripts/project_index.py`. Run it with `python` on Windows (not
`python3`, which may be the Microsoft Store stub) and `python3` elsewhere.

## What the user asked: `$ARGUMENTS`

- empty: run the script with `refresh`.
- `preview`: run `refresh --out-dir <a temporary folder>` and show the index files it wrote
  there. A preview changes nothing: not the profile folders, not the cache.

If the script answers that there is no config, this is a first run: read
`${CLAUDE_SKILL_DIR}/../setup/SKILL.md` and follow its **First run** steps.

Tell the user the result in their language, briefly: how many projects, which are new,
which are missing, which have no description, which folders were skipped or left unassigned,
which files were written.
Their language is the one they write in; when they have typed only the command, it is the
language of the script's summary, which follows their display language.

## Rules

- The script only reads the user's projects. Never change files inside them.
- Do not open session transcripts (`*.jsonl`) yourself.
- Do not edit `project-index.md` between its markers; it is regenerated. Notes outside the
  markers are kept.
- Nothing is sent over the network.
