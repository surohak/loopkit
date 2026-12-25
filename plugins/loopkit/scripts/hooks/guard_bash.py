#!/usr/bin/env python3
"""PreToolUse(Bash): ask before commands that destroy data or history; scan a push for secrets.

The command is split into simple commands the way a shell would, so a pattern that only appears
inside a quoted string (an echo, a commit message) is one word and does not match.
This is a seat belt against mistakes, not a wall against someone determined to get around it.
Left out on purpose, because they are everyday work: `git reset --hard`, `git checkout -- .`.
"""
import time

STARTED = time.monotonic()  # the deadline counts from here

import hashlib  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import shlex  # noqa: E402
import sys  # noqa: E402
import threading  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402
import kit  # noqa: E402
import secret_scan  # noqa: E402
import shellsplit  # noqa: E402

NAME = "guard_bash"
# seconds from the start for the whole check; the hook itself is stopped after 15
SCAN_BUDGET = 8.0
# the last resort, should a step overrun: answer "ask" and leave
BACKSTOP = 8.8
CALL_LIMIT = 3.0  # one quick git call
MAX_FINDINGS = 20

# A command with none of these words cannot match anything below.
RISKY = re.compile(r"(?i)push|\brm\b|drop|reset|truncate|flush|migrate|wipe|down|prune|delete|destroy|clean|volume|update|refresh|undo|rollback|schema|\bgit\b")
PUSHY = re.compile(r"(?i)push|\bgit\b")

# (words that must appear in this order, one of these flags or None, what would happen)
# A word matches a whole argument or the last part of a path (./bin/rails -> rails), in any case.
RULES = [
    # Prisma: drop the database and replay migrations
    (("prisma", "migrate", "reset"), None, "resets the database"),
    # Prisma: push or update the schema even though data would be lost
    (("prisma", "db", "push"), ("--force-reset", "--accept-data-loss"), "forces the schema onto the database and can lose data"),
    (("prisma", "db", "update"), ("--force", "--accept-data-loss", "-y", "--yes"), "forces the schema onto the database and can lose data"),
    # Drizzle: forced schema push, or removing migrations
    (("drizzle-kit", "push"), ("--force",), "forces the schema onto the database and can lose data"),
    (("drizzle-kit", "drop"), None, "removes database migrations"),
    # Rails and Rake
    (("rails", "db:reset"), None, "resets the database"),
    (("rails", "db:migrate:reset"), None, "resets the database"),
    (("rails", "db:drop"), None, "drops the database"),
    (("rails", "db:schema:load"), None, "rebuilds the database and empties its tables"),
    (("rake", "db:reset"), None, "resets the database"),
    (("rake", "db:migrate:reset"), None, "resets the database"),
    (("rake", "db:drop"), None, "drops the database"),
    (("rake", "db:schema:load"), None, "rebuilds the database and empties its tables"),
    # Laravel
    (("artisan", "migrate:fresh"), None, "drops every table"),
    (("artisan", "migrate:reset"), None, "rolls back every migration"),
    (("artisan", "migrate:refresh"), None, "rolls back and reruns every migration"),
    (("artisan", "db:wipe"), None, "drops every table"),
    # Django
    (("manage.py", "flush"), None, "empties the database"),
    (("django-admin", "flush"), None, "empties the database"),
    # Sequelize, TypeORM, Knex, Supabase
    (("sequelize", "db:drop"), None, "drops the database"),
    (("sequelize-cli", "db:drop"), None, "drops the database"),
    (("sequelize-cli", "db:migrate:undo:all"), None, "rolls back every migration"),
    (("typeorm", "schema:drop"), None, "drops the database schema"),
    (("knex", "migrate:rollback"), ("--all",), "rolls back every migration"),
    (("supabase", "db", "reset"), None, "resets the database"),
    # database server tools
    (("dropdb",), None, "drops a database"),
    (("mysqladmin", "drop"), None, "drops a database"),
    (("redis-cli", "flushall"), None, "empties the key store"),
    (("redis-cli", "flushdb"), None, "empties the key store"),
    # containers: these also delete the volumes that hold local data
    (("docker", "compose", "down"), ("-v", "--volumes"), "deletes the data volumes"),
    (("docker-compose", "down"), ("-v", "--volumes"), "deletes the data volumes"),
    (("docker", "volume", "rm"), None, "deletes data volumes"),
    (("docker", "volume", "prune"), None, "deletes data volumes"),
    (("docker", "system", "prune"), ("--volumes",), "deletes data volumes"),
]

