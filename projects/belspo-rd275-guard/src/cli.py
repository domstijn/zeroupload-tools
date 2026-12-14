"""CLI entrypoint for BELSPOGuard."""

from __future__ import annotations

import argparse
from pathlib import Path


def run_audit_file(fixture_path: Path, cache_dir: Path | None = None) -> dict:
    """Execute deterministic Art. 275/3 simulation on a JSON input file."""
    raise NotImplementedError("Stage 3 implementation pending")


def main() -> int:
    raise NotImplementedError("Stage 3 implementation pending")


if __name__ == "__main__":
    raise SystemExit(main())
