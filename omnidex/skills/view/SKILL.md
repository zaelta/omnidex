---
name: view
description: Open the project index as a page in the browser, with profile tabs, search, stack filters, the run summary and the exact text Claude reads.
when_to_use: The user runs /omnidex:view, or asks to see, show or browse the project index.
argument-hint: "[language code]"
disable-model-invocation: true
---

# View the project index

Run `${CLAUDE_SKILL_DIR}/../../scripts/project_index.py view` with `python` on Windows (not
`python3`, which may be the Microsoft Store stub) and `python3` elsewhere.

It refreshes the index, writes `project-index.html` next to the tool's config and opens it
in the default browser. The page is in the user's display language; if `$ARGUMENTS` names a
language code, add `--lang <code>`. Add `--no-open` when there is no desktop to open it on.

Tell the user, in their language, where the file is and what changed in the refresh. Their
language is the one they write in; when they have typed only the command, it is the language
of the script's summary, which follows their display language.

The page loads no external files and blocks network requests. If the script answers that
there is no config, read `${CLAUDE_SKILL_DIR}/../setup/SKILL.md` and follow **First run**.
