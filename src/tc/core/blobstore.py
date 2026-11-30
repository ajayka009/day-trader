"""Blob store for Parquet history (TECH-DESIGN 2, 11; DATA-MODEL 9). A local folder in development;
Google Cloud Storage in production (added with the deployment task)."""

from __future__ import annotations

import os
from pathlib import Path

import polars as pl

from tc.core.errors import StorageError


class LocalBlobStore:
    """Implements the `BlobStore` protocol over a local folder. Writes are atomic (write, then rename)."""

    def __init__(self, root: Path) -> None:
        self._root = root.resolve()

    def _path(self, rel: str) -> Path:
        p = (self._root / rel).resolve()
        if not p.is_relative_to(self._root):
            raise StorageError(f"path escapes the store root: {rel!r}")
        return p

    def read_parquet(self, path: str) -> pl.DataFrame:
        p = self._path(path)
        if not p.exists():
            raise StorageError(f"no such blob: {path}")
        return pl.read_parquet(p)

    def write_parquet(self, path: str, df: pl.DataFrame) -> None:
        p = self._path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_name(p.name + ".tmp")
        df.write_parquet(tmp)
        os.replace(tmp, p)

    def exists(self, path: str) -> bool:
        return self._path(path).exists()
