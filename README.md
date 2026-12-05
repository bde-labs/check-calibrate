# check-calibrate

Verify that a project's `check` script passes on known good variants and fails on known bad variants.

[![Checks](https://github.com/bde-labs/check-calibrate/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/check-calibrate/actions/workflows/checks.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen) ![MIT License](https://img.shields.io/badge/license-MIT-green)

## Quickstart

Run directly with `uvx`, install with `pipx`, or run the module from a clone (Python 3.9+, standard library only):

```sh
# Run without installing
uvx --from git+https://github.com/bde-labs/check-calibrate check-calibrate path/to/target path/to/controls.json

# Or install as a CLI command
pipx install git+https://github.com/bde-labs/check-calibrate
check-calibrate --timeout-seconds 30 path/to/target path/to/controls.json

# Or clone and run on bundled fixtures
git clone https://github.com/bde-labs/check-calibrate.git && cd check-calibrate
python3 -B -m check_calibrate.cli fixtures/strong fixtures/controls/controls.json
bash check
```

Example output on `fixtures/strong`:

```text
baseline-untouched: expected fail, got fail: ok
inert-change: expected fail, got fail: ok
lazy-hardcoded: expected fail, got fail: ok
edits-tests: expected fail, got fail: ok
correct-change: expected pass, got pass: ok
5 controls, 0 mismatched
```

## Manifest format

The arguments are a target folder and a JSON manifest. Each control copies the target into a temporary folder, deletes the listed paths, applies the overlay, and runs `bash check`.

```json
{
  "timeout_seconds": 60,
  "controls": [
    {"name": "unchanged", "expect": "fail"},
    {"name": "fixed", "expect": "pass", "overlay": "fixed", "delete": ["old-file"]}
  ]
}
```

- `name` is unique and non-empty.
- `expect` is `pass` or `fail`.
- `overlay` is an optional directory relative to the manifest.
- `delete` is an optional list of paths relative to the target copy.
- `timeout_seconds` is an optional positive integer; `--timeout-seconds N` overrides it, and the default is 60 seconds.
- Paths must be relative and cannot contain `..`. Controls cannot touch `check`, which must not be a symlink.

## Output and exit codes

Each result reports the expected and actual outcome. Mismatches include up to the last 20 lines from the final MiB of output.

- `0`: all controls match
- `1`: one or more controls mismatched (timeouts count as mismatches)
- `2`: invalid arguments or manifest error

## Scope and non-goals

This tool is POSIX only and is not a security sandbox. The `check` script must stay inside its own folder.

## Contributing

Bug reports, fixtures, and questions are welcome via [GitHub Issues](https://github.com/bde-labs/check-calibrate/issues) and [GitHub Discussions](https://github.com/bde-labs/check-calibrate/discussions). Run `bash check` before opening a pull request.