# programs that run SQL or database scripts given as text
SQL_CLIENTS = {"psql", "mysql", "mariadb", "sqlite3", "mongosh", "mongo", "cockroach", "clickhouse-client",
               "usql", "pgcli", "mycli", "sqlcmd", "turso", "d1", "execute"}
# SQL (or document database) statements that destroy data; a DELETE with no WHERE is one
SQL_DESTRUCTIVE = re.compile(
    r"(?i)\b(drop\s+(database|schema|table)|truncate\s+(table\s+)?[\w\"'`]+|delete\s+from\s+[\w.\"`]+\s*(;|$))"
    r"|dropDatabase\s*\(|\.drop\s*\(\s*\)")
SEARCHERS = {"grep", "rg", "ag"}
# programs that only talk about, read or move files that carry these names
TALK = SEARCHERS | {"echo", "printf", "man", "which", "type", "cat", "less", "more", "head", "tail", "ls",
                    "brew", "apt", "apt-get", "pip", "sed", "awk", "diff", "file", "wc", "touch", "vim",
                    "nano", "code", "open", "cp", "mv", "chmod", "gh"}
SHELLS = {"sh", "bash", "zsh"}
# programs after which the real program is a later word
RUNNERS = {"npx", "bunx", "pnpm", "yarn", "bun", "npm", "poetry", "uv", "pipenv", "bundle", "docker",
           "docker-compose", "kubectl", "python", "php", "ruby", "node", "dotenv", "dotenv-cli", "heroku",
           "fly", "flyctl", "railway", "vercel", "wrangler"}
# wrappers and shell words that come before the program, with their options that take a value
PREFIXES = {
    "sudo": {"-u", "-g", "-h", "-p", "-C", "-r", "-t"}, "env": {"-u", "-C", "-S"}, "nice": {"-n"},
    "timeout": {"-s", "-k", "--signal", "--kill-after"},
    "xargs": {"-n", "-I", "-P", "-L", "-d", "-E", "-s", "-a"},
    "doas": {"-u", "-C", "-a"}, "ionice": {"-c", "-n", "-p"}, "caffeinate": {"-t", "-w"}, "rtk": set(),
    "proxy": set(), "builtin": set(),
    "nohup": set(), "time": set(), "command": set(), "exec": set(), "stdbuf": set(), "setsid": set(),
    "if": set(), "then": set(), "elif": set(), "else": set(), "while": set(), "until": set(), "do": set(),
    "!": set(), "{": set(),
}
GIT_VALUE_OPTIONS = {"-c", "--git-dir", "--work-tree", "--namespace", "--config-env"}
PUSH_VALUE_OPTIONS = {"-o", "--push-option", "--receive-pack", "--exec", "--repo"}
# git's own subcommands; any other word may be an alias for push
GIT_COMMANDS = set("""add am annotate apply archive bisect blame branch bundle cat-file check-ignore checkout cherry
cherry-pick clean clone commit commit-tree config count-objects describe diff difftool fetch for-each-ref
format-patch fsck gc grep hash-object help init lfs log ls-files ls-remote ls-tree maintenance merge merge-base
mergetool mv name-rev notes prune pull push range-diff rebase reflog remote reset restore rev-list rev-parse
revert rm send-pack shortlog show show-ref sparse-checkout stage stash status submodule subtree switch
symbolic-ref tag update-index update-ref var version whatchanged worktree write-tree""".split())
# options of merge and cherry-pick whose next word is not a commit
MERGE_VALUE_OPTIONS = {"-m", "-F", "-s", "-X", "--strategy", "--strategy-option", "--message", "--file", "--mainline"}


