#!/usr/bin/env python3
"""Pekodex cross-repo CI parity verifier, pre-push guard, and GitHub Actions watcher.

Mirrors the exact checks run by GitHub Actions across peko/spec, peko/sources,
peko/dart, and peko/go, prevents cross-repo push races (pushing dart/go before
spec/sources), installs git pre-push hooks, and verifies remote GitHub Actions
runs after push.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import stat
import subprocess
import sys
import time
from pathlib import Path

SPEC_DIR = Path(__file__).resolve().parent.parent
WORKSPACE_ROOT = SPEC_DIR.parent
ALL_REPOS = ("spec", "sources", "dart", "go")
GITHUB_REPOS = {
    "spec": "pekodex/spec",
    "sources": "pekodex/sources",
    "dart": "pekodex/dart",
    "go": "pekodex/go",
}


def run_cmd(
    cmd: list[str],
    *,
    cwd: Path,
    env: dict[str, str] | None = None,
    capture: bool = False,
) -> subprocess.CompletedProcess[str]:
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    print(f"  $ {' '.join(cmd)}", flush=True)
    return subprocess.run(
        cmd,
        cwd=str(cwd),
        env=merged_env,
        text=True,
        capture_output=capture,
    )


def ensure_ok(cmd: list[str], *, cwd: Path, env: dict[str, str] | None = None) -> None:
    res = run_cmd(cmd, cwd=cwd, env=env)
    if res.returncode != 0:
        raise RuntimeError(f"Command failed (exit {res.returncode}): {' '.join(cmd)}")


def unpushed_commit_count(repo_dir: Path) -> int | None:
    if not (repo_dir / ".git").exists():
        return None
    res = subprocess.run(
        ["git", "rev-list", "--count", "@{u}..HEAD"],
        cwd=str(repo_dir),
        text=True,
        capture_output=True,
    )
    if res.returncode != 0:
        return None
    try:
        return int(res.stdout.strip())
    except ValueError:
        return None


def check_upstream_deps_pushed(repo: str) -> None:
    """Prevent pushing dart/go while spec or sources has unpushed commits.

    GitHub Actions for dart and go check out pekodex/spec and pekodex/sources
    from origin/main. Pushing dart or go before spec/sources causes CI to test
    against stale spec/sources contracts.
    """
    if repo not in ("dart", "go"):
        return

    blocking: list[str] = []
    for dep in ("spec", "sources"):
        dep_dir = WORKSPACE_ROOT / dep
        ahead = unpushed_commit_count(dep_dir)
        if ahead and ahead > 0:
            blocking.append(f"peko/{dep} ({ahead} unpushed commit(s))")

    if blocking:
        raise RuntimeError(
            f"Blocked push for peko/{repo}: dependent repo(s) have unpushed commits: "
            f"{', '.join(blocking)}. Push spec/sources first so GitHub Actions checks out the updated contract."
        )


def validate_json_file(path: Path) -> None:
    if not path.exists():
        raise RuntimeError(f"Expected JSON file not found: {path}")
    with path.open("r", encoding="utf-8") as fh:
        json.load(fh)
    print(f"  ✓ Valid JSON: {path.relative_to(WORKSPACE_ROOT)}", flush=True)


def verify_spec() -> None:
    print("\n==> Verifying peko/spec (Spec CI parity)", flush=True)
    validate_json_file(SPEC_DIR / "ecosystem.json")
    validate_json_file(SPEC_DIR / "v1" / "source.schema.json")
    validate_json_file(SPEC_DIR / "v1" / "client_contract.json")
    ensure_ok(
        [
            sys.executable,
            "scripts/sync_readmes.py",
            "--check",
            "--repo",
            "spec",
            "--readme",
            "README.md",
        ],
        cwd=SPEC_DIR,
    )


def verify_sources() -> None:
    sources_dir = WORKSPACE_ROOT / "sources"
    if not sources_dir.exists():
        print("\n==> Skipping peko/sources (directory not present)", flush=True)
        return
    print("\n==> Verifying peko/sources", flush=True)
    for json_file in sorted(sources_dir.glob("*.json")):
        validate_json_file(json_file)
    readme = sources_dir / "README.md"
    if readme.exists():
        ensure_ok(
            [
                sys.executable,
                str(SPEC_DIR / "scripts" / "sync_readmes.py"),
                "--check",
                "--repo",
                "sources",
                "--readme",
                str(readme),
            ],
            cwd=WORKSPACE_ROOT,
        )


def verify_dart(check_remote_sync: bool) -> None:
    dart_dir = WORKSPACE_ROOT / "dart"
    if not dart_dir.exists():
        raise RuntimeError(f"peko/dart not found at {dart_dir}")
    print("\n==> Verifying peko/dart (Dart CI parity)", flush=True)
    if check_remote_sync:
        check_upstream_deps_pushed("dart")

    ensure_ok(
        [
            sys.executable,
            str(SPEC_DIR / "scripts" / "sync_readmes.py"),
            "--check",
            "--repo",
            "dart",
            "--readme",
            str(dart_dir / "README.md"),
        ],
        cwd=WORKSPACE_ROOT,
    )
    ci_env = {
        "PEKODEX_SPEC_DIR": str(SPEC_DIR),
        "PEKODEX_SOURCES_DIR": str(WORKSPACE_ROOT / "sources"),
    }
    ensure_ok(["dart", "pub", "get"], cwd=dart_dir, env=ci_env)
    ensure_ok(["dart", "analyze"], cwd=dart_dir, env=ci_env)
    ensure_ok(["dart", "test", "--exclude-tags", "live"], cwd=dart_dir, env=ci_env)
    if shutil.which("steward"):
        ensure_ok(["steward", "check", "dart", "--severity", "gate"], cwd=dart_dir, env=ci_env)


def verify_go(check_remote_sync: bool) -> None:
    go_dir = WORKSPACE_ROOT / "go"
    if not go_dir.exists():
        raise RuntimeError(f"peko/go not found at {go_dir}")
    print("\n==> Verifying peko/go (Go CI parity)", flush=True)
    if check_remote_sync:
        check_upstream_deps_pushed("go")

    ensure_ok(
        [
            sys.executable,
            str(SPEC_DIR / "scripts" / "sync_readmes.py"),
            "--check",
            "--repo",
            "go",
            "--readme",
            str(go_dir / "README.md"),
        ],
        cwd=WORKSPACE_ROOT,
    )
    ci_env = {
        "PEKODEX_SPEC_DIR": str(SPEC_DIR),
        "PEKODEX_SOURCES_DIR": str(WORKSPACE_ROOT / "sources"),
    }
    ensure_ok(["go", "vet", "./..."], cwd=go_dir, env=ci_env)
    ensure_ok(["go", "test", "-race", "-count=1", "./..."], cwd=go_dir, env=ci_env)

    tmp_bin = go_dir / ".pekodex-ci-build-check"
    try:
        ensure_ok(["go", "build", "-o", str(tmp_bin), "./cmd/pekodex"], cwd=go_dir, env=ci_env)
    finally:
        if tmp_bin.exists():
            tmp_bin.unlink()

    if shutil.which("steward"):
        ensure_ok(["steward", "check", "backend", "--severity", "gate"], cwd=go_dir, env=ci_env)


def watch_github_ci(repos: list[str], timeout_seconds: int = 300) -> None:
    if not shutil.which("gh"):
        raise RuntimeError("GitHub CLI ('gh') is required for --watch-ci.")

    for repo in repos:
        repo_dir = WORKSPACE_ROOT / repo
        gh_repo = GITHUB_REPOS[repo]
        sha_res = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(repo_dir),
            text=True,
            capture_output=True,
            check=True,
        )
        head_sha = sha_res.stdout.strip()
        print(f"\n==> Watching GitHub Actions CI for {gh_repo} ({head_sha[:7]})", flush=True)

        deadline = time.time() + timeout_seconds
        run_id: str | None = None
        while time.time() < deadline:
            list_res = subprocess.run(
                [
                    "gh",
                    "run",
                    "list",
                    "-R",
                    gh_repo,
                    "--commit",
                    head_sha,
                    "--json",
                    "databaseId,status,conclusion",
                    "-L",
                    "1",
                ],
                text=True,
                capture_output=True,
            )
            if list_res.returncode == 0 and list_res.stdout.strip():
                runs = json.loads(list_res.stdout)
                if runs:
                    run_id = str(runs[0]["databaseId"])
                    status = runs[0].get("status")
                    conclusion = runs[0].get("conclusion")
                    if status == "completed":
                        if conclusion == "success":
                            print(f"  ✓ {gh_repo} CI passed (run {run_id})", flush=True)
                            break
                        subprocess.run(
                            ["gh", "run", "view", run_id, "-R", gh_repo, "--log-failed"]
                        )
                        raise RuntimeError(
                            f"{gh_repo} CI failed (run {run_id}, conclusion={conclusion})"
                        )
                    break
            time.sleep(3)

        if run_id is None:
            raise RuntimeError(f"No GitHub Actions run found for {gh_repo} @ {head_sha[:7]}")

        # Watch if not already completed
        watch_res = subprocess.run(
            ["gh", "run", "watch", run_id, "-R", gh_repo, "--exit-status"]
        )
        if watch_res.returncode != 0:
            subprocess.run(["gh", "run", "view", run_id, "-R", gh_repo, "--log-failed"])
            raise RuntimeError(f"{gh_repo} CI failed (run {run_id})")
        print(f"  ✓ {gh_repo} CI passed (run {run_id})", flush=True)


def install_hooks(repos: list[str]) -> None:
    script_path = Path(__file__).resolve()
    for repo in repos:
        repo_dir = WORKSPACE_ROOT / repo
        hooks_dir = repo_dir / ".git" / "hooks"
        if not hooks_dir.exists():
            print(f"  - Skipping peko/{repo} (.git/hooks not found)", flush=True)
            continue
        hook_path = hooks_dir / "pre-push"
        hook_body = f"""#!/usr/bin/env bash
