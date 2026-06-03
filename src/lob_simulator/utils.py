"""Utility helpers for scripts and experiments."""

from __future__ import annotations

from pathlib import Path


def ensure_output_dirs(root: Path | str = ".") -> tuple[Path, Path]:
    """Create and return figures and tables output directories."""
    root_path = Path(root)
    figures = root_path / "outputs" / "figures"
    tables = root_path / "outputs" / "tables"
    figures.mkdir(parents=True, exist_ok=True)
    tables.mkdir(parents=True, exist_ok=True)
    return figures, tables
