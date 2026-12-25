import json
import os
import re
import shutil
import unittest

from tests.support import KIT, PLUGIN, Temp, kit_module


NEW_KEYS = (("project", "prior", ""), ("hosting", "preview_url", ""),
            ("production", "public", False), ("limits", "margin_floor", 0))


class Kit(Temp):
    """Templates from a temp copy, with a stand-in owner's words log where the kit has none yet."""

    def setUp(self):
        super().setUp()
        copy = os.path.join(self.base, "templates")
        shutil.copytree(os.path.join(PLUGIN, "templates"), copy)
        note = os.path.join(copy, "notes", "owner-said.md")
        if not os.path.isfile(note):
            with open(note, "w", encoding="utf-8") as handle:
                handle.write("# stand-in\n")
        self.env["LOOPKIT_TEMPLATES"] = copy


class InitTest(Kit):
    def test_writes_files_and_fills_names(self):
        result = self.kit("init", "--name", 'Acme "Notes"')
        self.assertEqual(result.returncode, 0, result.stderr)
        config = json.loads(self.read("loopkit.config.json"))
        self.assertEqual(config["project"]["name"], 'Acme "Notes"')
        with open(os.path.join(PLUGIN, ".claude-plugin", "plugin.json")) as handle:
            self.assertEqual(config["kit_version"], json.load(handle)["version"])
        for name in ("AGENTS.md", "CLAUDE.md", ".loopkit/traps.md", ".loopkit/notes/context.md",
                     ".loopkit/notes/owner-said.md"):
            self.assertTrue(os.path.isfile(self.path(name)), name)
        self.assertNotIn("{{", self.read("AGENTS.md"))
        self.assertIn("wrote AGENTS.md", result.stdout)
        self.assertFalse(os.path.exists(self.path(".loopkit", "state.md")))

    def test_never_overwrites_and_appends_ignore_once(self):
        self.write("AGENTS.md", "mine\n")
        self.write(".gitignore", "dist")
        self.init()
        second = self.kit("init")
        self.assertEqual(second.returncode, 0)
        self.assertIn("kept  AGENTS.md", second.stdout)
        self.assertNotIn("wrote ", second.stdout)
        self.assertEqual(self.read("AGENTS.md"), "mine\n")
        self.assertEqual(self.read(".gitignore").count(".loopkit/local/"), 1)
        self.assertTrue(self.read(".gitignore").startswith("dist\n"))

    def test_uses_git_root_and_finds_it_from_below(self):
        self.git("init", "-q")
        below = self.path("src", "deep")
        os.makedirs(below)
        self.assertEqual(self.kit("init", cwd=below).returncode, 0)
        self.assertTrue(os.path.isfile(self.path("loopkit.config.json")))
        self.assertEqual(self.kit("stage", cwd=below).stdout.strip(), "start")

    def test_missing_templates_fails_clearly_and_writes_nothing(self):
        env = dict(self.env, LOOPKIT_TEMPLATES=self.path("nope"))
        result = self.kit("init", env=env)
        self.assertEqual(result.returncode, 3)
        self.assertIn("templates", result.stderr)
        self.assertEqual(os.listdir(self.dir), [])


