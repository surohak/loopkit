import importlib
import json
import os
import re
import shutil
import unittest
from concurrent.futures import ThreadPoolExecutor

from tests.support import PLUGIN, RANDOM, SCRIPTS, Temp, call, fake

HOOKS = ("session_start", "guard_bash", "question_gate", "edit_note", "stop_check", "route_prompt")


class HookCase(Temp):
    def event(self, **extra):
        data = {"session_id": "s1", "cwd": self.dir}
        data.update(extra)
        return data

    def off(self, name):
        self.write(".loopkit/local/hooks-off", name + "\n")


class AllHooksTest(HookCase):
    def test_empty_and_broken_input(self):
        # one broken input per hook as a real process; the reading of the others is shared code
        cases = [(name, "not json") for name in HOOKS]
        cases += [("guard_bash", raw) for raw in ("", "[1,2]", '{"tool_input": 5, "tool_name": "Bash"}')]
        cases += [("edit_note", raw) for raw in ("", "[1,2]", '{"tool_input": 5}')]
        with ThreadPoolExecutor(8) as pool:
            outputs = list(pool.map(lambda case: self.hook(case[0], None, raw=case[1]), cases))
        for (name, raw), output in zip(cases, outputs):
            if name != "session_start":
                self.assertIsNone(output, (name, raw))

    def test_hooks_json_points_at_real_files(self):
        with open(os.path.join(PLUGIN, "hooks", "hooks.json")) as handle:
            data = json.load(handle)
        seen = []
        for groups in data["hooks"].values():
            for group in groups:
                for entry in group["hooks"]:
                    script = entry["args"][-1]
                    self.assertTrue(script.startswith("${CLAUDE_PLUGIN_ROOT}/"))
                    real = script.replace("${CLAUDE_PLUGIN_ROOT}", PLUGIN)
                    self.assertTrue(os.path.isfile(real), real)
                    seen.append(os.path.basename(real)[:-3])
        self.assertEqual(sorted(seen), sorted(HOOKS))


class NoConfigTest(HookCase):
    def test_guards_are_silent_without_a_kit_config(self):
        cases = [("guard_bash", {"tool_name": "Bash", "tool_input": {"command": command}})
                 for command in ("git push origin main", "git reset --hard HEAD~1", "rm -rf .")]
        cases += [("question_gate", {"tool_name": "AskUserQuestion",
                                     "tool_input": {"questions": [{"question": "Tabs or spaces?"}]}}),
                  ("stop_check", {"hook_event_name": "Stop", "stop_hook_active": False}),
                  ("edit_note", {"tool_name": "Edit", "tool_input": {"file_path": self.path("app.py")}})]
        self.write("package.json", "{}")  # an existing project: an idea must not steer it
        cases += [("route_prompt", {"prompt": prompt})
                  for prompt in ("I have an idea, build me a new app", "fix this bug", "continue")]
        for name, extra in cases:
            with self.subTest(hook=name, payload=extra):
                self.assertIsNone(self.hook(name, self.event(**extra)))  # hook() also asserts exit 0
        self.assertEqual(os.listdir(self.dir), ["package.json"])


class SessionStartTest(HookCase):
    def context(self):
        output = self.hook("session_start", self.event(hook_event_name="SessionStart", source="startup"))
        if output is None:
            return None
        self.assertEqual(output["hookSpecificOutput"]["hookEventName"], "SessionStart")
        return output["hookSpecificOutput"]["additionalContext"]

    def test_outside_a_project(self):
        text = self.context()
        self.assertIn("this project does not use it", text)
        self.assertIn("/loopkit:start only when the owner asks", text)
        self.assertEqual(len(text.splitlines()), 1)

    def test_inside_a_project(self):
        self.init()
        self.kit("config", "set", "project.one_line", "Notes for teams")
        for number in range(30):
            self.write(".loopkit/state/task%02d.md" % number, "# t\n\nStatus: open\n")
        text = self.context()
        self.assertLessEqual(len(text.splitlines()), 40)
        for part in ("acme-notes - Notes for teams", "Stage: start", "task00.md", "and 22 more", "8. Plain words", "kit.py"):
            self.assertIn(part, text)
        self.assertNotIn("/loopkit:upgrade", text)
        self.kit("config", "set", "kit_version", "0.0.1")
        self.assertIn("/loopkit:upgrade", self.context())

    def test_off_switch(self):
        self.init()
        self.off("session_start")
        self.assertIsNone(self.context())


