"""rebuild/sim/run_sim_rb.py - headless MuJoCo verification of the REBUILD arm.

1. HOLD at home (no payload): steady-state error, actuator effort.
2. Static cross-check: sim gravity torque (qfrc_bias, qvel=0) vs the design
   torque model (rebuild/model/torque_env.py, numbers passed in
   static_ref.json) at the envelope-worst poses.
3. Coordinated motion: routines planned by the PRODUCT planner
   (software/robot-os soma_arm.TrajectoryPlanner.plan_via: synchronized
   min-jerk, joint/velocity/acceleration limits + payload torque gate) and
   streamed at 50 Hz into the position-controlled model with the payload
   mass on the TCP.  Records tracking error, actuator effort vs the
   firmware caps (saturation), joint speed vs limits, TCP height.
4. Planner gate test: over-envelope payloads must be refused.
Run: ~/Vector-sim/.venv/bin/python rebuild/sim/run_sim_rb.py [--frames]
"""
import json, math, os, sys
import numpy as np
import mujoco
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "software", "robot-os"))
from soma_arm import config as C
from soma_arm.planner import TrajectoryPlanner, PlanError

BEFORE = "--before" in sys.argv
TAG = "_before" if BEFORE else "_rb"
m = mujoco.MjModel.from_xml_path(os.path.join(HERE, "scene%s.xml" % TAG))
d = mujoco.MjData(m)
NJ = 6
pay_id = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "payload")
tcp_id = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SITE, "tcp")
CAP = np.array([m.actuator_forcerange[i][1] for i in range(NJ)])
VMAX = np.array(C.JOINT_VEL_MAX)
KVKP = np.array([m.actuator_biasprm[i][2] / m.actuator_biasprm[i][1] for i in range(NJ)])   # (-kv)/(-kp)
D = np.radians
out = {"caps": CAP.tolist()}

def set_payload(kg):
    m.body_mass[pay_id] = max(kg, 1e-4)
    mujoco.mj_setConst(m, d)

def reset(q):
    mujoco.mj_resetData(m, d); d.qpos[:NJ] = q; d.ctrl[:] = q; mujoco.mj_forward(m, d)

def settle(q, t=1.5):
    d.ctrl[:] = q
    for _ in range(int(t / m.opt.timestep)):
        mujoco.mj_step(m, d)

# ---------- 1. hold ----------
set_payload(0.0); reset(np.zeros(NJ)); settle(np.zeros(NJ), 3.0)
out["hold"] = dict(max_err_deg=float(np.degrees(np.abs(d.qpos[:NJ]).max())),
                   effort=[float(abs(d.actuator_force[i]) / CAP[i]) for i in range(NJ)],
                   tcp=d.site_xpos[tcp_id].round(4).tolist())
print("HOLD home: max err %.3f deg, effort/cap %s, TCP %s" % (out["hold"]["max_err_deg"],
      np.round(out["hold"]["effort"], 3).tolist(), out["hold"]["tcp"]))

# ---------- 2. static cross-check ----------
ref = json.load(open(os.path.join(HERE, "static_ref.json")))
rows = []
for r in ref:
    q = D(np.array(r["q_deg"])); set_payload(r["payload"]); reset(q)
    d.qvel[:] = 0; mujoco.mj_forward(m, d)
    tau = d.qfrc_bias[:NJ].copy()                    # gravity (+payload) generalized force
    j = r["joint"]
    rows.append(dict(name=r["name"], joint=j + 1, payload=r["payload"], sim=float(abs(tau[j])), model=r["tau"],
                     ratio=float(abs(tau[j]) / r["tau"])))
    print("STATIC %-10s J%d pl %.2f  sim %.3f  model %.3f  sim/model %.3f" % (r["name"], j + 1, r["payload"], abs(tau[j]), r["tau"], abs(tau[j]) / r["tau"]))
out["static"] = rows

