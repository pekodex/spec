<!-- pekodex:header:start -->
<div align="center">
  <img src="assets/logo.png" alt="Pekodex Specification" width="140" />

  <h1>Pekodex Specification</h1>

  <p><strong>Language-agnostic specification, JSON Schema, and Golden Conformance Suite for the Pekodex v1 declarative manga scraping engine.</strong></p>

  <p>
    <a href="https://github.com/pekodex/spec/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/pekodex/spec/ci.yml?branch=main&style=flat-square&label=CI" alt="CI" /></a>
    <a href="./v1/source.schema.json"><img src="https://img.shields.io/badge/JSON%20Schema-Draft%202020--12-334155?style=flat-square" alt="JSON Schema Draft 2020-12" /></a>
    <a href="https://github.com/pekodex/spec"><img src="https://img.shields.io/badge/Pekodex-v1-2EA44F?style=flat-square" alt="Pekodex v1" /></a>
    <a href="./LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue?style=flat-square" alt="MIT License" /></a>
  </p>

  <p>
    <a href="https://github.com/pekodex/spec"><strong>Spec</strong></a> ·
    <a href="https://github.com/pekodex/sources">Sources</a> ·
    <a href="https://github.com/pekodex/go">Go</a> ·
    <a href="https://github.com/pekodex/dart">Dart</a>
  </p>
</div>
<!-- pekodex:header:end -->

## Structure

- `v1/source.schema.json` — Official JSON Schema (Draft 2020-12) for Pekodex v1 source manifests and shared presets.
- `v1/conformance/` — Language-agnostic Golden Conformance Suite (mocked HTTP exchanges + expected normalized outputs) executed by every runtime implementation to guarantee 100% behavioral parity.
  - `01_json_api_mangaball.json` — JSON API, `delegateTo`, `ensure`, scanlator blacklist, and transforms.
  - `02_html_preset_madara.json` — `extends` preset inheritance and HTML/CSS extraction (`::text`, `::attr(...)`, `::html`).
  - `03_chapter_pagination_mangadex.json` — Multi-page automatic chapter pagination, deduplication, and `@Home` page assembly.
  - `manifests/` — Self-contained reference manifests used by the conformance runner.
- `ecosystem.json` & `scripts/sync_readmes.py` — Single source of truth and deterministic generator/drift checker for README headers and footers across all Pekodex repositories.

## Running Conformance in a Runtime

Point `PEKODEX_SPEC_DIR` to a local checkout of this repository:

```bash
# Go
PEKODEX_SPEC_DIR=../spec go test -v ./...

# Dart
PEKODEX_SPEC_DIR=../spec dart test test/conformance_suite_test.dart
```

## Syncing Ecosystem READMEs

```bash
# Regenerate headers and footers across all sibling repositories
python3 scripts/sync_readmes.py --write --all

# Verify zero drift (used in CI)
python3 scripts/sync_readmes.py --check --all
```

<!-- pekodex:footer:start -->
## Ecosystem

| Repository | Description |
| --- | --- |
| [`pekodex/spec`](https://github.com/pekodex/spec) | Language-agnostic specification, JSON Schema & Golden Conformance Suite |
| [`pekodex/sources`](https://github.com/pekodex/sources) | Official catalog of declarative source manifests, presets & AI tooling |
| [`pekodex/go`](https://github.com/pekodex/go) | Official Go runtime, single-binary `pekodex` CLI & MCP server |
| [`pekodex/dart`](https://github.com/pekodex/dart) | Official pure-Dart runtime, `peko` CLI & MCP server for Flutter and Dart |

## License

MIT — see [`LICENSE`](./LICENSE).

<div align="center">
  <sub>Part of the <a href="https://github.com/pekodex"><strong>Pekodex</strong></a> ecosystem · Built for Kiwi Mangá</sub>
</div>
<!-- pekodex:footer:end -->
