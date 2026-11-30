"""Compute the Great Year Standard v0.1 events and write the results.

Usage: python scripts/run_standard.py [out_dir] [n_samples]
"""
import csv
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import warnings
warnings.filterwarnings("ignore")

from aeonheliacal.params import RunConfig, Model, manifest
from aeonheliacal.provenance import GYS_CODE, GYS_DATA, code_hash, data_hashes, libraries, sha256_file
from aeonheliacal.standard import (arrival_year, dawn_year, pisces_cache, arc_of_visibility,
                                   sample_configs, MC_PRIORS, REF_VMAG, REF_BV)

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "results")
N = int(sys.argv[2]) if len(sys.argv) > 2 else 100
LATS = list(range(-60, 61, 5))
Y0, Y1 = -500, 2600
OUT.mkdir(parents=True, exist_ok=True)


def _mc_job(args):
    lat, cfgs = args
    cache = pisces_cache(cfgs[0])
    years = []
    for c in cfgs:
        cache.cfg = c
        d = dawn_year(lat, c, cache, Y0, Y1)
        years.append(d.year if d.status == "ok" else None)
    return lat, years


def main():
    t0 = time.time()
    base = RunConfig()

    arr = arrival_year(base)
    arr_v = arrival_year(RunConfig(model=Model(precession="vondrak2011")))

    cache = pisces_cache(base)
    std_rows = []
    for lat in LATS:
        d = dawn_year(lat, base, cache, Y0, Y1, scan_step=25)
        arc = arc_of_visibility(lat, 2000, base)
        std_rows.append({"lat": lat, "dawn_year": d.year, "status": d.status,
                         "last_pisces_star": d.last_star, "single_transition": d.monotonic,
                         "arc_of_visibility_2000_deg": None if arc is None else round(arc, 2)})
        print(f"lat {lat:+3d}  dawn {d.year}  {d.status}  {d.last_star}  arc {arc}", flush=True)

    # sensitivity: only Pisces stars V <= 4.0
    bright = RunConfig(model=Model(star_mag_limit=4.0))
    cache_b = pisces_cache(bright)
    for row in std_rows:
        d = dawn_year(row["lat"], bright, cache_b, Y0, Y1)
        row["dawn_year_V_le_4"] = d.year
        row["last_star_V_le_4"] = d.last_star

    # Monte Carlo over sky and observer
    cfgs = sample_configs(base, N)
    with Pool(2) as pool:
        mc = dict(pool.map(_mc_job, [(lat, cfgs) for lat in LATS]))
    for row in std_rows:
        ys = [y for y in mc[row["lat"]] if y is not None]
        row["mc_defined_fraction"] = round(len(ys) / N, 3)
        if ys:
            p5, p50, p95 = np.percentile(ys, [5, 50, 95])
            row.update(mc_p05=int(round(p5)), mc_median=int(round(p50)), mc_p95=int(round(p95)))
        else:
            row.update(mc_p05=None, mc_median=None, mc_p95=None)

    fields = list(std_rows[0].keys())
    with open(OUT / "dawn_by_latitude.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(std_rows)

    man = manifest(base, {
        "events": {"arrival_year_iau2006": round(arr, 2), "arrival_year_vondrak2011": round(arr_v, 2)},
        "dawn_definition": "first year in which no Pisces star (IAU, V<=6.0) is visible to the "
                           "standard observer on the March-equinox morning",
        "reference_star_for_arc": {"V": REF_VMAG, "B-V": REF_BV},
        "window_years": [Y0, Y1], "latitudes": LATS,
        "monte_carlo": {"samples": N, "seed": 20260320, "priors": MC_PRIORS},
        "provenance": {"manifest_version": 2, "data_sha256": data_hashes(GYS_DATA),
                       "code_sha256": code_hash(GYS_CODE), "libraries": libraries(),
                       "outputs_sha256": {"dawn_by_latitude.csv": sha256_file(OUT / "dawn_by_latitude.csv")}},
    })
    man["runtime_s"] = round(time.time() - t0, 1)       # outside the hash
    json.dump(man, open(OUT / "manifest.json", "w"), indent=2, default=list)
    print("arrival", arr, arr_v, "manifest", man["sha256"], "time", round(time.time() - t0, 1))
    plot(std_rows, arr, man["sha256"])


def plot(rows, arrival, sha):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ink, ink2, grid, blue = "#191919", "#666666", "#e5e5e5", "#257de0"
    lat = np.array([r["lat"] for r in rows])
    med = np.array([np.nan if r["mc_median"] is None else r["mc_median"] for r in rows], float)
    lo = np.array([np.nan if r["mc_p05"] is None else r["mc_p05"] for r in rows], float)
    hi = np.array([np.nan if r["mc_p95"] is None else r["mc_p95"] for r in rows], float)
    std = np.array([np.nan if r["dawn_year"] is None else r["dawn_year"] for r in rows], float)
    full = np.array([r["mc_defined_fraction"] >= 0.95 for r in rows])     # window does not truncate the spread
    med[~full] = lo[~full] = hi[~full] = np.nan

    fig, ax = plt.subplots(figsize=(9, 5.6), dpi=160)
    ax.fill_betweenx(lat, lo, hi, color=blue, alpha=0.18, linewidth=0)
    ax.plot(med, lat, color=blue, linewidth=2)
    ax.plot(std, lat, linestyle="none", marker="o", markersize=4.5, color=blue)
    ax.axvline(arrival, color=ink2, linewidth=1.2, linestyle=(0, (4, 3)))
    ax.text(arrival - 30, 57, f"Arrival {arrival:.0f}", ha="right", va="center", color=ink, fontsize=9)
    ax.text(np.nanmax(hi) + 40, -2, "Dawn: Pisces leaves\nthe equinox morning", ha="left",
            va="center", color=ink, fontsize=9)
    ax.text(-470, 55, "North of ~45 deg: Pisces has not been visible\non the equinox morning since at least 500 BCE",
            fontsize=8, color=ink2, va="center")
    ax.set_xlim(-500, 2700)
    ax.set_ylim(-63, 63)
    ax.set_xlabel("Year (CE)", color=ink)
    ax.set_ylabel("Latitude (deg)", color=ink)
    ax.set_title("Great Year Standard v0.1: Dawn by latitude", loc="left", color=ink, fontsize=12, pad=22)
    ax.text(0, 1.015, f"Line: median of {N} skies and observers; band: 5-95 %; dots: standard observer",
            transform=ax.transAxes, fontsize=8, color=ink2, va="bottom")
    ax.grid(color=grid, linewidth=0.8)
    for s in ax.spines.values():
        s.set_color(grid)
    ax.tick_params(colors=ink2)
    fig.text(0.99, 0.01, f"manifest {sha[:12]}", ha="right", fontsize=7, color=ink2)
    fig.tight_layout()
    fig.savefig(OUT / "dawn_by_latitude.png")


if __name__ == "__main__":
    main()
