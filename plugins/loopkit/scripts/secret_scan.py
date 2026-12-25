#!/usr/bin/env python3
"""Look for likely secrets in files or in the commits of a git range.

Prints `path:line: kind` and never the value. Exit 0 clean, 1 found, 2 could not scan.
A line that holds the words `secret-scan: allow` is skipped (for a confirmed false alarm).
Files over 1 MB, binaries and lock files are not read, and only the first 2000 characters of a
line are checked, so the time stays in proportion to the size of the input.
"""
import math
import os
import re
import select
import signal
import subprocess
import sys
import tempfile
import time

ALLOW_MARK = "secret-scan: allow"
MAX_BYTES = 1024 * 1024
MAX_LINE = 2000
# binary formats that are not reported when over the size limit
BINARY_SUFFIXES = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".ico", ".pdf", ".zip", ".gz", ".mp3", ".mp4",
                   ".mov", ".webm", ".wav", ".woff", ".woff2", ".ttf", ".otf", ".eot", ".psd", ".wasm")
MAX_BINARY_CHECKS = 500
OUT_OF_TIME = "ran out of time"
LOCK_FILES = {"package-lock.json", "npm-shrinkwrap.json", "pnpm-lock.yaml", "bun.lockb", "go.sum"}
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "dist", "build", ".next", "__pycache__"}
CONFIG_SUFFIXES = (".env", ".yml", ".yaml", ".ini", ".toml", ".properties", ".cfg", ".conf", ".sh")

# A line without any of these cannot match anything below.
HINT = re.compile(r"-----BEGIN|AKIA|ASIA|gh[pousr]_|github_pat_|glpat-|sk-|_live_|whsec_|xox|AIza|npm_|SG\.|hf_|eyJ|://"
                  r"|(?i:key|token|secret|pass|pwd|auth|credential|webhook)")

