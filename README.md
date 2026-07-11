# promptlint

A small linter for hand-written prompt markdown files. It reports empty
sections, repeated headings and lines past a character limit, and it estimates
the token count against the budget given on the command line.

The checks are deliberately shallow: the usual place to run it is a pre-commit
hook or a review step, where a person reads the same warnings before the prompt
is edited further.

python -m promptlint prompts/*.md --max-tokens 800

Source: https://github.com/m-kudrjashov/promptlint
