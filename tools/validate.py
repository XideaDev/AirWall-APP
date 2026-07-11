#!/usr/bin/env python3
"""Airwall Open Catalog validator.

Self-contained (Python 3 standard library only) so it runs on any CI runner
without dependencies, and without needing the private Airwall Swift toolchain.

It gates community pull requests on the checks that can be verified from the
catalog data alone: structure, rule types, domain normalization, duplicates,
label vocabulary, source mappings, and host-match tests. Broad, keyword, and
runtime-unsupported rules are surfaced as REVIEW items (not failures) because
they still require a human curator before release, per the governance design.

Full package-preview compilation against the real matcher happens in the
Admin backend after merge, not here. A merged PR is never a production release.
"""

import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

KNOWN_TYPES = {"DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD", "DOMAIN-REGEX", "IP-CIDR"}
# Types the runtime can index today. Others are allowed in source but must not
# silently reach a stable package; they are flagged for review.
STABLE_SUPPORTED = {"DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD"}
MATCH_TYPE_NAME = {"DOMAIN": "domain", "DOMAIN-SUFFIX": "domainSuffix", "DOMAIN-KEYWORD": "domainKeyword"}
DOMAIN_RE = re.compile(r"^([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)*$")
SOURCE_KINDS = {"official", "community", "upstreamImport", "local"}
REQUIRED_SOURCE_FIELDS = ["id", "name", "kind", "url", "branch", "pinnedCommit", "enabled", "licenseGrant"]
REQUIRED_MAPPING_FIELDS = [
    "sourceID", "path", "enabled", "defaultDecisionLabel", "defaultCategoryLabels",
    "defaultRiskLabels", "defaultSourceLabels", "confidence", "importPolicy", "reviewPolicy",
]

errors = []
reviews = []


def err(msg):
    errors.append(msg)


def review(msg):
    reviews.append(msg)


def load_json(path):
    try:
        return json.loads(path.read_text())
    except FileNotFoundError:
        err(f"{path.relative_to(REPO_ROOT)}: missing required file")
    except json.JSONDecodeError as e:
        err(f"{path.relative_to(REPO_ROOT)}: invalid JSON ({e})")
    return None


