"""Launch the sample app with one candidate theme applied as the real Streamlit theme.

Usage:
    uv run python work-tmp/themes/run_theme.py <slug> [--port 8611]
    uv run python work-tmp/themes/run_theme.py --list
    uv run python work-tmp/themes/run_theme.py --all [--base-port 8611]
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
APP = HERE / "sample_app.py"
RUNS_DIR = HERE / "_runs"
DEFAULT_BASE_PORT = 8611


def discover_slugs() -> list[str]:
    return sorted(path.stem for path in HERE.glob("*.toml"))


def prepare_run_dir(slug: str) -> Path:
    """Create ``_runs/<slug>/.streamlit/config.toml`` as a copy of the theme TOML."""
    config_dir = RUNS_DIR / slug / ".streamlit"
    config_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / f"{slug}.toml", config_dir / "config.toml")
    return RUNS_DIR / slug


def build_command(port: int) -> list[str]:
    return [
        "uv",
        "run",
        "--project",
        str(REPO_ROOT),
        "streamlit",
        "run",
        str(APP),
        "--global.developmentMode=false",
        "--server.headless=true",
        f"--server.port={port}",
    ]


def start(slug: str, port: int) -> subprocess.Popen[bytes]:
    run_dir = prepare_run_dir(slug)
    env = {**os.environ, "THEME_SLUG": slug}
    print(f"{slug}: http://localhost:{port}", flush=True)
    return subprocess.Popen(build_command(port), cwd=run_dir, env=env)


def run_all(slugs: list[str], base_port: int) -> int:
    processes = [start(slug, base_port + index) for index, slug in enumerate(slugs)]
    try:
        for process in processes:
            process.wait()
    except KeyboardInterrupt:
        pass
    finally:
        for process in processes:
            process.terminate()
    return 0


def parse_args(slugs: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument(
        "slug", nargs="?", choices=slugs or None, help="theme slug (TOML file stem)"
    )
    parser.add_argument(
        "--port",
        type=int,
        help="port for a single theme (default: base port + theme index)",
    )
    parser.add_argument("--base-port", type=int, default=DEFAULT_BASE_PORT)
    parser.add_argument(
        "--all", action="store_true", help="start every theme, one port each"
    )
    parser.add_argument(
        "--list", action="store_true", help="list themes with their default ports"
    )
    return parser.parse_args()


def main() -> int:
    slugs = discover_slugs()
    args = parse_args(slugs)
    if args.list or not (args.slug or args.all):
        if not slugs:
            print(f"No theme TOML files found in {HERE}")
            return 1
        for index, slug in enumerate(slugs):
            print(f"{slug}\tport {args.base_port + index}")
        return 0
    if args.all:
        return run_all(slugs, args.base_port)
    port = args.port or args.base_port + slugs.index(args.slug)
    try:
        return start(args.slug, port).wait()
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
