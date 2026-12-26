#!/usr/bin/env python3
"""UserPromptSubmit: when the owner's words clearly fit one kit skill, say so in one line.

So the owner never has to type a skill's name. It only adds context: it never blocks a prompt,
reads no network and starts no program. In a folder without the kit config it stays silent,
except for a product idea typed in a folder that holds no project yet.

Runs on every message, so like edit_note.py it imports little: kit.py is loaded only for a nudge.
The config name, the folder walk and the off switch are those of kit.py and common.py.
"""
import json
import os
import re
import sys

NAME = "route_prompt"
MAX_CHARS = 1500  # the ask is at the top; a long paste below it must not steer

# Phrases that count anywhere in a sentence. Written as `normal` leaves text: lower case, no apostrophes.
PHRASES = {
    "analytics": ("how are we doing", "how many sign ups", "how many signups", "is anyone using it",
                  "check the numbers", "revenue this week", "why did traffic drop"),
    "build": ("build the next batch", "build the next slice", "implement this", "code this",
              "add a button", "build this feature"),
    "check": ("check this", "is it ready", "test before shipping", "check before shipping",
              "review my change", "review my changes", "ready to ship"),
    "design": ("design the app", "design the ui", "design the screens", "what should it look like",
               "ui direction", "make it look good"),
    "fix": ("this is broken", "is broken", "fix this", "fix the bug", "fix a bug", "there is a bug",
            "theres a bug", "found a bug", "not working", "does not work", "doesnt work",
            "stopped working", "error log", "wrong number", "crashes when"),
    "go": ("take this idea to a live app", "make me an app", "build me an app", "make me a website",
           "build me a website", "resume the loopkit run"),
    "health": ("health check", "is the app ok", "check prod", "check production", "any errors",
               "what broke", "users say something is broken"),
    "idea": ("i have an idea", "i want to build", "what do you think of this idea", "help me define this",
             "what should version 1 be", "new app idea", "new product idea"),
    "launch": ("go live", "launch it", "launch the app", "launch the product", "open it to the public",
               "open to the public", "let people sign up"),
    "learn": ("learn from this", "what did we learn", "why does this keep happening", "keeps happening",
              "i already told you", "always do this", "for all future projects", "do it the same way as"),
    "plan": ("plan this", "make a plan", "break it into steps", "break this into steps",
             "roadmap for version 1", "what do we build first"),
    "ship": ("ship it", "ship this", "deploy it", "deploy this", "push this live"),
    "stack": ("what stack", "which stack", "which framework", "which database", "where to host",
              "where should we host", "scaffold the project"),
    "status": ("where are we at", "where are we now", "where are we on", "what is left", "whats left",
               "are you done", "what is running", "whats running", "what do you need from me"),
    "support": ("check the inbox", "a user wrote", "answer this complaint", "reply to users",
                "someone says it does not work", "someone says it doesnt work", "refund request"),
    "upgrade": ("upgrade loopkit", "update loopkit", "upgrade the kit", "update the kit", "upgrade is due",
                "why did the kit not update"),
}
# Words too common inside a sentence: they count only when they are the whole message.
ALONE = {
    "analytics": ("analytics", "conversion", "retention"),
    "idea": ("new app", "new product"),
    "launch": ("launch",),
    "learn": ("retro",),
    "ship": ("ship", "deploy", "release"),
    "status": ("status", "where are we"),
    "support": ("support",),
}
# Never suggested. `start` writes project files, and every routed skill already asks for it when needed.
NOT_ROUTED = ("start",)
# (the more specific skill, the one it wins over). Any other pair that both match is a tie.
BEATS = (
    ("fix", "build"), ("fix", "check"), ("fix", "ship"),
    ("support", "fix"), ("health", "fix"), ("learn", "fix"), ("learn", "build"),
    ("launch", "ship"), ("check", "build"),
    ("go", "idea"), ("go", "build"), ("build", "idea"),
)
NUDGES = ("continue", "go on", "next", "resume", "keep going")
FILLER = ("ok", "okay", "yes", "please", "now")
IDEAS = ("build me", "make me an app", "make me a website", "i have an idea", "i want to build",
         "new app", "new product", "build an app", "create an app", "take this idea")
NEGATED = re.compile(r"\b(?:dont|do not|not|never|without)(?: [a-z0-9]+)? $")

