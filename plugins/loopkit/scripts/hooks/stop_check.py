#!/usr/bin/env python3
"""Stop: once per session, ask for the state file's Position after a turn that changed files.

"Changed files" comes from the notes edit_note.py takes after each edit tool call. With no note
there is no way to tell, and the check stays silent.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402
import kit  # noqa: E402
import session_start  # noqa: E402

NAME = "stop_check"


def main(event):
    if event.get("stop_hook_active") or event.get("background_tasks"):
        return
    root = common.project_root(event)
    if root is None or common.switched_off(root, NAME):
        return
    record = session_start.session_file(root, event.get("session_id"))
    if not record:
        return
    note = record[:-len(".json")] + ".edits"
    if not os.path.isfile(note):
        return
    os.unlink(note)  # the note covers one turn
    if not os.path.isfile(record):
        return
    data = json.loads(kit.read_text(record))
    states = kit.open_states(root)
    if data.get("asked") or not states:
        return
    before = data.get("positions") or {}
    for path in states:
        name = os.path.basename(path)
        # a state file made or moved forward in this session is enough
        if name not in before or before[name] != session_start.position_hash(path):
            return
    data["asked"] = True
    kit.write_atomic(record, json.dumps(data))
    names = ", ".join(os.path.relpath(p, root) for p in states[:3])
    common.emit({"decision": "block", "reason": (
        "This turn changed project files, but no open state file has a new `## Position` (%s): update it for the "
        "task you worked on, or say in one line that none of them covers it." % names)})


if __name__ == "__main__":
    common.run(main)
