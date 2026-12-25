"""The push check may stay silent only after a full scan: slow, hung or flooded git must not pass."""
import json
import os
import shutil
import stat
import subprocess
import sys
import time
import unittest

from tests.support import RANDOM, SCRIPTS, fake
from tests.test_review import SECRET_LINE, PushCase

GUARD = os.path.join(SCRIPTS, "hooks", "guard_bash.py")
LIMIT = 10.0


class FakeGit(PushCase):
    def fake_git(self, rule):
        """Put a `git` first on PATH: it logs each call, applies `rule` (shell), then runs the real one."""
        folder = os.path.join(self.base, "bin")
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, "git")
        with open(path, "w") as handle:
            handle.write('#!/bin/sh\necho "$*" >> "%s/calls"\n%s\nexec "%s" "$@"\n'
                         % (self.base, rule, shutil.which("git")))
        os.chmod(path, os.stat(path).st_mode | stat.S_IEXEC)
        return dict(self.env, PATH=folder + os.pathsep + self.env["PATH"])

    def push(self, env, command="git push"):
        """The hook as Claude Code runs it: (decision or None, reason, seconds)."""
        event = {"session_id": "s1", "cwd": self.dir, "tool_name": "Bash", "tool_input": {"command": command}}
        started = time.monotonic()
        result = subprocess.run([sys.executable, "-I", "-B", GUARD], input=json.dumps(event), env=env, cwd=self.dir,
                                universal_newlines=True, stdout=subprocess.PIPE, timeout=40)
        seconds = time.monotonic() - started
        if not result.stdout:
            return None, "", seconds
        inner = json.loads(result.stdout)["hookSpecificOutput"]
        return inner["permissionDecision"], inner["permissionDecisionReason"], seconds


class SlowGitTest(FakeGit):
    def test_every_call_hangs(self):
        self.repo()
        self.commit_secret()
        decision, reason, seconds = self.push(self.fake_git("sleep 30"))
        self.assertEqual(decision, "ask", reason)
        self.assertLess(seconds, LIMIT)

    def test_a_slow_first_look_is_waited_for(self):
        self.repo()
        self.commit_secret()
        env = self.fake_git('case " $* " in *" rev-parse "*) sleep 1.5;; esac')
        decision, reason, _ = self.push(env)
        self.assertEqual(decision, "deny", reason)

    def test_force_push_when_the_branch_cannot_be_read(self):
        self.repo()
        env = self.fake_git('case " $* " in *" symbolic-ref "*) sleep 30;; esac')
        decision, reason, seconds = self.push(env, "git push -f")
        self.assertEqual(decision, "ask", reason)
        self.assertIn("main branch", reason)
        self.assertLess(seconds, LIMIT)

    def test_a_failing_look_at_uncommitted_work(self):
        self.repo()
        env = self.fake_git('case " $* " in *" diff "*) exit 128;; esac')
        decision, reason, _ = self.push(env, "git add -A && git commit -m x && git push")
        self.assertEqual(decision, "ask", reason)


class ManyFindingsTest(FakeGit):
    def test_a_flood_of_findings_stays_quick(self):
        self.repo()
        for number in range(3):
            self.write("keys%d.py" % number, "".join(SECRET_LINE + "\n" for _ in range(200)))
        self.git("add", ".")
        self.git("commit", "-qm", "dump")
        decision, reason, seconds = self.push(self.fake_git(":"))
        self.assertEqual(decision, "deny", reason)
        self.assertIn("20 or more", reason)
        self.assertNotIn(RANDOM, reason)
        with open(os.path.join(self.base, "calls")) as handle:
            self.assertLess(len(handle.readlines()), 10)
        self.assertLess(seconds, LIMIT)


class HeldPipeTest(FakeGit):
    def test_a_child_that_holds_the_pipe(self):
        self.repo()
        self.commit_secret()
        marker = os.path.join(self.base, "child")
        env = self.fake_git('case " $* " in *" log "*) sleep 30 & echo $! > "%s"; wait;; esac' % marker)
        decision, reason, seconds = self.push(env)
        self.assertEqual(decision, "ask", reason)
        self.assertLess(seconds, LIMIT)
        with open(marker) as handle:
            child = int(handle.read())
        time.sleep(0.3)
        state = subprocess.run(["ps", "-o", "stat=", "-p", str(child)], universal_newlines=True,
                               stdout=subprocess.PIPE).stdout.strip()
        self.assertTrue(not state or state.startswith("Z"), "git's child is still running")


class SmallGapsTest(PushCase):
    def test_wrappers_and_aliases(self):
        self.repo()
        self.commit_secret()
        self.git("config", "alias.p", "push")
        self.git("config", "alias.up", "!git push origin")
        for command in ("rtk git push", "rtk proxy git push", "caffeinate -i git push", "doas git push",
                        "ionice -c 3 git push", "builtin command git push", "git p", "git up",
                        "git -c alias.q=push q"):
            self.assertIn("conf.py:1", (self.decide(command) or ("", ""))[1], command)
        self.assertIsNone(self.decide("git st-unknown"))

    def test_forced_add_of_folders(self):
        self.repo()
        self.write(".gitignore", ".loopkit/local/\nprivate/\n")
        self.git("commit", "-qam", "ignore")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.write("private/conf.py", SECRET_LINE + "\n")
        for add in ("git add -f private", "git add -f private/*", "git add -Af"):
            self.forget()
            result = self.decide(add + " && git commit -m x && git push")
            self.assertIsNotNone(result, add)
            self.assertIn("private/conf.py:1", result[1])

    def test_merge_cherry_pick_and_switch_before_a_push(self):
        self.repo()
        self.git("checkout", "-qb", "other")
        self.commit_secret()
        self.git("checkout", "-q", "main")
        for command in ("git merge other && git push", "git cherry-pick other && git push",
                        "git checkout other && git push", "git rebase other && git push", "git reset --hard other && git push"):
            self.assert_blocked(command)

    def test_a_force_push_is_named_beside_findings(self):
        self.repo()
        self.commit_secret()
        reason = self.decide("git push -f origin main")[1]
        self.assertIn("conf.py:1", reason)
        self.assertIn("force-pushes over the main branch", reason)

    def test_a_branch_made_in_the_same_line_is_not_a_failure(self):
        self.repo()
        self.assertIsNone(self.decide("git checkout -b topic && git push -u origin topic"))

    def test_an_unknown_name_is_not_a_clean_scan(self):
        self.repo()
        self.assertEqual(self.decide("git push origin $BRANCH")[0], "ask")
        self.assertEqual(self.decide("git --git-dir /elsewhere/.git push")[0], "ask")

    def test_an_error_inside_the_check_asks(self):
        self.repo()
        import guard_bash
        from unittest import mock
        with mock.patch.object(guard_bash, "inspect", side_effect=ValueError):
            self.assertEqual(self.decide("git push")[0], "ask")


if __name__ == "__main__":
    unittest.main()
