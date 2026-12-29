# omnidex

A Claude Code plugin that keeps a short index of all your Claude Code projects and loads it
into every session, so Claude finds a project by name without asking for its path. `/go`
inside Claude Code and `ccd` in a terminal open a project in its own session, under the
Claude Code account it belongs to.

Full documentation, install steps and a demo: https://github.com/zaelta/omnidex

## Install

On Claude Code 2.1.275 or later, in one step:

```
/plugin install omnidex --marketplace zaelta/omnidex
```

On older versions:

```
/plugin marketplace add zaelta/omnidex
/plugin install omnidex@zaelta
```

Then run `/omnidex:setup`.

## Commands

| Command | What it does |
|---|---|
| `/omnidex:setup` | First run and later changes: accounts, excluded folders, rules, language |
| `/omnidex:refresh` | Rebuild the index |
| `/omnidex:view` | Open the index as a local page in the browser |
| `/omnidex:doctor` | Show what the tool sees on this machine; changes nothing |
| `/omnidex:ccd` | Install or remove `ccd` and `/go` |

## What it runs, reads, writes and sends

**Runs.** One Python script, `scripts/project_index.py`, using only the standard library.
The commands above start it. It installs no packages and downloads nothing.

**Reads, and never changes:**
- in each Claude Code config folder: the project list in `.claude.json`; the account type
  and the account and organization IDs from the same file, only to tell accounts apart
  (they are used while the command runs and never written anywhere; the e-mail address is
  never read); folder names and file dates in `projects/`, and the date of
  `history.jsonl`. It never opens a session file, your chat history or Claude's memory.
- in each project: the first lines of `CLAUDE.md`; if they give no description, the first
  lines of the README and then of up to three other `.md` files in the project's top
  folder; file names, and project files such as `.csproj` or `package.json`, for the stack
  and a description.
- optionally, folder names on your drives, to find folders with a `CLAUDE.md` that were
  never opened in Claude Code.

**Writes**, and asks before anything outside its own data folder:
- `project-index.md` in each config folder;
- three marked lines in that folder's `CLAUDE.md` that import the index (`/omnidex:setup`,
  after asking);
- its own data folder: `%APPDATA%\claude-project-index` on Windows,
  `~/Library/Application Support/claude-project-index` on macOS,
  `~/.config/claude-project-index` on Linux;
- with `/omnidex:ccd`, after asking: a small `/go` skill in each config folder, one
  `UserPromptSubmit` hook entry in each `settings.json`, and a `ccd` function between
  marker lines in your shell profile. `/omnidex:ccd remove` takes all three out again.

**The hook** runs on every prompt you send. It acts only when the prompt starts with
`/go`: it answers from the index, so the prompt never reaches the model, and it stores
nothing. Its code is `cmd_hook` in `scripts/project_index.py`.

**Opens** new terminal tabs that start `claude` in a project folder (Windows Terminal,
Terminal on macOS, GNOME Terminal, Konsole or Xfce Terminal on Linux), and the default
browser for `/omnidex:view`, on a local HTML file.

**Sends nothing.** No network access, no telemetry. The HTML page loads no external files
and blocks network requests with a Content-Security-Policy. E-mail addresses, and lines
that look like keys, tokens or passwords, are kept out of the index.

## License

Apache License 2.0. Copyright 2026 zaelta (Murat Can Özkan).