# Shapes that are a secret wherever they appear.
TOKEN_PATTERNS = [
    # PEM and PGP private key blocks
    ("private key block", re.compile(r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY(?: BLOCK)?-----")),
    # cloud access key ids
    ("cloud access key id", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    # storage account keys inside a connection string
    ("cloud storage key", re.compile(r"\bAccountKey=[A-Za-z0-9+/]{40,}")),
    # code host tokens
    ("code host token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{40,}|glpat-[A-Za-z0-9_-]{20,})")),
    # AI provider keys: a named prefix, or a long unbroken run after the short one
    ("AI provider key", re.compile(r"\bsk-(?:ant-|proj-|svcacct-)(?=[A-Za-z_-]*\d)[A-Za-z0-9_-]{20,}"
                                   r"|\bsk-(?=[A-Za-z]*\d)[A-Za-z0-9]{20,}")),
    # model hub tokens
    ("model hub token", re.compile(r"\bhf_[A-Za-z0-9]{30,}")),
    # live payment keys and webhook signing secrets
    ("payment secret", re.compile(r"\b(?:(?:sk|rk)_live_[A-Za-z0-9]{16,}|whsec_[A-Za-z0-9]{24,})")),
    # chat tool tokens
    ("chat token", re.compile(r"\bxox[abprs]-(?=[A-Za-z-]*\d)[A-Za-z0-9-]{20,}")),
    # chat webhook addresses, which let anyone post
    ("chat webhook", re.compile(r"https://(?:hooks\.slack\.com/services/[A-Za-z0-9/_-]{30,}"
                                r"|discord(?:app)?\.com/api/webhooks/\d+/[A-Za-z0-9_-]{30,})")),
    # web API keys
    ("web API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}")),
    # package registry and mail service tokens
    ("service token", re.compile(r"\b(?:npm_[A-Za-z0-9]{36}|SG\.[A-Za-z0-9_-]{22}\.[A-Za-z0-9_-]{43})")),
]
# signed tokens (three base64 parts); the ones meant for browsers are usually named so on the line
SIGNED_TOKEN = re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")

# A database or queue address with the password written into it.
URL_PASSWORD = re.compile(
    r"\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|rediss?|amqps?)://[^\s:/@'\"]*:([^\s@'\"]{6,})@([^\s/:'\"?]+)")
# A web address with a token as its password.
WEB_TOKEN = re.compile(r"\bhttps?://[^\s:/@'\"]+:([^\s@'\"/]{12,})@")

# name = value. The name is one whole run of name characters, so matching stays linear.
ASSIGNMENT = re.compile(
    r"""(?x)
    (?<![A-Za-z0-9_.\-])
    (?P<name>[A-Za-z0-9_.\-]+)
    ["']?\s*(?::\s*(?:str|string)\s*=|:=|=>|=|:)\s*
    (?:(?P<quote>["'`])(?P<quoted>[^"'`\s]{12,})(?P=quote)|(?P<bare>[^\s"'`,;\#]{12,}))
    """)
NAME_PARTS = re.compile(r"[A-Z]+\d*(?![a-z])|[A-Z]?[a-z]+\d*|\d+")
SECRET_ENDINGS = ("secret", "token", "password", "passwd", "apikey", "secretkey", "accesskey", "privatekey")
ENV_ONLY_WORDS = {"pass", "pwd", "auth", "credential", "credentials"}
# a "key" with one of these beside it is a lookup key, not a secret
PLAIN_KEYS = {"cache", "idempotency", "primary", "foreign", "partition", "sort", "s3", "object", "storage",
              "public", "publishable", "hot"}
# a name ending like this describes the thing and does not hold it
ABOUT_ENDINGS = {"address", "name", "path", "url", "id", "regex", "pattern", "prefix", "suffix", "header",
                 "field", "column", "type", "file", "dir"}

PLACEHOLDER = re.compile(
    r"(?i)example|placeholder|change[-_]?me|your[-_]|dummy|sample|redacted|xxxx|\*\*\*|\.\.\.|[<>]|\$\{|\$\(|\{\{|process\.env|os\.environ|^\$|^(?:test|fake)[-_]")
NOT_SECRET_SHAPES = re.compile(
    r"(?i)^(?:[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"  # ids
    r"|0x[0-9a-f]{40}"  # chain addresses
    r"|.*/[^/]*\.[a-z0-9]{2,4})$")  # file paths


def entropy(text):
    counts = {}
    for char in text:
        counts[char] = counts.get(char, 0) + 1
    return -sum((n / len(text)) * math.log2(n / len(text)) for n in counts.values())


def looks_random(value, floor=3.2):
    if PLACEHOLDER.search(value) or "://" in value or value.startswith(("/", "./", "../")):
        return False
    if NOT_SECRET_SHAPES.match(value):
        return False
    if not (re.search(r"\d", value) and re.search(r"[A-Za-z]", value)):
        return False
    # words joined by separators, such as a cache key name, are not random
    if re.match(r"^(?:[a-z]+\d{0,4}[-_.:/])+[a-z]*\d{0,4}$", value):
        return False
    return entropy(value) >= floor


def is_config_file(path):
    name = os.path.basename(path)
    return name.startswith(".env") or name.endswith(CONFIG_SUFFIXES) or "." not in name


def secret_name(name, path):
    """None when the name holds nothing private; else True for a password, False otherwise."""
    parts = [p.lower() for p in NAME_PARTS.findall(name)]
    if not parts or "public" in parts or "publishable" in parts or parts[-1] in ABOUT_ENDINGS:
        return None
    if any(p.endswith(("password", "passwd")) for p in parts):
        return True
    if any(p.endswith(SECRET_ENDINGS) for p in parts):
        return False
    if "key" in parts and not PLAIN_KEYS & set(parts):
        return False
    if os.path.basename(path).startswith(".env") and ENV_ONLY_WORDS & set(parts):
        return True
    return None


def scan_line(line, path=""):
    """The kind of secret on this line, or None."""
    if ALLOW_MARK in line:
        return None
    line = line[:MAX_LINE]
    if not HINT.search(line):
        return None
    for kind, pattern in TOKEN_PATTERNS:
        match = pattern.search(line)
        if match and not re.search(r"(?i)example|xxxx", match.group(0)):
            return kind
    if SIGNED_TOKEN.search(line) and not re.search(r"(?i)anon|public", line):
        return "signed access token"
    url = URL_PASSWORD.search(line)
    if url and not PLACEHOLDER.search(url.group(1)):
        host = url.group(2)
        # "db" is the usual local container name, so there only a random password counts
        if host not in ("localhost", "127.0.0.1") and (host != "db" or looks_random(url.group(1), 2.5)):
            return "password in a connection address"
    web = WEB_TOKEN.search(line)
    if web and looks_random(web.group(1)):
        return "token in a web address"
    for match in ASSIGNMENT.finditer(line):
        password = secret_name(match.group("name"), path)
        if password is None:
            continue
        value = match.group("quoted")
        if value is None:
            # unquoted values are only literal in config files; in code they are expressions
            value = match.group("bare")
            if not is_config_file(path) or "(" in value:
                continue
        if len(value) >= (12 if password else 16) and looks_random(value, 2.5 if password else 3.2):
            return "secret-looking value"
    return None


def skip_path(path):
    name = os.path.basename(path)
    return name in LOCK_FILES or name.endswith(".lock")


class Unfinished(RuntimeError):
    """A step did not finish, so nothing can be said about what it would have found."""


class Report(object):
    """What a scan found, and whether it finished before its deadline (a time.monotonic value)."""

    def __init__(self, deadline=None, limit=None):
        self.deadline = deadline
        self.limit = limit  # stop collecting after this many findings
        self.found = {}  # (path, line number, kind) -> the line, never printed
        self.problems = []  # why the scan is not complete
        self.too_big = []

    @property
    def unfinished(self):
        return bool(self.problems)

    def problem(self, text):
        if text not in self.problems:
            self.problems.append(text)

    def expired(self):
        return self.deadline is not None and time.monotonic() >= self.deadline

    def full(self):
        return self.limit is not None and len(self.found) >= self.limit

    def stop(self):
        """True when there is no point, or no time, to read more; says why."""
        if self.full():
            self.problem("stopped after %d findings" % self.limit)
        elif self.expired():
            self.problem(OUT_OF_TIME)
        else:
            return False
        return True

    def check(self, line, path, number):
        if self.full():
            return
        kind = scan_line(line, path)
        if kind:
            self.found.setdefault((path, number, kind), line[:MAX_LINE])


def scan_file(path, report, shown=None):
    shown = shown or path
    if skip_path(path) or not os.path.isfile(path):
        return
    if os.path.getsize(path) > MAX_BYTES:
        report.too_big.append(shown)
        return
    with open(path, "rb") as handle:
        data = handle.read()
    if b"\0" in data[:8000]:
        return
    for number, line in enumerate(data.decode("utf-8", "replace").split("\n"), 1):
        if not number % 500 and report.stop():
            return
        report.check(line, shown, number)


def scan_paths(paths, report=None):
    report = report or Report()
    for path in paths:
        if os.path.isdir(path):
            for folder, dirs, files in os.walk(path):
                dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
                for name in sorted(files):
                    scan_file(os.path.join(folder, name), report)
        else:
            scan_file(path, report)
    return sorted(report.found)


def _git(args):
    # quotePath off keeps non-English names readable; big files are reported as binary, not printed
    return ["git", "-c", "core.quotePath=false", "-c", "core.bigFileThreshold=1m", "-c", "log.showRoot=true"] + args


def _environment():
    return dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_NO_LAZY_FETCH="1")


