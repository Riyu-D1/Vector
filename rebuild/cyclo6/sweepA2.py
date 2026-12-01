"""rebuild/cyclo6/sweepA2.py - refine around the sweepA1 optimum at the
max disc thickness t = 6.5: pin-circle radius R (housing OD fixed),
shortening coefficient K1 (E = K1 R / NP), tip relief (h, frac, p).
All-pin SF metric (ev6.py), clearances 0.03/0.08, n_theta 13."""
import itertools, json
from multiprocessing import Pool
import ev6
from sweepA1 import TS, CLRS, job
if __name__ == "__main__":
    ds = []
    for R, K1, h, fr, p in itertools.product((23.5, 24.0, 24.5), (0.76, 0.78, 0.80, 0.82), (0.02, 0.04, 0.06, 0.08),
                                             (0.25, 0.30, 0.35, 0.40, 0.45, 0.50), (1.5, 2.0, 3.0)):
        ds.append(dict(N=40, R=R, RP=1.5, E=round(K1 * R / 41, 4), t=6.5, relief=(h, fr, p), clr_out=0.07, pcd=33.0))
    with Pool(11) as P:
        res = P.map(job, ds, chunksize=2)
    json.dump(res, open("sweepA2.json", "w"))
    ok = [r for r in res if r[2]]
    print("designs %d, gate-pass %d" % (len(res), len(ok)))
    ok.sort(key=lambda r: -min(r[2]["0.03"]["min_sf"], r[2]["0.08"]["min_sf"]))
    for d, g, o in ok[:40]:
        print("R%.1f E%.4f h%.2f fr%.2f p%.1f | SF.03 %.2f SF.08 %.2f | a_rel %.2f k1 %.3f rho_min %.3f rho_cvx %.3f" % (
            d["R"], d["E"], *d["relief"], o["0.03"]["min_sf"], o["0.08"]["min_sf"],
            max(o["0.03"]["a_rel"], o["0.08"]["a_rel"]), g["k1"], g["rho_min"], g["rho_cvx_disc"]))