def program(words):
    """(program name, words from the program on), past assignments and wrappers like sudo."""
    index = 0
    while index < len(words):
        word = words[index]
        base = os.path.basename(word)
        if re.match(r"^[A-Za-z_]\w*\+?=", word):
            index += 1
        elif base in PREFIXES:
            if base == "command" and words[index + 1:index + 2] in (["-v"], ["-V"]):
                return "", []  # only looks the program up
            values = PREFIXES[base]
            index += 1
            while index < len(words) and words[index].startswith("-"):
                index += 2 if words[index] in values else 1
            if base == "timeout":
                index += 1  # the duration
        else:
            return base, words[index:]
    return "", []


def normal(word):
    """The name a rule knows: no folder, no version, lower case."""
    name = os.path.basename(word).split("@")[0].lower() if word else word
    if re.match(r"^prisma[-_]?\d+$", name):
        return "prisma"
    if name.startswith("typeorm-ts-node"):
        return "typeorm"
    if re.match(r"^python[\d.]*$", name):
        return "python"
    if re.match(r"^push:\w+$", name):
        return "push"
    return name


def matches(name, words, sequence):
    # the rule's first word must be the program, unless a runner starts another program
    if normal(name) not in RUNNERS and normal(words[0]) != sequence[0]:
        return False
    position = 0
    for word in words:
        base, wanted = normal(word), sequence[position]
        if base == wanted or (":" in wanted and base.startswith(wanted + ":")):
            position += 1
            if position == len(sequence):
                return True
    return False


def has_flag(words, flags):
    for word in words:
        for flag in flags:
            if word == flag or word.startswith(flag + "="):
                return True
            if len(flag) == 2 and re.match(r"^-[A-Za-z]+$", word) and flag[1] in word[1:]:
                return True
    return False


def expand(target, cwd, root):
    """The absolute folder a path points at, or None when it cannot be known."""
    home = os.path.expanduser("~")
    names = [("${HOME}", home), ("$HOME", home), ("${CLAUDE_PROJECT_DIR}", root), ("$CLAUDE_PROJECT_DIR", root),
             ("$(git rev-parse --show-toplevel)", root)]
    if cwd:
        names += [("$(pwd)", cwd), ("`pwd`", cwd), ("${PWD}", cwd), ("$PWD", cwd)]
    for name, value in names:
        target = target.replace(name, value)
    target = os.path.expanduser(target)
    # "everything inside X" counts as X
    target = re.sub(r"(^|/)(\*|\.\*|\{\*,\.\*\}|\.\[!\.\]\*)$", r"\1.", target)
    if "$" in target or "`" in target or "*" in target:
        return None
    if not os.path.isabs(target):
        if not cwd:
            return None
        target = os.path.join(cwd, target)
    return os.path.realpath(target)


def rm_reason(words, cwd, root):
    args = words[1:]
    if not has_flag([a for a in args if a.startswith("-")], ("-r", "-R", "--recursive")):
        return None
    real_root = os.path.realpath(root)
    home = os.path.realpath(os.path.expanduser("~"))
    for target in (a for a in args if not a.startswith("-")):
        path = expand(target, cwd, root)
        if path is None:
            continue
        inside = os.path.join(path, "")
        if any(p == path or p.startswith(inside) for p in (real_root, home)):
            return "deletes the whole project or home folder"
        if path == os.path.join(real_root, ".git"):
            return "deletes the project's git history"
    return None


