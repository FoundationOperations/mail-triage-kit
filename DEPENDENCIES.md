# Optional dependency review

The default installation has no runtime dependency. The optional groups were
reviewed on 2026-09-16 from their package-index metadata and upstream license
files:

| Extra | Reviewed package range | Purpose | Upstream license |
|---|---|---|---|
| `imap` | `IMAPClient>=4.0.1,<5` | Read-only IMAP connection | BSD 3-Clause |
| `ai-anthropic` | `anthropic>=1.6.0,<2` | Explicitly consented AI classification | MIT |

These packages are resolved and installed by the operator; their source is not
vendored or redistributed here. Re-review resolved versions, vulnerabilities,
licenses, provider terms, and supported Python versions before a release.
