"""rebuild/sim/build_mjcf_rb.py - MuJoCo model of the REBUILD arm.

Composition = rebuild/assembly/export_assembly_rb.py (arm2b + cad3 D2 +
2x cyclo5 + rebuild wrist + R9 vendor proxies), split into the robot-os
kinematic bodies.  Changes vs final2/build_mjcf_f2.py (audit findings):
  * joint ranges = software/robot-os config (J1 +-150, was +-180 in F2)
  * actuator force limits = the REBUILD firmware caps (J2 3.3 / J3 2.2 N.m,
    Feetech torque-limit registers for J1/J4/J5/J6/grip) - F2 used 0.98 N.m
    for the STS3250 J1 and 3.5/2.25 for J2/J3 (stale)
  * J4 is the STS3250 (74.5 g), real cyclo module masses, PETG-CF 1.31 g/cc
  * reflected rotor inertia (armature) on J2/J3, PD gains with damping
  * 'payload' body at the TCP (mass set at run time) for the payload runs
Meshes -> rebuild/sim/meshes (scratch, gitignored).
Run: ~/opt/anaconda3/bin/python rebuild/sim/build_mjcf_rb.py
"""
import math, os, sys
import trimesh
from trimesh.transformations import rotation_matrix as rotmat, translation_matrix as tmat
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BEFORE = "--before" in sys.argv          # baseline: main @6e4beb5 part set + caps
TAG = "_before" if BEFORE else "_rb"
MESHDIR = os.path.join(HERE, "meshes" + ("_before" if BEFORE else "")); os.makedirs(MESHDIR, exist_ok=True)
sys.path.insert(0, os.path.join(ROOT, "cad", "arm2"))
sys.path.insert(0, os.path.join(ROOT, "software", "robot-os"))
import ap2 as P
from soma_arm import config as C

A2B, C3, CYC = (os.path.join(ROOT, d) for d in ("cad/arm2b/out", "cad3/out", "cyclo4/out" if BEFORE else "rebuild/cyclo6/out"))   # [UPGRADE] cyclo6
LIGHT = None if BEFORE else os.path.join(ROOT, "rebuild", "lighten", "out")   # [UPGRADE] Stage C lightened links
WR, WRB = os.path.join(ROOT, "refine", "out"), os.path.join(ROOT, "rebuild", "wrist", "out")
WR_RB = set() if BEFORE else {"w_j4_cradle", "w_link4", "w_link5_plate", "w_link5_cage", "w_grip_frame", "wrist_pin"}
WR_PARTS = {"w_j4_cradle", "w_link4", "w_link5_plate", "w_link5_cage", "w_grip_frame", "wrist_pin"} | {"vendor_sts3215_j5", "vendor_sts3215_j6", "vendor_sts3215_g", "vendor_rack_u",
                    "vendor_rack_d", "vendor_gear_grip", "finger_u", "finger_d"}
DROP = {"vendor_act_j2", "vendor_act_j3", "vendor_actout_j2", "vendor_actout_j3", "vendor_sts3215_j4",
        "vendor_6803_j2", "vendor_6803_j3", "back_spacer_j2", "back_spacer_j3", "flange_j2", "flange_j3",
        "j4_cradle", "link4", "link5", "grip_frame", "vendor_sts3215_j5", "vendor_sts3215_j6",
        "vendor_sts3215_g", "vendor_rack_u", "vendor_rack_d", "vendor_gear_grip", "finger_u", "finger_d"}
CYC_UP = {"housing", "pin_ring", "front_ring", "vendor_ringpins", "vendor_motor", "mag_puck", "vendor_magnet",
          "vendor_as5600", "vendor_6808", "disc1", "disc2", "hub", "vendor_6702a", "vendor_6702b"}
CYC_OUT = {"carrier", "out_flange", "vendor_dowels", "vendor_outpins", "vendor_685"}
J2P, J3P = P.J2_XZ, P.J3_XZ
M_J2 = rotmat(math.radians(P.POSE_J2), (0, 1, 0), (J2P[0], 0, J2P[1]))
M_J3 = rotmat(math.radians(P.POSE_J3), (0, 1, 0), (J3P[0], 0, J3P[1]))
RX90 = rotmat(math.radians(90.0), (1, 0, 0))
place = lambda jxz: tmat((jxz[0], P.ACT_BACK_Y, jxz[1])) @ RX90
M2_UP, M2_OUT = M_J2 @ place(J2P), place(J2P)
M3_UP, M3_OUT = M_J2 @ place(J3P), M_J2 @ M_J3 @ place(J3P)
FO = M_J2 @ M_J3
REPOSE = {"back_spacer_j2": M_J2, "back_spacer_j3": M_J2, "vendor_spring_j2": M_J2, "vendor_spring_j3": M_J2,
          "flange_j3": FO, "vendor_sts3250_j4": FO}
MESH = {}
for d, drop in ((A2B, DROP), (C3, set())):
    for f in sorted(os.listdir(d)):
        if f.endswith(".stl") and f[:-4] not in drop:
            src = os.path.join(d, f)
            if LIGHT and d == A2B and os.path.exists(os.path.join(LIGHT, f)):
                src = os.path.join(LIGHT, f)
            m = trimesh.load_mesh(src, force="mesh")
            if f[:-4] in REPOSE:
                m.apply_transform(REPOSE[f[:-4]])
            MESH[f[:-4]] = m
