"""Build the equal-area sky grid: N points on a Fibonacci sphere in the B1875.0
frame, each tagged with its IAU constellation. The Lattice measures each
constellation's area, extent and horizon placement from these points.

Usage: python scripts/build_sky_grid.py [N]
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from aeonheliacal.boundaries import constellation_b1875

N = int(sys.argv[1]) if len(sys.argv) > 1 else 40000
i = np.arange(N) + 0.5
z = 1 - 2 * i / N
phi = np.pi * (1 + 5 ** 0.5) * i
r = np.sqrt(1 - z * z)
xyz = np.stack([r * np.cos(phi), r * np.sin(phi), z], axis=1)
ra_h = (np.degrees(np.arctan2(xyz[:, 1], xyz[:, 0])) % 360) / 15
dec = np.degrees(np.arcsin(z))
cons = [constellation_b1875(a, d) for a, d in zip(ra_h, dec)]
bad = [k for k, c in enumerate(cons) if c is None or "|" in c]
names = sorted(set(c for c in cons if c and "|" not in c))
idx = np.array([names.index(c) if c in names else -1 for c in cons], dtype=np.int16)
out = Path(__file__).resolve().parents[1] / "aeonheliacal" / "data" / "sky_grid_b1875.npz"
np.savez_compressed(out, xyz=xyz.astype(np.float32), con=idx, names=np.array(names))
print(f"{N} points, {len(names)} constellations, {len(bad)} unassigned -> {out.name}")
