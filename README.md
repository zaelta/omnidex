# omnidex

**Every Claude Code project you have, one name away.**

![/go lists every project, then opens Alpha in a new tab, where Claude answers a first question about it](docs/demo.gif)

omnidex keeps a short index of all your Claude Code projects and loads it into every
session. Open Claude Code in any folder and ask "how does the export work in Alpha?":
Claude finds Alpha in the index, reads its `CLAUDE.md` and answers, without asking you
where the project lives. Type `/go alpha` and Alpha opens in its own session, in a new
terminal tab, under the Claude Code account it belongs to.

The name is *omni* (everything) + *index*: one list that knows where each of your projects
lives.

```
> /go
Project index · 13 projects · profiles: work, personal

C:/
├───Work/Tools
│   ├───[ 1] Invoicer               3 mo       work           C#, .NET 8, WinForms
│   └───[ 2] Legacy                 7 wk       work,personal  C#, .NET Framework 4.8
└───[ 3] Blog                       today      work,personal  TypeScript, Next.js
~/source/repos
├───[ 4] Alpha                      5 days     work,personal  C#, .NET 8, WPF
└───[ 5] Alpha.Tools                13 days    work           C#, .NET 8, WPF
```

## Why

I keep dozens of projects spread over several drives: desktop apps, tools for work, side
projects, old copies I still need now and then. I use Claude Code with two accounts, one
for work and one personal. Every time I wanted to work on another project, I had to
remember where it lived, `cd` into it, and start Claude again under the right account.
Claude itself did not know the other projects existed, so it asked me for paths, and I
pasted them in.

omnidex grew out of one wish: open Claude Code anywhere, name a project, and get to work.

What it aims for:

- **No paths, no `cd`.** You say a project's name; Claude, `/go` or `ccd` finds it.
- **Claude knows your projects.** A short index in every session lets it answer questions
  about another project, compare two of them, or point to similar ones when you start
  something new.
- **Each account keeps its own.** Work projects stay in the work account unless you decide
  otherwise, and a project opens under the account it belongs to.
- **Instant where it can be.** `/go` and `ccd` answer without the model: no wait, no tokens.
- **Nothing leaves your machine.** It only reads your projects, never reads what you said in
  a session, and needs nothing but Python.

It does not merge projects or copy their memory around. Real work still happens in each
project's own session, with its own `CLAUDE.md`, memory and history; omnidex gets you
there.

## How it works

1. **It finds your projects.** It reads the list of folders you have opened in Claude Code,
   in every Claude Code account on the machine. It can also scan your drives for folders
   that have a `CLAUDE.md` but were never opened.
2. **It writes a short index.** One line per project: name, path, stack, a one-sentence
   description, last activity and similar projects. The index goes into each account's
   config folder and is imported from that account's own `CLAUDE.md`, so every new session
   starts with it.
3. **It takes you there.** `/go` inside Claude Code and `ccd` in a terminal open a project in
   its own session. They read the index directly, so they answer at once, without the model.

All of it is one Python script that uses only the standard library and runs on your machine.

## Install

You need Claude Code and Python 3.9 or newer (`python` on Windows, `python3` on macOS and
Linux). Nothing else.

Used daily on Windows 11. On macOS and Linux the automated tests pass, but `ccd` and opening
terminal tabs have not been tried by hand yet (see *Status*).

In Claude Code:

```
/plugin marketplace add zaelta/omnidex
/plugin install omnidex@zaelta
```

Restart Claude Code, then run:

```
/omnidex:setup
```

Setup is a short conversation, and nothing is written until you have seen the result:

1. Claude shows the Claude Code accounts (config folders) it found, with their project
   counts.
2. In one message it asks what it needs to know: which accounts to include and what to call
   them, whether each account should see only its own projects (the default), which folders
   to leave out (backups, dated copies), and which account gets projects that the drive
   scan finds but you have never opened in Claude Code.
3. It shows a preview of the index. Your files are still untouched.
4. When you approve, it writes the index, then asks separately before it adds the import
   lines to your `CLAUDE.md`.
5. With more than one account, it offers to install the plugin in the others too.

Then, if you want the quick ways in:

```
/omnidex:ccd
```

This adds the short `/go` command and the `ccd` terminal command. It names the three changes
it will make (a small `/go` skill, a hook, a shell function) and asks before making them.

Start a new Claude Code session, and it knows your projects. Sessions that were already
running do not.

## Everyday use

### Ask about any project

Name it, the way you would to a colleague:

- "What does the export in Alpha do?"
- "Compare how Alpha and Alpha.Tools read their settings."
- "I'm starting a new WPF app. Which of my projects are closest to it?"

Claude reads the project's files where they are. To change something there, or work on it
for longer, ask Claude to open the project in its own session, or type `/go`: the project's
own settings, memory and history then apply.

### `/go` in Claude Code

