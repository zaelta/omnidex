---
name: doctor
description: Report what the project index sees on this machine without changing anything. Lists the Claude Code config folders, accounts, project counts, the language in use and what is installed.
when_to_use: The user runs /omnidex:doctor, or asks why a project is missing from the index, which accounts were found, or which language the tool uses.
argument-hint: "[lang]"
disable-model-invocation: true
---

# Check the project index

Run `${CLAUDE_SKILL_DIR}/../../scripts/project_index.py` with `python` on Windows (not
`python3`, which may be the Microsoft Store stub) and `python3` elsewhere.

- `$ARGUMENTS` empty: run `doctor` and explain the result in the user's language. It writes
  nothing.

The user's language is the one they write in. When they have typed only the command, use the
first display language on the `Language` line of the output, not English.
- `lang`: run `lang-check` and say which language is used and from which file.

Things worth pointing out:
- A folder marked `same account as` is a second folder of one account.
- `session folders without a path`: Claude Code keeps sessions for folders that are no longer
  in its project list. They are only counted; opening the project once in Claude Code, or
  `setup --include PATH`, brings it into the index.
- `No translation for '<code>'`: offer to write one. The steps are in the **Languages**
  section of `${CLAUDE_SKILL_DIR}/../setup/SKILL.md`.
- A project the user expects but does not see: it is listed by `/omnidex:refresh` as
  skipped (no project file in the folder), excluded, or unassigned (found only by the disk
  scan, and no assignment rule matches). `setup --include PATH` indexes a folder anyway.