class GuardTest(HookCase):
    def decide(self, command):
        # in this process, so hundreds of commands stay quick; test_runs_as_a_program covers the rest
        output = call("guard_bash", self.event(tool_name="Bash", tool_input={"command": command}), self.env)
        if output is None:
            return None
        inner = output["hookSpecificOutput"]
        self.assertEqual(inner["hookEventName"], "PreToolUse")
        return inner["permissionDecision"], inner["permissionDecisionReason"]

    def test_runs_as_a_program(self):
        self.init()
        for command, expected in (("rm -rf .", "ask"), ("npm test", None)):
            output = self.hook("guard_bash", self.event(tool_name="Bash", tool_input={"command": command}))
            self.assertEqual(output and output["hookSpecificOutput"]["permissionDecision"], expected)

    def test_asks_before_destructive_commands(self):
        self.init()
        commands = [
            "npx prisma migrate reset --force",
            "npx dotenv-cli -e x -- npx prisma db push --accept-data-loss",
            "bin/rails db:drop",
            "cd web && php artisan migrate:fresh",
            "dropdb acme",
            'psql "$URL" -c "DROP TABLE users;"',
            "echo 'drop database acme' | psql",
            "psql acme <<SQL\nTRUNCATE TABLE notes;\nSQL",
            "bash -c 'supabase db reset'",
            "docker compose down -v",
            "git push --force origin main",
            "git push -f origin HEAD:main",
            "git push origin +main",
            "git push origin --delete main",
            "rm -rf .",
            "rm -rf ./*",
            "rm -rf " + self.dir,
            "rm -fr ~",
            'rm -r "$HOME"',
            "rm -rf ..",
            "sudo rm -rf /",
            "rm -rf .git",
            "ls; rm -rf ../acme-notes",
            "ls  # look first\nrm -rf .",
        ]
        for command in commands:
            result = self.decide(command)
            self.assertIsNotNone(result, command)
            self.assertEqual(result[0], "ask", command)

    def test_leaves_ordinary_commands_alone(self):
        self.init()
        self.git("init", "-q", "-b", "main")  # a push is only quiet when there is a repository to scan
        self.git("add", ".")
        self.git("commit", "-qm", "setup")
        self.git("checkout", "-qb", "my-branch")
        commands = [
            "npm test",
            "echo 'npx prisma migrate reset'",
            "echo prisma migrate reset",
            'git commit -m "never run DROP TABLE or git push --force origin main"',
            'git commit -m "$(cat <<\'EOF\'\nprisma migrate reset; rm -rf ~\nEOF\n)"',
            "grep -r 'drop table' src",
            "rm -rf node_modules dist",
            "rm -f notes.txt",
            "rm -rf /tmp/acme-build",
            "prisma db push",
            "git push --force origin my-branch",
            "git push --dry-run --force origin main",
            "docker compose down",
            "ls  # never prisma migrate reset here",
            "echo \"unbalanced",
        ]
        for command in commands:
            self.assertIsNone(self.decide(command), command)

    def test_outside_a_project_and_off_switch(self):
        self.assertIsNone(self.decide("rm -rf ."))
        self.init()
        self.off("guard_bash")
        self.assertIsNone(self.decide("rm -rf ."))

    def test_push_with_a_secret(self):
        self.init()
        self.git("init", "-q", "-b", "main")
        self.git("add", ".")
        self.git("commit", "-qm", "setup")
        self.assertIsNone(self.decide("git push origin main"))
        self.write("conf.py", fake("API_KEY = '", RANDOM, "'\n"))
        self.git("add", "conf.py")
        self.git("commit", "-qm", "oops")
        decision, reason = self.decide("git push -u origin main")
        self.assertEqual(decision, "deny")
        self.assertIn("conf.py:1", reason)
        self.assertNotIn(RANDOM, reason)
        self.assertEqual(self.decide("git push -u origin main")[0], "ask")  # refused once only

    def test_commits_already_on_the_remote_are_not_scanned(self):
        self.init()
        self.git("init", "-q", "-b", "main")
        self.write("conf.py", fake("API_KEY = '", RANDOM, "'\n"))
        self.git("add", ".")
        self.git("commit", "-qm", "old")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.assertIsNone(self.decide("git -C %s push" % self.dir))