def git_parts(words):
    """(subcommand, its arguments, folders given with -C) for a git command."""
    index, folders = 1, []
    while index < len(words) and words[index].startswith("-"):
        if words[index] == "-C" and index + 1 < len(words):
            folders.append(words[index + 1])
            index += 2
        elif words[index] in GIT_VALUE_OPTIONS:
            index += 2
        else:
            index += 1
    if index >= len(words):
        return "", [], folders
    return words[index], words[index + 1:], folders


def git_quick(args, cwd, deadline, codes=(0,)):
    """(exit code, output) of a small read-only git command.

    Raises secret_scan.Unfinished when git did not finish or failed, so that neither is ever
    read as "there is nothing".
    """
    if deadline is not None:
        deadline = min(deadline, time.monotonic() + CALL_LIMIT)
    code, out = secret_scan.run_git(args, cwd, deadline)
    if code not in codes:
        raise secret_scan.Unfinished("git %s failed" % args[0])
    return code, out.decode("utf-8", "replace").strip()


def current_branch(cwd, result):
    """The branch name, "" when detached, or None when it could not be read."""
    try:
        return git_quick(["symbolic-ref", "-q", "--short", "HEAD"], cwd, result.deadline, (0, 1))[1]
    except secret_scan.Unfinished as error:
        result.problem("the current branch could not be read: %s" % error)
        return None


def parse_push(args, cwd, result):
    flags, positional, remote = [], [], None
    index = 0
    while index < len(args):
        arg = args[index]
        if arg in PUSH_VALUE_OPTIONS:
            if arg == "--repo" and index + 1 < len(args):
                remote = args[index + 1]
            index += 2
            continue
        if arg.startswith("--repo="):
            remote = arg[7:]
        elif arg.startswith("-o") and len(arg) > 2:
            pass  # a push option with its value attached
        elif arg.startswith("-") and len(arg) > 1:
            flags.append(arg)
        else:
            positional.append(arg)
        index += 1
    if positional:
        remote = positional[0]
    refspecs = []
    words = iter(positional[1:])
    for spec in words:
        if spec == "tag":
            spec = "refs/tags/" + next(words, "")
        refspecs.append(spec)
    delete = has_flag(flags, ("-d", "--delete"))
    force = has_flag(flags, ("-f", "--force", "--force-with-lease", "--mirror")) or any(r.startswith("+") for r in refspecs)
    sources, targets, deleted = [], [], []
    for spec in refspecs:
        source, colon, target = spec.lstrip("+").partition(":")
        target = (target if colon else source).replace("refs/heads/", "")
        if target == "HEAD":
            target = current_branch(cwd, result)
        if delete or (colon and not source):
            deleted.append(target)
        else:
            sources.append(source)
            targets.append(target)
    everything = has_flag(flags, ("--all", "--mirror", "--branches"))
    if not refspecs and not delete:
        targets = [current_branch(cwd, result)]
        sources = ["HEAD"]
    revisions = [s for s in sources if not s.startswith("-")]
    if everything:
        revisions.append("--branches")
    if has_flag(flags, ("--tags", "--mirror", "--follow-tags")):
        revisions.append("--tags")
    return {"force": force, "targets": targets, "deleted": deleted, "everything": everything,
            "remote": remote, "revisions": revisions, "dry": has_flag(flags, ("-n", "--dry-run"))}


class Findings(object):
    """What one Bash command would do."""

    def __init__(self, deadline=None):
        self.deadline = deadline
        self.problems = []  # what could not be found out
        self.incoming = []  # commits an earlier command in the line brings onto a branch
        self.created = []  # branches the line creates before it pushes
        self.reasons = []
        self.pushes = []
        self.writes = False  # the command also adds or commits, so the working tree is scanned too
        self.forced = []  # (folder, paths) of ignored files added with -f

    def problem(self, text):
        if text not in self.problems:
            self.problems.append(text)


