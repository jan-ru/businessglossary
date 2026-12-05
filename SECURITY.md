# Security policy

`businessglossary` is a one-person project: a SKOS business glossary kept as YAML, validated in CI
and exported as JSON and JSON-LD. There are no versioned releases; fixes go to `master` only.

## Reporting a vulnerability

Please **do not open a public issue** for a security problem.

Report it privately through GitHub instead: go to the repository's
[Security tab](https://github.com/jan-ru/businessglossary/security) and choose
**Report a vulnerability**
([GitHub docs](https://docs.github.com/en/code-security/security-advisories/guidance-on-reporting-and-writing-information-about-vulnerabilities/privately-reporting-a-security-vulnerability)).

Include what you found, where (file, commit or dependency), and how to reproduce it if you can.
This is a spare-time project, so replies are best effort; expect an acknowledgement within about
a week.

## In scope

- Code in this repository (`businessglossary/`, `scripts/`, `tests/`, CI workflows).
- Dependencies pinned in `pyproject.toml` / `uv.lock`, where the problem affects how this
  repository uses them. Problems in a dependency itself belong with that project.