for f in sorted(set(os.listdir(WR)) | set(os.listdir(WRB))):
    if f.endswith(".stl") and f[:-4] in WR_PARTS:
        MESH[f[:-4]] = trimesh.load_mesh(os.path.join(WRB if f[:-4] in WR_RB else WR, f), force="mesh")
for f in sorted(os.listdir(CYC)):
    if f.endswith(".stl"):
        n = f[:-4]; m = trimesh.load_mesh(os.path.join(CYC, f), force="mesh"); up = n in CYC_UP
        a = m.copy(); a.apply_transform(M2_UP if up else M2_OUT); MESH["cy2_" + n] = a
        b = m.copy(); b.apply_transform(M3_UP if up else M3_OUT); MESH["cy3_" + n] = b
for n, m in MESH.items():
    m.merge_vertices(); m.export(os.path.join(MESHDIR, n + ".stl"))

# joints from robot-os config (home chain positions, metres)
J = {"J1": ((0, 0, C.BASE_Z), (0, 0, 1)),
     "J2": ((C.D_J2[0], 0, C.BASE_Z + C.D_J2[2]), (0, 1, 0)),
     "J3": ((C.D_J2[0], 0, C.BASE_Z + C.D_J2[2] + C.U_J3[2]), (0, 1, 0))}
p3 = J["J3"][0]
p4 = (p3[0] + C.F_J4[0], 0, p3[2] + C.F_J4[2]); J["J4"] = (p4, (0, 1, 0))
p5 = (p4[0] + C.W_J5[0], 0, p4[2] + C.W_J5[2]); J["J5"] = (p5, (0, 0, 1))
p6 = (p5[0] + C.W_J6[0], 0, p5[2] + C.W_J6[2]); J["J6"] = (p6, (1, 0, 0))
TCP = (p6[0] + C.T_TCP[0], 0, p6[2])
LIM = {n: (C.JOINT_MIN[i], C.JOINT_MAX[i]) for i, n in enumerate(["J1", "J2", "J3", "J4", "J5", "J6"])}
# (force cap N.m, kp, kv, armature) - caps = REBUILD firmware (firmware/base-node/src/config.h)
STALL_3250, STALL_3215 = 4.90, 2.94
ACT = {"J1": (0.40 * STALL_3250, 40.0, 3.0, 0.01), "J2": (3.3, 300.0, 25.0, 0.032),
       "J3": (2.2, 200.0, 15.0, 0.032), "J4": (0.22 * STALL_3250, 60.0, 2.0, 0.006),
       "J5": (0.26 * STALL_3215, 40.0, 1.2, 0.004), "J6": (0.20 * STALL_3215, 15.0, 0.4, 0.004)}
if BEFORE:   # main: J2/J3 caps 3.0/2.0, no Feetech torque-limit writes (servos run to stall)
    ACT.update({"J1": (STALL_3250, 40.0, 3.0, 0.01), "J2": (3.0, 300.0, 25.0, 0.032), "J3": (2.0, 200.0, 15.0, 0.032),
                "J4": (STALL_3250, 60.0, 2.0, 0.006), "J5": (STALL_3215, 40.0, 1.2, 0.004), "J6": (STALL_3215, 15.0, 0.4, 0.004)})
BODIES = [
    ("base", None, ["base_plate", "base_link", "j1_cradle", "vendor_sts3250_j1", "base_reinf"]),
    ("upper_base", "J1", ["yaw_limit", "link1", "front_spacer_j2", "flange_j2"] + ["cy2_" + n for n in sorted(CYC_OUT)]),
    ("upper", "J2", ["upper_out", "upper_back", "back_spacer_j2", "back_spacer_j3", "vendor_spring_j2", "vendor_spring_j3"]
     + ["cy2_" + n for n in sorted(CYC_UP)] + ["cy3_" + n for n in sorted(CYC_UP)]),
    ("fore", "J3", ["front_spacer_j3", "flange_j3", "dogleg_l", "dogleg_r", "fore_l2", "fore_r2", "w_j4_cradle",
                    "wrist_pin", "vendor_sts3250_j4"] + ["cy3_" + n for n in sorted(CYC_OUT)]),
    ("wrist4", "J4", ["w_link4", "vendor_sts3215_j5"]),
    ("wrist5", "J5", ["w_link5_plate", "w_link5_cage", "vendor_sts3215_j6"]),
    ("grip", "J6", ["w_grip_frame", "vendor_sts3215_g", "vendor_gear_grip", "vendor_rack_u", "vendor_rack_d", "finger_u", "finger_d"]),
]
VMASS = {"vendor_sts3250_j1": 0.0745, "vendor_sts3250_j4": 0.0745, "vendor_sts3215_j5": 0.055,
         "vendor_sts3215_j6": 0.055, "vendor_sts3215_g": 0.055, "vendor_gear_grip": 0.008,
         "vendor_rack_u": 0.012, "vendor_rack_d": 0.012, "wrist_pin": 0.00095,
         "vendor_spring_j2": 0.006, "vendor_spring_j3": 0.006}