DIFF_OPTIONS = ["--no-color", "--no-ext-diff", "--no-textconv", "--src-prefix=a/", "--dst-prefix=b/", "-U0"]

# Windows has no process groups or select() on pipes
POSIX = os.name == "posix"
RUNNING = set()


def _kill(process):
    """Stop git and everything it started."""
    try:
        if POSIX:
            os.killpg(process.pid, signal.SIGKILL)
        else:
            process.kill()
    except OSError:
        pass


def kill_running():
    for process in list(RUNNING):
        _kill(process)


def _left(deadline):
    if deadline is None:
        return None
    left = deadline - time.monotonic()
    if left <= 0:
        raise Unfinished(OUT_OF_TIME)
    return left


def _chunks(process, deadline):
    """git's output as it arrives. Never waits past the deadline, whoever still holds the pipe."""
    if not POSIX:
        try:
            yield process.communicate(timeout=_left(deadline))[0]
        except subprocess.TimeoutExpired:
            raise Unfinished(OUT_OF_TIME)
        return
    handle = process.stdout.fileno()
    while True:
        if not select.select([handle], [], [], _left(deadline))[0]:
            raise Unfinished(OUT_OF_TIME)
        chunk = os.read(handle, 65536)
        if not chunk:
            return
        yield chunk


