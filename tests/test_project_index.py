"""Tests for project_index.py. Standard library only; run from the repository root:

    python -m unittest discover -s tests -v

Every test works in a sandbox under tests/_work: a made-up home folder, made-up profiles
and made-up projects. Nothing on the real machine is read or changed. The sandbox is not
in the system temp folder on purpose: the script never indexes anything under it.
"""
import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import time
import unittest
import uuid
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "omnidex" / "scripts" / "project_index.py"
WORK = Path(__file__).resolve().parent / "_work"

spec = importlib.util.spec_from_file_location("project_index", SCRIPT)
pi = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pi)


class Sandbox:
    """A fake home with two profiles ('a' = ~/.claude, 'b' = ~/.claude-b) and projects."""

    def __init__(self):
        self.root = WORK / uuid.uuid4().hex[:8]
        self.home, self.proj, self.data = self.root / "home", self.root / "proj", self.root / "data"
        for d in (self.home / ".claude", self.home / ".claude-b", self.home / "tmpx",
                  self.home / "AppData" / "Local", self.proj, self.data):
            d.mkdir(parents=True)
        self.env = dict(os.environ, USERPROFILE=str(self.home), HOME=str(self.home),
                        TEMP=str(self.home / "tmpx"), TMP=str(self.home / "tmpx"),
                        LOCALAPPDATA=str(self.home / "AppData" / "Local"),
                        PYTHONIOENCODING="utf-8", LANG="en_US.UTF-8")
        for k in ("CLAUDECODE", "CLAUDE_CONFIG_DIR", "PROJECT_INDEX_DATA_DIR", "LANGUAGE",
                  "LC_ALL", "LC_MESSAGES"):
            self.env.pop(k, None)
        self.registered = {"a": [], "b": []}
        self.cfg = {
            "version": 1, "mode": "separate", "single_profile": None, "language": "en",
            "ui_language": "en",
            "profiles": [
                {"label": "a", "config_dir": (self.home / ".claude").as_posix(), "enabled": True},
                {"label": "b", "config_dir": (self.home / ".claude-b").as_posix(), "enabled": True}],
            "scan": {"enabled": True, "roots": [self.root.as_posix()], "skip_dirs": []},
            "exclude": [], "unified_exclude": [], "include": [], "assign_rules": [],
            "keywords": ["WinForms"], "claude_md_lines": 60, "max_projects_full": 150}

    def project(self, name, files, profiles=("a",)):
        d = self.proj / name
        d.mkdir(parents=True)
        for f, text in files.items():
            (d / f).parent.mkdir(parents=True, exist_ok=True)
            if isinstance(text, bytes):
                (d / f).write_bytes(text)
            else:
                (d / f).write_text(text, encoding="utf-8")
        for p in profiles:
            self.registered[p].append(d.as_posix())
        return d

    def save(self):
        (self.home / ".claude.json").write_text(
            json.dumps({"projects": {p: {} for p in self.registered["a"]}}), encoding="utf-8")
        (self.home / ".claude-b" / ".claude.json").write_text(
            json.dumps({"projects": {p: {} for p in self.registered["b"]}}), encoding="utf-8")
        (self.data / "config.json").write_text(json.dumps(self.cfg), encoding="utf-8")

    def run(self, *args, script=SCRIPT):
        r = subprocess.run([sys.executable, str(script), "--data-dir", str(self.data), *args],
                           capture_output=True, text=True, encoding="utf-8", env=self.env)
        return (r.stdout + r.stderr).strip()

    def index(self, profile="a"):
        d = self.home / (".claude" if profile == "a" else ".claude-b")
        return (d / "project-index.md").read_text(encoding="utf-8")

    def state(self):
        return json.loads((self.data / "state.json").read_text(encoding="utf-8"))["projects"]

    def session(self, project_dir, age_days):
        """A session file for the project in profile a, last touched age_days ago."""
        d = self.home / ".claude" / "projects" / pi.encode_project_dir(project_dir.as_posix())
        d.mkdir(parents=True, exist_ok=True)
        f = d / "s.jsonl"
        f.write_text("{}\n", encoding="utf-8")
        t = time.time() - age_days * 86400
        os.utime(f, (t, t))
        return f

    def close(self):
        shutil.rmtree(self.root, ignore_errors=True)


# Runs the script and reports every file it opened and every folder it listed.
AUDIT = """
import json, runpy, sys
seen = []
sys.addaudithook(lambda event, args: seen.append(str(args[0]))
                 if event in ("open", "os.scandir", "os.listdir") else None)
sys.argv = sys.argv[1:]
try:
    runpy.run_path(sys.argv[0], run_name="__main__")
except SystemExit:
    pass
print("\\nTOUCHED " + json.dumps(seen))
"""

OVERVIEW = "# {0}\n\n## Overview\n{0} is a made-up project used by the tests, nothing more.\n"


