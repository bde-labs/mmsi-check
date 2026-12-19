Classify one saved nine-digit maritime identity by its ITU-R M.585-10 prefix.

[![Checks](https://github.com/bde-labs/mmsi-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/mmsi-check/actions/workflows/checks.yml)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)
![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen)
![MIT](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

Run from the repository with Python, or install using uvx or pipx:

```sh
uvx --from git+https://github.com/bde-labs/mmsi-check mmsi-check samples/clean.txt
pipx install git+https://github.com/bde-labs/mmsi-check
python3 -B -m mmsi_check samples/clean.txt
```

The sample command prints:

```text
mmsi all-coast 009990000
```

## What it checks

The checker reads one file containing nine ASCII digits and an optional final LF. It reports the class selected by the ITU-R M.585-10 prefix rules.

## Scope and non-goals

It works offline and does not look up a registry or validate a MID. It does not parse the twelve-character MPP form or implement Annex 3.

## Contributing

Issues, fixtures, and pull requests are welcome. Run `bash check` before submitting changes.