set -euo pipefail

if [ "${{PEKODEX_SKIP_PRE_PUSH:-0}}" = "1" ]; then
  echo "[pekodex pre-push] Skipped via PEKODEX_SKIP_PRE_PUSH=1"
  exit 0
fi

python3 "{script_path}" --repo "{repo}" --pre-push
"""
        hook_path.write_text(hook_body, encoding="utf-8")
        hook_path.chmod(hook_path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        print(f"  ✓ Installed pre-push hook in {hook_path}", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify Pekodex CI parity locally before pushing and watch GitHub Actions after pushing."
    )
    parser.add_argument(
        "--repo",
        choices=ALL_REPOS,
        action="append",
        help="Target repo(s) to verify (can be repeated).",
    )
    parser.add_argument("--all", action="store_true", help="Verify all Pekodex repos in order.")
    parser.add_argument(
        "--pre-push",
        action="store_true",
        help="Run local CI parity checks and block dart/go pushes if spec/sources has unpushed commits.",
    )
    parser.add_argument(
        "--install-hooks",
        action="store_true",
        help="Install git pre-push hooks in the target repo(s).",
    )
    parser.add_argument(
        "--watch-ci",
        action="store_true",
        help="Watch GitHub Actions CI for the current HEAD commit of the target repo(s).",
    )
    args = parser.parse_args()

    repos = list(ALL_REPOS) if args.all or not args.repo else args.repo

    try:
        if args.install_hooks:
            install_hooks(repos)
            return 0

        if args.watch_ci:
            watch_github_ci(repos)
            return 0

        for repo in repos:
            if repo == "spec":
                verify_spec()
            elif repo == "sources":
                verify_sources()
            elif repo == "dart":
                verify_dart(check_remote_sync=args.pre_push)
            elif repo == "go":
                verify_go(check_remote_sync=args.pre_push)

        print("\n✅ All Pekodex CI parity checks passed!", flush=True)
        return 0
    except Exception as exc:
        print(f"\n❌ {exc}", file=sys.stderr, flush=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