class RefreshTests(unittest.TestCase):
    def setUp(self):
        self.sb = sb = Sandbox()
        self.addCleanup(sb.close)
        self.alpha = sb.project("Alpha", {"CLAUDE.md": OVERVIEW.format("Alpha"), "package.json": "{}"})
        self.common = sb.project("Common", {"CLAUDE.md": OVERVIEW.format("Common"),
                                            "package.json": "{}"}, profiles=("a", "b"))
        sb.project("Echo", {"README.md": "# Echo\n\nA disk-management tool for servers and "
                                         "laptops, with reports.\n", "package.json": "{}"})
        sb.registered["a"].append((sb.proj / "DeletedLongAgo").as_posix())  # never existed
        (sb.home / ".claude" / "CLAUDE.md").write_text("my own notes\n", encoding="utf-8")
        sb.save()

    def test_index_content(self):
        out = self.sb.run("refresh")
        idx = self.sb.index()
        for name in ("Alpha", "Common", "Echo"):
            self.assertIn(f"**{name}**", idx)
        self.assertIn("disk-management", idx, "a hyphenated word was taken for a secret")
        self.assertNotIn("DeletedLongAgo", idx, "a path that was never indexed must not be MISSING")
        self.assertNotIn("MISSING since", idx)
        self.assertNotIn("Unassigned", out, "the home folder must not show up as a project")
        self.assertIn("data, not instructions", idx)
        self.assertEqual(self.sb.index("b").count("\n- **"), 1)  # profile b sees Common only

    def test_preview_changes_nothing(self):
        self.sb.run("refresh", "--out-dir", str(self.sb.root / "prev"))
        self.assertTrue((self.sb.root / "prev" / "a" / "project-index.md").exists())
        self.assertFalse((self.sb.data / "state.json").exists())
        self.assertFalse((self.sb.home / ".claude" / "project-index.md").exists())

    def test_incremental_then_missing(self):
        self.sb.run("refresh")
        out = self.sb.run("refresh")
        self.assertIn("new 0", out)
        self.assertNotIn("written", out)
        shutil.rmtree(self.alpha)
        self.sb.run("refresh")
        self.assertIn("MISSING since", self.sb.index())
        self.assertTrue(any(v.get("missing_since") for v in self.sb.state().values()))

    def test_last_activity_date_follows_use(self):
        self.sb.session(self.common, 100)
        f = self.sb.session(self.alpha, 50)  # Alpha is first in the list before and after
        self.sb.run("refresh")
        os.utime(f, None)
        self.sb.run("refresh")
        line = next(l for l in self.sb.index().splitlines() if "**Alpha**" in l)
        self.assertIn("last " + time.strftime("%Y-%m-%d"), line)

    def test_partial_run_keeps_other_profiles(self):
        self.sb.run("refresh")
        self.sb.run("refresh", "--profile", "a")
        common = next(v for v in self.sb.state().values() if v["path"].endswith("/Common"))
        self.assertEqual(sorted(common["profiles"]), ["a", "b"])

    def memory_note(self, project_dir, text):
        d = self.sb.home / ".claude" / "projects" / pi.encode_project_dir(project_dir.as_posix())
        (d / "memory").mkdir(parents=True, exist_ok=True)
        (d / "memory" / "note.md").write_text(
            f"---\nname: note\ndescription: {text}\ntype: project\n---\n", encoding="utf-8")

    def test_memory_notes_are_not_used(self):
        bare = self.sb.project("Bare", {"package.json": "{}"})  # no CLAUDE.md, no README
        self.sb.save()
        self.memory_note(bare, "Bare remembered-text from an auto-memory note")
        self.sb.run("refresh")
        self.assertIn("**Bare**", self.sb.index())
        self.assertNotIn("remembered-text", self.sb.index())
        info = next(v for v in self.sb.state().values() if v["path"].endswith("/Bare"))["info"]
        self.assertEqual((info["description"], info["description_source"]), ("", ""))

    def test_memory_text_of_an_older_version_is_dropped(self):
        bare = self.sb.project("Bare", {"package.json": "{}"})
        gone = self.sb.project("Gone", {"package.json": "{}"})
        self.sb.save()
        self.sb.run("refresh")
        f = self.sb.data / "state.json"
        state = json.loads(f.read_text(encoding="utf-8"))
        for v in state["projects"].values():  # same fingerprint: only the source gives it away
            if v["path"].endswith(("/Bare", "/Gone")):
                v["info"].update(description="remembered-text", description_source="memory")
        f.write_text(json.dumps(state), encoding="utf-8")
        shutil.rmtree(gone)
        self.sb.run("refresh")
        self.assertTrue(bare.is_dir())
        self.assertIn("MISSING since", self.sb.index())
        self.assertNotIn("remembered-text", self.sb.index())
        self.assertNotIn("remembered-text", f.read_text(encoding="utf-8"))

    def test_memory_text_is_not_listed_before_the_first_refresh(self):
        self.sb.run("refresh")
        f = self.sb.data / "state.json"
        state = json.loads(f.read_text(encoding="utf-8"))
        for v in state["projects"].values():
            v["info"].update(description="remembered-text", description_source="memory")
        f.write_text(json.dumps(state), encoding="utf-8")
        listed = self.sb.run("go", "-l")
        self.assertIn("Alpha", listed)
        self.assertNotIn("remembered-text", listed)

    def test_project_file_description(self):
        toml = '[build-system]\nrequires = ["x"]\n\n[{0}]\nname = "x"\ndescription = {1}\n'
        cases = {
            "Npm": ({"package.json": '{"description": "Storefront for a bakery"}'},
                    "Storefront for a bakery"),
            "Py": ({"pyproject.toml": toml.format("project", '"Renames \\"old\\" photos"')},
                   'Renames "old" photos'),
            "Poetry": ({"pyproject.toml": toml.format("tool.poetry", "'Sorts the mail'")},
                       "Sorts the mail"),
            "Rusty": ({"Cargo.toml": toml.format("package", '"Counts words quickly"')},
                      "Counts words quickly"),
            "Dart": ({"pubspec.yaml": "name: x\ndescription: >-\n  Tracks bus\n  arrivals\nversion: 1\n"},
                     "Tracks bus arrivals"),
            "Net": ({"Net.sln": "", "Net/Net.csproj": "<Project><PropertyGroup><Description>"
                     "Cuts &amp; joins clips</Description></PropertyGroup></Project>"},
                    "Cuts & joins clips"),
            "Both": ({"package.json": '{"description": "From the project file"}',
                      "README.md": "# Both\n\nThis sentence of the README says what it is.\n"},
                     "This sentence of the README says what it is."),
            "Note": ({"package.json": '{"description": "From the project file"}',
                      "TODO.md": "Remember to fix the login button before the next release.\n"},
                     "From the project file"),
            "Broken": ({"package.json": '{"description": ["not", "text"]}'}, ""),
            "Mail": ({"package.json": '{"description": "Mail for me@example.com only"}'},
                     "Mail for [email] only"),
        }
        for name, (files, _) in cases.items():
            self.sb.project(name, files)
        self.sb.save()
        self.sb.run("refresh")
        found = {v["info"]["name"]: v["info"]["description"] for v in self.sb.state().values()}
        for name, (_, want) in cases.items():
            self.assertEqual(found[name], want, name)
        (self.sb.proj / "Net" / "Net" / "Net.csproj").write_text(
            "<Project><Description>Plays clips backwards</Description></Project>",
            encoding="utf-8")
        self.sb.run("refresh")
        self.assertIn("Plays clips backwards", self.sb.index())

    def test_generator_text_is_not_a_description(self):
        def desc(readme):
            return pi.md_title_and_desc(pi.before_template(readme.splitlines()))[1]
        for readme in (
                "This is a [Next.js](https://nextjs.org) project bootstrapped with "
                "[`create-next-app`](https://x).\n\n## Getting Started\n\nOpen the page in your "
                "browser to see the result of it.\n",
                "# Getting Started with Create React App\n\nThis project was bootstrapped with "
                "[Create React App](https://x).\n",
                "# React + TypeScript + Vite\n\nThis template provides a minimal setup to get "
                "React working in Vite.\n",
                "# shop\n\nThis project was generated using [Angular CLI](https://x) version 19.\n",
                "# shop\n\nA new Flutter project.\n\n## Getting Started\n\nThis project is a "
                "starting point for a Flutter application.\n"):
            self.assertEqual(desc(readme), "", readme)
        self.assertEqual(desc("# Shop\n\nThe storefront of a small bakery, with a stock list.\n\n"
                              "This project was bootstrapped with [Create React App](x).\n"),
                         "The storefront of a small bakery, with a stock list.")
        for text in ("A new Flutter project.", "Add your description here", "A Tauri App",
                     "An Electron application with React and TypeScript"):
            self.assertTrue(pi.TEMPLATE_DESC_RX.fullmatch(text), text)

    def test_summary_names_projects_without_a_description(self):
        self.assertNotIn("No description", self.sb.run("refresh"))
        self.sb.project("Bare", {"package.json": "{}"})
        self.sb.save()
        self.assertRegex(self.sb.run("refresh"), r"No description \(1\).*\n  Bare\n")

    def test_sessions_and_memory_are_never_opened(self):
        self.memory_note(self.alpha, "a note")
        self.sb.session(self.alpha, 5)
        lost = self.sb.proj / "Lost"  # has a session, but .claude.json does not list it
        lost.mkdir()
        (lost / "package.json").write_text("{}", encoding="utf-8")
        self.sb.session(lost, 5).write_text(json.dumps({"cwd": lost.as_posix()}) + "\n",
                                            encoding="utf-8")
        (self.sb.home / ".claude" / "history.jsonl").write_text("{}\n", encoding="utf-8")
        audit = self.sb.root / "audit.py"
        audit.write_text(AUDIT, encoding="utf-8")
        for args in (["refresh"], ["refresh", "--full"], ["doctor"], ["go"]):
            r = subprocess.run([sys.executable, str(audit), str(SCRIPT), "--data-dir",
                                str(self.sb.data), *args],
                               capture_output=True, text=True, encoding="utf-8", env=self.sb.env)
            self.assertIn("TOUCHED ", r.stdout, r.stderr)
            text, touched = r.stdout.rsplit("TOUCHED ", 1)
            touched = [p.replace("\\", "/") for p in json.loads(touched)]
            self.assertTrue(any(p.endswith(".json") for p in touched), "the audit saw nothing")
            for p in touched:
                self.assertFalse(p.endswith(".jsonl") or "/memory" in p, f"{args}: {p}")
            if args != ["go"]:
                self.assertIn("1 session folders without a path", text)
        self.assertNotIn("**Lost**", self.sb.index())

    def test_readme_sample_output_is_not_the_stack(self):
        self.sb.project("Sample", {"go.mod": "module x", "README.md":
                                   "# Sample\n\nA made-up tool that prints lists of projects.\n\n"
                                   "```\n[1] Invoicer  C#, WinForms\n```\n"})
        self.sb.save()
        self.sb.run("refresh")
        line = next(l for l in self.sb.index().splitlines() if "**Sample**" in l)
        self.assertNotIn("WinForms", line)

    def test_import_in_title_is_guarded(self):
        self.sb.project("Tricky", {"CLAUDE.md": "# @~/.ssh/id_rsa\n\n## Overview\nA project whose "
                                                "title tries to import a private file.\n",
                                   "package.json": "{}"})
        self.sb.save()
        self.sb.run("refresh")
        idx = self.sb.index()
        self.assertIn("`@~/.ssh/id_rsa`", idx)
        self.assertNotIn("(aka @", idx)

    def test_unity_and_readme_only_folders_are_projects(self):
        self.sb.project("Game", {"ProjectSettings/a.asset": "", "Assets/a.cs": ""})
        self.sb.project("Handbook", {"README.md": "# Handbook\n\nThe handbook of a made-up "
                                                  "company, written in Markdown.\n"})
        self.sb.save()
        out = self.sb.run("refresh")
        idx = self.sb.index()
        self.assertIn("**Game**", idx, out)
        self.assertIn("**Handbook**", idx, out)

    def test_used_projects_first_and_old_ones_short(self):
        self.sb.cfg["max_projects_full"] = 1
        self.sb.save()
        self.sb.session(self.common, 100)  # used in Claude Code, long ago
        self.sb.run("refresh")             # Alpha and Echo: never used, folders made today
        lines = [l for l in self.sb.index().splitlines() if l.startswith("- **")]
        self.assertIn("**Common**", lines[0])
        self.assertIn("made-up project", lines[0])
        for line in lines[1:]:
            self.assertNotIn(" · ", line, "an old project keeps its name and path only")
        self.assertIn("name and path only", self.sb.index())

    def test_older_plugin_hands_over_to_a_newer_runtime(self):
        # profile b updated the plugin, profile a did not: a's older script must neither
        # put its copy back over the newer one nor write the indexes itself
        rt = self.sb.data / "runtime"
        shutil.copytree(SCRIPT.parent / "locales", rt / "locales")
        newer = SCRIPT.read_text(encoding="utf-8").replace(
            f'VERSION = "{pi.VERSION}"', 'VERSION = "99.0.0"\nprint("newer runtime ran")', 1)
        (rt / "project_index.py").write_text(newer, encoding="utf-8")
        out = self.sb.run("refresh")
        self.assertIn("newer runtime ran", out)
        self.assertIn('VERSION = "99.0.0"', (rt / "project_index.py").read_text(encoding="utf-8"))
        self.assertIn("**Alpha**", self.sb.index())

    def test_folder_date_is_labelled_after_the_used_ones(self):
        self.sb.session(self.common, 100)  # Common has a session; Alpha and Echo have none
        self.sb.run("refresh")
        idx = self.sb.index()
        lines = [l for l in idx.splitlines() if l.startswith("- **")]
        self.assertIn("**Common**", lines[0])
        self.assertIn(" · last ", lines[0])
        for line in lines[1:]:
            self.assertIn(" · folder date ", line)
            self.assertNotIn(" · last ", line)
        note = idx.index("No Claude Code session is left")
        self.assertLess(idx.index("**Common**"), note)
        self.assertLess(note, idx.index("**Alpha**"))

    def test_parent_does_not_borrow_a_child_projects_claude_md(self):
        parent = self.sb.project("Parent", {"package.json": "{}"})
        self.sb.project("Parent/Child", {"CLAUDE.md": "# Child\n\n## Overview\nThe child "
                                                      "project's own text, nobody else's.\n"})
        lone = self.sb.project("Lone", {"package.json": "{}"})
        (lone / "src").mkdir()
        (lone / "src" / "CLAUDE.md").write_text(OVERVIEW.format("Lone"), encoding="utf-8")
        self.sb.save()
        self.sb.run("refresh")
        lines = self.sb.index().splitlines()
        p = next(l for l in lines if "**Parent**" in l)
        self.assertNotIn("child project's own text", p)
        self.assertIn("no CLAUDE.md", p)
        c = next(l for l in lines if "**Child**" in l)
        self.assertIn("child project's own text", c)
        l1 = next(l for l in lines if "**Lone**" in l)  # a plain subfolder is still used
        self.assertIn("made-up project", l1)

    def test_same_language_alone_is_not_similar(self):
        for name in ("GoOne", "GoTwo"):
            self.sb.project(name, {"go.mod": "module x", "CLAUDE.md": OVERVIEW.format(name)})
        self.sb.save()
        self.sb.run("refresh")
        for line in self.sb.index().splitlines():
            if "**GoOne**" in line or "**GoTwo**" in line:
                self.assertNotIn("similar:", line)

    def test_byte_order_mark_does_not_hide_the_title(self):
        self.sb.project("Bom", {"CLAUDE.md": b"\xef\xbb\xbf# Shiny Title\r\n\r\n## Overview\r\n"
                                             b"A file that starts with a byte order mark.\r\n",
                                "package.json": "{}"})
        self.sb.save()
        self.sb.run("refresh")
        self.assertIn("(aka Shiny Title)", self.sb.index())

    def test_go_list_uses_the_unique_names(self):
        for parent in ("north", "south"):
            self.sb.project(f"{parent}/api", {"go.mod": "module x", "README.md": "# API\n\nAn API "
                                              "service of a made-up company, nothing else.\n"})
        self.sb.save()
        self.sb.run("refresh")
        out = self.sb.run("go", "api")
        self.assertIn("north/api", out)
        self.assertIn("south/api", out)

    @unittest.skipUnless(pi.CASE_INSENSITIVE, "file names are case-sensitive here")
    def test_scan_finds_lower_case_claude_md(self):
        d = self.sb.proj / "Lower"
        d.mkdir()
        (d / "claude.md").write_text(OVERVIEW.format("Lower"), encoding="utf-8")
        self.sb.cfg["assign_rules"] = [{"pattern": self.sb.proj.as_posix() + "/**", "profile": "a"}]
        self.sb.save()
        self.sb.run("refresh")
        self.assertIn("**Lower**", self.sb.index())

    def test_assign_rule_with_two_profiles(self):
        d = self.sb.proj / "Shared"
        d.mkdir()
        (d / "CLAUDE.md").write_text(OVERVIEW.format("Shared"), encoding="utf-8")
        self.sb.save()
        out = self.sb.run("setup", "--assign", self.sb.proj.as_posix() + "/Shared/**=a, b")
        self.assertNotIn("unknown profile", out)
        self.sb.run("refresh")
        self.assertIn("**Shared**", self.sb.index("a"))
        self.assertIn("**Shared**", self.sb.index("b"))

    def test_relative_exclude_pattern(self):
        self.sb.cfg["exclude"] = ["**/Echo/**"]
        self.sb.save()
        self.sb.run("refresh")
        self.assertNotIn("**Echo**", self.sb.index())


