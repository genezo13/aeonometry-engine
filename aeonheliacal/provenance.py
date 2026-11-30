"""Provenance: what a result was computed from.

Hashes of the data files and source modules, and the versions of the
libraries, so a hash over a result also fingerprints how it was made.
"""
from __future__ import annotations

import hashlib
import platform
from pathlib import Path

import erfa
import numpy as np

PKG = Path(__file__).parent
DATA = PKG / "data"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def data_hashes(names):
    return {n: sha256_file(DATA / n) for n in sorted(names)}


def code_hash(modules):
    """One SHA-256 over the named package modules, in name order."""
    h = hashlib.sha256()
    for m in sorted(modules):
        h.update(m.encode())
        h.update((PKG / f"{m}.py").read_bytes())
    return h.hexdigest()


def libraries():
    return {"python": platform.python_version(), "pyerfa": erfa.__version__, "numpy": np.__version__}


GYS_DATA = ("zodiac_stars_hyg41.csv", "iau_boundaries_b1875.json")
GYS_CODE = ("boundaries", "catalog", "ephem", "heliacal", "params", "standard", "timescales", "vision")
SEAL_DATA = ("sky_grid_b1875.npz", "iau_boundaries_b1875.json", "dial_stars_hyg41.csv", "zodiac_stars_hyg41.csv")
