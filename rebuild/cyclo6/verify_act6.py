"""rebuild/cyclo6/verify_act6.py - before/after actuator verification,
cyclo5 (REBUILD, as built in rebuild/cyclo5) vs cyclo6 (this directory),
both evaluated with the SAME physics: cyclo6/load_model.py (= cyclo5
physics, vectorised, check_equiv.py) with the corrected all-pin contact
metric.  The cyclo5 legacy metric (max-force pin only, what
cyclo5/verify_act5.py reported) is tabulated next to it.

Per geometry and effective flank clearance (0.01/0.03/0.05/0.08/0.10 mm):
  * lobe SF(T) = 50 / (0.6 p0_max), T = 0.25..3.25 step 0.25 + 3.05 + 3.3,
    both discs, n_theta crank angles -> min over 0..T_worst(3.06) and 0..cap(3.3)
  * SF at T_worst J2 = 3.06 N.m, J3 = 1.96 N.m (torque_env_final.txt)
  * locked-motor backlash: flank (load-model gap field, worst crank angle)
    + out-pin (2 CLR_OUT / (PCD/2)); also the conservative variant where the
    out-pin hole grows by the same print error as the flank (clr - nominal)
  * 6702 radial load at T_worst / cap / motor bound 4.71 -> SF vs C0 0.58 kN
    (chrome 52100, mandated) and vs 0.29 kN (stainless lower bound)
Usage: python verify_act6.py [--ntheta 25] [--geoms cyclo5,cyclo6]
Writes verify_act6.json + verify_act6.txt."""
import argparse, importlib.util, json, math, os, sys
from multiprocessing import Pool
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))
C5 = os.path.join(H, "..", "cyclo5")
TS = sorted(set([0.25 * i for i in range(1, 14)] + [1.96, 3.06, 3.3]))
CLRS = (0.01, 0.03, 0.05, 0.08, 0.10)
T_J2, T_J3, CAP2, MOTOR2 = 3.06, 1.96, 3.3, 4.71
_M = {}


def mods(geom):
    if geom in _M:
        return _M[geom]
    sys.path.insert(0, C5 if geom == "cyclo5" else H)
    import ap, cyc
    s = importlib.util.spec_from_file_location("lm6", os.path.join(H, "load_model.py"))
    L = importlib.util.module_from_spec(s); s.loader.exec_module(L)
    _M[geom] = (ap, cyc, L)
    return _M[geom]


def sf_job(a):
    geom, clr, T, nth = a
    ap, cyc, L = mods(geom); ap.CLR_TOOTH = clr
    t = ap.Z_DISC1[1] - ap.Z_DISC1[0]; mat = L.MATS["PETG-CF"]
    out = []
    for second in (False, True):
        rows = L.sweep(T, mat, t, None, None, n_theta=nth, second=second)
        ga = max(rows, key=lambda r: r["p0_all"]); gl = max(rows, key=lambda r: r["Fmax"])
        out.append((50.0 / (0.6 * ga["p0_all"]), 50.0 / (0.6 * gl["p0"]), max(r["a_rel"] for r in rows), ga["rho_all"], ga["F_all"]))
    sf = min(o[0] for o in out); leg = min(o[1] for o in out)
    return geom, clr, T, sf, leg, max(o[2] for o in out), out[0][3], out[0][4]


def brg_job(a):
    geom, clr, T, nth = a
    ap, cyc, L = mods(geom); ap.CLR_TOOTH = clr
    t = ap.Z_DISC1[1] - ap.Z_DISC1[0]; mat = L.MATS["PETG-CF"]
    fmax, pb = 0.0, 0.0
    for i in range(nth):
        th = 2 * math.pi * i / nth
        r = L.ring_pass(T, th, False, t, mat)
        Fr = (r["F"][:, None] * r["st"]["u"]).sum(0)
        op = L.solve_outpins(T, th, False, t, mat[0], mat[1])
        Fo = -op["F"].sum() * np.array([math.cos(th), math.sin(th)])
        fmax = max(fmax, float(np.hypot(*(Fr + Fo)))); pb = max(pb, float(op["p"].max()))
    return geom, clr, T, fmax, pb


