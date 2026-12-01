"""rebuild/cyclo6/sweepA1.py - stage-A screening sweep (all-pin SF metric,
ev6.py).  Pin diameter x eccentricity x tip-relief (depth h, start frac,
exponent p) at t = 6.0, clearances 0.03/0.08, T grid to the 3.3 cap,
n_theta 13.  Writes sweepA1.json; prints the top designs by min(SF@.03, SF@.08)."""
import itertools, json, sys
from multiprocessing import Pool
import ev6
TS = (0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 2.5, 3.0, 3.3)
CLRS = (0.03, 0.08)
def job(d):
    g = ev6.gates(d)
    if not g["ok"]:
        return d, g, None
    out = {}
    for c in CLRS:
        pts = [ev6.sf_point(d, c, T, nth=13) for T in TS]
        out[str(c)] = dict(min_sf=min(p["sf"] for p in pts), min_leg=min(p["sf_legacy"] for p in pts),
                           Tmin=TS[min(range(len(TS)), key=lambda i: pts[i]["sf"])], a_rel=max(p["a_rel"] for p in pts),
                           sf=[p["sf"] for p in pts])
    return d, g, out
if __name__ == "__main__":
    ds = []
    for RP, Es in ((1.5, (0.36, 0.40, 0.43, 0.46)), (1.25, (0.40, 0.46, 0.52, 0.58))):
        for E, h, fr, p in itertools.product(Es, (0.03, 0.06, 0.10, 0.15, 0.22, 0.30), (0.35, 0.45, 0.55, 0.65), (1.5, 2.0, 3.0)):
            ds.append(dict(N=40, R=23.5, RP=RP, E=E, t=6.0, relief=(h, fr, p), clr_out=0.07, pcd=33.0))
    with Pool(11) as P:
        res = P.map(job, ds, chunksize=2)
    json.dump(res, open("sweepA1.json", "w"))
    ok = [r for r in res if r[2]]
    print("designs %d, gate-pass %d" % (len(res), len(ok)))
    ok.sort(key=lambda r: -min(r[2]["0.03"]["min_sf"], r[2]["0.08"]["min_sf"]))
    for d, g, o in ok[:30]:
        print("RP%.2f E%.2f h%.2f fr%.2f p%.1f | SF.03 %.2f (T%.2f) SF.08 %.2f (T%.2f) | legacy %.2f/%.2f | a_rel %.2f k1 %.2f rho_cvx %.3f" % (
            d["RP"], d["E"], *d["relief"], o["0.03"]["min_sf"], o["0.03"]["Tmin"], o["0.08"]["min_sf"], o["0.08"]["Tmin"],
            o["0.03"]["min_leg"], o["0.08"]["min_leg"], max(o["0.03"]["a_rel"], o["0.08"]["a_rel"]), g["k1"], g["rho_cvx_disc"]))
