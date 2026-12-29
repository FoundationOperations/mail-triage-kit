# Contributing

Contributions should preserve the fixture-first safety boundary:

- use only fictional identities on `example.com`, `example.net`, or
  `example.org`;
- never include real messages, rules, labels, routes, credentials, hosts, or
  screenshots;
- keep scan non-mutating and rules deterministic by default;
- require explicit confirmation for side effects and explicit consent for each
  external AI provider;
- add a failing public-interface test before changing behavior; and
- keep providers in separate optional dependency groups.

Run the local gates before proposing a change:

```console
python -m pip install --upgrade 'pip==26.2.1' 'setuptools==84.1.0'
python -m pip install '.[dev,imap,ai-anthropic]'
python -m pytest
python -m build
python -m pip_audit
```

Changes that introduce mailbox mutation, a new provider, new transmitted
fields, or credential persistence require a focused security review and clear
documentation of scope, retention, failure behavior, and redaction.