def inspect(command, cwd, root, mains, result, depth=0):
    try:
        events = shellsplit.parse(command)
    except shellsplit.Unbalanced:
        inspect_broken(command, cwd, root, mains, result, depth)
        return
    pipes = {}
    for event in events:
        if isinstance(event, dict):
            pipes.setdefault(event["pipe"], []).append(event)
    checked, stack = set(), []
    for event in events:
        if event == "open":
            stack.append(cwd)
            continue
        if event == "close":
            cwd = stack.pop()
            continue
        if event["pipe"] not in checked:
            checked.add(event["pipe"])
            inspect_sql(pipes[event["pipe"]], result)
        name, words = program(event["words"])
        if name in SHELLS and depth < 3:
            for body in event["stdin"]:
                inspect(body, cwd, root, mains, result, depth + 1)
        if not name:
            continue
        if name == "cd":
            cwd = expand(words[1] if len(words) > 1 else "~", cwd, root)
        elif (name in SHELLS or name == "eval") and depth < 3:
            inner = None
            if name == "eval":
                inner = " ".join(words[1:])
            else:
                for index, word in enumerate(words[:-1]):
                    if re.match(r"^-[a-z]*c$", word):
                        inner = words[index + 1]
                        break
            if inner:
                inspect(inner, cwd, root, mains, result, depth + 1)
        elif name == "rm":
            reason = rm_reason(words, cwd, root)
            if reason:
                result.reasons.append(reason)
        elif name == "git":
            inspect_git(words, cwd, root, mains, result)
        elif name not in TALK and "--help" not in words:
            for sequence, flags, effect in RULES:
                if matches(name, words, sequence) and (flags is None or has_flag(words, flags)):
                    result.reasons.append(effect)
                    break


def inspect_sql(commands, result):
    """One pipeline: SQL given to a database client as an argument, through a pipe or a heredoc."""
    parsed = [program(c["words"]) for c in commands]
    if not any(n in SQL_CLIENTS or SQL_CLIENTS & set(w) for n, w in parsed if n not in TALK):
        return
    text = []
    for (name, words), command in zip(parsed, commands):
        if name not in SEARCHERS:
            text += words[1:] + command["stdin"]
    if any(SQL_DESTRUCTIVE.search(part) for part in text + [" ".join(text)]):
        result.reasons.append("runs SQL that drops or empties data")


def alias_of(name, words, cwd, result):
    """The alias this subcommand stands for, or "" when it is none."""
    for index, word in enumerate(words[1:-1], 1):
        if word == "-c" and words[index + 1].startswith("alias.%s=" % name):
            return words[index + 1].split("=", 1)[1]
    if not re.match(r"^[\w.-]+$", name):
        return ""
    try:
        where = cwd if cwd and os.path.isdir(cwd) else None
        return git_quick(["config", "--get", "alias." + name], where, result.deadline, (0, 1))[1]
    except secret_scan.Unfinished as error:
        result.problem("git could not say what `git %s` stands for: %s" % (name, error))
        return ""


def note_branches(sub, args, where, result):
    """Commands that change what a later push in the same line sends."""
    plain = []
    words = iter(args)
    for word in words:
        if word == "--":
            break
        if word in MERGE_VALUE_OPTIONS:
            next(words, None)
        elif word == "-":
            plain.append("@{-1}")  # the branch checked out before
        elif not word.startswith("-"):
            plain.append(word)
    if sub in ("merge", "cherry-pick", "rebase"):
        result.incoming += plain
    elif sub == "branch":
        if plain and not any(a.startswith("-") for a in args):
            result.created.append(plain[0])
    elif has_flag(args, ("-b", "-B", "-c", "-C", "--orphan")):
        result.created += plain[:1]
        result.incoming += plain[1:2]  # the start point
    elif plain and not (where and os.path.exists(os.path.join(where, plain[0]))):
        result.incoming.append(plain[0])