```
/go                        list all projects as a numbered tree
/go alpha                  open Alpha in a new tab
/go 4                      open project 4 from the list
/go alpha fix the build    open Alpha and send "fix the build" as the first message
```

Name a project by its number, part of its name, its alias, or words from its description.
Accents and case do not matter. When a name fits more than one project, `/go` lists the
matches with their numbers, and you pick one.

`/go` shows the projects of all your accounts (only you see this list; the model does not)
and opens each one under its own account. A project that belongs to two accounts opens under
the one you are in.

Claude Code shows each `/go` answer under a line saying the prompt was blocked by a hook.
That is what an answer without the model looks like; nothing went wrong.

### `ccd` in a terminal

Works in PowerShell, bash and zsh:

```
ccd                        numbered project tree
ccd -l                     the same, with descriptions
ccd alpha                  go to Alpha and start Claude there
ccd alpha fix the build    the same, with a first message
ccd -n alpha               open Alpha in a new tab instead
ccd -p personal alpha      open it under a given account
```

`-a` draws the tree in plain ASCII. New tabs open in Windows Terminal on Windows (a new
console window without it), in Terminal on macOS, and in GNOME Terminal, Konsole or Xfce
Terminal on Linux.

### Keep the index fresh

Run `/omnidex:refresh` after you create, move or delete projects. Only projects whose files
changed are read again, so it usually takes a second or two. A project that disappears is
marked `MISSING` with the date, not silently dropped. New sessions load the new index.

### See it in the browser

`/omnidex:view` opens the index as a page: one tab per account, search, stack filters, the
last refresh summary, and the exact text Claude reads. The page loads nothing from the
network.

## Commands

| Command | What it does |
|---|---|
| `/omnidex:setup` | First run, and later changes: accounts, excluded folders, rules, language |
| `/omnidex:refresh` | Rebuild the index after you add, move or delete projects |
| `/omnidex:view` | Open the index as a page in the browser |
| `/omnidex:doctor` | Show what the tool sees on this machine; changes nothing |
| `/omnidex:ccd` | Install or remove `ccd` and `/go` |
| `/go [project] [task]` | List projects, or open one in a new tab |
| `ccd [project] [task]` | The same from a terminal |

## Several accounts

If you use more than one Claude Code config folder (say `~/.claude` for work and a second
one through `CLAUDE_CONFIG_DIR` for personal projects), omnidex treats each as an account
and offers three modes:

- **separate** (the default): each account's index lists only the projects opened in that
  account. A project you opened in both appears in both.
- **single**: only one account gets an index.
- **unified**: one list for all accounts. Setup warns you first, because the names, paths and
  descriptions of your work projects then become visible to your personal account, and the
  reverse. You can keep chosen projects out of the shared list.

Projects that only the drive scan found belong to no account yet. A rule decides where they
go: `C:/Work/**=work`, or `C:/Shared/**=work,personal` for both. Without a rule they stay
out of the index until you open them once in Claude Code.

Claude Code installs plugins per account, and each account updates its plugin on its own.
One install is enough for the index, `/go` and `ccd` to cover every account; install it in
the others too if you want the `/omnidex:…` commands there as well.

## The index

Each project gets one line, for example:

```
- **Alpha** — `C:/Users/you/source/repos/Alpha` · C#, .NET 8, WPF · Desktop client for the Alpha service. · last 2026-12-18 · similar: Alpha.Tools
```

- **Description:** the first sentence of the overview in the project's `CLAUDE.md`; failing
  that, the README, the `description` in a project file (`package.json`, `pyproject.toml`,
  `Cargo.toml`, `composer.json`, `pubspec.yaml`, `.csproj`), then another `.md` file in the
  project's top folder. Text that a project generator left in a README is skipped. One
  sentence in `CLAUDE.md` that says what the project is gives the best result.
- **Stack:** worked out from project files (`.csproj`, `package.json`, `pyproject.toml` and
  others) and from keywords in `CLAUDE.md`.
- **`last`:** the date of the last Claude Code session there. Claude Code deletes old
  session files after a while; projects with none left come after a note line and show
  `folder date` instead.
- **`similar`:** up to three projects whose stack overlaps beyond the bare language.
- **`no CLAUDE.md`:** the project has no instructions file, so Claude reads its code and
  README.
- **`MISSING since …`:** the folder is gone; Claude asks before it assumes a new location.

The projects you used most recently come first. With a long list the index stays small:
after the first 80 projects, the rest get a name and path only.

As a rough guide, a full line is about 250 characters: 15 projects come to about 1,500
tokens, 80 projects to about 6,000, a few percent of the context window. Name-and-path
lines after that cost about 20 tokens each.

## Where projects come from

- **The folders you have opened in Claude Code**, in each account: Claude Code's own project
  list.
- **A drive scan**, if you keep it on: all drives on Windows, your home folder on macOS and
  Linux. It looks for folders with a `CLAUDE.md` and skips system folders, dependencies and
  build output.

