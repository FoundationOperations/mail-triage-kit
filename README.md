# Mail Triage Kit

Mail Triage Kit is a deterministic, fixture-first reference implementation for
planning mail triage safely. It is a **new public edition** of concepts proven
in an internal tool; the production source remains private. No private code,
rules, prompts, fixtures, account details, operations, or Git history were
copied into this repository.

The safe default is deliberately narrow: read fictional messages, evaluate
first-match rules, and print an action plan with a content-free digest. `scan`
does not mutate a mailbox or write state. The only apply adapter shipped here
writes a local synthetic journal; live mailbox mutation is not implemented.

## Credential-free demo

Python 3.11 through 3.13 is supported.

```console
python -m venv .venv
. .venv/bin/activate
python -m pip install .
mail-triage demo
```

The demo needs no account, network connection, credential, or configuration.
Its identities use IANA-reserved example domains.

To build a deterministic plan from the included fixtures:

```console
mail-triage scan \
  --messages examples/messages.example.json \
  --rules examples/rules.example.yaml \
  --state-dir .mail-triage-state > plan.json
```

## Walkthrough · Read a plan before applying it

The included [rules](examples/rules.example.yaml) match an update and a
receipt in the [fictional inbox](examples/messages.example.json). Inspect
the summary without printing the message references:

```console
$ python -c 'import json; p = json.load(open("plan.json")); print(p["digest"]); print("Mutated:", p["mutated"])'
{'action_counts': {'record-receipt': 1, 'record-update': 1}, 'total_actions': 2}
Mutated: False
```

Each message contributes one proposed action. If the counts surprise you,
inspect the matching rules in order and repeat the scan before confirming
anything. The redirected plan is a local file. The mailbox is unchanged.

The example YAML files intentionally use JSON syntax, which is valid YAML. This
keeps the default installation dependency-free and the examples unambiguous.

## Explicit local apply

An apply without confirmation is rejected and creates no state:

```console
mail-triage apply --plan plan.json --state-dir .mail-triage-state
```

Confirming applies the plan to `actions.json` and advances `state.json` only
after the journal write succeeds:

```console
mail-triage apply \
  --confirm \
  --plan plan.json \
  --state-dir .mail-triage-state
```

Replaying the same plan skips its completed message references. If an action
sink fails, that message is not added to the processed set and its watermark
does not advance. This ordering is the reference pattern for a future,
separately reviewed mutation adapter.

## Architecture and data flow

```mermaid
flowchart LR
    F[Synthetic fixture] --> R[Deterministic rules]
    I[Read-only IMAP adapter] --> R
    R -->|matched| P[Redacted action plan]
    R -->|unmatched and consented| A[Optional AI provider]
    A --> P
    P -->|apply plus confirm| J[Local journal]
    J -->|success only| S[Replay state]
```

In prose: a synthetic fixture or an explicitly configured read-only IMAP
connection supplies messages. Deterministic rules run first. Only unmatched
messages may reach an optional AI provider, and only configured transmitted
fields are sent. Scan output is an action plan containing opaque message
references plus a digest of action counts, not addresses, message IDs, or
bodies. `apply --confirm` writes the local journal, then records replay state
after success.

## Optional IMAP source

Install the IMAP adapter separately:

```console
python -m pip install '.[imap]'
```

`ReadOnlyIMAPSource` selects the folder with `readonly=True`, searches, and
fetches with `BODY.PEEK[]`. It exposes no send, delete, archive, move, label, or
flag mutation method. Pass credentials at runtime from a secret manager or
environment; never put them in an example file or commit them. Use a dedicated
account or app password with the smallest available read-only scope.

## Optional AI classification

AI is absent from the default dependency set. Install the one provider adapter
separately:

```console
python -m pip install '.[ai-anthropic]'
```

AI use requires all of the following:

- `--ai` on the scan;
- a config naming `anthropic`, a model, an action allowlist, and transmitted
  fields; and
- the matching `--consent-provider anthropic` flag.

For example:

```console
mail-triage scan \
  --ai \
  --config examples/config.example.yaml \
  --consent-provider anthropic \
  --messages examples/messages.example.json \
  --rules examples/rules.example.yaml \
  --state-dir .mail-triage-state
```

The supported transmitted fields are `subject`, `sender_domain`, and a
500-character `body_excerpt`. The public example enables only `subject` and
`sender_domain`. The provider also receives the selected model name and action
allowlist as control metadata. Review the provider's current retention,
training, regional, and account terms before consenting. The toolkit supplies
no provider credential and does not log provider requests or responses.

## Threat model and controls

The primary risks are accidental mailbox mutation, duplicate side effects,
credential disclosure, sensitive content leaving the local machine, and
private operational details entering logs or fixtures. Controls include:

- a credential-free demo and reserved-domain fixture validation;
- non-mutating scan behavior and a read-only IMAP surface;
- explicit `--confirm` before the local apply path;
- rules before AI, a separate provider extra, named transmitted fields, and
  explicit provider consent;
- opaque message references in plans;
- success-only state advancement and replay deduplication; and
- a recursive redaction helper for addresses, bodies, credentials, tokens,
  passwords, and message IDs.

These controls do not make arbitrary third-party rules, prompts, providers, or
future mutation adapters safe. Treat those as new security boundaries and
review them independently.

## Least privilege, scope, retention, and redaction

The toolkit has no telemetry. `scan` writes only to standard output. Confirmed
local apply retains the action plan fields and opaque message references under
the chosen state directory until the operator removes that directory. Raw
fixture content is not copied there. The optional IMAP adapter holds
credentials only for the active client call. The optional AI provider receives
only the configured fields; provider-side retention is governed by the
operator's provider agreement.

`redact_for_log` is intended for structured diagnostics. It removes address,
body, credential, password, token, sender, and message-ID fields recursively
and masks addresses embedded in other strings. User-requested synthetic demo
output is data output, not a diagnostic log.

## Authorship and provenance

Eric Diaz defined the publication boundary, reviewed the private tool at the
approved source snapshot, and is responsible for this blank-page public
edition. The internal production tool was developed and operated in a
collaborative, AI-assisted environment; this repository does not claim sole
authorship of its private history. This public implementation and its tests,
examples, and documentation were newly authored with AI assistance and human
review.

IMAPClient and the Anthropic Python SDK remain independently maintained vendor
dependencies and are not copied or vendored here. Their reviewed versions and
license sources are recorded in [dependency notes](DEPENDENCIES.md).

## Status and limitations

This is an alpha reference toolkit, maintained on a best-effort basis. It is
not a hosted service, a production mailbox agent, or a claim of measured
business outcomes. It does not ship live mailbox mutations, HTML-body
normalization, attachment processing, provider retries, or a production secret
store. See [support](SUPPORT.md), [security](SECURITY.md), and
[contributing](CONTRIBUTING.md) before extending those boundaries.

## License

Original code, tests, examples, and documentation in this repository are
available under the [MIT License](LICENSE).
