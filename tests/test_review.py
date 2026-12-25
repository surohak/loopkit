"""One group for each serious finding of the first review, so none comes back."""
import json
import os
import subprocess
import sys
import time
import unittest

from tests.support import KIT, RANDOM, SCRIPTS, fake
from tests import test_hooks as hooks

sys.path.insert(0, SCRIPTS)
import secret_scan  # noqa: E402

SECRET_LINE = fake("API_KEY = '", RANDOM, "'")


class PushCase(hooks.HookCase):
    decide = hooks.GuardTest.decide

    def repo(self):
        self.init()
        self.git("init", "-q", "-b", "main")
        self.git("add", ".")
        self.git("commit", "-qm", "setup")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")

    def commit_secret(self):
        self.write("conf.py", SECRET_LINE + "\n")
        self.git("add", "conf.py")
        self.git("commit", "-qm", "oops")

    def forget(self):
        path = self.path(".loopkit", "local", "push-gate.json")
        if os.path.exists(path):
            os.unlink(path)

    def assert_blocked(self, command):
        self.forget()
        result = self.decide(command)
        self.assertIsNotNone(result, command)
        self.assertEqual(result[0], "deny", (command, result[1]))
        self.assertIn("conf.py:1", result[1])


class RedirectTest(PushCase):  # B1
    def test_redirects_and_options_still_scan(self):
        self.repo()
        self.commit_secret()
        for command in ("git push origin main 2>&1 | tail -3", "git push 2>&1", "git push > /tmp/log 2>&1",
                        "git push origin main &> out.log", "git push -o ci.skip origin main",
                        'git -C "$PWD" push', "git push origin $BRANCH", "git --git-dir .git push",
                        "timeout 60 git push", "git push origin 'main"):
            self.assert_blocked(command)

    def test_redirected_force_push_asks(self):
        self.repo()
        for command in ("git push --force 2>&1", "git push -f > /tmp/log 2>&1", "git push -f origin main 2>&1 | tail -1",
                        "if git push -f origin main; then echo ok; fi", "git --git-dir .git push -f origin main"):
            result = self.decide(command)
            self.assertIsNotNone(result, command)
            self.assertEqual(result[0], "ask", command)

    def test_tag_push(self):
        self.repo()
        self.commit_secret()
        self.git("tag", "v1")
        self.assert_blocked("git push origin tag v1")


class SameCommandTest(PushCase):  # B2
    def test_commit_and_push_in_one_command(self):
        self.repo()
        self.write("conf.py", SECRET_LINE + "\n")
        self.assert_blocked("git add -A && git commit -m x && git push")
        self.git("add", "conf.py")
        self.assert_blocked("git commit -m x; git push 2>&1")

    def test_in_a_repository_with_no_commit_yet(self):
        self.init()
        self.git("init", "-q", "-b", "main")
        self.write("conf.py", SECRET_LINE + "\n")
        self.assert_blocked("git add . && git commit -m first && git push -u origin main")

    def test_an_ignored_file_is_left_out_unless_forced(self):
        self.repo()
        self.write(".env", fake("SESSION_SECRET=", RANDOM, "\n"))
        self.assertIsNone(self.decide("git add -A && git commit -m x && git push"))
        self.assertEqual(self.decide("git add -f .env && git commit -m x && git push")[0], "deny")


