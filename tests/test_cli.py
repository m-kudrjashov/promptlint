"""Tests for the promptlint command line."""

import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from promptlint.cli import EXIT_ISSUES, EXIT_OK, EXIT_USAGE, main

CLEAN = "# Title\n\nSome body text.\n"


def run(argv):
    """Call main with stdout captured."""
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        code = main(argv)
    return code, buffer.getvalue()


class MainTest(unittest.TestCase):
    def test_clean_file_exits_zero(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "prompt.md"
            path.write_text(CLEAN, encoding="utf-8")
            code, output = run([str(path)])
        self.assertEqual(code, EXIT_OK)
        self.assertIn("0 issue(s)", output)

    def test_findings_exit_one(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "prompt.md"
            path.write_text("# Title\n\n## Empty\n", encoding="utf-8")
            code, output = run([str(path)])
        self.assertEqual(code, EXIT_ISSUES)
        self.assertIn("PL001", output)

    def test_json_report(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "prompt.md"
            path.write_text("# Title\n\n## Empty\n", encoding="utf-8")
            code, output = run([str(path), "--json"])
        self.assertEqual(code, EXIT_ISSUES)
        payload = json.loads(output)
        self.assertEqual(payload["total"], 1)
        self.assertEqual(payload["issues"][0]["code"], "PL001")

    def test_missing_file_exits_two(self):
        code, _output = run(["does-not-exist.md"])
        self.assertEqual(code, EXIT_USAGE)

    def test_quiet_suppresses_findings(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "prompt.md"
            path.write_text("# Title\n\n## Empty\n", encoding="utf-8")
            code, output = run([str(path), "--quiet"])
        self.assertEqual(code, EXIT_ISSUES)
        self.assertNotIn("PL001", output)


if __name__ == "__main__":
    unittest.main()
