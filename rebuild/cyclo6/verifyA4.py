"""rebuild/cyclo6/verifyA4.py - dense check of the sweepA4 short-list:
n_theta 37, BOTH discs, T = 0.25..3.25 step 0.25 + 3.06 + 3.3, clearances
0.01..0.05 step 0.01 + 0.08 + 0.10; flank backlash at 0.03/0.08."""
import json, sys
from multiprocessing import Pool
import ev6
TS = sorted(set([0.25 * i for i in range(1, 14)] + [3.06, 3.3]))
CLRS = (0.01, 0.02, 0.03, 0.04, 0.05, 0.08, 0.10)
CANDS = {
    "c1": dict(N=40, R=24.5, RP=1.5, E=0.49, t=5.6, relief=(0.08, 0.200, 2.5), clr_out=0.07, pcd=33.0),
    "c2": dict(N=40, R=24.5, RP=1.5, E=0.49, t=5.6, relief=(0.08, 0.225, 2.5), clr_out=0.07, pcd=33.0),
    "c3": dict(N=40, R=24.5, RP=1.5, E=0.49, t=5.6, relief=(0.07, 0.250, 2.5), clr_out=0.07, pcd=33.0),
    "t5": dict(N=40, R=24.5, RP=1.5, E=0.49, t=5.0, relief=(0.08, 0.200, 2.5), clr_out=0.07, pcd=33.0),
}
def job(a):
    k, c, T, sec = a
    r = ev6.sf_point(CANDS[k], c, T, nth=37, second=sec)
    return k, c, T, sec, r["sf"], r["a_rel"]
def bl(a):
    k, c = a
    return k, c, ev6.backlash(CANDS[k], c, nth=37)
if __name__ == "__main__":
    jobs = [(k, c, T, s) for k in CANDS for c in CLRS for T in TS for s in (False, True)]
    with Pool(11) as P:
        res = P.map(job, jobs, chunksize=4)
        bls = P.map(bl, [(k, c) for k in CANDS for c in (0.03, 0.08)])
    out = {}
    for k in CANDS:
        print(k, CANDS[k])
        for c in CLRS:
            v = [r for r in res if r[0] == k and r[1] == c]
            mn = min(v, key=lambda r: r[4])
            out.setdefault(k, {})[str(c)] = dict(min_sf=mn[4], at_T=mn[2], disc2=mn[3], a_rel=max(r[5] for r in v))
            print("   clr %.2f minSF %.3f @T %.2f disc%d  a_rel %.2f" % (c, mn[4], mn[2], 2 if mn[3] else 1, max(r[5] for r in v)))
        for kk, c, b in bls:
            if kk == k:
                print("   backlash @%.2f: flank %.3f + out-pin %.3f = %.3f deg" % (c, b["flank"], b["outpin"], b["total"]))
    json.dump(out, open("verifyA4.json", "w"), indent=1)
