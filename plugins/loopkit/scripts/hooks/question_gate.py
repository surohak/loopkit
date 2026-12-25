#!/usr/bin/env python3
"""PreToolUse(AskUserQuestion): one check before a question box opens.

A question that is plainly about money, sending, publishing, deleting or signing in opens at
once. Any other is refused one time; after a refusal, questions in that session open for
10 minutes, so a reworded question is never refused twice in a row.
"""
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402
import kit  # noqa: E402

NAME = "question_gate"
WINDOW = 600
OWNERS = re.compile(
    r"(?i)([$€£]\s?\d|\d\s?(usd|eur|gbp|dollars?|euros?)\b"
    r"|\b(money|price[sd]?|pricing|cost(s|ly)?|spend(ing)?|pay(s|ing|ment|ments)?|paid|refunds?|charges?|budget|"
    r"subscri(be|ption)|purchase|buy|billing)\b"
    r"|\b(send(s|ing)?|sent|post(s|ed|ing)? (it|this|the|to)|publish(es|ed|ing)?|e-?mail (it|this|the|them|to)|"
    r"announce|submit|reply to)\b"
    r"|\b(deploy(s|ed|ing|ment)?|releas(e|es|ed|ing)|production|go(es|ing)? live|merg(e|es|ed|ing)|"
    r"migrat(e|es|ed|ing|ion|ions)|domain)\b"
    r"|\b(delet(e|es|ed|ing|ion)|drop (the |a )?(table|database|schema|column)|wipe|erase|destroy|irreversible|"
    r"cannot be undone|can't be undone|force[- ]push)\b"
    r"|\b(sign(ing)?[- ]?(in|into)|log(ging)?[- ]?(in|into)|password|credentials?|api keys?|access tokens?|captcha)\b)")
REASON = (
    "One check before asking: is this the owner's question (money, a step that goes out or cannot be undone, "
    "a taste choice, a fact only they have)? If not, decide, write `Decided: X, why` and continue. "
    "If it is, ask again and the box opens."
)


def texts(question):
    parts = [str(question.get("question", ""))]
    for option in question.get("options") or []:
        if isinstance(option, dict):
            parts += [str(option.get("label", "")), str(option.get("description", ""))]
    return " ".join(parts)


def main(event):
    if event.get("tool_name") != "AskUserQuestion":
        return
    root = common.project_root(event)
    if root is None or common.switched_off(root, NAME):
        return
    questions = [q for q in (event.get("tool_input") or {}).get("questions") or [] if isinstance(q, dict)]
    if not questions or OWNERS.search(" ".join(texts(q) for q in questions)):
        return
    session = str(event.get("session_id") or "")
    path = os.path.join(root, kit.KIT_DIR, "local", "question-gate.json")
    now = time.time()
    try:
        seen = json.loads(kit.read_text(path))
        seen = {k: v for k, v in seen.items() if now - v < WINDOW}
    except Exception:
        seen = {}
    if session in seen:
        return
    seen[session] = now
    # refuse only after the refusal is remembered, so it can never repeat forever
    kit.write_atomic(path, json.dumps(seen))
    common.pre_tool("deny", REASON)


if __name__ == "__main__":
    common.run(main)