class CommandsTest(Kit):
    def test_runs_as_a_program(self):
        self.assertEqual(self.run_script(KIT, ["init"]).returncode, 0)
        self.assertEqual(self.run_script(KIT, ["stage"]).stdout, "start\n")
        self.assertEqual(self.run_script(KIT, ["nonsense"]).returncode, 2)

    def test_outside_a_project(self):
        self.assertEqual(self.kit("stage").returncode, 3)
        self.assertEqual(self.kit("doctor").returncode, 3)
        self.assertIn("project none", self.kit("version").stdout)

    def test_wrong_use(self):
        self.assertEqual(self.kit().returncode, 2)
        self.assertEqual(self.kit("nonsense").returncode, 2)
        self.init()
        self.assertEqual(self.kit("config", "set", "git.main").returncode, 2)
        self.assertEqual(self.kit("stage", "set", "later").returncode, 2)
        self.assertEqual(self.kit("config", "set", "commands", "x").returncode, 2)

    def test_config_keeps_types_and_format(self):
        self.init()
        for key, value in (("limits.spend_total_usd", "25"), ("limits.spend_per_batch_usd", "1.5"),
                           ("production.writes_need_owner", "false"), ("commands.test", "true"),
                           ("hosting.provider", "acme host")):
            self.assertEqual(self.kit("config", "set", key, value).returncode, 0, key)
        text = self.read("loopkit.config.json")
        data = json.loads(text)
        self.assertIn('\n  "project": {\n    "name"', text)
        self.assertEqual(data["limits"]["spend_total_usd"], 25)
        self.assertEqual(data["limits"]["spend_per_batch_usd"], 1.5)
        self.assertIs(data["production"]["writes_need_owner"], False)
        self.assertEqual(data["commands"]["test"], "true")
        self.assertEqual(self.kit("config", "get", "production.writes_need_owner").stdout.strip(), "false")
        self.assertEqual(self.kit("config", "get", "hosting.provider").stdout.strip(), "acme host")
        self.assertEqual(self.kit("config", "get", "nothing.here").returncode, 3)

    def test_cmd_and_stage(self):
        self.init()
        self.assertEqual(self.kit("cmd", "test").returncode, 3)
        self.kit("config", "set", "commands.test", "npm test")
        self.assertEqual(self.kit("cmd", "test").stdout, "npm test\n")
        self.assertEqual(self.kit("stage", "set", "build").returncode, 0)
        self.assertEqual(self.kit("stage").stdout.strip(), "build")

    def test_state(self):
        self.init()
        self.assertEqual(self.kit("state", "path", "login").returncode, 3)
        result = self.kit("state", "new", "login", "--title", "Sign in page")
        self.assertEqual(result.returncode, 0, result.stderr)
        path = result.stdout.strip()
        self.assertEqual(path, self.path(".loopkit", "state", "login.md"))
        self.assertIn("# login: Sign in page", self.read(".loopkit", "state", "login.md"))
        with open(path, "a") as handle:
            handle.write("kept line\n")
        self.assertEqual(self.kit("state", "new", "login", "--title", "Other").returncode, 0)
        self.assertIn("kept line", self.read(".loopkit", "state", "login.md"))
        self.assertEqual(self.kit("state", "path", "login").stdout.strip(), path)
        self.assertEqual(self.kit("state", "list").stdout.strip(), path)
        text = self.read(".loopkit", "state", "login.md").replace("## Position\n", "## Position\nDone\n")
        self.write(".loopkit/state/login.md", text)
        self.assertEqual(self.kit("state", "list").stdout, "")
        self.assertEqual(self.kit("state", "new", "../x", "--title", "t").returncode, 2)
        self.assertEqual(self.kit("state", "new", "y").returncode, 2)

    def test_records(self):
        self.init()
        first = self.kit("record", "add", "decision", "--title", "Use SQLite", "--src", "chat").stdout.strip()
        second = self.kit("record", "add", "decision", "--title", "Ship it", "--link", first).stdout.strip()
        other = self.kit("record", "add", "release", "--title", "v1").stdout.strip()
        self.assertEqual((first, second, other), ("decision-0001", "decision-0002", "release-0001"))
        found = self.kit("record", "find", "sqlite")
        self.assertEqual(json.loads(found.stdout)["id"], first)
        self.assertEqual(len(self.kit("record", "find", first).stdout.splitlines()), 2)
        self.assertEqual(self.kit("record", "find", "absent").returncode, 0)
        self.assertEqual(self.kit("record", "add", "gossip", "--title", "x").returncode, 2)
        self.assertEqual(self.kit("record", "add", "result").returncode, 2)

    def test_traps(self):
        self.init()
        self.assertEqual(self.kit("trap", "list").stdout, "")  # the example in a comment is skipped
        self.kit("trap", "add", "--area", "auth", "--rule", "Check the session", "--why", "leaked once")
        self.kit("trap", "add", "--area", "db", "--rule", "Add only", "--why", "lost a column")
        self.assertEqual(len(self.kit("trap", "list").stdout.splitlines()), 2)
        only = self.kit("trap", "list", "--area", "DB").stdout
        self.assertIn("Add only", only)
        self.assertNotIn("session", only)
        self.assertEqual(self.kit("trap", "add", "--area", "db").returncode, 2)

    def test_trap_rows_stay_in_the_table(self):
        self.init()
        self.write(".loopkit/traps.md", self.read(".loopkit", "traps.md") + "\nNotes below the table.\n")
        self.kit("trap", "add", "--area", "ui", "--rule", "a | b", "--why", "c")
        lines = self.read(".loopkit", "traps.md").splitlines()
        row = [i for i, line in enumerate(lines) if line.startswith("| ui ")][0]
        self.assertEqual(lines[row - 1], "|---|---|---|---|")
        self.assertIn("a \\| b", lines[row])
        self.write(".loopkit/traps.md", "# Traps\n")
        self.kit("trap", "add", "--area", "ui", "--rule", "r", "--why", "w")
        self.assertEqual(len(self.kit("trap", "list").stdout.splitlines()), 1)

    def test_doctor_and_version(self):
        self.init()
        good = self.kit("doctor")
        self.assertEqual(good.returncode, 0, good.stdout)
        os.unlink(self.path("AGENTS.md"))
        self.kit("config", "set", "kit_version", "0.0.1")
        bad = self.kit("doctor")
        self.assertEqual(bad.returncode, 3)
        self.assertIn("AGENTS.md", bad.stdout)
        self.assertIn("upgrade", bad.stdout)
        self.assertTrue(re.match(r"kit \S+\nproject 0\.0\.1\n$", self.kit("version").stdout))
        self.write("loopkit.config.json", "{broken")
        self.assertEqual(self.kit("doctor").returncode, 3)

    def test_doctor_flags_a_contact_that_reaches_nobody(self):
        self.init()
        for bad in ("support@example.com", "support\uff20example.com", "help@acme.test",
                    "https://example.org/contact", "placeholder", "TBD"):
            self.kit("config", "set", "data.support_inbox", bad)
            result = self.kit("doctor")
            self.assertEqual(result.returncode, 3, bad)
            self.assertIn("data.support_inbox", result.stdout, bad)
        for good in ("help@acme-notes.app", "GitHub issues", "https://acme-notes.app/contact", ""):
            self.kit("config", "set", "data.support_inbox", good)
            self.assertEqual(self.kit("doctor").returncode, 0, good)

    def test_doctor_flags_a_look_alike_character_in_an_address(self):
        self.init()
        self.kit("config", "set", "hosting.production_url", "https://acme\uff0enotes.app")
        result = self.kit("doctor")
        self.assertEqual(result.returncode, 3)
        self.assertIn("plain ASCII", result.stdout)

    def test_new_keys_are_written_with_empty_values(self):
        self.init()
        data = json.loads(self.read("loopkit.config.json"))
        for group, key, empty in NEW_KEYS:
            self.assertEqual(data[group][key], empty, key)
            self.assertIs(type(data[group][key]), type(empty), key)

    def test_a_template_hint_is_not_a_position(self):
        text = "## Position\n\n<!-- per line: Seen working -->\n\n## Open questions\n"
        self.assertEqual(kit_module.section(text, "Position"), "")
        self.assertTrue(kit_module.is_closed(text.replace("-->", "-->\nDone")))

    def test_launch_stage_follows_ship(self):
        self.init()
        self.assertEqual(kit_module.STAGES[-3:], ("ship", "launch", "live"))
        self.assertEqual(self.kit("stage", "set", "launch").returncode, 0)
        self.assertEqual(self.kit("stage").stdout.strip(), "launch")
        self.assertEqual(self.kit("doctor").returncode, 0)

    def test_an_older_project_stays_valid(self):
        self.init()
        data = json.loads(self.read("loopkit.config.json"))
        for group, key, _ in NEW_KEYS:
            del data[group][key]
        self.write("loopkit.config.json", json.dumps(data))
        good = self.kit("doctor")
        self.assertEqual(good.returncode, 0, good.stdout)
        os.unlink(self.path(".loopkit", "notes", "owner-said.md"))
        self.assertIn(".loopkit/notes/owner-said.md", self.kit("doctor").stdout)
        self.assertIn("wrote .loopkit/notes/owner-said.md", self.kit("init").stdout)
        self.assertEqual(self.kit("config", "set", "production.public", "false").returncode, 0)
        self.assertIs(json.loads(self.read("loopkit.config.json"))["production"]["public"], False)

    def test_doctor_checks_the_new_keys(self):
        self.init()
        for key, bad, good in (("production.public", "yes", "true"), ("limits.margin_floor", "40", "0.4"),
                               ("limits.margin_floor", "half", "0"),
                               ("hosting.preview_url", "https://example.com", "https://closed.acme-notes.app")):
            self.kit("config", "set", key, bad)
            result = self.kit("doctor")
            self.assertEqual(result.returncode, 3, (key, bad))
            self.assertIn(key, result.stdout)
            self.kit("config", "set", key, good)
            self.assertEqual(self.kit("doctor").returncode, 0, (key, good))


if __name__ == "__main__":
    unittest.main()