def other_git_dir(words, where):
    """True when --git-dir points somewhere else than the folder's own repository."""
    values = [w[10:] for w in words if w.startswith("--git-dir=")]
    values += [words[i + 1] for i, w in enumerate(words[:-1]) if w == "--git-dir"]
    repo = kit.find_git_root(where)
    own = os.path.realpath(os.path.join(repo or where, ".git"))
    return any(expand(v, where, where) != own for v in values)


def inspect_git(words, cwd, root, mains, result, depth=0):
    sub, args, folders = git_parts(words)
    where = cwd
    for folder in folders:
        where = expand(folder, where, root)
    if sub and sub not in GIT_COMMANDS and depth < 3:
        alias = alias_of(sub, words, where or root, result)
        if alias.startswith("!"):
            inspect(alias[1:] + " " + " ".join(shlex.quote(a) for a in args), where or root, root, mains, result,
                    depth + 1)
        elif alias:
            try:
                expanded = shlex.split(alias)
            except ValueError:
                expanded = alias.split()
            start = len(words) - len(args) - 1
            inspect_git(words[:start] + expanded + args, cwd, root, mains, result, depth + 1)
        return
    if sub in ("add", "commit", "stage"):
        result.writes = True
        if sub != "commit" and has_flag(args, ("-f", "--force")):
            paths = [a for a in args if not a.startswith("-")]
            if where is None or any("$" in a or "`" in a for a in paths):
                result.problem("the files added with -f could not be worked out")
            elif paths or has_flag(args, ("-A", "--all")):
                result.forced.append((where, paths or ["."]))
    elif sub in ("merge", "cherry-pick", "rebase", "reset", "checkout", "switch", "branch"):
        note_branches(sub, args, where, result)
    elif sub == "clean":
        if has_flag(args, ("-f", "--force")) and has_flag(args, ("-x", "-X")) and not has_flag(args, ("-n", "--dry-run")):
            result.reasons.append("deletes ignored files, such as local settings files, for good")
    elif sub == "push":
        push = parse_push(args, where or root, result)
        if push["dry"]:
            return
        push["folder"] = where or root
        push["unknown"] = where is None or other_git_dir(words, where)
        # a branch made earlier in this line does not exist yet: it will hold what HEAD holds
        push["revisions"] = ["HEAD" if r in result.created else r for r in push["revisions"]]
        if push["revisions"]:
            push["revisions"] += [r for r in result.incoming if r not in push["revisions"]]
        add_push_reasons(push, mains, result)
        if push["revisions"]:
            result.pushes.append(push)


def add_push_reasons(push, mains, result):
    if push["force"] and (push["everything"] or any(t in mains for t in push["targets"])):
        result.reasons.append("force-pushes over the main branch and can erase commits")
    elif push["force"] and None in push["targets"]:
        result.reasons.append("force-pushes a branch that could not be read, which may be the main branch")
    if any(t in mains for t in push["deleted"]):
        result.reasons.append("deletes the main branch on the remote")


def inspect_broken(command, cwd, root, mains, result, depth):
    """A quote or bracket never closes: check each piece, and count anything like a push as one."""
    pieces = [p for p in re.split(r"\n|;|&&|\|\||\|", command) if p.strip()]
    if len(pieces) > 1 and depth < 3:
        for piece in pieces:
            inspect(piece, cwd, root, mains, result, depth + 1)
        return
    words = command.split()
    if "push" in words and any(os.path.basename(w).lstrip("$('\"`") == "git" for w in words):
        push = parse_push(words[words.index("push") + 1:], cwd or root, result)
        push.update({"folder": cwd or root, "unknown": False, "revisions": ["HEAD"]})
        add_push_reasons(push, mains, result)
        result.pushes.append(push)