def run_git(args, cwd=None, deadline=None, data=None, on_line=None):
    """Run git in its own process group. Returns (exit code, output).

    With on_line, each output line (bytes) goes there instead, and a False from it stops git; the
    exit code is then None. Raises Unfinished when git cannot start or does not finish in time.
    """
    _left(deadline)
    feed = None
    try:
        if data is not None:
            feed = tempfile.TemporaryFile()  # a file cannot fill up and block, as a pipe can
            feed.write(data)
            feed.seek(0)
        process = subprocess.Popen(_git(args), cwd=cwd, env=_environment(), stdin=feed or subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=POSIX)
    except OSError:
        raise Unfinished("git could not be run")
    finally:
        if feed:
            feed.close()
    RUNNING.add(process)
    finished = False
    try:
        output, rest = [], b""
        for chunk in _chunks(process, deadline):
            if on_line is None:
                output.append(chunk)
                continue
            lines = (rest + chunk).split(b"\n")
            rest = lines.pop()
            for line in lines:
                if on_line(line) is False:
                    return None, b""
        if rest and on_line(rest) is False:
            return None, b""
        try:
            code = process.wait(timeout=_left(deadline))
        except subprocess.TimeoutExpired:
            raise Unfinished(OUT_OF_TIME)
        finished = True
        return code, b"".join(output)
    finally:
        if not finished:
            _kill(process)
        process.stdout.close()
        process.wait()
        RUNNING.discard(process)


class _Patch(object):
    """Reads one git patch line by line and checks the added lines."""

    def __init__(self, report):
        self.report = report
        self.commit, self.path, self.number, self.header = None, None, 0, True
        self.binaries = []  # (commit or None, path) of files git would not show
        self.count = 0

    def __call__(self, raw):
        self.count += 1
        if not self.count % 500 and self.report.stop():
            return False
        line = raw.decode("utf-8", "replace")
        if line.startswith("commit "):
            self.commit, self.path, self.header = line[7:].strip(), None, True
        elif line.startswith("diff --git "):
            self.path, self.header = None, True
        elif self.header and line.startswith("+++ "):
            target = line[4:].rstrip("\t").strip('"')
            self.path = target[2:] if target.startswith("b/") else None
        elif self.header and line.startswith("Binary files "):
            target = line.rsplit(" and ", 1)[-1][:-len(" differ")].strip('"')
            if target.startswith("b/") and not target.lower().endswith(BINARY_SUFFIXES) and not skip_path(target):
                self.binaries.append((self.commit, target[2:]))
        elif line.startswith("@@"):
            match = re.search(r"\+(\d+)", line)
            self.number, self.header = int(match.group(1)) if match else 0, False
        elif not self.header and line.startswith("+"):
            if self.path and not skip_path(self.path):
                self.report.check(line[1:], self.path, self.number)
                if self.report.full():
                    self.report.stop()
                    return False
            self.number += 1


