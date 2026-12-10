#!/usr/bin/env python3
"""Deterministic README header/footer generator and drift checker for Pekodex."""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from pathlib import Path
from typing import Any

HEADER_START = "<!-- pekodex:header:start -->"
HEADER_END = "<!-- pekodex:header:end -->"
FOOTER_START = "<!-- pekodex:footer:start -->"
FOOTER_END = "<!-- pekodex:footer:end -->"

HEADER_RE = re.compile(
    re.escape(HEADER_START) + r".*?" + re.escape(HEADER_END),
    re.DOTALL,
)
FOOTER_RE = re.compile(
    re.escape(FOOTER_START) + r".*?" + re.escape(FOOTER_END),
    re.DOTALL,
)


def load_config(config_path: Path) -> dict[str, Any]:
    with config_path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def render_header(config: dict[str, Any], repo: dict[str, Any]) -> str:
    badges_lines = [
        f'    <a href="{b["href"]}"><img src="{b["src"]}" alt="{b["alt"]}" /></a>'
        for b in repo["badges"]
    ]
    nav_parts = []
    for item in config["repositories"]:
        label = (
            f'<strong>{item["label"]}</strong>'
            if item["id"] == repo["id"]
            else item["label"]
        )
        nav_parts.append(f'<a href="{item["url"]}">{label}</a>')
    nav_html = " ·\n    ".join(nav_parts)

    lines = [
        HEADER_START,
        '<div align="center">',
        f'  <img src="{repo["logo"]}" alt="{repo["title"]}" width="{repo["logoWidth"]}" />',
        "",
        f'  <h1>{repo["title"]}</h1>',
        "",
        f'  <p><strong>{repo["tagline"]}</strong></p>',
        "",
        "  <p>",
        *badges_lines,
        "  </p>",
        "",
        "  <p>",
        f"    {nav_html}",
        "  </p>",
        "</div>",
        HEADER_END,
    ]
    return "\n".join(lines)


def render_footer(config: dict[str, Any]) -> str:
    rows = [
        f'| [`{item["repo"]}`]({item["url"]}) | {item["ecosystemDescription"]} |'
        for item in config["repositories"]
    ]
    lines = [
        FOOTER_START,
        "## Ecosystem",
        "",
        "| Repository | Description |",
        "| --- | --- |",
        *rows,
        "",
        "## License",
        "",
        "MIT — see [`LICENSE`](./LICENSE).",
        "",
        '<div align="center">',
        f'  <sub>{config["footerNote"]}</sub>',
        "</div>",
        FOOTER_END,
    ]
    return "\n".join(lines)


def apply_blocks(content: str, header: str, footer: str) -> str:
    if not HEADER_RE.search(content):
        raise ValueError(
            f"Missing header markers ({HEADER_START} ... {HEADER_END})."
        )
    if not FOOTER_RE.search(content):
        raise ValueError(
            f"Missing footer markers ({FOOTER_START} ... {FOOTER_END})."
        )
    updated = HEADER_RE.sub(lambda _: header, content, count=1)
    updated = FOOTER_RE.sub(lambda _: footer, updated, count=1)
    if not updated.endswith("\n"):
        updated += "\n"
    return updated


def process_repo(
    config: dict[str, Any],
    repo_id: str,
    readme_path: Path,
    write: bool,
) -> bool:
    repos_by_id = {r["id"]: r for r in config["repositories"]}
    if repo_id not in repos_by_id:
        raise ValueError(
            f"Unknown repo id '{repo_id}'. Valid ids: {', '.join(repos_by_id)}"
        )

    if not readme_path.is_file():
        raise FileNotFoundError(f"README not found: {readme_path}")

    original = readme_path.read_text(encoding="utf-8")
    expected = apply_blocks(
        original,
        render_header(config, repos_by_id[repo_id]),
        render_footer(config),
    )

    if original == expected:
        print(f"OK   {repo_id}: {readme_path}")
        return True

    if write:
        readme_path.write_text(expected, encoding="utf-8")
        print(f"SYNC {repo_id}: updated {readme_path}")
        return True

    diff = "".join(
        difflib.unified_diff(
            original.splitlines(keepends=True),
            expected.splitlines(keepends=True),
            fromfile=f"{readme_path} (current)",
            tofile=f"{readme_path} (expected)",
        )
    )
    print(f"DRIFT {repo_id}: {readme_path}\n{diff}", file=sys.stderr)
    return False


def main() -> int:
    spec_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(
        description="Sync or check deterministic Pekodex README headers and footers."
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="Write rendered blocks into README(s).")
    mode.add_argument("--check", action="store_true", help="Exit non-zero if any README has drift.")

    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--all", action="store_true", help="Process all ecosystem repositories.")
    target.add_argument("--repo", help="Single repository id (e.g. spec, sources, go, dart).")

    parser.add_argument(
        "--workspace",
        type=Path,
        default=spec_root.parent,
        help="Parent directory containing sibling repos when using --all.",
    )
    parser.add_argument(
        "--readme",
        type=Path,
        help="Path to README.md when using --repo (default: <workspace>/<repo>/README.md).",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=spec_root / "ecosystem.json",
        help="Path to ecosystem.json.",
    )

    args = parser.parse_args()
    config = load_config(args.config)

    ok = True
    try:
        if args.all:
            for repo in config["repositories"]:
                readme_path = args.workspace / repo["id"] / "README.md"
                if not process_repo(config, repo["id"], readme_path, write=args.write):
                    ok = False
        else:
            readme_path = args.readme or (args.workspace / args.repo / "README.md")
            if not process_repo(config, args.repo, readme_path, write=args.write):
                ok = False
    except (ValueError, FileNotFoundError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
