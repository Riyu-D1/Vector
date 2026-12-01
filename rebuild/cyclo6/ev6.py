"""rebuild/cyclo6/ev6.py - evaluator for cyclo6 candidate geometries
(load_model.py physics = cyclo5 physics, vectorised; check_equiv.py).

Metric (cyclo6): lobe-contact SF = 50 / (0.6 * p0) with p0 the peak Hertz
pressure over EVERY loaded ring pin and every crank angle (cyclo5's
verify/sweep scripts used only the max-FORCE pin; lightly-loaded pins on the
sharp convex lobe region can carry a higher pressure).  The legacy
max-force-pin SF is reported alongside for comparison.

Design dict keys: N, R, RP, E, t (disc thickness), relief (h, frac, p),
clr_out, pcd (out-pin PCD).  'clr' = effective flank clearance = uniform
equidistant offset of the printed flank beyond the pin radius (cyclo5's
CLR_TOOTH convention, verify_act5.py)."""
import math, os, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))
if H not in sys.path:
    sys.path.insert(0, H)
import ap, cyc, load_model as L

MAT = L.MATS["PETG-CF"]
CYCLO5 = dict(N=40, R=23.5, RP=1.5, E=0.46, t=5.0, relief=(0.03, 0.5, 2.0), clr_out=0.07, pcd=33.0)


def configure(d):
    ap.GEAR[999] = dict(N=d["N"], R=d["R"], RP=d["RP"], E=d["E"])
    ap.RATIO = 999
    ap.TIP_RELIEF = tuple(d["relief"])
    ap.CLR_OUT = d["clr_out"]
    ap.OUT_PIN_PCD = d["pcd"]
    ap.OUT_PIN_D = 2 * d.get("out_rp", 1.5)


def gates(d):
    configure(d)
    ap.CLR_TOOTH = 0.03
    c = cyc.checks(999)
    edge = c["r_min"] - (ap.OUT_PIN_PCD / 2 + c["hole_d"] / 2)
    inner = ap.OUT_PIN_PCD / 2 - c["hole_d"] / 2 - ap.DISC_BORE / 2     # web between hole and 6702 bore
    # relieved, as-printed outline at the largest tabulated clearance: convex rho + simple polygon
    ap.CLR_TOOTH = 0.10
    p = cyc.profile(999, m=40000)
    kap = L.curvature(p)
    rho_cvx = float(1.0 / kap.max()) if kap.max() > 0 else 1e9
    ok = (c["k1"] < 0.95 and c["E"] <= c["e_lim"] + 1e-9 and c["gap"] >= 0.3
          and c["rho_min"] > c["RP"] + 0.10 and edge >= 1.6 and inner >= 1.6)
    return dict(ok=bool(ok), k1=c["k1"], gap=c["gap"], rho_min=c["rho_min"], edge=edge, inner=inner,
                r_min=c["r_min"], r_max=c["r_max"], hole_d=c["hole_d"], rho_cvx_disc=rho_cvx)


def sf_point(d, clr, T, nth=25, second=False):
    """min over crank angles: (SF_all, SF_legacy, a_rel max, n_min, governing row)."""
    configure(d)
    ap.CLR_TOOTH = clr
    rows = L.sweep(T, MAT, d["t"], None, 999, n_theta=nth, second=second)
    ga = max(rows, key=lambda r: r["p0_all"])
    gl = max(rows, key=lambda r: r["Fmax"])
    return dict(sf=MAT[2] / (0.6 * ga["p0_all"]), sf_legacy=MAT[2] / (0.6 * gl["p0"]),
                a_rel=max(r["a_rel"] for r in rows), n_min=min(r["n"] for r in rows),
                rho=ga["rho_all"], F=ga["F_all"], r_ct=ga["r_ct_all"], theta=ga["theta"], pin=ga["pin_all"])


def backlash(d, clr, nth=25, second=False):
    """Locked-motor output lost motion (deg): flank = worst crank angle of
    [min_{l>1} g/l + min_{l<-1} g/|l|] (disc and carrier co-rotate through
    the out pins), out-pin = 2*CLR_OUT/(PCD/2)."""
    configure(d)
    ap.CLR_TOOTH = clr
    worst = 0.0
    for i in range(nth):
        st = L.pin_state(2 * math.pi * i / nth, second, None, 999)
        g, l = np.clip(st["g"], 0, None), st["l"]
        bp = min(g[k] / l[k] for k in range(len(g)) if l[k] > 1.0)
        bm = min(g[k] / -l[k] for k in range(len(g)) if l[k] < -1.0)
        worst = max(worst, bp + bm)
    flank = math.degrees(worst)
    opin = math.degrees(2 * d["clr_out"] / (d["pcd"] / 2))
    return dict(flank=flank, outpin=opin, total=flank + opin)