class TimeTest(PushCase):  # B3
    def test_long_lines_are_fast(self):
        started = time.monotonic()
        for line in ("key" * 5000, "a." * 5000 + "token", "sk-" * 3000, "password" + " " * 9000):
            secret_scan.scan_line(line, "a.py")
        self.assertLess(time.monotonic() - started, 1.0)

    def test_an_unfinished_scan_asks(self):
        self.repo()
        self.commit_secret()
        self.env["LOOPKIT_SCAN_BUDGET"] = "0"
        decision, reason = self.decide("git push")
        self.assertEqual(decision, "ask")
        self.assertIn("did not finish", reason)

    def test_a_huge_quoted_command_is_fast(self):
        self.init()
        started = time.monotonic()
        self.assertIsNone(self.decide("python3 -c 'print(\"" + "drop x " * 150000 + "\")'"))
        self.assertLess(time.monotonic() - started, 4.0)

    def test_files_over_the_limit_are_said(self):
        self.repo()
        self.write("big.py", SECRET_LINE + "\n" + "x = 1\n" * 200000)
        self.git("add", "big.py")
        self.git("commit", "-qm", "big")
        decision, reason = self.decide("git push")
        self.assertEqual(decision, "ask")
        self.assertIn("1 file over 1 MB was not scanned", reason)


class CliTest(PushCase):  # B4
    def test_state_close(self):
        self.init()
        self.kit("state", "new", "login", "--title", "t")
        self.assertIn("Status: open", self.read(".loopkit", "state", "login.md"))
        self.assertEqual(self.kit("state", "close", "login").returncode, 0)
        self.assertIn("Status: done", self.read(".loopkit", "state", "login.md"))
        self.assertEqual(self.kit("state", "list").stdout, "")
        self.write(".loopkit/state/old.md", "# old: t\n\n## Plan\nStatus: done\n")
        self.assertIn("old.md", self.kit("state", "list").stdout)  # a batch is not the file
        self.kit("state", "close", "old")
        self.assertIn("# old: t\n\nStatus: done\n", self.read(".loopkit", "state", "old.md"))
        self.assertIn("## Plan\nStatus: done", self.read(".loopkit", "state", "old.md"))
        self.assertEqual(self.kit("state", "close", "none").returncode, 3)

    def test_record_list_and_find(self):
        self.init()
        for title in ("first", "second", "say \"hi\" \u2028 there"):
            self.kit("record", "add", "decision", "--title", title)
        self.kit("record", "add", "release", "--title", "v1")
        rows = self.kit("record", "list", "--type", "decision", "--last", "2").stdout.split("\n")[:-1]
        self.assertEqual([json.loads(r)["id"] for r in rows], ["decision-0002", "decision-0003"])
        self.assertEqual(len(self.kit("record", "list").stdout.split("\n")[:-1]), 4)
        self.assertIn("decision-0003", self.kit("record", "find", 'say "hi"').stdout)
        self.assertEqual(self.kit("record", "find", "title").stdout, "")  # field names do not count
        self.assertIn("release-0001", self.kit("record", "find", "release").stdout)

    def test_parallel_writes_are_all_kept(self):
        self.init()
        runs = [subprocess.Popen([sys.executable, "-B", KIT, "trap", "add", "--area", "a%d" % n,
                                  "--rule", "r", "--why", "w"], cwd=self.dir, env=self.env,
                                 stdout=subprocess.DEVNULL) for n in range(8)]
        runs += [subprocess.Popen([sys.executable, "-B", KIT, "config", "set", "data.k%d" % n, "v"],
                                  cwd=self.dir, env=self.env) for n in range(8)]
        for run in runs:
            self.assertEqual(run.wait(), 0)
        self.assertEqual(len(self.kit("trap", "list").stdout.splitlines()), 8)
        data = json.loads(self.read("loopkit.config.json"))["data"]
        self.assertEqual(len([k for k in data if k.startswith("k")]), 8)

    def test_small_things(self):
        with open(self.path(".gitignore"), "wb") as handle:
            handle.write(b"dist\r\n\xff\r\n")
        self.init()
        with open(self.path(".gitignore"), "rb") as handle:
            data = handle.read()
        self.assertTrue(data.startswith(b"dist\r\n\xff\r\n"))
        self.assertIn(b".loopkit/local/\r\n", data)
        self.assertEqual(self.kit("config", "set", "commands.test", "--x").returncode, 0)
        self.assertEqual(self.kit("cmd", "test").stdout, "--x\n")
        self.kit("config", "set", "git.main", "2024")
        self.assertEqual(json.loads(self.read("loopkit.config.json"))["git"]["main"], "2024")


