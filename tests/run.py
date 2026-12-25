#!/usr/bin/env python3
"""Run the test classes in parallel and print one summary line: python3 tests/run.py"""
import os
import re
import subprocess
import sys
import time
import unittest
from concurrent.futures import ThreadPoolExecutor

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def classes(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from classes(item)
        else:
            yield "%s.%s" % (type(item).__module__, type(item).__qualname__)


def run(name):
    result = subprocess.run([sys.executable, "-B", "-m", "unittest", name], cwd=REPO, universal_newlines=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    count = re.search(r"(?m)^Ran (\d+) test", result.stdout)
    return result.returncode, int(count.group(1)) if count else 0, result.stdout


def main():
    started = time.monotonic()
    sys.dont_write_bytecode = True
    sys.path.insert(0, REPO)
    found = unittest.defaultTestLoader.discover(os.path.join(REPO, "tests"), top_level_dir=REPO)
    names = sorted(set(classes(found)))
    with ThreadPoolExecutor(min(8, os.cpu_count() or 2)) as pool:
        results = list(pool.map(run, names))
    failed = [output for code, _, output in results if code]
    for output in failed:
        print(output)
    print("%s: %d tests in %d classes, %d classes failed, %.1f s"
          % ("FAILED" if failed else "OK", sum(r[1] for r in results), len(names), len(failed),
             time.monotonic() - started))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
