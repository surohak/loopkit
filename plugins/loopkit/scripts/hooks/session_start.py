#!/usr/bin/env python3
"""SessionStart: a short project picture, and a snapshot the stop check compares against."""
import hashlib
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402
import kit  # noqa: E402

NAME = "session_start"
MAX_STATES = 8
RULES = [
    "Done means first: relied-on work starts with 1-4 lines of what a user does and sees; a separate checker gets only those.",
    "Ask the owner only for money, outward or irreversible steps, a real taste or strategy choice, or a fact only they have; otherwise write `Decided: X, why` and tell them.",
    "Seen it work before \"done\": merged is not deployed; anything unchecked is \"not verified\".",
    "A turn ends done, waiting with a bounded wait, or blocked on the owner's item.",
    "What the owner did not say is marked `Assumed:`; nothing they gave is cut without naming it first.",
    "Size the work first: small (just do it), medium (short plan in the state file), large (full path).",
    "Secrets are never printed, copied or committed; production data is read-only unless the owner says otherwise.",
    "Plain words, result first, no internal ids in what the owner reads.",
    "No clock-time promises: say what is waited on and what happens next.",
    "A report of work says per Done means line: \"Seen working\", \"Tests only\" or \"Not checked\".",
    "A product point the owner states goes in `.loopkit/notes/owner-said.md` in their words; the newest line wins.",
    "An automated send, submit, pay or post runs only behind a script that first reads what already went out and logs what goes.",
]


def session_file(root, session_id):
    safe = re.sub(r"[^A-Za-z0-9_-]", "", str(session_id or ""))[:64]
    if not safe:
        return None
    return os.path.join(root, kit.KIT_DIR, "local", "sessions", safe + ".json")


def position_hash(path):
    return hashlib.sha1(kit.section(kit.read_text(path), "Position").encode("utf-8")).hexdigest()


def snapshot(root, session_id):
    """Remember each Position section once per session; resume and compaction keep the first."""
    target = session_file(root, session_id)
    if not target or os.path.exists(target):
        return
    folder = os.path.dirname(target)
    os.makedirs(folder, exist_ok=True)
    cutoff = time.time() - 14 * 86400
    for name in os.listdir(folder):
        old = os.path.join(folder, name)
        if os.path.getmtime(old) < cutoff:
            os.unlink(old)
    data = {"positions": {os.path.basename(p): position_hash(p) for p in kit.open_states(root)}}
    kit.write_atomic(target, json.dumps(data))


def short(text, limit=160):
    text = kit.one_line(text or "")
    return text if len(text) <= limit else text[:limit - 3] + "..."


def build_context(root):
    data = kit.load_config(root)
    name = short(kit.lookup(data, "project.name"), 80) or os.path.basename(root)
    about = short(kit.lookup(data, "project.one_line"))
    cli = 'python3 "%s"' % os.path.join(kit.PLUGIN_ROOT, "scripts", "kit.py")
    lines = ["loopkit project: %s%s" % (name, " - " + about if about else ""),
             "Stage: %s" % (short(kit.lookup(data, "project.stage"), 20) or "not set")]
    states = kit.open_states(root)
    if states:
        lines.append("Open state files:")
        lines += ["- %s" % os.path.relpath(p, root) for p in states[:MAX_STATES]]
        if len(states) > MAX_STATES:
            lines.append("- and %d more (`kit.py state list`)" % (len(states) - MAX_STATES))
    else:
        lines.append("Open state files: none")
    lines.append("This project works by these rules:")
    lines += ["%d. %s" % (i, rule) for i, rule in enumerate(RULES, 1)]
    lines.append("Project commands come from the config: `%s cmd <name>` (test, test_changed, typecheck, "
                 "lint, build, dev, deploy); exit 3 means the project has none." % cli)
    version = kit.lookup(data, "kit_version")
    if kit.is_older(version, kit.kit_version()):
        lines.append("The project files are from an older kit (%s, now %s): run /loopkit:upgrade."
                     % (short(version, 20), kit.kit_version()))
    return "\n".join(lines)


def main(event):
    root = common.project_root(event)
    if root is None:
        context = ("loopkit is installed, but this project does not use it; set it up with /loopkit:start "
                   "only when the owner asks for it.")
    else:
        if common.switched_off(root, NAME):
            context = None
        else:
            try:
                context = build_context(root)
            except kit.KitError as error:
                context = "loopkit: %s. `kit.py doctor` checks the project files." % short(str(error), 300)
        try:
            snapshot(root, event.get("session_id"))
        except (OSError, UnicodeDecodeError, kit.KitError):
            pass
    if context:
        common.emit({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": context}})


if __name__ == "__main__":
    common.run(main)
