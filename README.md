# Pekodex Specification (`spec`)

Language-agnostic specification, JSON Schema, and Golden Conformance Suite for the **Pekodex v1** declarative manga scraping engine.

## Structure

- `v1/source.schema.json` — Official JSON Schema (Draft 2020-12) for Pekodex v1 source manifests and shared presets.
- `v1/conformance/` — Language-agnostic Golden Conformance Suite (mocked HTTP exchanges + expected normalized outputs) executed by every runtime implementation to guarantee 100% behavioral parity.
  - `01_json_api_mangaball.json` — JSON API, `delegateTo`, `ensure`, scanlator blacklist, and transforms.
  - `02_html_preset_madara.json` — `extends` preset inheritance and HTML/CSS extraction (`::text`, `::attr(...)`, `::html`).
  - `03_chapter_pagination_mangadex.json` — Multi-page automatic chapter pagination, deduplication, and `@Home` page assembly.
  - `manifests/` — Self-contained reference manifests used by the conformance runner.

## Ecosystem Repositories

- [`pekodex/spec`](https://github.com/pekodex/spec) — Specification & Golden Conformance Suite
- [`pekodex/sources`](https://github.com/pekodex/sources) — Declarative source manifests, theme presets & AI contributor tooling
- [`pekodex/go`](https://github.com/pekodex/go) — Official Go runtime, `pekodex` CLI & MCP server
- [`pekodex/dart`](https://github.com/pekodex/dart) — Official Dart/Flutter runtime

## Running Conformance in a Runtime

Point `PEKODEX_SPEC_DIR` to a local checkout of this repository:

```bash
# Go
PEKODEX_SPEC_DIR=../spec go test -v ./...

# Dart
PEKODEX_SPEC_DIR=../spec dart test test/conformance_suite_test.dart
```

## License

MIT — see [`LICENSE`](./LICENSE).
