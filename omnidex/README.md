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
  never read); file dates in `projects/`; the first `cwd` value of a session file, only for
  a folder that `.claude.json` has no path for; auto-memory notes marked as project notes.
  `/omnidex:doctor`, which setup also runs first, looks through the first few lines of
  recent session files for the line naming the account, to spot a folder used by several
  accounts. It never
  reads what was said in a session.
- in each project: the first lines of `CLAUDE.md`, the README, and project files such as
  `.csproj` or `package.json` to work out the stack.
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