def bl_job(a):
    geom, clr, nth = a
    ap, cyc, L = mods(geom); ap.CLR_TOOTH = clr
    worst = 0.0
    for second in (False, True):
        for i in range(nth):
            st = L.pin_state(2 * math.pi * i / nth, second)
            g, l = np.clip(st["g"], 0, None), st["l"]
            bp = min(g[k] / l[k] for k in range(len(g)) if l[k] > 1.0)
            bm = min(g[k] / -l[k] for k in range(len(g)) if l[k] < -1.0)
            worst = max(worst, bp + bm)
    r_op = ap.OUT_PIN_PCD / 2
    opin = math.degrees(2 * ap.CLR_OUT / r_op)
    opin_c = math.degrees(2 * (ap.CLR_OUT + max(0.0, clr - 0.03)) / r_op)
    return geom, clr, math.degrees(worst), opin, opin_c


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--ntheta", type=int, default=25); a.add_argument("--geoms", default="cyclo5,cyclo6")
    o = a.parse_args(); geoms = o.geoms.split(",")
    sf, bb, bl = [], [], []
    for g in geoms:
        with Pool(11) as p:
            sf += p.map(sf_job, [(g, c, T, o.ntheta) for c in CLRS for T in TS], chunksize=1)
            bb += p.map(brg_job, [(g, c, T, o.ntheta) for c in (0.03, 0.08) for T in (T_J3, T_J2, CAP2, MOTOR2)])
            bl += p.map(bl_job, [(g, c, o.ntheta) for c in CLRS])
    out, lines = {}, ["n_theta %d, both discs, T grid %s" % (o.ntheta, ", ".join("%.2f" % t for t in TS))]
    for g in geoms:
        lines.append("== %s" % g)
        for c in CLRS:
            s = {T: (v, lg, ar) for gg, cc, T, v, lg, ar, _, _ in sf if gg == g and cc == c}
            mn = lambda Tmax, k=0: min(v[k] for T, v in s.items() if T <= Tmax + 1e-9)
            _, _, fl, op, opc = next(x for x in bl if x[0] == g and x[1] == c)
            d = dict(minSF_to_Tworst=mn(T_J2), minSF_to_cap=mn(CAP2), legacy_minSF_to_cap=mn(CAP2, 1),
                     SF_at_J2_worst=s[T_J2][0], SF_at_J3_worst=s[T_J3][0],
                     a_rel_max=max(v[2] for v in s.values()), SF_curve={"%.2f" % T: v[0] for T, v in sorted(s.items())},
                     backlash_flank_deg=fl, backlash_outpin_deg=op, backlash_total_deg=fl + op, backlash_total_conservative_deg=fl + opc)
            b = {T: (f, pb) for gg, cc, T, f, pb in bb if gg == g and cc == c}
            if b:
                d.update(F6702={"%.2f" % k: v[0] for k, v in b.items()}, SF6702_chrome={"%.2f" % k: 580.0 / v[0] for k, v in b.items()},
                         SF6702_stainless={"%.2f" % k: 290.0 / v[0] for k, v in b.items()}, p_outpin_at_J2=b[T_J2][1])
            out.setdefault(g, {})["%.2f" % c] = d
            lines.append("  clr %.2f  minSF(0..%.2f)=%.2f  minSF(0..cap %.1f)=%.2f [legacy max-F-pin %.2f]  SF@J2 %.2f  SF@J3 %.2f"
                         " | backlash flank %.2f + out-pin %.2f = %.2f deg (conservative %.2f) | a/R max %.2f%s"
                         % (c, T_J2, d["minSF_to_Tworst"], CAP2, d["minSF_to_cap"], d["legacy_minSF_to_cap"], d["SF_at_J2_worst"],
                            d["SF_at_J3_worst"], fl, op, fl + op, fl + opc, d["a_rel_max"],
                            ("" if not b else " | 6702 F@J2 %.0f N SF chrome %.2f (stainless %.2f), @motor %.2f; p_opin %.1f MPa"
                             % (b[T_J2][0], 580 / b[T_J2][0], 290 / b[T_J2][0], 580 / b[MOTOR2][0], b[T_J2][1]))))
    json.dump(out, open(os.path.join(H, "verify_act6.json"), "w"), indent=1)
    open(os.path.join(H, "verify_act6.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))