class AllowMarkTest(PushCase):  # H1
    def test_a_mark_added_later_clears_the_finding(self):
        self.repo()
        self.commit_secret()
        self.assert_blocked("git push")
        self.write("conf.py", SECRET_LINE + "  # secret-scan: allow\n")
        self.git("commit", "-qam", "confirmed false alarm")
        self.forget()
        self.assertIsNone(self.decide("git push"))


class MemoryTest(PushCase):  # H2
    def test_asks_when_the_refusal_cannot_be_saved(self):
        self.repo()
        self.commit_secret()
        os.makedirs(self.path(".loopkit", "local", "push-gate.json"))
        self.assertEqual(self.decide("git push")[0], "ask")

    def test_another_remote_is_scanned(self):
        self.repo()
        self.commit_secret()
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.git("remote", "add", "origin", "../nowhere")
        self.git("remote", "add", "public", "../nowhere-else")
        self.assertIsNone(self.decide("git push origin main"))
        self.assert_blocked("git push public main")


class ParsingTest(PushCase):  # H3 to H6
    def check(self, asks, silent):
        self.init()
        for command in asks:
            result = self.decide(command)
            self.assertIsNotNone(result, command)
            self.assertEqual(result[0], "ask", command)
        for command in silent:
            self.assertIsNone(self.decide(command), command)

    def test_odd_quotes_do_not_switch_the_guard_off(self):
        self.check(["echo $'don\\'t' ; rm -rf .", "cat <<\\EOF\nit's\nEOF\nrm -rf .", "echo \"oops\nrm -rf ."], [])

    def test_things_that_only_look_like_a_heredoc(self):
        self.check(["cat <<<foo\nrm -rf .", "echo $((1<<n))\nrm -rf .", "echo a <<nothing\nrm -rf ."],
                   ["cat <<\\EOF > notes.md\nrm -rf .\nEOF"])

    def test_folder_tracking(self):
        self.check(["(cd /usr/lib && ls); rm -rf *", "cd src && rm -rf ..", "rm -rf $(pwd)"],
                   ['cd "$(mktemp -d)" && rm -rf ./*', 'cd "$X" && rm -rf ./*'])

    def test_wrappers_and_forms(self):
        self.check(
            ["redis-cli FLUSHALL", "redis-cli -n 1 FLUSHDB", "nice -n 10 rm -rf .", "sudo -u me rm -rf /",
             "ls | xargs -n 1 rm -rf .", 'echo "$(rm -rf .)"', "echo `rm -rf .`", "rails db:migrate:reset",
             "rails db:drop:all", "rake db:schema:load", "django-admin flush", "python3 manage.py flush",
             "docker volume rm data", "docker system prune --volumes", "npx prisma@5 migrate reset",
             "npx prisma7 db update -y", "git clean -fdx", 'psql -c "DELETE FROM users;"'],
            ["cat scripts/dropdb", "brew info dropdb", "npx prisma migrate reset --help",
             'psql -c "select 1" | grep -i "drop table"', "docker system prune", "git clean -ndx",
             'psql -c "delete from notes where id = 1"'])


class StopNoteTest(hooks.HookCase):  # H7
    def test_the_transcript_is_not_read(self):
        self.init()
        self.kit("state", "new", "login", "--title", "t")
        self.hook("session_start", self.event(source="startup"))
        self.assertIsNone(self.hook("stop_check", self.event(transcript_path="/nowhere")))
        self.hook("edit_note", self.event(tool_name="Write", tool_input={"file_path": self.path("a.py")}))
        self.assertEqual(self.hook("stop_check", self.event())["decision"], "block")

    def test_broken_config_is_said(self):
        self.init()
        self.write("loopkit.config.json", "{bad")
        output = self.hook("session_start", self.event(source="startup"))
        self.assertIn("cannot read", output["hookSpecificOutput"]["additionalContext"])


if __name__ == "__main__":
    unittest.main()
