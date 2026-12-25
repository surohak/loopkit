"""Shared helpers for the tests: temp projects and running the scripts as programs."""
import contextlib
import importlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN = os.path.join(REPO, "plugins", "loopkit")
SCRIPTS = os.path.join(PLUGIN, "scripts")
KIT = os.path.join(SCRIPTS, "kit.py")
sys.path.insert(0, SCRIPTS)
sys.dont_write_bytecode = True  # also when discovery skips tests/__init__.py
import kit as kit_module  # noqa: E402


class Temp(unittest.TestCase):
    """A temp folder with its own HOME, so nothing on the real machine is read."""

    def setUp(self):
        self.base = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.base, True)
        self.home = os.path.join(self.base, "home")
        self.dir = os.path.join(self.base, "acme-notes")
        os.makedirs(self.home)
        os.makedirs(self.dir)
        # the real templates are used; variables a git hook would set must not leak in
        outer = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "LOOPKIT_"))}
        self.env = dict(outer, HOME=self.home, GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t.invalid",
                        GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t.invalid")
        self.env.pop("CLAUDE_PROJECT_DIR", None)
        self.env.pop("XDG_CONFIG_HOME", None)

    def run_script(self, script, args=(), cwd=None, stdin="", env=None, flags=("-B",)):
        return subprocess.run([sys.executable] + list(flags) + [script] + list(args), cwd=cwd or self.dir,
                              input=stdin, env=env or self.env, universal_newlines=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def kit(self, *args, cwd=None, env=None):
        """kit.py in this process (starting Python each time is slow); run_script runs it for real."""
        out, err = io.StringIO(), io.StringIO()
        before = os.getcwd()
        with mock.patch.dict(os.environ, env or self.env, clear=True), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            os.chdir(cwd or self.dir)
            try:
                code = kit_module.main(list(args))
            except SystemExit as stop:
                code = stop.code
            finally:
                os.chdir(before)
        return subprocess.CompletedProcess(args, code, out.getvalue(), err.getvalue())

    def init(self):
        result = self.kit("init")
        self.assertEqual(result.returncode, 0, result.stderr)

    def path(self, *parts):
        return os.path.join(self.dir, *parts)

    def read(self, *parts):
        with open(self.path(*parts), encoding="utf-8") as handle:
            return handle.read()

    def write(self, name, text):
        target = self.path(name)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8") as handle:
            handle.write(text)
        return target

    def git(self, *args):
        result = subprocess.run(["git"] + list(args), cwd=self.dir, env=self.env, universal_newlines=True,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def hook(self, name, event, raw=None):
        """Run a hook; returns its parsed output, or None when it stayed silent."""
        stdin = raw if raw is not None else json.dumps(event)
        result = self.run_script(os.path.join(SCRIPTS, "hooks", name + ".py"), stdin=stdin,
                                 flags=("-I", "-B"))  # as hooks.json runs it
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout) if result.stdout.strip() else None


def call(name, event, env):
    """A hook's main() in this process, with its printed decision parsed; None when silent."""
    hooks = os.path.join(SCRIPTS, "hooks")
    if hooks not in sys.path:
        sys.path.insert(0, hooks)
    module = importlib.import_module(name)
    printed = io.StringIO()
    with mock.patch.dict(os.environ, env, clear=True), contextlib.redirect_stdout(printed):
        module.main(event)
    return json.loads(printed.getvalue()) if printed.getvalue() else None


def fake(*parts):
    """Secret-looking strings are joined at run time, so no test file holds one."""
    return "".join(parts)


RANDOM = fake("q7Hd2", "Lm9Xv4", "Rb8Tn3", "Kc6Wp1", "Zs5Jf0", "Ya2Ge7")
