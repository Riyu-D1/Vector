"""rebuild/cyclo5/verify_act5.py - final before/after actuator verification
(cyclo4 D4 baseline vs cyclo5 REBUILD), load_model.py physics unchanged.

Per geometry and effective flank clearance (0.01/0.03/0.05/0.08 mm):
  * lobe-contact stress SF(T) = 50/(0.6 p0) on a 0.25 N.m grid 0.25..3.5
    -> min over 0..T_worst (3.05) and over 0..cap (3.3)
  * SF at the real worst static torque T_worst = 3.05 N.m (J2) and 1.95 (J3)
  * 6702 eccentric-bearing radial load at T_worst / cap / motor bound 4.71
    -> static SF vs C0 = 0.29 kN (SKF W 61702-2RS1, lowest published)
  * output-pin bearing pressure in the printed disc at T_worst
  * free output backlash from the clearance field: min_k g_k / l_k
Writes verify_act5.json + verify_act5.txt.
"""
import json, math, os, sys
from multiprocessing import Pool
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))
TS = [0.25 * i for i in range(1, 15)]
CLRS = (0.01, 0.03, 0.05, 0.08)
T_J2, T_J3, CAP2, MOTOR2 = 3.05, 1.95, 3.3, 4.71

def mods(geom):
    sys.path.insert(0, os.path.join(H, "..", "..", "cyclo4") if geom == "cyclo4" else H)
    import ap, cyc, load_model as L
    return ap, cyc, L

def sf_job(a):
    geom, clr, T = a
    ap, cyc, L = mods(geom); ap.CLR_TOOTH = clr
    t = ap.Z_DISC1[1] - ap.Z_DISC1[0]
    rows = L.sweep(T, L.MATS["PETG-CF"], t, None, None, n_theta=25)
    pk = max(rows, key=lambda r: r["Fmax"])
    return geom, clr, T, 50.0 / (0.6 * pk["p0"]), pk["p0"], min(r["n"] for r in rows)

def brg_job(a):
    geom, clr, T = a
    ap, cyc, L = mods(geom); ap.CLR_TOOTH = clr
    t = ap.Z_DISC1[1] - ap.Z_DISC1[0]; mat = L.MATS["PETG-CF"]
    fmax, pb = 0.0, 0.0
    for i in range(25):
        th = 2 * math.pi * i / 25
        r = L.ring_pass(T, th, False, t, mat)
        Fr = (r["F"][:, None] * r["st"]["u"]).sum(0)
        op = L.solve_outpins(T, th, False, t, mat[0], mat[1])
        Fo = -op["F"].sum() * np.array([math.cos(th), math.sin(th)])
        fmax = max(fmax, float(np.hypot(*(Fr + Fo)))); pb = max(pb, float(op["p"].max()))
    st = L.pin_state(0.0, False)
    l = np.abs(st["l"]); g = np.clip(st["g"], 0, None)
    bl = float(np.degrees(2 * min(g[k] / l[k] for k in range(len(g)) if l[k] > 1.0) / 40.0 * 40.0))  # disc rotation both ways = output backlash
    return geom, clr, T, fmax, pb, bl

if __name__ == "__main__":
    sf, bb = [], []
    for g in ("cyclo4", "cyclo5"):          # fresh worker pool per geometry: ap/cyc/load_model are
        with Pool(8) as p:                  # module-level imports and would otherwise stay cached
            sf += p.map(sf_job, [(g, c, T) for c in CLRS for T in TS])
            bb += p.map(brg_job, [(g, c, T) for c in CLRS for T in (T_J3, T_J2, CAP2, MOTOR2)])
    out = {}
    lines = []
    for g in ("cyclo4", "cyclo5"):
        lines.append("== %s" % g)
        for c in CLRS:
            s = {T: v for gg, cc, T, v, p0, n in sf if gg == g and cc == c}
            mn_w = min(v for T, v in s.items() if T <= T_J2 + 1e-9)
            mn_c = min(v for T, v in s.items() if T <= CAP2 + 1e-9)
            at = lambda T: np.interp(T, sorted(s), [s[k] for k in sorted(s)])
            b = {T: (f, pb, bl) for gg, cc, T, f, pb, bl in bb if gg == g and cc == c}
            out.setdefault(g, {})[str(c)] = dict(SF_curve={str(k): v for k, v in s.items()}, minSF_to_Tworst=mn_w, minSF_to_cap=mn_c,
                SF_at_J2_worst=float(at(T_J2)), SF_at_J3_worst=float(at(T_J3)),
                F6702={str(k): v[0] for k, v in b.items()}, SF6702_C0={str(k): 290.0 / v[0] for k, v in b.items()},
                p_outpin_at_J2=b[T_J2][1], backlash_deg=b[T_J2][2])
            lines.append("  clr %.2f  minSF(0..%.2f)=%.2f  minSF(0..cap %.1f)=%.2f  SF@J2 %.2f  SF@J3 %.2f | 6702 F@J2 %.0f N SF_C0 %.2f, @cap %.2f, @motor %.2f | p_opin %.1f MPa | backlash %.2f deg"
                         % (c, T_J2, mn_w, CAP2, mn_c, at(T_J2), at(T_J3), b[T_J2][0], 290 / b[T_J2][0], 290 / b[CAP2][0], 290 / b[MOTOR2][0], b[T_J2][1], b[T_J2][2]))
    json.dump(out, open(os.path.join(H, "verify_act5.json"), "w"), indent=1)
    open(os.path.join(H, "verify_act5.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))
