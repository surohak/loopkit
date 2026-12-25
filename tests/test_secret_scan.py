import os
import sys
import unittest

from tests.support import RANDOM, SCRIPTS, Temp, fake

sys.path.insert(0, SCRIPTS)
import secret_scan  # noqa: E402

SCAN = os.path.join(SCRIPTS, "secret_scan.py")

HITS = [
    ("a.pem", fake("-----BEGIN RSA ", "PRIVATE KEY-----")),
    ("a.js", fake("const id = 'AK", "IA", "Q7HD2LM9XV4RB8TN'")),
    ("a.py", fake("t = 'gh", "p_", RANDOM, RANDOM[:8], "'")),
    ("a.ts", fake("sk", "-ant-", RANDOM)),
    ("a.ts", fake("sk", "_live_", RANDOM)),
    ("app.py", fake("API_KEY = '", RANDOM, "'")),
    (".env", fake("SESSION_SECRET=", RANDOM)),
    ("c.json", fake('{"password": "', RANDOM, '"}')),
    (".env", fake("DATABASE_URL=postgres", "://app:", RANDOM, "@db.acme.invalid/x")),
]

CLEAN = [
    ("a.py", "API_KEY = os.environ['API_KEY']"),
    ("a.ts", "const token = process.env.API_TOKEN"),
    ("a.ts", "const cacheKey = 'user-profile-settings-v2'"),
    ("a.ts", "const secretKey = buildTheSecretKey(options2)"),
    (".env.example", "API_KEY=your-api-key-here-1234"),
    ("README.md", "Set `password` to something long."),
    (".env", fake("DATABASE_URL=postgres", "://app:", "devpass1", "@localhost:5432/x")),
    ("a.ts", fake("publishableKey: '", RANDOM, "'")),
    ("a.py", fake("API_KEY = '", RANDOM, "'  # secret-scan: allow")),
    ("a.css", "keyframes: fade-in-from-left"),
]


class LineTest(unittest.TestCase):
    def test_hits(self):
        for path, line in HITS:
            self.assertIsNotNone(secret_scan.scan_line(line, path), (path, line[:12]))

    def test_clean(self):
        for path, line in CLEAN:
            self.assertIsNone(secret_scan.scan_line(line, path), line[:40])


class CliTest(Temp):
    def test_files(self):
        secret = fake("API_KEY = '", RANDOM, "'")
        self.write("src/app.py", "import os\n" + secret + "\n")
        self.write("ok.py", "print(1)\n")
        self.write("package-lock.json", secret)
        self.write("blob.bin", "\0" + secret)
        result = self.run_script(SCAN, ["."])
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stdout.strip(), "./src/app.py:2: secret-looking value")
        self.assertNotIn(RANDOM, result.stdout + result.stderr)
        self.assertEqual(self.run_script(SCAN, ["ok.py"]).returncode, 0)
        self.assertEqual(self.run_script(SCAN, ["missing.py"]).returncode, 2)
        self.assertEqual(self.run_script(SCAN, []).returncode, 2)

    def test_range_catches_a_secret_removed_later(self):
        self.git("init", "-q", "-b", "main")
        self.write("a.py", "x = 1\n")
        self.git("add", ".")
        self.git("commit", "-qm", "one")
        base = self.git("rev-parse", "HEAD").strip()
        self.write("a.py", "x = 1\n" + fake("token = '", RANDOM, "'\n"))
        self.git("commit", "-qam", "two")
        self.write("a.py", "x = 1\n")
        self.git("commit", "-qam", "three")
        result = self.run_script(SCAN, ["--range", base + "..HEAD"])
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stdout.strip(), "a.py:2: secret-looking value")
        self.assertEqual(self.run_script(SCAN, ["--range", "HEAD..HEAD"]).returncode, 0)
        self.assertEqual(self.run_script(SCAN, ["--range", "nope..HEAD"]).returncode, 2)


if __name__ == "__main__":
    unittest.main()
