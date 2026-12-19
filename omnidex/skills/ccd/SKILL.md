---
name: ccd
description: Set up or remove the quick ways to open a project in its own Claude session. Installs the ccd terminal command and the short /go command.
when_to_use: The user runs /omnidex:ccd, or asks to set up, fix or remove ccd or /go.
argument-hint: "[remove]"
disable-model-invocation: true
---

# ccd and /go

Both open a project from the index in its own Claude session, under the account (profile)
that project belongs to. They read the tool's cache only, so they answer at once.

- In a terminal: `ccd` lists the projects as a numbered folder tree (`-l` adds descriptions,
  `-a` draws it in ASCII). `ccd <name|number> [task]` switches to the folder and starts
  Claude there, with the task as the first message. `ccd -n …` uses a new tab, `-p LABEL`
  picks the profile. A name can be part of the name, the alias, a folder, or description words.
- In a Claude session: `/go` lists them, `/go <name|number> [task]` opens one in a new tab.
  A hook answers `/go` before the message reaches the model, so it costs no tokens.

## What the user asked: `$ARGUMENTS`

Run `${CLAUDE_SKILL_DIR}/../../scripts/project_index.py` with `python` on Windows (not
`python3`, which may be the Microsoft Store stub) and `python3` elsewhere.

Talk to the user in the language they write in. When they have typed only the command and
this conversation does not show their language yet, run `doctor` first and use the first
display language on its `Language` line, not English.

**Set up** (empty arguments). Ask first, naming all three changes, then run:
1. `go-install`: writes a small personal skill, `skills/go/SKILL.md`, into each profile
   folder. A plugin's own commands are always typed as `/omnidex:…`; this is what
   makes the short `/go` exist. A `go` skill that is not ours is left alone.
2. `hook-install`: adds one UserPromptSubmit hook to each profile's `settings.json`. Say
   plainly what it does: it runs on every message the user sends, looks at the first word,
   and acts only when that word is `/go`. Other settings and other hooks stay as they are.
3. `shell-install`: adds a `ccd` function between marker lines to the shell profile:
   `$PROFILE` for Windows PowerShell (`--shell pwsh` for PowerShell 7), `~/.bashrc` or
   `~/.zshrc` elsewhere (`--file PATH` to choose another). Other lines stay as they are.

Then tell the user: open a new terminal for `ccd`, and a new Claude session for `/go`.

If `shell-install` prints a NOTE about PowerShell's execution policy, `ccd` will not load
until the policy allows the user's own scripts. Explain this and show the command from the
note. It changes a security setting of the user's machine: run it only if the user asks you
to, and never with `-Scope LocalMachine` or a policy looser than `RemoteSigned`.

**Remove** (`remove`). Ask first, then run `shell-uninstall`, `hook-uninstall` and
`go-uninstall`.

## Notes

- All three reach every profile in the config at once: `/go` and `ccd` work in a profile
  even if the plugin itself is installed only in another one.
- If the user declines the hook, `/go` still works, through the model: slower, a few tokens.
- `setup --natural-switch on` also lets the hook answer one-line switches without a prefix
  ("switch to Alpha", "Alpha'ya geç") when the word names exactly one project. It is off by
  default, because a sentence that merely starts that way would open a tab.
- `ccd`, `/go` and the index point at a copy of the script in the tool's data folder
  (`runtime/`), which the plugin refreshes itself; nothing breaks when the plugin updates.
