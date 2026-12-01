"""rebuild/cyclo6/sweepA3.py - stage-A sweep at the axially feasible disc
thickness t = 5.6 mm (module length 55.0 kept: carrier plate 2.5 -> 1.5,
hub/disc gaps 0.45/0.15/0.10 -> 0.25/0.15/0.10).  R x K1 x tip relief,
clearances 0.01/0.03/0.05/0.08, n_theta 13, T grid to the 3.3 cap.
c* = largest tabulated clearance with min SF >= 2 at it AND at every
smaller tabulated clearance."""
import itertools, json
from multiprocessing import Pool
import ev6
TS = (0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 2.5, 3.0, 3.3)
CLRS = (0.01, 0.03, 0.05, 0.08)
def job(d):
    g = ev6.gates(d)
    if not g["ok"]:
        return d, g, None
    out = {}
    for c in CLRS:
        pts = [ev6.sf_point(d, c, T, nth=13) for T in TS]
        out[str(c)] = dict(min_sf=min(p["sf"] for p in pts), a_rel=max(p["a_rel"] for p in pts), sf=[p["sf"] for p in pts])
    return d, g, out
def cstar(o, gate=2.0):
    cs = 0.0
    for c in CLRS:
        if o[str(c)]["min_sf"] >= gate:
            cs = c
        else:
            break
    return cs
if __name__ == "__main__":
    ds = []
    for R, K1, h, fr, p in itertools.product((24.0, 24.5), (0.78, 0.80, 0.82), (0.02, 0.04, 0.06, 0.08, 0.10),
                                             (0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50), (2.0, 3.0)):
        ds.append(dict(N=40, R=R, RP=1.5, E=round(K1 * R / 41, 4), t=5.6, relief=(h, fr, p), clr_out=0.07, pcd=33.0))
    with Pool(11) as P:
        res = P.map(job, ds, chunksize=2)
    json.dump(res, open("sweepA3.json", "w"))
    ok = [r for r in res if r[2]]
    print("designs %d, gate-pass %d" % (len(res), len(ok)))
    ok.sort(key=lambda r: (-cstar(r[2]), -min(r[2][str(c)]["min_sf"] for c in CLRS)))
    for d, g, o in ok[:40]:
        print("R%.1f E%.4f h%.2f fr%.2f p%.1f | c* %.2f | SF .01 %.2f .03 %.2f .05 %.2f .08 %.2f | a_rel %.2f rho_min %.3f" % (
            d["R"], d["E"], *d["relief"], cstar(o), *[o[str(c)]["min_sf"] for c in CLRS],
            max(o[str(c)]["a_rel"] for c in CLRS), g["rho_min"]))
