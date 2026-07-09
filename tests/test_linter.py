"""Tests for the promptlint rules."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from promptlint.linter import Issue, estimate_tokens, format_issue, lint_file, lint_text

CLEAN = """# Planner prompt

You are a planning assistant.

## Steps

1. Read the request.
2. Return a short plan.
"""


class EstimateTokensTest(unittest.TestCase):
    def test_words_and_punctuation(self):
        self.assertEqual(estimate_tokens("one two, three"), 4)

    def test_empty_text(self):
        self.assertEqual(estimate_tokens(""), 0)


class CleanFileTest(unittest.TestCase):
    def test_clean_prompt_has_no_issues(self):
        self.assertEqual(lint_text(CLEAN, "clean.md"), [])

    def test_headings_inside_fences_are_ignored(self):
        text = "# Title\n\n```\n# not a heading\n```\n\nBody text.\n"
        self.assertEqual(lint_text(text, "fenced.md"), [])


class EmptySectionTest(unittest.TestCase):
    def test_trailing_heading_is_empty(self):
        issues = lint_text("# Title\n\n## Empty\n", "empty.md")
        self.assertEqual([issue.code for issue in issues], ["PL001"])
        self.assertEqual(issues[0].line, 3)

    def test_parent_with_intro_text_is_not_empty(self):
        text = "# Title\n\nIntro line.\n\n## Child\n\nChild body.\n"
        self.assertEqual(lint_text(text, "parent.md"), [])

    def test_empty_file(self):
        issues = lint_text("", "blank.md")
        self.assertEqual(issues[0].code, "PL005")


class DuplicateHeadingTest(unittest.TestCase):
    def test_repeat_is_reported_once(self):
        text = "# Title\n\n## Steps\n\nOne.\n\n## Steps\n\nTwo.\n"
        issues = lint_text(text, "dup.md")
        self.assertEqual([issue.code for issue in issues], ["PL002"])
        self.assertIn("line 3", issues[0].message)

    def test_case_and_spacing_are_normalised(self):
        text = "# Title\n\n## Next  Step\n\nOne.\n\n## next step\n\nTwo.\n"
        codes = [issue.code for issue in lint_text(text, "case.md")]
        self.assertEqual(codes, ["PL002"])


class LongLineTest(unittest.TestCase):
    def test_line_over_limit(self):
        text = "# Title\n\n" + "x" * 60 + "\n"
        issues = lint_text(text, "long.md", max_line=40)
        self.assertEqual([issue.code for issue in issues], ["PL003"])

    def test_long_line_inside_fence_is_allowed(self):
        text = "# Title\n\n```\n" + "y" * 60 + "\n```\n"
        self.assertEqual(lint_text(text, "fenced.md", max_line=40), [])


class TokenBudgetTest(unittest.TestCase):
    def test_budget_exceeded(self):
        text = "# Title\n\n" + "word " * 20 + "\n"
        issues = lint_text(text, "big.md", max_tokens=5)
        self.assertEqual([issue.code for issue in issues], ["PL004"])

    def test_budget_respected(self):
        self.assertEqual(lint_text(CLEAN, "clean.md", max_tokens=200), [])


class ArgumentTest(unittest.TestCase):
    def test_zero_budget_is_rejected(self):
        with self.assertRaises(ValueError):
            lint_text(CLEAN, max_tokens=0)

    def test_narrow_width_is_rejected(self):
        with self.assertRaises(ValueError):
            lint_text(CLEAN, max_line=5)


class ReportingTest(unittest.TestCase):
    def test_format_issue(self):
        issue = Issue("a.md", 4, "PL001", "section 'x' has no body")
        self.assertEqual(format_issue(issue), "a.md:4: PL001 section 'x' has no body")

    def test_lint_file_reads_disk(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "prompt.md"
            path.write_text(CLEAN, encoding="utf-8")
            self.assertEqual(lint_file(path), [])


if __name__ == "__main__":
    unittest.main()
