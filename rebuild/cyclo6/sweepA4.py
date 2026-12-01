"""rebuild/cyclo6/sweepA4.py - local refinement around the sweepA3 optimum
(R 24.5, E ~0.48-0.49, relief h 0.06-0.09 from 20-30 % lobe height) at
t = 5.0 (no axial restack) and 5.6; objective = largest c* (SF >= 2 at
0.01, 0.03, 0.05 in turn), then the lightest (thinnest) design."""
import itertools, json
from multiprocessing import Pool
import ev6
TS = (0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 2.5, 3.0, 3.3)
CLRS = (0.01, 0.03, 0.05)
def job(d):
    g = ev6.gates(d)
    if not g["ok"]:
        return d, g, None
    out = {}
    for c in CLRS:
        pts = [ev6.sf_point(d, c, T, nth=13) for T in TS]
        out[str(c)] = dict(min_sf=min(p["sf"] for p in pts), a_rel=max(p["a_rel"] for p in pts), sf=[p["sf"] for p in pts])
        if out[str(c)]["min_sf"] < 1.85:          # cannot reach c* beyond this clearance
            break
    return d, g, out
def cstar(o):
    cs = 0.0
    for c in CLRS:
        if str(c) in o and o[str(c)]["min_sf"] >= 2.0:
            cs = c
        else:
            break
    return cs
if __name__ == "__main__":
    ds = [dict(N=40, R=24.5, RP=1.5, E=E, t=t, relief=(h, fr, p), clr_out=0.07, pcd=33.0)
          for t, E, h, fr, p in itertools.product((5.0, 5.6), (0.478, 0.485, 0.49), (0.06, 0.07, 0.08, 0.09),
                                                  (0.20, 0.225, 0.25, 0.275, 0.30), (2.0, 2.5, 3.0))]
    with Pool(11) as P:
        res = P.map(job, ds, chunksize=2)
    json.dump(res, open("sweepA4.json", "w"))
    ok = [r for r in res if r[2]]
    key = lambda r: (-cstar(r[2]), r[0]["t"], -min(v["min_sf"] for v in r[2].values()))
    ok.sort(key=key)
    print("designs %d" % len(res))
    for d, g, o in ok[:40]:
        print("t%.1f E%.3f h%.2f fr%.3f p%.1f | c* %.2f | SF %s" % (d["t"], d["E"], *d["relief"], cstar(o),
              " ".join("%s:%.2f" % (k, v["min_sf"]) for k, v in o.items())))