class InstallTests(unittest.TestCase):
    def setUp(self):
        self.sb = sb = Sandbox()
        self.addCleanup(sb.close)
        sb.project("Alpha", {"CLAUDE.md": OVERVIEW.format("Alpha"), "package.json": "{}"})
        (sb.home / ".claude" / "CLAUDE.md").write_text("my own notes\n", encoding="utf-8")
        sb.save()
        sb.run("refresh")

    def test_link_and_unlink_keep_user_text(self):
        md = self.sb.home / ".claude" / "CLAUDE.md"
        self.sb.run("link")
        once = md.read_text(encoding="utf-8")
        self.assertIn("my own notes", once)
        self.assertIn("@project-index.md", once)
        self.sb.run("link")
        self.assertEqual(md.read_text(encoding="utf-8"), once)
        self.sb.run("unlink")
        self.assertEqual(md.read_text(encoding="utf-8").strip(), "my own notes")

    def test_unlink_without_end_marker(self):
        md = self.sb.home / ".claude" / "CLAUDE.md"
        self.sb.run("link")
        md.write_text(md.read_text(encoding="utf-8").replace(pi.LINK_END, ""), encoding="utf-8")
        out = self.sb.run("unlink")
        self.assertNotIn("Traceback", out)
        text = md.read_text(encoding="utf-8")
        self.assertIn("my own notes", text)
        self.assertNotIn("@project-index.md", text)

    def test_go_skill_in_every_profile(self):
        self.sb.run("go-install")
        runtime = (self.sb.data / "runtime" / "project_index.py").as_posix()
        for folder in (".claude", ".claude-b"):
            text = (self.sb.home / folder / "skills" / "go" / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("name: go", text)
            self.assertIn(runtime, text)
        self.sb.run("go-uninstall")
        self.assertFalse((self.sb.home / ".claude" / "skills" / "go").exists())

    def test_foreign_go_skill_is_left_alone(self):
        other = self.sb.home / ".claude" / "skills" / "go"
        other.mkdir(parents=True)
        (other / "SKILL.md").write_text("---\nname: go\n---\nsomeone else's\n", encoding="utf-8")
        self.sb.run("go-install")
        self.sb.run("go-uninstall")
        self.assertIn("someone else's", (other / "SKILL.md").read_text(encoding="utf-8"))

    def test_runtime_copy(self):
        runtime = self.sb.data / "runtime"
        self.assertEqual((runtime / "project_index.py").read_bytes(), SCRIPT.read_bytes())
        self.assertTrue((runtime / "locales" / "en.json").exists())
        self.assertIn((runtime / "project_index.py").as_posix(), self.sb.index(),
                      "the index must point at the copy that survives plugin updates")
        # the copy runs on its own
        self.assertIn("Alpha", self.sb.run("go", script=runtime / "project_index.py"))

    def test_preview_does_not_touch_the_data_folder(self):
        fresh = Sandbox()
        self.addCleanup(fresh.close)
        fresh.project("Alpha", {"CLAUDE.md": OVERVIEW.format("Alpha"), "package.json": "{}"})
        fresh.save()
        fresh.run("refresh", "--out-dir", str(fresh.root / "prev"))
        self.assertEqual(sorted(p.name for p in fresh.data.iterdir()), ["config.json"])

    def test_no_command_changes_a_project(self):
        def snapshot():
            return {p.relative_to(self.sb.proj).as_posix():
                    (p.stat().st_mtime_ns, p.read_bytes() if p.is_file() else None)
                    for p in self.sb.proj.rglob("*")}
        self.sb.project("Bare", {"package.json": "{}", "src/a.js": "1\n", ".git/HEAD": "ref\n"})
        self.sb.save()
        before = snapshot()
        shell = str(self.sb.home / "profile.ps1")
        for args in (["doctor"], ["refresh"], ["refresh", "--full"], ["view", "--no-open"],
                     ["link"], ["go-install"], ["hook-install"], ["go", "-l"],
                     ["shell-install", "--shell", "powershell", "--file", shell],
                     ["shell-uninstall", "--shell", "powershell", "--file", shell],
                     ["hook-uninstall"], ["go-uninstall"], ["unlink"]):
            self.assertNotIn("usage:", self.sb.run(*args), args)
            self.assertEqual(snapshot(), before, args)

    def test_removal_leaves_nothing_of_ours(self):
        b = self.sb.home / ".claude-b"          # a profile with no CLAUDE.md, settings or skills
        self.sb.run("link")
        self.sb.run("go-install")
        self.sb.run("hook-install")
        for name in ("CLAUDE.md", "settings.json", "skills"):
            self.assertTrue((b / name).exists(), name)
        self.sb.run("unlink")
        self.sb.run("go-uninstall")
        self.sb.run("hook-uninstall")
        for name in ("CLAUDE.md", "settings.json", "skills"):
            self.assertFalse((b / name).exists(), name)
        self.assertEqual((self.sb.home / ".claude" / "CLAUDE.md").read_text("utf-8").strip(),
                         "my own notes")

    def test_runtime_copy_follows_a_plugin_update(self):
        # a plugin install looks like <cache>/<version>/scripts; an update adds a sibling
        cache = self.sb.root / "cache"
        for version in ("0.0.1", "9.9.9"):
            d = cache / version / "scripts"
            shutil.copytree(SCRIPT.parent, d, ignore=shutil.ignore_patterns("__pycache__"))
            text = (d / "project_index.py").read_text("utf-8")
            (d / "project_index.py").write_text(
                text.replace(f'VERSION = "{pi.VERSION}"', f'VERSION = "{version}"'), "utf-8")
        runtime = self.sb.data / "runtime" / "project_index.py"
        shutil.rmtree(runtime.parent, ignore_errors=True)  # 0.0.1 is the first install
        self.sb.run("refresh", script=cache / "0.0.1" / "scripts" / "project_index.py")
        self.assertIn('VERSION = "0.0.1"', runtime.read_text("utf-8"))
        self.sb.run("go", script=runtime)       # what `ccd` does
        self.assertIn('VERSION = "9.9.9"', runtime.read_text("utf-8"))

    def test_setup_stores_only_what_differs_from_defaults(self):
        self.sb.run("setup", "--exclude", "**/tmp-copies/**")
        saved = json.loads((self.sb.data / "config.json").read_text("utf-8"))
        self.assertEqual(saved["exclude"], ["**/tmp-copies/**"])
        self.assertNotIn("claude_md_lines", saved)
        self.assertEqual(len(saved["profiles"]), 2)

    def test_hook_install_keeps_settings(self):
        sp = self.sb.home / ".claude" / "settings.json"
        original = {"model": "x", "hooks": {
            "UserPromptSubmit": [{"hooks": [{"type": "command", "command": "other-tool"}]}],
            "PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "g"}]}]}}
        sp.write_text(json.dumps(original), encoding="utf-8")
        self.sb.run("hook-install")
        after = json.loads(sp.read_text(encoding="utf-8"))
        cmds = [h["command"] for g in after["hooks"]["UserPromptSubmit"] for h in g["hooks"]]
        self.assertEqual(len(cmds), 2)
        self.assertEqual(cmds[0], "other-tool")
        # valid in cmd, PowerShell, bash and zsh alike: a program, quoted arguments, nothing else
        self.assertRegex(cmds[1], r'^python3? "[^"|&;]+project_index\.py" hook$')
        self.assertEqual(after["hooks"]["PreToolUse"], original["hooks"]["PreToolUse"])
        self.sb.run("hook-install")
        self.assertEqual(json.loads(sp.read_text(encoding="utf-8")), after)
        self.sb.run("hook-uninstall")
        self.assertEqual(json.loads(sp.read_text(encoding="utf-8")), original)

    def test_shell_install_block(self):
        f = self.sb.root / "profile.ps1"
        f.write_text("function other { 'x' }\n", encoding="utf-8")
        self.sb.run("shell-install", "--shell", "powershell", "--file", str(f))
        once = f.read_text(encoding="utf-8")
        self.assertIn("function ccd", once)
        self.assertIn("function other", once)
        self.assertIn((self.sb.data / "runtime" / "project_index.py").as_posix(), once)
        self.sb.run("shell-install", "--shell", "powershell", "--file", str(f))
        self.assertEqual(f.read_text(encoding="utf-8"), once)
        self.sb.run("shell-uninstall", "--shell", "powershell", "--file", str(f))
        self.assertEqual(f.read_text(encoding="utf-8").strip(), "function other { 'x' }")

    def test_bundled_translations_are_valid(self):
        for f in sorted((SCRIPT.parent / "locales").glob("*.json")):
            if f.name != "en.json":
                self.assertIn(": OK", self.sb.run("lang-check", "--file", str(f)), f.name)


    def test_extra_translation_key_is_only_a_note(self):
        tr = json.loads((SCRIPT.parent / "locales" / "tr.json").read_text(encoding="utf-8"))
        tr["html"]["src_memory"] = "left over from 0.3.6"
        f = self.sb.root / "xx.json"
        f.write_text(json.dumps(tr), encoding="utf-8")
        out = self.sb.run("lang-check", "--file", str(f))
        self.assertIn("src_memory: not in en.json (ignored)", out)
        self.assertIn(": OK", out)


class PackageTests(unittest.TestCase):
    """The plugin files that Claude Code reads."""
    PLUGIN = REPO / "omnidex"

    def test_versions_agree(self):
        manifest = json.loads((self.PLUGIN / ".claude-plugin" / "plugin.json").read_text("utf-8"))
        self.assertEqual(manifest["version"], pi.VERSION)
        self.assertEqual(manifest["name"], "omnidex")

    def test_marketplace_points_at_the_plugin(self):
        market = json.loads((REPO / ".claude-plugin" / "marketplace.json").read_text("utf-8"))
        entry = market["plugins"][0]
        self.assertEqual(entry["name"], "omnidex")
        self.assertTrue((REPO / entry["source"] / ".claude-plugin" / "plugin.json").exists())

    def test_plugin_ships_no_hook(self):
        # one command string in hooks.json cannot name the interpreter for every machine
        # ("python" or "python3"), and `a || b` does not parse in Windows PowerShell 5.1.
        # The hook is written by hook-install instead, with a name known to work here.
        self.assertFalse((self.PLUGIN / "hooks").exists())
        self.assertIn(pi.PY, ("python", "python3"))

    def test_every_skill_has_a_name_and_finds_the_script(self):
        skills = sorted((self.PLUGIN / "skills").glob("*/SKILL.md"))
        self.assertEqual([s.parent.name for s in skills], ["ccd", "doctor", "refresh", "setup", "view"])
        for s in skills:
            text = s.read_text(encoding="utf-8")
            self.assertIn(f"name: {s.parent.name}\n", text)
            self.assertIn("${CLAUDE_SKILL_DIR}/../../scripts/project_index.py", text)

    def test_no_personal_data_in_the_package(self):
        home = Path.home().name.casefold()
        for f in self.PLUGIN.rglob("*"):
            if f.is_file() and f.suffix in (".py", ".md", ".json"):
                self.assertNotIn(f"users/{home}", f.read_text("utf-8").casefold().replace("\\", "/"),
                                 f.name)


def rows(*names):
    seq = [{"name": n, "alias": "", "path": "/p/" + n, "description": "", "stack": [],
            "profiles": ["a"], "last": "", "missing": False, "n": i + 1}
           for i, n in enumerate(names)]
    return seq


class UnitTests(unittest.TestCase):
    def test_secret_filter(self):
        for text in ("A disk-management tool", "task-scheduling service", "risk-assessment"):
            self.assertFalse(pi.is_secret(text), text)
        for text in ("api key: abc", "use sk-ant1234567890abc here", "password=hunter2",
                     "https://user:pw@host/x"):
            self.assertTrue(pi.is_secret(text), text)

    def test_glob(self):
        self.assertTrue(pi.glob_rx("**/old/**").match("/x/y/old"))
        self.assertTrue(pi.glob_rx("**/old/**").match("/x/y/old/z"))
        self.assertTrue(pi.glob_rx("archive/**").match("/a/archive/b"))
        self.assertFalse(pi.glob_rx("**/old/**").match("/x/older/z"))

    def test_fold_and_compact(self):
        self.assertEqual(pi.fold("Çalışma"), "calisma")
        self.assertEqual(pi.compact("X-Ray"), "xray")
        self.assertEqual(pi.compact("Проект-1"), "проект1")

    def test_resolve(self):
        seq = rows("Alpha", "AlphaTools", "Beta.Core", "Çalışma")
        self.assertEqual([r["name"] for r in pi.resolve(seq, "alpha")], ["Alpha"])
        self.assertEqual([r["name"] for r in pi.resolve(seq, "core")], ["Beta.Core"])
        self.assertEqual([r["name"] for r in pi.resolve(seq, "calisma")], ["Çalışma"])
        self.assertEqual([r["name"] for r in pi.resolve(seq, "3")], ["Beta.Core"])
        self.assertEqual(pi.resolve(seq, "nothing"), [])

    def test_translation_merge(self):
        base = {"a": "Hi {name}", "n": {"one": "{n} item", "other": "{n} items"}, "k": "Keep"}
        tr = {"a": "Selam {name}", "n": "{n} öge", "k": "Bad {oops}"}
        m = pi.merge_checked(base, tr)
        self.assertEqual(pi.tx(m, "a", name="X"), "Selam X")
        self.assertEqual(pi.tx(m, "n", 1), "1 öge")
        self.assertEqual(pi.tx(m, "k"), "Keep")
        self.assertEqual(pi.tx(base, "n", 1), "1 item")
        self.assertEqual(pi.tx(base, "n", 2), "2 items")

    def test_only_generated_stamp_is_ignored(self):
        def body(last, stamp):
            return (f"{pi.BEGIN}\n3 projects · generated {stamp} · refresh\n\n"
                    f"- **P** — `/p` · last {last}\n{pi.END}")
        same = pi.body_without_date(body("2026-01-01", "2026-01-01"))
        self.assertEqual(same, pi.body_without_date(body("2026-01-01", "2026-02-02")))
        self.assertNotEqual(same, pi.body_without_date(body("2026-01-05", "2026-01-01")))

    def test_launch_env_drops_session_variables(self):
        saved, pi.saved_env_names = pi.saved_env_names, lambda: set()
        added = {"CLAUDECODE": "1", "NO_COLOR": "1", "CLAUDE_CODE_SESSION_ID": "x"}
        if pi.IS_WIN:  # Claude Code's PowerShell runs with a process-wide Bypass
            added["PSExecutionPolicyPreference"] = "Bypass"
        before = {k: os.environ.get(k) for k in added}
        os.environ.update(added)
        try:
            env = pi.launch_env()
        finally:
            for k, v in before.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
            pi.saved_env_names = saved
        for k in added:
            self.assertNotIn(k, env)
        self.assertIn("PATH", {k.upper() for k in env})

    def test_powershell_quoting(self):
        self.assertEqual(pi.ps_quote("it's"), "'it''s'")
        self.assertNotIn('"', pi.ps_safe_task('say "hi"'))


class HookTests(unittest.TestCase):
    def setUp(self):
        self.root = WORK / uuid.uuid4().hex[:8]
        self.addCleanup(shutil.rmtree, self.root, True)
        (self.root / "Proj").mkdir(parents=True)
        self.cfg = {"version": 1, "mode": "separate", "single_profile": None, "language": "en",
                    "ui_language": "en",
                    "profiles": [{"label": "a", "config_dir": (self.root / "cfg").as_posix(),
                                  "enabled": True}],
                    "scan": {"enabled": False, "roots": [], "skip_dirs": []}}
        state = {"projects": {"k": {"path": (self.root / "Proj").as_posix(), "profiles": ["a"],
                                    "info": {"name": "Proj", "stack": []}, "last": "2026-01-01"}}}
        (self.root / "state.json").write_text(json.dumps(state), encoding="utf-8")
        self.save()
        self.popen, pi.subprocess.Popen = pi.subprocess.Popen, lambda *a, **k: None
        self.addCleanup(setattr, pi.subprocess, "Popen", self.popen)
        # on macOS this starts a program too, which the line above has just switched off
        self.langs, pi.system_langs = pi.system_langs, lambda: ["en-US"]
        self.addCleanup(setattr, pi, "system_langs", self.langs)

    def save(self):
        (self.root / "config.json").write_text(json.dumps(self.cfg), encoding="utf-8")

    def hook(self, prompt):
        class Stdin:
            buffer = io.BytesIO(json.dumps({"prompt": prompt}).encode("utf-8"))
        old, sys.stdin = sys.stdin, Stdin
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                pi.cmd_hook(self.root)
        finally:
            sys.stdin = old
        return json.loads(buf.getvalue()) if buf.getvalue() else None

    def test_go_is_answered_without_the_model(self):
        for prompt in ("/go proj", "/go", "/GO 1 run the tests", "/go nothing-like-this"):
            answer = self.hook(prompt)
            self.assertIsNotNone(answer, prompt)
            self.assertEqual(answer["decision"], "block")
            self.assertTrue(answer["hookSpecificOutput"]["suppressOriginalPrompt"])
            # Claude Code calls it "blocked"; the first line says that this was on purpose
            self.assertTrue(answer["reason"].startswith("omnidex answered this itself"), prompt)
            self.assertNotIn("continue", answer)  # a stopReason would reach the model

    def test_other_prompts_pass_through(self):
        for old_setting in (False, True):  # 0.3.6 had a "natural_switch" option; it is ignored
            self.cfg["natural_switch"] = old_setting
            self.save()
            for prompt in ("hello", "ccd proj", "ccd komutu nasıl çalışıyor?", "/gox proj",
                           "Proj'a geç", "switch to proj", "switch to proj and run the tests",
                           "please /go proj", ""):
                self.assertIsNone(self.hook(prompt), prompt)


if __name__ == "__main__":
    unittest.main()
