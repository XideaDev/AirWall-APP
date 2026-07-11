## What this PR changes
<!-- Which rules / sources / labels change, and why -->

## Source evidence
<!-- Upstream reference or authority for these rules -->

## Intended labels
<!-- decision / category / risk / source labels, from catalog/labels.json -->

## Tests
- [ ] Added or updated at least one positive host-match test in `tests/host-matches.json`
- [ ] Added a negative host-match test if the rule is broad
- [ ] `python3 tools/validate.py` passes locally

## Review class (check one)
- [ ] Safe community addition — narrow rule, low risk
- [ ] Broad community addition — broad suffix or keyword, needs senior review
- [ ] Risk category update — ads / tracking / privacy / malware-like / risky labels
- [ ] Official promotion — community evidence promoted to official (needs official source proof)
- [ ] Infrastructure change — schema, tooling, or CI

> A merged PR is **not** a production release. Rules reach Airwall users only after
> Airwall review, compilation, signing, and staged (canary → beta → stable) publishing.
