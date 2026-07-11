# Contributing to the Airwall Open Catalog

Thank you for helping improve Airwall's destination intelligence. This repository
is the **collaboration and review surface** for the rules that let Airwall label
and explain outbound connections. It is **not** the production trust root — see
[Trust boundary](#trust-boundary).

## How a contribution flows

```
You open a PR  ─▶  CI validates (tools/validate.py)  ─▶  human review
             ─▶  merged into this repo  ─▶  Airwall Admin imports, reviews,
             compiles, signs  ─▶  staged publish (canary → beta → stable)
             ─▶  Airwall app downloads the signed package
```

**A merged PR is not a release.** Merging means "accepted into the open catalog",
not "shipped to users". Rules reach users only after Airwall's signed publish.

## Rule format

Rule files use the Loon-style `.lsr` format: one `TYPE,VALUE` per line, `#` for
comments.

| Type | Example | Status |
| --- | --- | --- |
| `DOMAIN` | `DOMAIN,www.apple.com` | Supported |
| `DOMAIN-SUFFIX` | `DOMAIN-SUFFIX,icloud.com` | Supported (broad single-label suffixes need review) |
| `DOMAIN-KEYWORD` | `DOMAIN-KEYWORD,chatgpt` | Always needs human review |
| `DOMAIN-REGEX` | `DOMAIN-REGEX,^.*apple\.com$` | Not stable-eligible yet — held for review |
| `IP-CIDR` | `IP-CIDR,203.0.113.0/24` | Not stable-eligible yet — held for review |

Domains must be lowercase and well-formed. Duplicate `TYPE,VALUE` pairs are rejected.

## Labels

Every rule is labeled through its source mapping (`mappings.json`). All label
values must come from [`catalog/labels.json`](catalog/labels.json): `decision`,
`category`, `risk`, and `source`. Use `Community` for community submissions;
`Official` requires official source proof.

## What to include in a PR

- The rule entries or source-mapping changes.
- Source evidence (upstream reference or authority).
- Intended labels.
- At least one **positive** host-match test in [`tests/host-matches.json`](tests/host-matches.json).
- At least one **negative** host-match test when the rule is broad.

## Validate locally before pushing

```bash
python3 tools/validate.py
```

The validator checks structure, rule types, domain normalization, duplicates,
label vocabulary, source mappings, and host-match tests. Broad / keyword /
runtime-unsupported rules are reported as `REVIEW` (not failures) — they still
need a human curator before release.

## Review classes

| Class | Needs |
| --- | --- |
| Safe community addition | Narrow rule, low risk |
| Broad community addition | Senior reviewer (broad suffix / keyword) |
| Risk category update | Care on ads / tracking / privacy / malware-like / risky labels |
| Official promotion | Official source proof |
| Infrastructure change | Schema / tooling / CI review |

## Trust boundary

- This repository is a collaboration input, **never a production trust root**.
- The Airwall app **never** trusts a GitHub PR or a raw rule file directly; it only
  consumes packages that Airwall has compiled and **signed**.
- Signing keys are never stored in this repository.
- Rules are declarative data only — never executable logic.
