"""Structural checks for hand-written prompt markdown files.

The linter is intentionally shallow. It reports what a reviewer would point
out anyway: headings with no body, headings repeated across a file, lines
that run past a readable width, and a rough token budget.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

HEADING_RE = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t]*$")
FENCE_RE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})")
TOKEN_RE = re.compile(r"\w+|[^\w\s]")

DEFAULT_MAX_TOKENS = 800
DEFAULT_MAX_LINE = 120
MIN_LINE_WIDTH = 20


@dataclass(frozen=True)
class Issue:
    """One finding, tied to a file and a one-based line number."""

    path: str
    line: int
    code: str
    message: str

    def as_dict(self) -> dict:
        """Return the finding as a plain dictionary."""
        return {
            "path": self.path,
            "line": self.line,
            "code": self.code,
            "message": self.message,
        }


def estimate_tokens(text: str) -> int:
    """Count words plus standalone punctuation as a token estimate."""
    return len(TOKEN_RE.findall(text))


def format_issue(issue: Issue) -> str:
    """Render one finding in the classic file:line: code message form."""
    return f"{issue.path}:{issue.line}: {issue.code} {issue.message}"


def _headings(lines):
    """Return (line number, level, title) tuples, skipping fenced blocks."""
    found = []
    fence = None
    for number, raw in enumerate(lines, start=1):
        text = raw.rstrip()
        fence_match = FENCE_RE.match(text)
        if fence_match:
            marker = fence_match.group(1)[0]
            if fence is None:
                fence = marker
            elif marker == fence:
                fence = None
            continue
        if fence is not None:
            continue
        match = HEADING_RE.match(text)
        if match:
            found.append((number, len(match.group(1)), match.group(2).strip()))
    return found


def _duplicate_headings(path, headings):
    """Flag headings whose normalised text already appeared earlier."""
    issues = []
    seen = {}
    for number, _level, title in headings:
        key = re.sub(r"\s+", " ", title.lower())
        if key in seen:
            message = f"duplicate heading '{title}' (first seen on line {seen[key]})"
            issues.append(Issue(path, number, "PL002", message))
        else:
            seen[key] = number
    return issues


def _empty_sections(path, lines, headings):
    """Flag headings with no non-blank lines before the next peer heading."""
    issues = []
    for index, (number, level, title) in enumerate(headings):
        end = len(lines)
        for later_number, later_level, _later_title in headings[index + 1:]:
            if later_level <= level:
                end = later_number - 1
                break
        body = lines[number:end]
        if not any(line.strip() for line in body):
            issues.append(Issue(path, number, "PL001", f"section '{title}' has no body"))
    return issues


def _long_lines(path, lines, max_line):
    """Flag prose lines wider than max_line; fenced blocks are exempt."""
    issues = []
    fence = None
    for number, raw in enumerate(lines, start=1):
        text = raw.rstrip()
        fence_match = FENCE_RE.match(text)
        if fence_match:
            marker = fence_match.group(1)[0]
            if fence is None:
                fence = marker
            elif marker == fence:
                fence = None
            continue
        if fence is None and len(text) > max_line:
            message = f"line is {len(text)} characters (limit {max_line})"
            issues.append(Issue(path, number, "PL003", message))
    return issues


def lint_text(text, path="<memory>", max_tokens=DEFAULT_MAX_TOKENS, max_line=DEFAULT_MAX_LINE):
    """Lint markdown source and return issues ordered by line then code."""
    if max_tokens < 1:
        raise ValueError("max_tokens must be positive")
    if max_line < MIN_LINE_WIDTH:
        raise ValueError(f"max_line must be at least {MIN_LINE_WIDTH}")
    lines = text.splitlines()
    if not text.strip():
        return [Issue(path, 1, "PL005", "file has no content")]
    headings = _headings(lines)
    issues = []
    issues.extend(_duplicate_headings(path, headings))
    issues.extend(_empty_sections(path, lines, headings))
    issues.extend(_long_lines(path, lines, max_line))
    tokens = estimate_tokens(text)
    if tokens > max_tokens:
        issues.append(Issue(path, 1, "PL004", f"estimated {tokens} tokens (limit {max_tokens})"))
    issues.sort(key=lambda issue: (issue.line, issue.code))
    return issues


def lint_file(path, max_tokens=DEFAULT_MAX_TOKENS, max_line=DEFAULT_MAX_LINE):
    """Read a prompt file from disk and lint it."""
    file_path = Path(path)
    text = file_path.read_text(encoding="utf-8")
    return lint_text(text, str(file_path), max_tokens, max_line)