for k in ("cy2_", "cy3_"):
    VMASS.update({k + "vendor_motor": 0.085, k + "vendor_6808": 0.031, k + "vendor_6702a": 0.0036,
                  k + "vendor_6702b": 0.0036, k + "vendor_685": 0.0013, k + "vendor_magnet": 0.0005,
                  k + "vendor_as5600": 0.0015})
STEEL = ("vendor_ringpins", "vendor_outpins", "vendor_dowels")
FILL = {"housing": 0.80}
CYC_FULL = {"pin_ring", "front_ring", "disc1", "disc2", "carrier", "out_flange", "hub", "mag_puck"}

def part_mass(n):
    if n in VMASS:
        return VMASS[n]
    v = MESH[n].volume / 1e6     # m^3 -> use g/cc below
    base = n[4:] if n[:4] in ("cy2_", "cy3_") else n
    if base in STEEL:
        return MESH[n].volume * 7.85e-6
    if n[:4] in ("cy2_", "cy3_"):
        return MESH[n].volume * 1.31e-6 * (FILL.get(base, 1.0) if base in CYC_FULL or base in FILL else 1.0)
    return MESH[n].volume * 1.31e-6 * 0.6

f3 = lambda v: " ".join("%.5f" % x for x in v)
x = ['<mujoco model="soma_arm%s">' % TAG, '  <compiler meshdir="%s" angle="radian"/>' % os.path.basename(MESHDIR),
     '  <option gravity="0 0 -9.81" timestep="0.001" integrator="implicitfast"/>',
     '  <default><joint damping="0.05"/><geom contype="0" conaffinity="0" rgba="0.32 0.34 0.38 1"/></default>', '  <asset>']
for b in BODIES:
    for n in b[2]:
        x.append('    <mesh name="%s" file="%s.stl" scale="0.001 0.001 0.001"/>' % (n, n))
x += ['  </asset>', '  <worldbody>']
depth = 1
for bn, jn, ns in BODIES:
    pad = "  " * (depth + 1)
    x.append('%s<body name="%s">' % ("  " * depth, bn))
    if jn:
        pos, ax = J[jn]
        x.append('%s<joint name="%s" pos="%s" axis="%s" range="%.4f %.4f" armature="%.4f"/>' % (pad, jn, f3(pos), f3(ax), *LIM[jn], ACT[jn][3]))
    for n in ns:
        col = ' rgba="0.85 0.45 0.15 1"' if n.startswith("vendor_sts") or n.endswith("vendor_motor") else ""
        x.append('%s<geom name="g_%s" type="mesh" mesh="%s" mass="%.5f"%s/>' % (pad, n, n, part_mass(n), col))
    if bn == "grip":
        x.append('%s<site name="tcp" pos="%s" size="0.004"/>' % (pad, f3(TCP)))
        x.append('%s<body name="payload" pos="%s"><geom name="g_payload" type="sphere" size="0.012" mass="0.001" rgba="0.1 0.6 0.2 1"/></body>' % (pad, f3(TCP)))
    depth += 1
for bn in reversed(BODIES):
    depth -= 1; x.append('%s</body>' % ("  " * depth))
x += ['  </worldbody>', '  <actuator>']
for jn in ("J1", "J2", "J3", "J4", "J5", "J6"):
    cap, kp, kv, _ = ACT[jn]
    x.append('    <position name="%s" joint="%s" kp="%.1f" kv="%.2f" ctrlrange="%.4f %.4f" forcerange="%.3f %.3f"/>' % (jn, jn, kp, kv, *LIM[jn], -cap, cap))
x += ['  </actuator>', '  <keyframe><key name="home" qpos="0 0 0 0 0 0" ctrl="0 0 0 0 0 0"/></keyframe>', '</mujoco>']
open(os.path.join(HERE, "arm%s.xml" % TAG), "w").write("\n".join(x) + "\n")
open(os.path.join(HERE, "scene%s.xml" % TAG), "w").write('''<mujoco model="soma_arm_scene">
  <compiler meshdir="%s" angle="radian"/>
  <include file="arm%s.xml"/>''' % (os.path.basename(MESHDIR), TAG) + '''
  <visual><global offwidth="1280" offheight="960"/></visual>
  <worldbody>
    <light directional="true" pos="1 -1 2.5" dir="-0.4 0.4 -1" diffuse="0.8 0.8 0.8"/>
    <geom name="floor" type="plane" pos="0 0 -0.001" size="2 2 0.05" rgba="0.85 0.85 0.85 1"/>
  </worldbody>
</mujoco>
''')
tot = 0
for bn, jn, ns in BODIES:
    m = sum(part_mass(n) for n in ns); tot += m
    print("%-11s %.4f kg  (%d parts)" % (bn, m, len(ns)))
print("moving mass (excl. base) %.3f kg" % (tot - sum(part_mass(n) for n in BODIES[0][2])))
print("WROTE arm%s.xml scene%s.xml, TCP" % (TAG, TAG), TCP)