def _too_big(binaries, cwd, report):
    """git calls a file over the size limit binary: find those, so they are not passed over silently."""
    if len(binaries) > MAX_BINARY_CHECKS:
        report.problem("too many binary files to check their size")
        binaries = binaries[:MAX_BINARY_CHECKS]
    committed = [(c, p) for c, p in binaries if c]
    report.too_big += [p for c, p in binaries if not c and os.path.isfile(os.path.join(cwd, p))
                       and os.path.getsize(os.path.join(cwd, p)) > MAX_BYTES]
    if not committed:
        return
    names = "".join("%s:%s\n" % item for item in committed).encode("utf-8")
    code, out = run_git(["cat-file", "--batch-check"], cwd, report.deadline, data=names)
    rows = out.decode("utf-8", "replace").splitlines()
    if code != 0 or len(rows) != len(committed):
        raise Unfinished("git could not tell the size of some files")
    for (commit, path), row in zip(committed, rows):
        size = row.split()[-1]
        if not size.isdigit():
            raise Unfinished("git could not tell the size of some files")
        if int(size) > MAX_BYTES:
            report.too_big.append(path)


def scan_history(revisions, cwd, report):
    """Scan the lines added by each commit, so a secret removed in a later commit still counts.

    Raises Unfinished when git does not finish, RuntimeError when it cannot list the commits.
    """
    if report.stop():
        return
    base = ["log"] + DIFF_OPTIONS + ["-p", "--format=commit %H"]
    # show what a merge itself added (conflict fixes); older git does not know this option
    for merges in (["--diff-merges=remerge"], []):
        patch = _Patch(report)
        code = run_git(base + merges + list(revisions) + ["--"], cwd, report.deadline, on_line=patch)[0]
        if code is None:
            return  # stopped early, and the report says why
        if code == 0:
            _too_big(patch.binaries, cwd, report)
            return
        if patch.count:
            break  # it failed part way, which the plainer command would hide
    raise RuntimeError("git could not list the commits")


def _listed(args, cwd, report):
    code, out = run_git(args, cwd, report.deadline)
    if code != 0:
        raise Unfinished("git could not list the files")
    return [n for n in out.decode("utf-8", "replace").split("\0") if n]


def scan_worktree(root, report, forced=()):
    """What a commit made now could pick up: staged, changed and new files that are not ignored.

    `forced` holds (folder, paths) of each `git add -f`, whose ignored files count too.
    """
    for cached in (["--cached"], []):
        if report.stop():
            return
        patch = _Patch(report)
        code = run_git(["diff"] + cached + DIFF_OPTIONS + ["--"], root, report.deadline, on_line=patch)[0]
        if code is None:
            return
        if code != 0:
            raise Unfinished("git could not show the uncommitted changes")
        _too_big(patch.binaries, root, report)
    others = ["ls-files", "-z", "--others", "--exclude-standard"]
    paths = [(os.path.join(root, n), n) for n in _listed(others, root, report)]
    for folder, specs in forced:
        for name in _listed(others + ["--ignored", "--"] + specs, folder, report):
            path = os.path.join(folder, name)
            paths.append((path, os.path.relpath(path, root)))
    for path, name in paths:
        if report.stop():
            return
        try:
            scan_file(path, report, name)
        except OSError:
            report.problem("a file could not be read")


def scan_commits(revisions, cwd=None):
    """Findings in a range. Raises RuntimeError."""
    report = Report()
    scan_history(revisions, cwd, report)
    return sorted(report.found)


def format_findings(found):
    return ["%s:%d: %s" % item for item in found]


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    usage = "usage: secret_scan.py <file or folder>... | --range <git range>"
    if not args or args[0] in ("-h", "--help"):
        print(usage, file=sys.stderr)
        return 2
    report = Report()
    try:
        if args[0] == "--range":
            if len(args) != 2 or args[1].startswith("-"):
                print(usage, file=sys.stderr)
                return 2
            found = scan_commits([args[1]])
        else:
            missing = [p for p in args if not os.path.exists(p)]
            if missing:
                print("no such file: %s" % ", ".join(missing), file=sys.stderr)
                return 2
            found = scan_paths(args, report)
    except (OSError, RuntimeError) as error:
        print("secret scan failed: %s" % error, file=sys.stderr)
        return 2
    for path in report.too_big:
        print("not scanned, over 1 MB: %s" % path, file=sys.stderr)
    for line in format_findings(found):
        print(line)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