# A fresh folder holds at most this many entries, all of them of these harmless kinds.
FRESH_ENTRIES = 6
FRESH_NAMES = (".git", ".gitignore", ".gitattributes", ".editorconfig", ".ds_store")
AGENT_FILES = ("agents.md", "claude.md", "claude.local.md", "gemini.md")


def normal(text):
    text = text.lower().replace("'", "").replace("\u2019", "")
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text).split())


def clauses(prompt):
    """Sentence parts, so a "not" in one does not cancel a phrase in the next."""
    return [" %s " % normal(part) for part in re.split(r"[.,;:!?()\n]+", prompt)]


def said(parts, phrase):
    """The phrase as whole words, somewhere it is not negated."""
    needle = " %s " % phrase
    for part in parts:
        at = part.find(needle)
        while at >= 0:
            if not NEGATED.search(part[:at + 1]):
                return True
            at = part.find(needle, at + 1)
    return False


def bare(prompt):
    """The whole message without politeness around it."""
    words = normal(prompt).split()
    while words and words[0] in FILLER:
        words.pop(0)
    while words and words[-1] in FILLER:
        words.pop()
    return " ".join(words)


def match(prompt):
    """The one skill the prompt fits, or None when none or several do."""
    parts, whole = clauses(prompt), bare(prompt)
    found = {name for name, phrases in PHRASES.items() if any(said(parts, p) for p in phrases)}
    found.update(name for name, words in ALONE.items() if whole in words)
    left = found - {loser for winner, loser in BEATS if winner in found}
    return left.pop() if len(left) == 1 else None


def project_root(event):
    for start in (event.get("cwd") or os.getcwd(), os.environ.get("CLAUDE_PROJECT_DIR")):
        folder = os.path.abspath(start) if start else None
        while folder:
            if os.path.isfile(os.path.join(folder, "loopkit.config.json")):
                return folder
            parent = os.path.dirname(folder)
            folder = None if parent == folder else parent
    return None


def switched_off(root):
    try:
        with open(os.path.join(root, ".loopkit", "local", "hooks-off"), encoding="utf-8") as handle:
            return any(line.strip() in (NAME, NAME + ".py") for line in handle)
    except (OSError, UnicodeDecodeError):
        return False


def run_open(root):
    """Only an open state file with the key `launch` means a run is in progress (skills/go)."""
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import kit

    path = kit.state_file(root, "launch")
    return os.path.isfile(path) and not kit.is_closed(kit.read_text(path))


def harmless(entry):
    name = entry.name.lower()
    if name == ".git" or name in FRESH_NAMES and entry.is_file():
        return True
    if not entry.is_file() or name in AGENT_FILES:
        return False
    return name.startswith(("readme", "license")) or name.endswith(".md")


def is_fresh(folder):
    """No project here yet, and this is not a new folder inside one."""
    with os.scandir(folder) as entries:
        for count, entry in enumerate(entries, 1):
            if count > FRESH_ENTRIES or not harmless(entry):
                return False
    home = os.path.expanduser("~")
    parent = os.path.dirname(os.path.abspath(folder))
    while parent != home and parent != os.path.dirname(parent):
        if any(os.path.exists(os.path.join(parent, mark))
               for mark in (".git", "package.json", "pyproject.toml", "AGENTS.md", "CLAUDE.md")):
            return False
        parent = os.path.dirname(parent)
    return True


def route(event):
    prompt = event.get("prompt")
    if not isinstance(prompt, str):
        return None
    prompt = prompt.strip()[:MAX_CHARS]
    # a typed command, or a message the harness wrapped in tags: not the owner asking in words
    if not prompt or prompt.startswith(("/", "<")):
        return None
    root = project_root(event)
    if root is None:
        folder = event.get("cwd") or os.getcwd()
        parts = clauses(prompt)
        return "go" if any(said(parts, p) for p in IDEAS) and is_fresh(folder) else None
    if switched_off(root):
        return None
    if bare(prompt) in NUDGES:
        return "go" if run_open(root) else None
    return match(prompt)


def main(event):
    skill = route(event)
    if skill:
        sys.stdout.write(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": (
            "This message fits the kit skill `loopkit:%s`: load it with the Skill tool before anything else, "
            "unless the message is only a question about the project, then answer it instead." % skill)}}))


if __name__ == "__main__":
    try:
        main(json.load(sys.stdin))
    except BaseException:  # a hook never gets in the way
        pass
    sys.exit(0)
