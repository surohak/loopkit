"""What every hook shares: read the event, find the project, honour the off switch, never crash."""
import json
import os
import sys

SCRIPTS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import kit  # noqa: E402


def read_event():
    event = json.loads(sys.stdin.read() or "{}")
    return event if isinstance(event, dict) else {}


def project_root(event):
    cwd = event.get("cwd") or os.getcwd()
    root = kit.find_root(cwd)
    if root is None and os.environ.get("CLAUDE_PROJECT_DIR"):
        root = kit.find_root(os.environ["CLAUDE_PROJECT_DIR"])
    return root


def switched_off(root, name):
    """A line with the hook's name in .loopkit/local/hooks-off turns it off for this project."""
    try:
        text = kit.read_text(os.path.join(root, kit.KIT_DIR, "local", "hooks-off"))
    except (OSError, UnicodeDecodeError):
        return False
    return any(line.strip() in (name, name + ".py") for line in text.splitlines())


def emit(data):
    sys.stdout.write(json.dumps(data))


def pre_tool(decision, reason):
    emit({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                 "permissionDecision": decision,
                                 "permissionDecisionReason": reason}})


def run(main):
    """Any error means the hook stays out of the way."""
    try:
        main(read_event())
    except BaseException:
        pass
    sys.exit(0)
