#!/usr/bin/env python3
"""loopkit command line: project setup, config, state files, records and traps.

Standard library only. Exit codes: 0 success, 2 wrong use, 3 a value is empty or missing.
Hooks import this file, so importing it must do nothing but define things.
"""
import argparse
import contextlib
import datetime
import json
import os
import re
import sys
import tempfile
import unicodedata

try:
    import fcntl
except ImportError:  # not available everywhere; records are then written without a lock
    fcntl = None

CONFIG_NAME = "loopkit.config.json"
KIT_DIR = ".loopkit"
STAGES = ("start", "idea", "stack", "design", "plan", "build", "check", "ship", "launch", "live")
FLOWS = ("pr", "direct")
RECORD_TYPES = ("decision", "release", "result", "experiment", "support", "incident")
NOTE_FILES = ("context.md", "architecture.md", "commands.md", "troubleshooting.md", "owner-said.md")
PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")
TRAP_HEADER = "| area | rule | why | added |\n|---|---|---|---|"
# example and stand-in addresses: they look like a contact and reach nobody
PLACEHOLDER_RE = re.compile(r"(?:[@/.]|^)(?:example\.(?:com|org|net)|localhost)(?![a-z0-9-]|\.[a-z0-9])"
                            r"|\.(?:example|invalid|test)(?![a-z0-9.-])"
                            r"|placeholder|your-?(?:domain|email)|change-?me|^(?:todo|tbd)$")


class KitError(Exception):
    def __init__(self, message, code=3):
        Exception.__init__(self, message)
        self.code = code


# ---------- files ----------

def read_text(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def write_atomic(path, text):
    """Replace a file in one step, so an interrupted write never leaves half a file."""
    path = os.path.realpath(path)  # a linked file stays a link
    folder = os.path.dirname(path) or "."
    os.makedirs(folder, exist_ok=True)
    mode = 0o644
    if os.path.exists(path):
        mode = os.stat(path).st_mode & 0o777
    handle, temp = tempfile.mkstemp(dir=folder, prefix=".kit-")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            out.write(text)
        os.chmod(temp, mode)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


@contextlib.contextmanager
def locked(root):
    """One writer at a time, so two sessions cannot lose each other's change."""
    folder = os.path.join(root, KIT_DIR, "local")
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "kit.lock"), "a") as handle:
        if fcntl:
            fcntl.flock(handle, fcntl.LOCK_EX)
        yield