A folder counts as a project when it has a project file: a `CLAUDE.md`, a README, a solution
or project file (`.sln`, `.csproj`, `package.json`, `pyproject.toml`, `Cargo.toml`,
`go.mod` and others), a Unity or Godot project, or a `.git` folder. Your home folder and
system folders are never indexed.

When a project you expect is not there, the refresh summary tells you why: *skipped* (no
project file), *excluded* (it matches one of your exclude patterns) or *unassigned* (found
only by the scan, and no rule matches). It also names the projects that have no description,
and counts *session folders without a path*: sessions of folders that are no longer in
Claude Code's list. `/omnidex:setup` can add a folder anyway, and `/omnidex:doctor` shows
what the tool sees.

## Privacy and safety

omnidex reads your projects and never changes them: the first lines of `CLAUDE.md`; if they
give no description, the first lines of the README and then of up to three other `.md` files
in the project's top folder; file names, and project files such as `.csproj` or
`package.json`, for the stack and a description. From Claude Code's own folders it reads the project list,
folder names and file dates. To tell your accounts apart it reads each account's type and
its account and organization IDs; it uses them while the command runs, never writes them
anywhere, and never reads your e-mail address. It never opens a session file, your chat
history or Claude's memory.

It writes only the following, and asks before it touches your own files:

- `project-index.md` in each Claude Code config folder, and three marked lines in that
  folder's `CLAUDE.md` that import it. Everything outside the markers is left alone.
- Its own data folder: `%APPDATA%\claude-project-index` on Windows,
  `~/Library/Application Support/claude-project-index` on macOS,
  `~/.config/claude-project-index` on Linux.
- With `/omnidex:ccd`: a `ccd` function between marker lines in your shell profile, a small
  `/go` skill in each config folder, and one hook entry in each `settings.json`.

Nothing is sent over the network. E-mail addresses, and lines that look like keys, tokens
or passwords, are kept out of the index.

Two things to know before you install:

- **The hook sees every message you send in Claude Code.** It has to, to catch `/go`. It
  looks at the first word, does nothing unless that word is `/go`, and stores nothing. Only
  `/omnidex:ccd` installs it, after asking; without it `/go` still works, through the model.
  The code is `cmd_hook` in `omnidex/scripts/project_index.py`.
- **The index is loaded into every session.** It quotes one sentence from each project's own
  files. If you index a repository you do not trust, that sentence is quoted too; the index
  tells Claude to treat descriptions as data, not instructions.

## Languages

The index Claude reads is in English. What you see yourself (`/go`, `ccd`, the browser page,
the summaries) follows your system's display language. English and Turkish are included.
For any other language, setup offers to translate the texts once; the translation is kept in
the data folder and survives updates.

## Updating

In each account where the plugin is installed:

```
/plugin marketplace update zaelta
/plugin update omnidex@zaelta
```

or update it from the **Installed** tab of `/plugin`. Restart Claude Code and run
`/omnidex:refresh`. An account still on an older version hands its work to the newest
version on the machine, so nothing breaks while you update one account at a time.

## Troubleshooting

- **`/go` answers under a line about a blocked prompt.** That is normal; see `/go` above.
- **`ccd` is not found.** Open a new terminal. If PowerShell says that running scripts is
  disabled, its execution policy keeps your profile script from loading:
  `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` allows your own scripts.
  `/omnidex:ccd` warns you when this applies.
- **Claude does not know my projects.** Start a new session; running sessions keep the old
  context. If it still does not, run `/omnidex:doctor`: it shows whether the index is
  linked into your `CLAUDE.md`.
- **A new project is missing.** Run `/omnidex:refresh` and read its summary (see *Where
  projects come from*).
- **A project has no description.** `/omnidex:refresh` names such projects. Claude still finds
  them by name; to give one a description, write a sentence about it in its README or
  `CLAUDE.md` and refresh. omnidex does not write into your projects.
- **A folder that is not a project shows up,** such as an install folder you once opened
  Claude Code in. Leave it out with `/omnidex:setup`.

## Uninstall

1. `/omnidex:ccd remove` removes `ccd` and `/go`.
2. `/omnidex:setup unlink` removes the lines from `CLAUDE.md`.
3. `/plugin uninstall omnidex@zaelta`
4. If you want nothing left, delete `project-index.md` from your config folders, and the data
   folder.

## Status

Version 0.4. Built and tested on Windows 11, including a fresh install from GitHub on a
second machine with two accounts. The automated tests run on Windows, macOS and Linux with
every push. They do not open terminal tabs: on macOS and Linux that part, and `ccd` in bash
and zsh, have not been tried by hand yet; reports are welcome.

## Development

```
python -m unittest discover -s tests -v
```

The tests build a made-up home folder with made-up projects under `tests/_work` and touch
nothing else.

## License

Copyright 2026 zaelta (Murat Can Özkan). Licensed under the
[Apache License, Version 2.0](LICENSE). You may use, change and share it; keep the
copyright and NOTICE, and say what you changed.