def parse_lsr(path):
    """Return list of (rule_type, value, line_number). Records parse errors."""
    rules = []
    for i, raw in enumerate(path.read_text().splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "," not in line:
            err(f"{path.relative_to(REPO_ROOT)}:{i}: not `TYPE,VALUE`: {line!r}")
            continue
        rule_type, value = (p.strip() for p in line.split(",", 1))
        rules.append((rule_type, value, i))
    return rules


def check_rule(rule_type, value, where):
    if rule_type not in KNOWN_TYPES:
        err(f"{where}: unknown rule type {rule_type!r} (known: {', '.join(sorted(KNOWN_TYPES))})")
        return
    if not value:
        err(f"{where}: empty value for {rule_type}")
        return
    if rule_type in ("DOMAIN", "DOMAIN-SUFFIX"):
        if value != value.lower():
            err(f"{where}: domain must be lowercase: {value!r}")
        elif not DOMAIN_RE.match(value):
            err(f"{where}: not a valid domain: {value!r}")
        if rule_type == "DOMAIN-SUFFIX" and "." not in value:
            review(f"{where}: broad single-label suffix {value!r} — needs human review")
    if rule_type == "DOMAIN-KEYWORD":
        if value != value.lower() or " " in value:
            err(f"{where}: keyword must be lowercase and space-free: {value!r}")
        review(f"{where}: DOMAIN-KEYWORD {value!r} — keyword rules always need human review")
    if rule_type not in STABLE_SUPPORTED:
        review(f"{where}: {rule_type} is not stable-eligible yet — review/hold, not auto-published")


def match_host(host, rules):
    """Most-specific match: exact DOMAIN > longest DOMAIN-SUFFIX > DOMAIN-KEYWORD."""
    best = None  # (specificity, length, rule)
    for rule_type, value, file, _ in rules:
        hit, spec = False, 0
        if rule_type == "DOMAIN" and host == value:
            hit, spec = True, 3
        elif rule_type == "DOMAIN-SUFFIX" and (host == value or host.endswith("." + value)):
            hit, spec = True, 2
        elif rule_type == "DOMAIN-KEYWORD" and value in host:
            hit, spec = True, 1
        if hit:
            key = (spec, len(value))
            if best is None or key > best[0]:
                best = (key, (rule_type, value, file))
    return best[1] if best else None


def main():
    labels = load_json(REPO_ROOT / "catalog" / "labels.json") or {}
    label_sets = {k: set(v) for k, v in labels.items()}

    def check_labels(kind, values, where):
        allowed = label_sets.get(kind, set())
        for v in values:
            if v not in allowed:
                err(f"{where}: {kind} label {v!r} not in catalog/labels.json vocabulary")

    all_rules = []          # (type, value, file_name, source_dir_name)
    file_to_mapping = {}    # file_name -> mapping dict
    seen = {}               # (type, value) -> where (duplicate detection)

    import_root = REPO_ROOT / "catalog" / "imports"
    source_dirs = sorted(p for p in import_root.glob("*") if p.is_dir()) if import_root.is_dir() else []
    if not source_dirs:
        err("catalog/imports/: no source directories found")

    for sdir in source_dirs:
        rel = sdir.relative_to(REPO_ROOT)
        src = load_json(sdir / "pinned-source.json")
        if src is not None:
            for f in REQUIRED_SOURCE_FIELDS:
                if f not in src:
                    err(f"{rel}/pinned-source.json: missing field {f!r}")
            if src.get("kind") not in SOURCE_KINDS:
                err(f"{rel}/pinned-source.json: kind {src.get('kind')!r} not in {sorted(SOURCE_KINDS)}")

        mappings = load_json(sdir / "mappings.json")
        if mappings is None:
            continue
        if not isinstance(mappings, list):
            err(f"{rel}/mappings.json: must be a JSON array")
            continue

        for m in mappings:
            where = f"{rel}/mappings.json"
            for f in REQUIRED_MAPPING_FIELDS:
                if f not in m:
                    err(f"{where}: mapping missing field {f!r}")
            check_labels("decision", [m.get("defaultDecisionLabel", "")], where)
            check_labels("category", m.get("defaultCategoryLabels", []), where)
            check_labels("risk", m.get("defaultRiskLabels", []), where)
            check_labels("source", m.get("defaultSourceLabels", []), where)

            rule_file = sdir / m.get("path", "")
            if not rule_file.is_file():
                err(f"{where}: path {m.get('path')!r} does not exist")
                continue
            file_to_mapping[m["path"]] = m

            for rule_type, value, ln in parse_lsr(rule_file):
                loc = f"{rule_file.relative_to(REPO_ROOT)}:{ln}"
                check_rule(rule_type, value, loc)
                key = (rule_type, value)
                if key in seen:
                    err(f"{loc}: duplicate rule {rule_type},{value} (also {seen[key]})")
                else:
                    seen[key] = loc
                    all_rules.append((rule_type, value, m["path"], sdir.name))

    # Host-match tests
    tests = load_json(REPO_ROOT / "tests" / "host-matches.json")
    if isinstance(tests, list):
        for t in tests:
            host = t.get("host", "")
            hit = match_host(host, all_rules)
            if hit is None:
                err(f"host-match test: {host!r} matched no rule (expected {t.get('expectedMatchType')})")
                continue
            rule_type, value, file_name = hit
            got_type = MATCH_TYPE_NAME.get(rule_type, rule_type)
            if got_type != t.get("expectedMatchType"):
                err(f"host-match test: {host!r} -> {got_type} but expected {t.get('expectedMatchType')}")
            if file_name != t.get("expectedSourceFile"):
                err(f"host-match test: {host!r} matched {file_name} but expected {t.get('expectedSourceFile')}")
            m = file_to_mapping.get(file_name, {})
            effective = [m.get("defaultDecisionLabel")] + list(m.get("defaultCategoryLabels", []))
            if "expectedLabels" in t and effective != t["expectedLabels"]:
                err(f"host-match test: {host!r} labels {effective} != expected {t['expectedLabels']}")

    print(f"Airwall Open Catalog validator — {len(all_rules)} rules across {len(source_dirs)} source(s)")
    for r in reviews:
        print(f"  REVIEW: {r}")
    if errors:
        print(f"\n{len(errors)} error(s):")
        for e in errors:
            print(f"  ERROR: {e}")
        print("\nFAILED")
        return 1
    print(f"\n{len(reviews)} item(s) flagged for human review; 0 errors. PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