def scan_push(push, result, report):
    """Scan what one push would publish. Returns what was found in it."""
    repo = kit.find_git_root(push["folder"])
    if repo is None:
        report.problem("no git repository was found to scan")
        return {}
    before = dict(report.found)
    remote = push["remote"]
    exclude = ["--not", "--remotes"]
    if remote:
        # commits on another remote are still news to this one, and to an address all of them are
        known = remote in git_quick(["remote"], repo, report.deadline)[1].split()
        exclude = ["--not", "--remotes=%s" % remote] if known else []
    revisions = push["revisions"]
    if git_quick(["rev-parse", "-q", "--verify", "HEAD"], repo, report.deadline, (0, 1))[0]:
        # no commit yet, so neither HEAD nor the branch it names holds anything
        unborn = ("HEAD", git_quick(["symbolic-ref", "-q", "--short", "HEAD"], repo, report.deadline, (0, 1))[1])
        revisions = [r for r in revisions if r not in unborn]
    if revisions:
        try:
            secret_scan.scan_history(revisions + exclude, push["folder"], report)
        except secret_scan.Unfinished:
            raise
        except RuntimeError:
            # a name git does not know: still look at what is here, but do not call it scanned
            report.problem("git could not list the commits being pushed")
            names = any("$" in r or "`" in r for r in revisions)
            secret_scan.scan_history((["--branches"] if names else ["HEAD"]) + exclude, push["folder"], report)
    if result.writes and not report.stop():
        secret_scan.scan_worktree(repo, report, result.forced)
    new = {k: v for k, v in report.found.items() if k not in before}
    tips = [r for r in push["revisions"] if not r.startswith("-")] or ["HEAD"]
    for key in allowed_at_tip(repo, tips, new, result.writes, report):
        del new[key]
    return new


def allowed_at_tip(repo, tips, found, working_tree, report):
    """The findings whose line carries the allow mark in its newest version. One git call for all."""
    if not found:
        return []
    paths = sorted({key[0] for key in found})
    specs = [(tip, path) for path in paths for tip in tips[:3]]
    versions = {path: [] for path in paths}
    if working_tree:
        for path in paths:
            full = os.path.join(repo, path)
            try:
                if os.path.isfile(full) and os.path.getsize(full) <= secret_scan.MAX_BYTES:
                    versions[path].append(kit.read_text(full))
            except (OSError, UnicodeDecodeError):
                pass
    try:
        names = "".join("%s:%s\n" % spec for spec in specs).encode("utf-8")
        out = secret_scan.run_git(["cat-file", "--batch"], repo, report.deadline, data=names)[1]
    except secret_scan.Unfinished as error:
        report.problem(str(error))
        out = b""
    position = 0
    for _, path in specs:
        end = out.find(b"\n", position)
        if end < 0:
            break
        header = out[position:end].split()
        position = end + 1
        if len(header) == 3 and header[2].isdigit():  # otherwise the name is missing there
            size = int(header[2])
            versions[path].append(out[position:position + size].decode("utf-8", "replace"))
            position += size + 1
    marked = {path: [line for text in texts if secret_scan.ALLOW_MARK in text
                     for line in text.split("\n") if secret_scan.ALLOW_MARK in line]
              for path, texts in versions.items()}
    return [key for key, line in found.items() if any(line.strip() in current for current in marked[key[0]])]


def seen_before(root, findings):
    """True when this set of findings was already refused, or when that cannot be remembered."""
    path = os.path.join(root, kit.KIT_DIR, "local", "push-gate.json")
    key = hashlib.sha1("\n".join(findings).encode("utf-8")).hexdigest()
    try:
        data = json.loads(kit.read_text(path))
        data = dict(data)
    except Exception:
        data = {}
    if key in data:
        return True
    data[key] = time.time()
    try:
        kit.write_atomic(path, json.dumps(dict(sorted(data.items(), key=lambda i: i[1])[-200:])))
    except OSError:
        return True  # ask a person rather than let it through
    return False


def scan_budget():
    """The time for the check; the environment can only shorten it."""
    try:
        return min(SCAN_BUDGET, float(os.environ["LOOPKIT_SCAN_BUDGET"]))
    except (KeyError, ValueError):
        return SCAN_BUDGET


