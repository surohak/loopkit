#!/usr/bin/env python3
"""PostToolUse(Edit|Write|NotebookEdit): note that a project file changed, for the stop check.

Runs after every edit, so it imports only the standard library and starts no other program.
The names below (config file, kit folder, note path) are those of kit.py and session_start.py.
"""
import json
import os
import re
import sys


def project_root(start):
    folder = os.path.abspath(start)
    while not os.path.isfile(os.path.join(folder, "loopkit.config.json")):
        parent = os.path.dirname(folder)
        if parent == folder:
            return None
        folder = parent
    return folder


def main(event):
    path = (event.get("tool_input") or {}).get("file_path")
    session = re.sub(r"[^A-Za-z0-9_-]", "", str(event.get("session_id") or ""))[:64]
    if not path or not session:
        return
    root = project_root(event.get("cwd") or os.getcwd())
    if root is None and os.environ.get("CLAUDE_PROJECT_DIR"):
        root = project_root(os.environ["CLAUDE_PROJECT_DIR"])
    if root is None:
        return
    try:
        with open(os.path.join(root, ".loopkit", "local", "hooks-off"), encoding="utf-8") as handle:
            off = {line.strip() for line in handle}
    except (OSError, UnicodeDecodeError):
        off = set()
    relative = os.path.relpath(os.path.realpath(path), os.path.realpath(root))
    # one off switch for the reminder and its notes
    if off & {"stop_check", "stop_check.py"} or relative.split(os.sep)[0] in ("..", ".loopkit"):
        return
    folder = os.path.join(root, ".loopkit", "local", "sessions")
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, session + ".edits"), "a", encoding="utf-8") as handle:
        handle.write(relative + "\n")


if __name__ == "__main__":
    try:
        main(json.load(sys.stdin))
    except BaseException:  # a hook never gets in the way
        pass
    sys.exit(0)
