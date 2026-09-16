# Security policy

## Supported versions

Security fixes are applied to the current `main` branch. No released version is
currently supported under a long-term maintenance promise.

## Reporting a vulnerability

After publication, use the repository's private security-advisory form under
the **Security** tab. Do not place credentials, message content, account names,
or exploitable details in a public issue. Until a private reporting channel is
available, do not publish sensitive details; report only that a private contact
path is needed.

## Disclosure boundary

This repository accepts reports about its public code and synthetic examples.
It does not accept or authorize testing against private systems, real
mailboxes, external AI accounts, provider infrastructure, or any production
environment. Never submit real mail, secrets, tokens, message IDs, or personal
data as a reproduction fixture.

The public toolkit has no production connection and ships no mailbox-mutation
adapter. Any downstream mutation adapter, prompt, or rule set is outside this
project's reviewed security boundary.
