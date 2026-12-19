---
name: setup
description: Set up or change the project index. Chooses which Claude Code accounts (config folders) are indexed and how, which folders are left out, and links the index into the user-level CLAUDE.md.
when_to_use: The user runs /omnidex:setup, uses the project index for the first time, or asks to change its profiles, mode, excluded folders, assignment rules or language, or to link or unlink it.
argument-hint: "[link | unlink | lang]"
disable-model-invocation: true
---

# Set up the project index

One dependency-free Python script does the work:
`${CLAUDE_SKILL_DIR}/../../scripts/project_index.py`. Run it with `python` on Windows (not
`python3`, which may be the Microsoft Store stub) and `python3` elsewhere, for example:

```
python "${CLAUDE_SKILL_DIR}/../../scripts/project_index.py" doctor
```

Talk to the user in the language they write in, in every message and question. When they
have typed only the command, use the first display language on the `Language` line that
`doctor` prints (`tr-TR` is Turkish, `de-DE` German, …), not English.

## What the user asked: `$ARGUMENTS`

- empty: do **First run** below. With a config already there, start from it and change only
  what the user asks for.
- `link` / `unlink`: ask first (see **Rules**), then run the command.
- `lang`: see **Languages**.

## First run

1. Run `doctor`. Show the user the config folders it found: account type, suggested label,
   last use, project counts. If its `Language` line says there is no translation for the
   user's language, offer to write one (see **Languages**).
   - A folder marked `same account as` is a second folder of one account. Suggest leaving it out.
   - A folder with the NOTE about `/login` switching holds projects of several accounts.
     Explain that its projects are not tied to one account, so per-account indexes cannot
     separate them.
2. Ask the user, in one message, with your suggestions:
   - which folders are profiles, and their labels (`team`, `pro`, …);
   - the mode: `separate` (default: every profile sees only its own projects), `single`
     (one profile only) or `unified` (one list for all profiles). If they choose `unified`,
     show this warning word for word and ask which projects to keep out (`--unified-exclude`):
     "Unified mode puts the project names, paths and descriptions of every profile into
     every profile's context. If one profile is a work account, its projects become visible
     to your other account, and the reverse."
   - folders to exclude (backups, copies), as globs: `~/Desktop/old-copies/**` for one
     place, `**/archive/**` for a folder name at any depth;
   - assignment rules for projects that only the disk scan finds (not opened in any
     profile yet): `C:/Work/**=team`, or `C:/Work/**=team,pro` for projects the user works
     on from both accounts. Projects that match no rule are listed as "unassigned" and stay
     out of the index until the user opens them in a profile. A project opened in a profile
     is in that profile's index without any rule.
3. Run `setup` with their answers, e.g.
   `setup --profile team=~/.claude --profile pro=~/.claude-work --exclude "~/Desktop/old-copies/**" --assign "C:/Work/**=team"`.
   Add `--reset` to start over. Other flags: `--mode`, `--single LABEL`, `--language tr`
   (the index Claude reads; English or Turkish), `--ui-language CODE`, `--root PATH` (disk
   scan roots), `--include PATH` (index a folder that has no project file).
4. Run a preview, `refresh --out-dir <temporary folder>`, and show the index files. A
   preview changes nothing.
5. When the user approves, run `refresh`. It writes `project-index.md` into each profile folder.
6. Ask before `link`. It adds this block to each profile's own `CLAUDE.md`
   (`~/.claude/CLAUDE.md`, or `CLAUDE.md` in the `CLAUDE_CONFIG_DIR` folder):
   ```
   <!-- BEGIN project-index (auto-generated) -->
   @project-index.md
   <!-- END project-index -->
   ```
   Lines outside the markers are never changed. New sessions load the index; running
   sessions do not.
7. With more than one profile: Claude Code installs a plugin per profile, so the
   `/omnidex:…` commands exist only where the plugin is installed. The index, `/go` and
   `ccd` cover every profile from here. Offer to install the plugin in the others too, so
   the commands are there as well: for each, with `CLAUDE_CONFIG_DIR` set to that profile's
   folder, run `claude plugin marketplace add <source>` and
   `claude plugin install omnidex@<marketplace>`. Take the source and the marketplace name
   from `claude plugin marketplace list` in this profile (the entry this plugin came from),
   so the other profile gets the same copy the same way; a GitHub source that worked here
   also has its sign-in here. Use `zaelta/omnidex` and `zaelta` only when the list does not
   show it. Then tell the user that each profile updates its plugin on its own.
8. Offer `/omnidex:ccd`: the `ccd` terminal command and the short `/go` command, which
   open a project in its own session.

## Languages

What the script shows the user directly (`ccd`, `/go`, the HTML page, the refresh summary)
comes from `scripts/locales/<code>.json`. The code is the OS display language: the Windows
display-language list, `LANG`/`AppleLanguages` on macOS, `LANGUAGE`/`LANG` on Linux.
`setup --ui-language CODE` overrides it (`auto` goes back). English and Turkish are bundled;
with no file for any preferred language, English is used.

For another language, you write the translation, in this conversation:
1. Read `${CLAUDE_SKILL_DIR}/../../scripts/locales/en.json`.
2. Translate the values only. Keep every key, every `{placeholder}` and the `one`/`other`
   plural keys (one plain string is fine where the language has no plural). Set `_language`
   to the language's own name, `decimal` to its decimal separator.
3. Write it to `<data dir>/locales/<code>.json`, the path `doctor` and `lang-check` print. A
   file there survives updates and wins over a bundled one.
4. Run `lang-check --file <that path>` and fix what it reports. A string that still fails is
   shown in English, so a mistake never breaks a command.

## Rules

- The script only reads the user's projects. Never change files inside them.
- `link` and `unlink` change the user's own `CLAUDE.md`: ask first, every time.
- Do not open session transcripts (`*.jsonl`) yourself. The script reads only their file
  times, and the first `cwd` value when `.claude.json` has no path for a folder.
- Do not edit `project-index.md` between its markers; it is regenerated. Notes outside the
  markers are kept.
- The config lives in the user's app-data folder (`%APPDATA%\claude-project-index\config.json`
  on Windows, `~/Library/Application Support/claude-project-index` on macOS,
  `~/.config/claude-project-index` on Linux). One config serves all profiles. Edit it directly
  for `keywords` (stack words looked for in CLAUDE.md) and `claude_md_lines`. The same folder
  holds `state.json` (cache), `runtime/` (a copy of the script for `ccd` and `/go`) and,
  after a view, `project-index.html`.
- Nothing is sent over the network.

## Using the index

After `link`, the index is in context in every new session. To suggest similar projects for
a new one, read the `similar` field and the stack of the closest entries, then read their
CLAUDE.md files. No script run is needed for that.
