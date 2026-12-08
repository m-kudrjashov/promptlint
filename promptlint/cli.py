"""Command line front end for promptlint."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .linter import (
    DEFAULT_MAX_LINE,
    DEFAULT_MAX_TOKENS,
    MIN_LINE_WIDTH,
    format_issue,
    lint_text,
)

EXIT_OK = 0
EXIT_ISSUES = 1
EXIT_USAGE = 2


def build_parser():
    """Build the argument parser used by the module entry point."""
    parser = argparse.ArgumentParser(
        prog="promptlint",
        description="Lint prompt markdown files for structural problems.",
    )
    parser.add_argument("paths", nargs="+", metavar="PATH", help="prompt file or glob such as prompts/*.md")
    parser.add_argument(
        "--max-tokens",
        type=int,
        default=DEFAULT_MAX_TOKENS,
        help="token budget per file (default: %(default)s)",
    )
    parser.add_argument(
        "--max-line",
        type=int,
        default=DEFAULT_MAX_LINE,
        help="maximum prose line width (default: %(default)s)",
    )
    parser.add_argument("--quiet", action="store_true", help="print the summary only")
    parser.add_argument("--json", action="store_true", help="print a JSON report instead of text")
    return parser


def expand_paths(patterns):
    """Resolve globs, keeping the given order and dropping repeats."""
    resolved = []
    for pattern in patterns:
        if any(char in pattern for char in "*?["):
            matches = sorted(Path().glob(pattern))
        else:
            matches = [Path(pattern)]
        for match in matches:
            if match not in resolved:
                resolved.append(match)
    return resolved


def main(argv=None):
    """Run the linter over every matched file and return an exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.max_tokens < 1 or args.max_line < MIN_LINE_WIDTH:
        parser.error(f"--max-tokens must be at least 1 and --max-line at least {MIN_LINE_WIDTH}")
    files = expand_paths(args.paths)
    missing = [str(path) for path in files if not path.is_file()]
    if missing:
        for name in missing:
            print(f"promptlint: no such file: {name}", file=sys.stderr)
        return EXIT_USAGE
    results = []
    for path in files:
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as error:
            print(f"promptlint: cannot read {path}: {error}", file=sys.stderr)
            return EXIT_USAGE
        results.append((path, lint_text(text, str(path), args.max_tokens, args.max_line)))
    total = sum(len(issues) for _path, issues in results)
    if args.json:
        payload = {
            "files": [str(path) for path, _issues in results],
            "issues": [issue.as_dict() for _path, issues in results for issue in issues],
            "total": total,
        }
        print(json.dumps(payload, indent=2))
    else:
        for _path, issues in results:
            for issue in issues:
                if not args.quiet:
                    print(format_issue(issue))
        print(f"promptlint: {len(files)} file(s), {total} issue(s)")
    return EXIT_ISSUES if total else EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
