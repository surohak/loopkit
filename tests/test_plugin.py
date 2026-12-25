"""The plugin's own files: skill size and frontmatter, references that resolve, nothing from one machine."""
import json
import os
import re
import unittest

from tests.support import PLUGIN, REPO, kit_module

SKILLS = os.path.join(PLUGIN, "skills")
TEMPLATES = os.path.join(PLUGIN, "templates")
# files a skill names that live in a user's project, not in the kit
PROJECT_FILES = {"design.md", "stack.md", "START.md", "START-HERE.md", "kit-feedback.md", "README.md",
                 "CLAUDE.md", "AGENTS.md", "CHANGELOG.md", "SKILL.md"}
HOME_RE = re.compile(r"(?:/Users|/home)/[A-Za-z0-9._-]+|[A-Za-z]:\\Users\\")
NAMED_RE = re.compile(r"(?<![A-Za-z0-9._/<>-])((?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_-]+\.md)(?![A-Za-z0-9])")


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def files(top):
    for folder, folders, names in os.walk(top):
        folders[:] = [f for f in folders if f != "__pycache__"]
        for name in names:
            if not name.endswith(".pyc") and name != ".DS_Store":
                yield os.path.join(folder, name)


def skills():
    return sorted(n for n in os.listdir(SKILLS) if os.path.isdir(os.path.join(SKILLS, n)))


class SkillTest(unittest.TestCase):
    def test_frontmatter_and_body_length(self):
        for name in skills():
            with self.subTest(skill=name):
                text = read(os.path.join(SKILLS, name, "SKILL.md"))
                match = re.match(r"---\n(.*?)\n---\n", text, re.S)
                self.assertTrue(match, "no frontmatter")
                fields = dict(line.split(":", 1) for line in match.group(1).splitlines() if ":" in line)
                self.assertEqual(fields.get("name", "").strip(), name)
                self.assertTrue(fields.get("description", "").strip())
                self.assertNotIn(": ", fields["description"].strip(), "a colon and space breaks the YAML")
                self.assertLess(len(text[match.end():].splitlines()), 150)

    def test_named_skill_files_exist(self):
        anywhere = set()
        for top in (SKILLS, TEMPLATES):
            anywhere.update(os.path.basename(p) for p in files(top))
        missing = []
        for path in files(SKILLS):
            for named in NAMED_RE.findall(read(path)):
                parts = named.split("/")
                if "skills" in parts:  # skills/<x>/<file>.md, with or without a root in front
                    found = os.path.isfile(os.path.join(PLUGIN, *parts[parts.index("skills"):]))
                elif len(parts) == 2 and parts[0] in skills():
                    found = os.path.isfile(os.path.join(SKILLS, *parts))
                elif len(parts) == 1:
                    found = named in anywhere or named in PROJECT_FILES
                else:
                    continue
                if not found:
                    missing.append("%s names %s" % (os.path.relpath(path, PLUGIN), named))
        self.assertEqual(missing, [])


class PluginTest(unittest.TestCase):
    def test_no_home_paths(self):
        found = []
        for path in files(PLUGIN):
            for number, line in enumerate(read(path).splitlines(), 1):
                if HOME_RE.search(line):
                    found.append("%s:%d" % (os.path.relpath(path, PLUGIN), number))
        self.assertEqual(found, [])

    def test_versions_agree(self):
        version = json.loads(read(os.path.join(PLUGIN, ".claude-plugin", "plugin.json")))["version"]
        self.assertEqual(re.search(r"(?m)^## (\S+)", read(os.path.join(PLUGIN, "CHANGELOG.md"))).group(1), version)
        json.loads(read(os.path.join(REPO, ".claude-plugin", "marketplace.json")))

    def test_conventions_match_the_code(self):
        text = read(os.path.join(REPO, "docs", "conventions.md"))
        documented = json.loads(re.search(r"```json\n(.*?)```", text, re.S).group(1))
        template = json.loads(read(os.path.join(TEMPLATES, "loopkit.config.json")))
        self.assertEqual({k: sorted(v) for k, v in documented.items() if isinstance(v, dict)},
                         {k: sorted(v) for k, v in template.items() if isinstance(v, dict)})
        stages = re.search(r"`project.stage` is one of: (.*)\.", text).group(1)
        self.assertEqual(tuple(re.findall(r"`(\w+)`", stages)), kit_module.STAGES)


if __name__ == "__main__":
    unittest.main()