# ---------- 3. coordinated routines ----------
R = {
 "pick_and_place_0.25kg": (0.25, [(35, -25, -45, 20, -15, 50), (45, -35, -60, 30, -20, 90), (10, -15, -40, 10, 10, 20),
                                   (-35, -10, -45, -20, 20, -60), (-40, -15, -50, -30, 10, -90), (0, 0, 0, 0, 0, 0)]),
 "wide_sweep_0.25kg": (0.25, [(-60, -20, -40, 25, 0, -60), (-20, 5, -20, -15, 20, 0), (20, -30, -60, 30, -20, 60),
                              (60, 0, -30, -25, 25, 120), (0, 0, 0, 0, 0, 0)]),
 "reach_and_wave_0kg": (0.0, [(0, -45, -20, 40, 0, 0), (0, -30, -10, -30, 30, 90), (15, -30, -10, 30, -30, -90),
                              (-15, -30, -10, -30, 30, 90), (0, 0, 0, 0, 0, 0)]),
 "fold_and_unfold_0kg": (0.0, [(0, -60, -120, 45, 0, 0), (0, -90, -150, 60, 0, 180), (30, -60, -100, 30, -30, 0),
                               (0, -20, -60, 0, 0, 0), (0, 0, 0, 0, 0, 0)]),
 "full_reach_0.38kg": (0.38, [(0, 60, -83, 23, 0, 0), (0, 70, -95, 25, 0, 0), (90, 30, -60, 30, 0, 0),
                              (150, -88, -110, 14, 0, 0), (0, 0, 0, 0, 0, 0)]),
 "close_in_0.5kg": (0.5, [(0, -10, -60, 40, 0, 0), (40, 10, -100, 60, 20, 90), (-40, 10, -100, 60, -20, -90),
                          (0, -20, -40, 0, 0, 0), (0, 0, 0, 0, 0, 0)]),
}
P = TrajectoryPlanner()
res = {}
frames = []
for name, (pl, wps) in R.items():
    q0 = np.zeros(NJ)
    try:
        # baseline run: main had no payload gate matching these loads -> plan unguarded, observe physics
        T, traj = P.plan_via(list(q0), [list(D(np.array(w, float))) for w in wps], payload_kg=0.0 if BEFORE else pl,
                             allow_unverified=True)   # actuator-capability study above the 0.25 kg rating
    except PlanError as e:
        res[name] = dict(planned=False, reason=str(e)); print("ROUTINE %-24s REFUSED by planner: %s" % (name, e)); continue
    set_payload(pl); reset(q0); settle(q0, 1.0)
    ts = np.array([t for t, _ in traj]); qs = np.array([q for _, q in traj])
    keep = np.concatenate([[True], np.diff(ts) > 1e-9]); ts, qs = ts[keep], qs[keep]   # plan_via repeats segment joints
    vs = np.gradient(qs, ts, axis=0)            # streamed velocity reference (ESC VEL_FF / servo goal speed)
    n = int((T + 1.0) / m.opt.timestep)
    err = np.zeros(NJ); eff = np.zeros(NJ); sat = np.zeros(NJ); vmax = np.zeros(NJ); zmin = 9.0; tcp_r = 0.0
    for k in range(n):
        t = k * m.opt.timestep
        tgt = np.array([np.interp(min(t, T), ts, qs[:, j]) for j in range(NJ)])
        vff = np.array([np.interp(min(t, T), ts, vs[:, j]) for j in range(NJ)])
        d.ctrl[:] = tgt + KVKP * vff               # PD on (q*, qd*): kp(q*+kv/kp qd*-q) - kv qd
        mujoco.mj_step(m, d)
        if k % 10 == 0:
            e = np.abs(d.qpos[:NJ] - tgt); err = np.maximum(err, e)
            f = np.abs(d.actuator_force[:NJ]) / CAP; eff = np.maximum(eff, f); sat += (f > 0.999)
            vmax = np.maximum(vmax, np.abs(d.qvel[:NJ]))
            p = d.site_xpos[tcp_id]; zmin = min(zmin, float(p[2])); tcp_r = max(tcp_r, float(math.hypot(p[0], p[1])))
        if "--frames" in sys.argv and k % int(0.5 / m.opt.timestep) == 0 and len(frames) < 400:
            frames.append((name, t, d.qpos[:NJ].copy()))
    nsamp = n // 10
    res[name] = dict(planned=True, payload=pl, T=T, max_track_err_deg=np.degrees(err).round(3).tolist(),
                     max_effort_over_cap=eff.round(3).tolist(), saturated_frac=(sat / nsamp).round(4).tolist(),
                     max_speed_over_limit=(vmax / VMAX).round(3).tolist(), tcp_zmin_m=round(zmin, 4), tcp_rmax_m=round(tcp_r, 4))
    print("ROUTINE %-24s %.1f s  err max %.2f deg  effort/cap max %.2f (J%d)  sat %.3f  v/vmax %.2f  TCP zmin %.3f r %.3f" % (
        name, T, np.degrees(err).max(), eff.max(), int(eff.argmax()) + 1, (sat / nsamp).max(), (vmax / VMAX).max(), zmin, tcp_r))
out["routines"] = res

# ---------- 4. planner gate ----------
gate = {}
for nm, q, pl in (("0.38kg_back_horizontal", (150, -92, -112, 14, 0, 0), 0.38),
                  ("0.50kg_back_horizontal", (150, -92, -112, 14, 0, 0), 0.50),
                  ("0.50kg_close_in", (0, -36, 12, 18, 0, 0), 0.50),
                  ("0.60kg_close_in", (0, -36, 12, 18, 0, 0), 0.60)):
    try:
        P.check_torque(list(D(np.array(q, float))), pl)
        try:
            P.check_payload(pl); gate[nm] = "accepted (torque + rating)"
        except PlanError as e2:
            gate[nm] = "torque OK; refused by rating gate: " + str(e2)
    except PlanError as e:
        gate[nm] = "refused: " + str(e)
    print("GATE %-24s %s" % (nm, gate[nm]))
out["planner_gate"] = gate
json.dump(out, open(os.path.join(HERE, "sim_results%s.json" % TAG), "w"), indent=1)

if "--frames" in sys.argv and frames:
    os.makedirs(os.path.join(HERE, "frames"), exist_ok=True)
    try:
        rd = mujoco.Renderer(m, 480, 640)
        cam = mujoco.MjvCamera(); cam.lookat[:] = (0.08, 0, 0.18); cam.distance = 0.95; cam.azimuth = 135; cam.elevation = -18
        sel = frames[:: max(1, len(frames) // 12)][:12]
        imgs = []
        for nm, t, q in sel:
            mujoco.mj_resetData(m, d); d.qpos[:NJ] = q; mujoco.mj_forward(m, d)
            rd.update_scene(d, cam); imgs.append(rd.render().copy())
        np.save(os.path.join(HERE, "frames", "frames.npy"), np.stack(imgs))
        print("rendered %d frames" % len(imgs))
    except Exception as e:
        print("offscreen render unavailable:", e)
print("SIM DONE")