class Answer(object):
    """The one decision this run prints, whether the check or the backstop gets there first."""

    def __init__(self):
        self.lock = threading.Lock()
        self.given = False

    def give(self, decision, reason):
        with self.lock:
            if not self.given:
                self.given = True
                common.pre_tool(decision, reason)
                sys.stdout.flush()

    def backstop(self, started):
        def fire():
            try:
                self.give("ask", "The push check did not finish in time, so a person should confirm this command.")
                secret_scan.kill_running()
            finally:
                os._exit(0)

        timer = threading.Timer(max(0.0, started + BACKSTOP - time.monotonic()), fire)
        timer.daemon = True
        timer.start()
        return timer


def main(event, started=None):
    if event.get("tool_name") != "Bash":
        return
    command = (event.get("tool_input") or {}).get("command")
    if not isinstance(command, str) or not RISKY.search(command):
        return
    started = started or time.monotonic()
    pushy = PUSHY.search(command)
    answer = Answer()
    timer = answer.backstop(started) if pushy else None
    try:
        check(event, command, started + scan_budget(), answer)
    except BaseException:
        # for anything that may push, a broken check must not pass for a clean one
        if not pushy:
            raise
        answer.give("ask", "The push check stopped with an error, so a person should confirm this command.")
    finally:
        if timer:
            timer.cancel()


def check(event, command, deadline, answer):
    root = common.project_root(event)
    if root is None or common.switched_off(root, NAME):
        return
    cwd = event.get("cwd") or root
    try:
        branch = kit.lookup(kit.load_config(root), "git.main")
    except kit.KitError:
        branch = None
    mains = {str(branch or "main"), "main", "master"}
    result = Findings(deadline)
    inspect(command, cwd, root, mains, result)

    report = secret_scan.Report(deadline, MAX_FINDINGS)
    report.problems += result.problems
    found, unknown_folder = {}, False
    for push in result.pushes:
        unknown_folder = unknown_folder or push["unknown"]
        if report.stop():
            break
        try:
            found.update(scan_push(push, result, report))
        except secret_scan.Unfinished as error:
            report.problem(str(error))
        except Exception:
            report.problem("the scan stopped with an error")

    skipped = len(set(report.too_big))
    if skipped:
        report.problem("%d file%s over 1 MB %s not scanned" % ((skipped,) + (("", "was") if skipped == 1 else ("s", "were"))))
    unfinished = None
    if report.unfinished:
        unfinished = ("The secret scan did not finish (%s), so a person should confirm this command."
                      % "; ".join(report.problems[:3]))
    reasons = list(dict.fromkeys(result.reasons))
    if unknown_folder:
        reasons.append("pushes from a folder the secret scan could not work out")
    also = " This command also %s." % "; it also ".join(reasons) if reasons else ""
    if found:
        lines = secret_scan.format_findings(sorted(found))
        shown = ", ".join(lines[:8]) + (" and %d more" % (len(lines) - 8) if len(lines) > 8 else "")
        if report.full():
            shown += " (%d or more in all)" % MAX_FINDINGS
        note = also + (" " + unfinished if unfinished else "")
        if seen_before(root, lines):
            answer.give("ask", "This push still holds likely secrets at %s; confirm only if each one is a "
                               "false alarm.%s" % (shown, note))
        else:
            answer.give("deny", "This push holds likely secrets at %s: remove them from the commits (and replace "
                                "any key that was shared), or if they are false alarms run the same push again "
                                "so the owner can confirm.%s" % (shown, note))
        return
    parts = ["Please confirm: this command %s." % "; it also ".join(reasons)] if reasons else []
    if unfinished:
        parts.append(unfinished)
    if parts:
        answer.give("ask", " ".join(parts))


if __name__ == "__main__":
    common.run(lambda event: main(event, STARTED))