def write_new(path, text):
    """Create a file only if nothing is there. Returns False when it was kept."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    try:
        with open(path, "x", encoding="utf-8") as out:
            out.write(text)
    except FileExistsError:
        return False
    return True


# ---------- project ----------

def _walk_up(start):
    current = os.path.abspath(start)
    while True:
        yield current
        parent = os.path.dirname(current)
        if parent == current:
            return
        current = parent


def find_root(start=None):
    """The nearest folder at or above `start` that holds the config, or None."""
    for folder in _walk_up(start or os.getcwd()):
        if os.path.isfile(os.path.join(folder, CONFIG_NAME)):
            return folder
    return None


def find_git_root(start=None):
    for folder in _walk_up(start or os.getcwd()):
        if os.path.exists(os.path.join(folder, ".git")):
            return folder
    return None


def require_root():
    root = find_root()
    if root is None:
        raise KitError("no %s here or above: run `kit.py init` first" % CONFIG_NAME)
    return root


def load_config(root):
    path = os.path.join(root, CONFIG_NAME)
    try:
        data = json.loads(read_text(path))
    except (OSError, ValueError) as error:
        raise KitError("cannot read %s: %s" % (CONFIG_NAME, error))
    if not isinstance(data, dict):
        raise KitError("%s is not a JSON object" % CONFIG_NAME)
    return data


def save_config(root, data):
    write_atomic(os.path.join(root, CONFIG_NAME),
                 json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def lookup(data, dotted):
    node = data
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


def typed(text):
    """true, false and plain numbers become their JSON types; everything else stays text."""
    if text in ("true", "false"):
        return text == "true"
    if re.match(r"^-?(0|[1-9]\d*)$", text):
        return int(text)
    if re.match(r"^-?(0|[1-9]\d*)\.\d+$", text):
        return float(text)
    return text


def kit_version():
    path = os.path.join(PLUGIN_ROOT, ".claude-plugin", "plugin.json")
    try:
        return str(json.loads(read_text(path))["version"])
    except (OSError, ValueError, KeyError, TypeError):
        raise KitError("cannot read the kit version from %s" % path)


def version_tuple(text):
    parts = [int(part) for part in re.findall(r"\d+", str(text))[:3]]
    return tuple(parts + [0] * (3 - len(parts)))


def is_older(project_version, current):
    if not project_version:
        return False
    return version_tuple(project_version) < version_tuple(current)


# ---------- state files ----------

def section(text, heading):
    """The body under a `## heading`, up to the next `## ` heading; HTML comments are template hints."""
    body, inside = [], False
    for line in text.splitlines():
        if line.startswith("## "):
            if inside:
                break
            inside = line[3:].strip().lower() == heading.lower()
            continue
        if inside:
            body.append(line)
    return re.sub(r"<!--.*?-->", "", "\n".join(body), flags=re.S).strip()


def header(text):
    """The lines above the first `## ` section."""
    return re.split(r"(?m)^## ", text, maxsplit=1)[0]


def with_status(text, status):
    """The file with the `Status:` line under the title set; added when an older file has none."""
    top = header(text)
    rest = text[len(top):]
    line = re.compile(r"(?im)^[ \t]*status:[^\r\n]*")
    if line.search(top):
        return line.sub("Status: " + status, top, count=1) + rest
    lines = top.split("\n")
    place = 1 if lines and lines[0].startswith("# ") else 0
    lines[place:place] = ["", "Status: " + status] if place else ["Status: " + status, ""]
    return "\n".join(lines) + rest


def is_closed(text):
    """Closed: `Status: done|closed` under the title, or a Position that starts with just Done or Closed."""
    if re.search(r"(?im)^\s*status:\s*(done|closed)\s*$", header(text)):
        return True
    lines = section(text, "Position").splitlines()
    return bool(lines) and bool(re.match(r"(?i)^\s*(done|closed)\.?\s*$", lines[0]))


def state_dir(root):
    return os.path.join(root, KIT_DIR, "state")


def open_states(root):
    folder = state_dir(root)
    found = []
    if not os.path.isdir(folder):
        return found
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        if not name.endswith(".md") or not os.path.isfile(path):
            continue
        try:
            if not is_closed(read_text(path)):
                found.append(path)
        except (OSError, UnicodeDecodeError):
            continue
    return found


def state_file(root, key):
    if not NAME_RE.match(key):
        raise KitError("a key uses letters, digits, dot, dash and underscore only", 2)
    return os.path.join(state_dir(root), key + ".md")


# ---------- init ----------

def templates_dir():
    return os.environ.get("LOOPKIT_TEMPLATES") or os.path.join(PLUGIN_ROOT, "templates")


def fill(text, values, as_json=False):
    for key, value in values.items():
        if as_json:
            value = json.dumps(value, ensure_ascii=False)[1:-1]
        text = text.replace("{{%s}}" % key, value)
    return text


def plan_init(source, root):
    """(template path, target path) pairs; fails before anything is written."""
    if not os.path.isdir(source):
        raise KitError("templates folder is missing: %s" % source)
    pairs = [(os.path.join(source, name), os.path.join(root, name))
             for name in (CONFIG_NAME, "AGENTS.md", "CLAUDE.md")]
    notes = os.path.join(source, "notes")
    names = sorted(n for n in os.listdir(notes) if n.endswith(".md")) if os.path.isdir(notes) else []
    missing = [] if names else ["notes/*.md"]
    pairs += [(os.path.join(notes, n), os.path.join(root, KIT_DIR, "notes", n)) for n in names]
    pairs.append((os.path.join(source, "traps.md"), os.path.join(root, KIT_DIR, "traps.md")))
    for extra in ("state.md", "gitignore-lines.txt"):
        if not os.path.isfile(os.path.join(source, extra)):
            missing.append(extra)
    missing += [os.path.relpath(s, source) for s, _ in pairs if not os.path.isfile(s)]
    if missing:
        raise KitError("templates are missing from %s: %s" % (source, ", ".join(missing)))
    return pairs


def cmd_init(args):
    cwd = os.getcwd()
    root, git_root = find_root(cwd), find_git_root(cwd)
    # A config above the repository belongs to something else.
    if root and git_root and root != git_root and git_root.startswith(os.path.join(root, "")):
        root = None
    root = root or git_root or cwd
    source = templates_dir()
    pairs = plan_init(source, root)
    name = args.name or os.path.basename(root) or "project"
    version = kit_version()
    values = {"PROJECT_NAME": name, "KIT_VERSION": version}
    wrote, kept = [], []

    for template, target in pairs:
        is_config = os.path.basename(target) == CONFIG_NAME
        text = fill(read_text(template), values, as_json=is_config)
        if is_config:
            try:
                data = json.loads(text)
                data.setdefault("project", {})
                if not data.get("kit_version"):
                    data["kit_version"] = version
                if args.name or not data["project"].get("name"):
                    data["project"]["name"] = name
            except (ValueError, TypeError, AttributeError) as error:
                raise KitError("the config template is not valid: %s" % error)
            text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
        (wrote if write_new(target, text) else kept).append(os.path.relpath(target, root))

    for folder in ("state", "maps", "local"):
        os.makedirs(os.path.join(root, KIT_DIR, folder), exist_ok=True)

    ignore = os.path.join(root, ".gitignore")
    existing = b""
    if os.path.exists(ignore):
        with open(ignore, "rb") as handle:
            existing = handle.read()
    have = {line.strip() for line in existing.decode("utf-8", "replace").splitlines()}
    wanted = read_text(os.path.join(source, "gitignore-lines.txt")).splitlines()
    new = [l for l in wanted if l.strip() and not l.lstrip().startswith("#") and l.strip() not in have]
    if new:
        block = [l for l in wanted if l.strip() in new or (l.lstrip().startswith("#") and l.strip() not in have)]
        end = "\r\n" if b"\r\n" in existing else "\n"
        joiner = "" if not existing or existing.endswith(b"\n") else end
        with open(ignore, "ab") as handle:
            handle.write((joiner + end.join(block) + end).encode("utf-8"))
        wrote.append(".gitignore (added %d line(s))" % len(new))
    else:
        kept.append(".gitignore")

    print("project: %s" % root)
    for item in wrote:
        print("wrote %s" % item)
    for item in kept:
        print("kept  %s" % item)
    return 0


# ---------- config, commands, stage ----------

def show(value, label):
    if value is None or value == "" or value == {} or value == []:
        raise KitError("%s is empty" % label)
    print(value if isinstance(value, str) else json.dumps(value, ensure_ascii=False))
    return 0


def set_value(root, dotted, value):
    with locked(root):
        _set_value(root, dotted, value)


def _set_value(root, dotted, value):
    data = load_config(root)
    parts = dotted.split(".")
    if not all(parts):
        raise KitError("bad key: %s" % dotted, 2)
    if dotted == "project.stage" and value not in STAGES:
        raise KitError("stage must be one of: %s" % ", ".join(STAGES), 2)
    if dotted == "git.flow" and value not in FLOWS:
        raise KitError("git.flow must be one of: %s" % ", ".join(FLOWS), 2)
    node = data
    for part in parts[:-1]:
        node = node.setdefault(part, {})
        if not isinstance(node, dict):
            raise KitError("%s is not a group of settings" % part, 2)
    if isinstance(node.get(parts[-1]), dict):
        raise KitError("%s is a group of settings: set one key inside it" % dotted, 2)
    node[parts[-1]] = value
    save_config(root, data)


def cmd_config(args):
    root = require_root()
    if args.action == "get":
        if args.value is not None:
            raise KitError("config get takes one key", 2)
        return show(lookup(load_config(root), args.key), args.key)
    if args.value is None:
        raise KitError("config set needs a value", 2)
    # Commands, versions and names are always text, even when they look like a number.
    text_only = args.key == "kit_version" or args.key.split(".")[0] in ("commands", "project", "git")
    set_value(root, args.key, args.value if text_only else typed(args.value))
    return 0


def cmd_cmd(args):
    return show(lookup(load_config(require_root()), "commands." + args.name), "commands." + args.name)


def cmd_stage(args):
    root = require_root()
    if args.action is None:
        return show(lookup(load_config(root), "project.stage"), "project.stage")
    if args.action != "set" or args.value is None:
        raise KitError("use: stage, or stage set <stage>", 2)
    set_value(root, "project.stage", args.value)
    return 0


# ---------- state ----------

def cmd_state(args):
    root = require_root()
    if args.action == "list":
        for path in open_states(root):
            print(path)
        return 0
    if not args.key:
        raise KitError("state %s needs a key" % args.action, 2)
    path = state_file(root, args.key)
    if args.action in ("path", "close"):
        if not os.path.isfile(path):
            raise KitError("no state file for %s" % args.key)
        if args.action == "close":
            with locked(root):
                write_atomic(path, with_status(read_text(path), "done"))
        print(path)
        return 0
    if not args.title:
        raise KitError("state new needs --title", 2)
    template = os.path.join(templates_dir(), "state.md")
    if not os.path.isfile(template):
        raise KitError("templates are missing: %s" % template)
    data = load_config(root)
    values = {"KEY": args.key, "TITLE": args.title, "KIT_VERSION": kit_version(),
              "PROJECT_NAME": str(lookup(data, "project.name") or "")}
    text = fill(read_text(template), values)
    if not re.search(r"(?im)^status:", header(text)):
        text = with_status(text, "open")
    if not write_new(path, text):
        print("kept the existing state file", file=sys.stderr)
    print(path)
    return 0


# ---------- records ----------

def read_records(path):
    rows = []
    if not os.path.exists(path):
        return rows
    # split on newlines only: a title may hold other separator characters
    for line in read_text(path).split("\n"):
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def add_record(root, kind, title, source=None, links=None):
    path = os.path.join(root, KIT_DIR, "records.jsonl")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a+", encoding="utf-8") as handle:
        if fcntl:
            fcntl.flock(handle, fcntl.LOCK_EX)  # two sessions must not get the same id
        handle.seek(0)
        text = handle.read()
        numbers = [0]
        for line in text.split("\n"):
            match = re.search(r'"id":\s*"%s-(\d+)"' % kind, line)
            if match:
                numbers.append(int(match.group(1)))
        record_id = "%s-%04d" % (kind, max(numbers) + 1)
        row = {"id": record_id, "date": datetime.date.today().isoformat(), "type": kind, "title": title}
        if source:
            row["src"] = source
        if links:
            row["links"] = links
        if text and not text.endswith("\n"):
            handle.write("\n")
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    return record_id


def cmd_record(args):
    root = require_root()
    if args.action == "add":
        if args.value not in RECORD_TYPES:
            raise KitError("record type must be one of: %s" % ", ".join(RECORD_TYPES), 2)
        if not args.title or not args.title.strip():
            raise KitError("record add needs --title", 2)
        print(add_record(root, args.value, args.title.strip(), args.src, args.link))
        return 0
    rows = read_records(os.path.join(root, KIT_DIR, "records.jsonl"))
    if args.action == "list":
        if args.value:
            raise KitError("use: record list [--type T] [--last N]", 2)
        if args.type and args.type not in RECORD_TYPES:
            raise KitError("record type must be one of: %s" % ", ".join(RECORD_TYPES), 2)
        if args.last < 1:
            raise KitError("--last needs a number above 0", 2)
        rows = [r for r in rows if not args.type or r.get("type") == args.type][-args.last:]
    else:
        if not args.value:
            raise KitError("record find needs a text to look for", 2)
        needle = args.value.lower()
        rows = [r for r in rows if any(needle in v.lower() for v in values_of(r))]
    for row in rows:
        print(json.dumps(row, ensure_ascii=False))
    if not rows:
        print("no matching records", file=sys.stderr)
    return 0


def values_of(node):
    """Every value in a record, as text; field names do not count."""
    if isinstance(node, dict):
        node = list(node.values())
    if isinstance(node, list):
        for item in node:
            for value in values_of(item):
                yield value
    else:
        yield str(node)


# ---------- traps ----------

def one_line(text):
    return " ".join(str(text).split())


def cells(line):
    """The cells of a table line; an escaped pipe stays inside its cell."""
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def read_traps(path):
    """Trap rows as (area, line): table rows after a `| area |` header, outside HTML comments."""
    if not os.path.exists(path):
        return []
    text = re.sub(r"<!--.*?-->", "", read_text(path), flags=re.S)
    rows, inside = [], False
    for line in text.splitlines():
        if not line.lstrip().startswith("|"):
            inside = False
            continue
        first = cells(line)[0]
        if first.lower() == "area":
            inside = True
        elif inside and not re.match(r"^:?-+:?$", first):
            rows.append((first, line.strip()))
    return rows


def with_trap(text, row):
    """The file with the row added at the end of its trap table; a table is made if there is none."""
    lines = text.rstrip("\n").split("\n")
    in_comment, inside, last = False, False, None
    for index, line in enumerate(lines):
        if "<!--" in line:
            in_comment = "-->" not in line.split("<!--")[-1]
            continue
        if in_comment:
            in_comment = "-->" not in line
            continue
        if not line.lstrip().startswith("|"):
            inside = False
        elif cells(line)[0].lower() == "area":
            inside = True
        if inside:
            last = index
    if last is None:
        lines += [""] + TRAP_HEADER.split("\n") + [row]
    else:
        lines.insert(last + 1, row)
    return "\n".join(lines) + "\n"


def cmd_trap(args):
    path = os.path.join(require_root(), KIT_DIR, "traps.md")
    if args.action == "list":
        for area, line in read_traps(path):
            if not args.area or area.lower() == args.area.lower():
                print(line)
        return 0
    area, rule, why = (one_line(v or "").replace("|", "\\|") for v in (args.area, args.rule, args.why))
    if not (area and rule and why):
        raise KitError("trap add needs --area, --rule and --why", 2)
    row = "| %s | %s | %s | %s |" % (area, rule, why, datetime.date.today().isoformat())
    with locked(os.path.dirname(os.path.dirname(path))):
        existing = read_text(path) if os.path.exists(path) else "# Traps\n"
        write_atomic(path, with_trap(existing, row))
    print(row)
    return 0


# ---------- doctor, version ----------

def address_problem(value):
    """Why users could not use this contact or public address, or None (empty is judged elsewhere)."""
    text = str(value or "").strip()
    plain = unicodedata.normalize("NFKC", text).lower()
    if PLACEHOLDER_RE.search(plain):
        return "is a placeholder: no contact or address yet"
    if ("@" in plain or "://" in plain) and any(ord(char) > 127 for char in text):
        return "is not plain ASCII: a look-alike character breaks the link"
    return None

def check_project(root):
    problems = []
    try:
        data = load_config(root)
    except KitError as error:
        return [str(error)]
    for key in ("kit_version", "project.name", "project.stage", "stack", "commands",
                "git.main", "git.flow", "hosting", "production", "data", "limits"):
        if lookup(data, key) in (None, ""):
            problems.append("config: %s is missing" % key)
    for key in ("data.support_inbox", "hosting.production_url", "hosting.preview_url"):
        why = address_problem(lookup(data, key))
        if why:
            problems.append("config: %s %s" % (key, why))
    stage = lookup(data, "project.stage")
    if stage and stage not in STAGES:
        problems.append("config: project.stage '%s' is not a known stage" % stage)
    flow = lookup(data, "git.flow")
    if flow and flow not in FLOWS:
        problems.append("config: git.flow must be pr or direct")
    # keys added in 0.2.0 may be absent; only a value of the wrong kind is a problem
    public = lookup(data, "production.public")
    if public is not None and not isinstance(public, bool):
        problems.append("config: production.public must be true or false")
    floor = lookup(data, "limits.margin_floor")
    if floor is not None and (isinstance(floor, bool) or not isinstance(floor, (int, float))
                              or not 0 <= floor < 1):
        problems.append("config: limits.margin_floor must be a share from 0 to below 1")
    wanted = ["AGENTS.md", "CLAUDE.md", KIT_DIR + "/traps.md"]
    wanted += ["%s/notes/%s" % (KIT_DIR, n) for n in NOTE_FILES]
    problems += ["file missing: %s" % n for n in wanted if not os.path.isfile(os.path.join(root, n))]
    ignore = os.path.join(root, ".gitignore")
    text = ""
    if os.path.isfile(ignore):
        with open(ignore, encoding="utf-8", errors="replace") as handle:
            text = handle.read()
    if not re.search(r"(?m)^/?\.loopkit(/local)?/?\*?\s*$", text):
        problems.append(".gitignore does not ignore .loopkit/local/")
    ids = [r.get("id") for r in read_records(os.path.join(root, KIT_DIR, "records.jsonl"))]
    twice = sorted({str(i) for i in ids if i and ids.count(i) > 1})
    if twice:
        problems.append("records.jsonl uses an id twice (two branches merged): %s" % ", ".join(twice))
    version = lookup(data, "kit_version")
    if is_older(version, kit_version()):
        problems.append("project files are from kit %s: run /loopkit:upgrade" % version)
    return problems


def cmd_doctor(args):
    problems = check_project(require_root())
    if not problems:
        print("ok")
        return 0
    for problem in problems:
        print("- " + problem)
    return 3


def cmd_version(args):
    print("kit %s" % kit_version())
    root = find_root()
    project = lookup(load_config(root), "kit_version") if root else None
    print("project %s" % (project or "none"))
    return 0


def build_parser():
    parser = argparse.ArgumentParser(prog="kit.py")
    sub = parser.add_subparsers(dest="command")
    sub.required = True

    def add(name, func):
        command = sub.add_parser(name)
        command.set_defaults(func=func)
        return command

    add("init", cmd_init).add_argument("--name")
    config = add("config", cmd_config)
    config.add_argument("action", choices=("get", "set"))
    config.add_argument("key")
    config.add_argument("value", nargs="?")
    add("cmd", cmd_cmd).add_argument("name")
    stage = add("stage", cmd_stage)
    stage.add_argument("action", nargs="?")
    stage.add_argument("value", nargs="?")
    state = add("state", cmd_state)
    state.add_argument("action", choices=("new", "path", "list", "close"))
    state.add_argument("key", nargs="?")
    state.add_argument("--title")
    record = add("record", cmd_record)
    record.add_argument("action", choices=("add", "find", "list"))
    record.add_argument("value", nargs="?")
    record.add_argument("--title")
    record.add_argument("--src")
    record.add_argument("--link", action="append")
    record.add_argument("--type")
    record.add_argument("--last", type=int, default=20)
    trap = add("trap", cmd_trap)
    trap.add_argument("action", choices=("add", "list"))
    trap.add_argument("--area")
    trap.add_argument("--rule")
    trap.add_argument("--why")
    add("doctor", cmd_doctor)
    add("version", cmd_version)
    return parser


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    # a value may start with a dash
    if argv[:2] == ["config", "set"] and len(argv) == 4 and argv[3].startswith("-"):
        argv.insert(2, "--")
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except KitError as error:
        print("kit: %s" % error, file=sys.stderr)
        return error.code
    except (OSError, UnicodeDecodeError) as error:
        print("kit: %s" % error, file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