class QuestionGateTest(HookCase):
    def ask(self, question, session="s1"):
        event = self.event(tool_name="AskUserQuestion", session_id=session,
                           tool_input={"questions": [{"question": question, "header": "h",
                                                      "options": [{"label": "A", "description": "a"}]}]})
        output = call("question_gate", event, self.env)
        return None if output is None else output["hookSpecificOutput"]["permissionDecision"]

    def test_runs_as_a_program(self):
        self.init()
        output = self.hook("question_gate", self.event(tool_name="AskUserQuestion",
                                                       tool_input={"questions": [{"question": "Tabs?"}]}))
        self.assertEqual(output["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_refuses_once(self):
        self.init()
        self.assertEqual(self.ask("Tabs or spaces?"), "deny")
        self.assertIsNone(self.ask("Tabs or spaces?"))
        self.assertIsNone(self.ask("Which folder name?"))  # never refused twice in a row
        self.assertIsNone(self.ask("Tabs or spaces?"))
        self.assertEqual(self.ask("Which folder name?", session="s2"), "deny")

    def test_window_passes(self):
        self.init()
        self.ask("Tabs or spaces?")
        path = self.path(".loopkit", "local", "question-gate.json")
        with open(path) as handle:
            data = json.load(handle)
        with open(path, "w") as handle:
            json.dump({key: value - 601 for key, value in data.items()}, handle)
        self.assertEqual(self.ask("Tabs or spaces?"), "deny")

    def test_owner_questions_open_at_once(self):
        self.init()
        for question in ("Spend $20 on a plan?", "Publish the release now?", "Delete the old data?",
                         "Can you sign in to the host?", "Send the email to users?", "Deploy to production now?",
                         "Merge the pull request into main?", "Run the migration on the live database?"):
            self.assertIsNone(self.ask(question), question)

    def test_outside_and_off(self):
        self.assertIsNone(self.ask("Tabs or spaces?"))
        self.init()
        self.off("question_gate")
        self.assertIsNone(self.ask("Tabs or spaces?"))


class StopCheckTest(HookCase):
    def setup_session(self):
        self.init()
        self.kit("state", "new", "login", "--title", "Sign in")
        self.hook("session_start", self.event(source="startup"))

    def note(self, name, session="s1"):
        """What the edit tools report after writing a file."""
        self.assertIsNone(call("edit_note", self.event(
            session_id=session, tool_name="Edit", tool_input={"file_path": self.path(name)}), self.env))

    def stop(self, edited=("app.py",), **extra):
        for name in edited:
            self.note(name, extra.get("session_id", "s1"))
        return call("stop_check", self.event(stop_hook_active=False, **extra), self.env)

    def test_asks_once(self):
        self.setup_session()
        output = self.stop()
        self.assertEqual(output["decision"], "block")
        self.assertIn("login.md", output["reason"])
        self.assertIsNone(self.stop())

    def test_silent_cases(self):
        self.setup_session()
        self.assertIsNone(self.stop(edited=()))  # nothing is known to have changed
        self.assertIsNone(self.stop(edited=(".loopkit/notes/context.md",)))
        self.note("a.py")
        self.assertIsNone(call("stop_check", self.event(stop_hook_active=True), self.env))
        self.assertIsNone(self.stop(background_tasks=[{"id": "1"}]))
        self.off("stop_check")
        self.assertIsNone(self.stop())

    def test_runs_as_programs(self):
        self.setup_session()
        self.hook("edit_note", self.event(tool_name="Edit", tool_input={"file_path": self.path("a.py")}))
        self.assertEqual(self.hook("stop_check", self.event())["decision"], "block")

    def test_updated_position_is_enough(self):
        self.setup_session()
        text = self.read(".loopkit", "state", "login.md")
        self.write(".loopkit/state/login.md", text.replace("## Position\n", "## Position\nStep 2 of 3\n"))
        self.assertIsNone(self.stop())

    def set_up_during_the_session(self):
        """The session started in an empty folder, so no snapshot was taken."""
        self.hook("session_start", self.event(source="startup"))
        self.init()
        self.kit("state", "new", "launch", "--title", "Notes app")

    def fill_position(self, text):
        state = self.read(".loopkit", "state", "launch.md")
        self.write(".loopkit/state/launch.md", state.replace("## Position\n", "## Position\n%s\n" % text))

    def test_project_set_up_during_the_session(self):
        self.set_up_during_the_session()
        output = self.stop()
        self.assertEqual(output["decision"], "block")
        self.assertIn("launch.md", output["reason"])
        self.assertIsNone(self.stop())  # at most once

    def test_set_up_during_the_session_then_position_goes_stale(self):
        self.set_up_during_the_session()
        self.fill_position("Batch 1 of 2")
        self.assertIsNone(self.stop())
        self.assertEqual(self.stop()["decision"], "block")  # later turn, same Position
        self.assertIsNone(self.stop())

    def test_no_open_state_or_no_project(self):
        self.setup_session()
        shutil.rmtree(self.path(".loopkit", "state"))
        self.assertIsNone(self.stop())
        os.unlink(self.path("loopkit.config.json"))
        self.assertIsNone(self.stop())


class RoutePromptTest(HookCase):
    def route(self, prompt, cwd=None):
        """The skill the router names, or None when it is silent."""
        output = call("route_prompt", self.event(prompt=prompt, cwd=cwd or self.dir), self.env)
        if output is None:
            return None
        inner = output["hookSpecificOutput"]
        self.assertEqual(inner["hookEventName"], "UserPromptSubmit")
        return re.search(r"`loopkit:(\w+)`", inner["additionalContext"]).group(1)

    def expect(self, cases):
        for prompt, skill in cases:
            with self.subTest(prompt=prompt):
                self.assertEqual(self.route(prompt), skill)

    def test_runs_as_a_program(self):
        self.init()
        output = self.hook("route_prompt", self.event(prompt="ship it"))
        self.assertIn("`loopkit:ship`", output["hookSpecificOutput"]["additionalContext"])
        for raw in ("", "not json", "[1]", '{"prompt": 5}'):
            self.assertIsNone(self.hook("route_prompt", None, raw=raw), raw)

    def test_every_routed_skill(self):
        self.init()
        self.expect([
            ("How many sign-ups this week?", "analytics"), ("analytics", "analytics"),
            ("build the next batch", "build"), ("Is it ready?", "check"),
            ("What should it look like?", "design"), ("This is broken, the total is off", "fix"),
            ("Make me an app that tracks plants", "go"), ("run a health check", "health"),
            ("I have an idea for reminders", "idea"), ("ok, launch", "launch"),
            ("I already told you, use metric units", "learn"), ("make a plan for exports", "plan"),
            ("Ship it!", "ship"), ("deploy", "ship"), ("Which database should this use?", "stack"),
            ("What\u2019s left?", "status"), ("status please", "status"), ("check the inbox", "support"),
            ("please upgrade loopkit", "upgrade"),
        ])

    def test_the_specific_skill_wins(self):
        self.init()
        self.expect([
            ("implement this: the date is not working", "fix"), ("fix this and ship it", "fix"),
            ("ship it and open it to the public", "launch"), ("go live, deploy it", "launch"),
            ("a user wrote that export does not work", "support"),
            ("users say something is broken", "health"),
            ("why does this keep happening, it is broken", "learn"),
            ("I want to build the next batch", "build"),
            ("It's not perfect, ship it", "ship"),
        ])

    def test_silent_in_a_kit_project(self):
        self.init()
        self.expect([(prompt, None) for prompt in (
            "/loopkit:ship", "/clear", "", "   ", "<task-notification>ship it</task-notification>",
            "make a plan and check the inbox",  # a tie
            "don't ship it yet", "do not deploy this",
            "Thanks, that reads well.", "Rename the settings screen heading to Preferences",
            "add the new product photos to the gallery", "the release notes mention the support team",
            "update the kitchen page", "x" * 2000 + " ship it",
        )])

    def test_nudge_needs_an_open_run(self):
        self.init()
        self.assertIsNone(self.route("continue"))
        self.kit("state", "new", "login", "--title", "Sign in")
        self.assertIsNone(self.route("continue"))  # another task is not a run
        self.kit("state", "new", "launch", "--title", "Notes app")
        self.expect([(prompt, "go") for prompt in ("continue", "go on", "Next.", "resume", "ok, keep going")])
        self.assertIsNone(self.route("what comes next in the list"))
        self.kit("state", "close", "launch")
        self.assertIsNone(self.route("continue"))

    def test_off_switch(self):
        self.init()
        self.off("route_prompt")
        self.assertIsNone(self.route("ship it"))

    def test_fresh_folder(self):
        idea = "I want to build a plant tracker"
        self.assertEqual(self.route(idea), "go")
        self.assertIsNone(self.route("What time zone is this log in?"))
        self.assertIsNone(self.route("ship it"))
        self.write("README.md", "# x\n")
        os.makedirs(self.path(".git"))
        self.assertEqual(self.route("build me a new app"), "go")

    def test_not_fresh(self):
        idea = "build me a new app"
        for name in ("package.json", "requirements.txt", "AGENTS.md", "CLAUDE.md", "main.py",
                     ".claude/x", "src/a", "other-repo/a"):
            with self.subTest(entry=name):
                self.write(name, "")
                self.assertIsNone(self.route(idea))
                shutil.rmtree(self.dir)
                os.makedirs(self.dir)
        for number in range(8):
            self.write("note%d.md" % number, "")
        self.assertIsNone(self.route(idea))

    def test_new_folder_inside_a_project(self):
        os.makedirs(self.path(".git"))
        os.makedirs(self.path("empty"))
        self.assertIsNone(self.route("build me a new app", cwd=self.path("empty")))

    def test_every_skill_is_routed_or_listed(self):
        self.route("hello")  # puts the hooks folder on the import path
        router = importlib.import_module("route_prompt")
        routed = set(router.PHRASES)
        self.assertEqual(routed & set(router.NOT_ROUTED), set())
        skills = os.path.join(PLUGIN, "skills")
        folders = {n for n in os.listdir(skills) if os.path.isdir(os.path.join(skills, n))}
        self.assertEqual(routed | set(router.NOT_ROUTED), folders)
        self.assertLessEqual(set(router.ALONE) | {s for pair in router.BEATS for s in pair}, routed)


if __name__ == "__main__":
    unittest.main()
