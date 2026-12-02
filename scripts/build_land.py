"""Build aeonheliacal/data/land_ne50m.json for the zenith map.

Source: Natural Earth 1:50m land (public domain), as packaged in the npm
module world-atlas 2.0.2 (land-50m.json, TopoJSON, ISC licence).

  npm pack world-atlas@2 && tar xzf world-atlas-2.0.2.tgz
  python scripts/build_land.py package/land-50m.json

Rings are simplified (Douglas-Peucker, 0.06 degrees), tiny islands dropped
(fewer than 4 points after simplification), and written as [lon, lat] pairs in
hundredths of a degree.
"""
import json
import sys as _sys
_sys.setrecursionlimit(100000)
import sys
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parents[1] / "aeonheliacal" / "data" / "land_ne50m.json"
TOL = 0.06


def dp(pts, tol):
    if len(pts) < 3:
        return pts
    a, b = pts[0], pts[-1]
    ab = b - a; n = np.hypot(*ab)
    r = pts - a
    d = np.abs(ab[0] * r[:, 1] - ab[1] * r[:, 0]) / n if n else np.hypot(r[:, 0], r[:, 1])
    i = int(np.argmax(d))
    if d[i] > tol:
        return np.vstack([dp(pts[:i + 1], tol)[:-1], dp(pts[i:], tol)])
    return np.vstack([a, b])


def main(src):
    topo = json.load(open(src))
    sc, tr = topo["transform"]["scale"], topo["transform"]["translate"]
    arcs = []
    for arc in topo["arcs"]:
        q = np.cumsum(np.array(arc, float), axis=0)
        arcs.append(np.column_stack([q[:, 0] * sc[0] + tr[0], q[:, 1] * sc[1] + tr[1]]))
    rings = []
    for geo in topo["objects"]["land"]["geometries"]:
        polys = geo["arcs"] if geo["type"] == "MultiPolygon" else [geo["arcs"]]
        for poly in polys:
            for ring in poly:
                pts = []
                for i in ring:
                    a = arcs[i] if i >= 0 else arcs[~i][::-1]
                    pts.extend(a[1:] if pts else a)
                pts = np.array(pts)
                s = dp(pts, TOL)
                if len(s) >= 4:
                    rings.append(np.round(s * 100).astype(int).ravel().tolist())
    OUT.write_text(json.dumps({"source": "Natural Earth 1:50m land (public domain), via world-atlas 2.0.2",
                               "units": "hundredths of a degree, [lon, lat] pairs", "rings": rings},
                              separators=(",", ":")))
    print(OUT, len(rings), "rings", sum(len(r) // 2 for r in rings), "points", OUT.stat().st_size, "bytes")


if __name__ == "__main__":
    main(sys.argv[1])
