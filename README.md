# Airwall Open Catalog

Open, community-reviewable rule catalog for [Airwall](https://github.com/XideaDev/AirWall)'s
Air Trust Engine — the destination-intelligence rules that let Airwall label and
explain outbound network connections (e.g. "Community · AI Service · API").

This repository is the **collaboration and review surface**. It is **not** the
production trust root: the Airwall app only ever consumes rule packages that
Airwall has compiled and **signed**, never raw files from here.

## Repository layout

```text
catalog/
  labels.json              # governed label vocabulary (single source of truth)
  official/                # vendor-authoritative rules (Official) — needs source proof
  community/               # community-contributed rules (Community)
  imports/
    shunt-rules/           # upstream Loon import: .lsr rules + mapping + pinned source
tests/
  host-matches.json        # host → expected match type / labels / source file
schemas/
  pinned-source.schema.json
  source-mapping.schema.json
tools/
  validate.py              # self-contained PR validator (Python 3 stdlib, zero deps)
```

## From contribution to your Mac

```
PR ─▶ CI validate ─▶ human review ─▶ merge (≠ release)
   ─▶ Airwall Admin: import → review → compile → sign
   ─▶ staged publish: canary → beta → stable
   ─▶ Airwall app: verify signature → install → label live connections
```

**A merged PR is not a production release.** See [CONTRIBUTING.md](CONTRIBUTING.md).

## Contributing

1. Add or edit rules under `catalog/community/` (or `catalog/imports/<source>/`).
2. Add a positive host-match test in `tests/host-matches.json` (and a negative one if broad).
3. Run `python3 tools/validate.py` — it must pass.
4. Open a PR; CI runs the same validator.

Full guide: [CONTRIBUTING.md](CONTRIBUTING.md).

## License

Code and tooling: [MIT](LICENSE). Rule data contributions are accepted under the
same license unless a file states otherwise.
