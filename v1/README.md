# Pekodex v1 Golden Conformance Suite

Language-agnostic golden test fixtures for verifying behavioral parity across **Dart**, **Go**, and **Python** implementations of the Pekodex v1 scraping engine.

## Fixture Schema

Each `*.json` file in this directory defines a self-contained test scenario:

- `name` (`string`): Scenario title.
- `manifestPath` (`string`, optional): Path to an existing manifest relative to the repo root.
- `manifest` (`object`, optional): Inline manifest JSON (can declare `"extends"`).
- `presets` (`map<string, string>`, optional): Map of preset reference keys to file paths relative to the repo root.
- `language` (`string`, optional): Default language for the source instance.
- `mocks` (`array`): Ordered mock HTTP responses matched by `method` + `urlContains` (and optional `bodyContains`). `body` may be a string (HTML/text) or a JSON value (serialized by the runner).
- `calls` (`array`): Sequential operations (`popular`, `latest`, `search`, `details`, `chapters`, `pages`) with `input` parameters and `expect` assertions on the normalized output.

## Running in Dart

```bash
dart test test/conformance_suite_test.dart
```

Future `peko/go` and `peko/python` runtimes must pass 100% of the fixtures in this directory without modification.
