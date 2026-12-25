"""Split a shell command into its simple commands, the way a shell would read it.

Not a full shell: enough to know which words are program arguments and which are quoted text,
comments, redirections or heredoc bodies. Runs in one pass, so a very long command stays fast.

parse(text) returns a list of events in order: "open" and "close" around a subshell or a
substitution, and {"words": [...], "pipe": n, "stdin": [...]} for each simple command.
Commands joined by a pipe share the same "pipe" number.
"""
import re

PLAIN = re.compile(r"[^ \t\r\n'\"\\$`;&|()<>#]+")
QUOTED = re.compile(r'[^"\\$`]+')
MAX_DEPTH = 40


class Unbalanced(ValueError):
    """A quote or bracket never closes."""


class _Scanner(object):
    def __init__(self, text, depth=0):
        self.text = text
        self.pos = 0
        self.events = []
        self.pipe = 0
        self.depth = depth

    def at(self, prefix):
        return self.text.startswith(prefix, self.pos)

    def commands(self, closer=None):
        """Read commands until the end, or until `closer` for a nested list."""
        self.depth += 1
        if self.depth > MAX_DEPTH:
            raise Unbalanced("too deeply nested")
        text, size = self.text, len(self.text)
        state = {"command": None, "word": None, "target": None}
        heredocs = []

        def command():
            if state["command"] is None:
                state["command"] = {"words": [], "pipe": self.pipe, "stdin": []}
            return state["command"]

        def add(piece):
            if state["word"] is None:
                state["word"] = []
            state["word"].append(piece)

        def end_word():
            if state["word"] is None:
                return
            word, target = "".join(state["word"]), state["target"]
            state["word"] = state["target"] = None
            if target is None:
                command()["words"].append(word)
            elif target == "herestring":
                command()["stdin"].append(word)
            elif target in ("heredoc", "heredoc-tabs"):
                heredocs.append((command(), word, target == "heredoc-tabs"))

        def end_command():
            end_word()
            current = state["command"]
            state["command"] = state["target"] = None
            if current is not None:
                self.events.append(current)

        while self.pos < size:
            match = PLAIN.match(text, self.pos)
            if match:
                add(match.group())
                self.pos = match.end()
                continue
            char = text[self.pos]
            if char in " \t\r":
                end_word()
                self.pos += 1
            elif char == "\n":
                end_command()
                self.pos += 1
                self.pipe += 1
                self.read_heredocs(heredocs)
            elif char == "\\":
                following = text[self.pos + 1:self.pos + 2]
                if following != "\n":
                    add(following)
                self.pos += 2
            elif char == "'":
                end = text.find("'", self.pos + 1)
                if end < 0:
                    raise Unbalanced("single quote")
                add(text[self.pos + 1:end])
                self.pos = end + 1
            elif char == '"':
                add(self.double_quoted())
            elif char == "$":
                add(self.dollar())
            elif char == "`":
                add(self.backticks())
            elif char == "#":
                if state["word"] is None:
                    end = text.find("\n", self.pos)
                    self.pos = size if end < 0 else end
                else:
                    add(char)
                    self.pos += 1
            elif char in ";&|" and not self.at("&>"):
                end_command()
                operator = char
                self.pos += 1
                while self.pos < size and text[self.pos] in ";&|":
                    operator += text[self.pos]
                    self.pos += 1
                if operator not in ("|", "|&"):
                    self.pipe += 1
            elif char == "(":
                if state["command"] is None and state["word"] is None and self.at("(("):
                    self.arithmetic()
                    continue
                end_command()
                self.pos += 1
                self.nested()
            elif char == ")":
                end_command()
                self.pos += 1
                if closer:
                    self.depth -= 1
                    return
            else:  # a redirection
                word = state["word"]
                if word is not None and "".join(word).isdigit():
                    state["word"] = None  # the 2 of 2>&1
                end_word()
                if self.text[self.pos + 1:self.pos + 2] == "(":
                    self.pos += 2
                    self.nested()
                elif self.at("<<<"):
                    self.pos += 3
                    state["target"] = "herestring"
                elif self.at("<<"):
                    self.pos += 2
                    state["target"] = "heredoc"
                    if self.at("-"):
                        self.pos += 1
                        state["target"] = "heredoc-tabs"
                else:
                    self.pos += 1
                    while self.pos < size and text[self.pos] in "<>&|":
                        self.pos += 1
                    state["target"] = "drop"
                command()
        if closer:
            raise Unbalanced("bracket")
        end_command()
        self.depth -= 1

    def nested(self):
        self.events.append("open")
        self.pipe += 1
        self.commands(")")
        self.pipe += 1
        self.events.append("close")

    def read_heredocs(self, heredocs):
        """Take each body whose closing line exists; without one it was not a heredoc."""
        while heredocs:
            command, delimiter, tabs = heredocs.pop(0)
            closing = re.compile(r"(?m)^%s%s[ \t\r]*$" % (r"\t*" if tabs else "", re.escape(delimiter)))
            found = closing.search(self.text, self.pos)
            if found:
                command["stdin"].append(self.text[self.pos:found.start()])
                self.pos = found.end() + 1

    def double_quoted(self):
        text, size, parts = self.text, len(self.text), []
        self.pos += 1
        while self.pos < size:
            match = QUOTED.match(text, self.pos)
            if match:
                parts.append(match.group())
                self.pos = match.end()
                continue
            char = text[self.pos]
            if char == '"':
                self.pos += 1
                return "".join(parts)
            if char == "\\":
                parts.append(text[self.pos + 1:self.pos + 2])
                self.pos += 2
            elif char == "$" and not self.at("$'"):
                parts.append(self.dollar())
            elif char == "`":
                parts.append(self.backticks())
            else:
                parts.append(char)
                self.pos += 1
        raise Unbalanced("double quote")

    def dollar(self):
        """What a `$` starts. Substitutions are read as commands and kept in the word as typed."""
        start = self.pos
        if self.at("$'"):
            index = start + 2
            while index < len(self.text) and self.text[index] != "'":
                index += 2 if self.text[index] == "\\" else 1
            if index >= len(self.text):
                raise Unbalanced("quote")
            self.pos = index + 1
            return self.text[start + 2:index]
        if self.at("$(("):
            self.pos += 1
            self.arithmetic()
        elif self.at("$("):
            self.pos += 2
            self.nested()
        else:
            self.pos += 1
        return self.text[start:self.pos]

    def arithmetic(self):
        """Skip `(( ... ))`: a `<<` in there is a shift, not a heredoc."""
        depth, index = 0, self.pos
        while index < len(self.text):
            if self.text[index] == "(":
                depth += 1
            elif self.text[index] == ")":
                depth -= 1
                if not depth:
                    self.pos = index + 1
                    return
            index += 1
        raise Unbalanced("bracket")

    def backticks(self):
        start, index = self.pos, self.pos + 1
        while index < len(self.text) and self.text[index] != "`":
            index += 2 if self.text[index] == "\\" else 1
        if index >= len(self.text):
            raise Unbalanced("backtick")
        inner = _Scanner(self.text[start + 1:index], self.depth)
        inner.commands()
        self.events += ["open"] + inner.events + ["close"]
        self.pos = index + 1
        return self.text[start:self.pos]


def parse(text):
    scanner = _Scanner(text)
    scanner.commands()
    return scanner.events
