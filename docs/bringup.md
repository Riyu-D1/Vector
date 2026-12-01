# SOMA first power-up checklist (bring-up) — carrier v1.3

Read this fully before touching the supply. **12 V / 8 A is real
energy** — enough to strip printed gears, burn a stalled servo or
weld a loose wire.

v1.3 adds a **hardware safety relay**: `MOTOR_EN` (IO40) drives Q3 →
relay K1 → `+12V_MOT` on J18/J20. The motors have NO power until
firmware deliberately closes it, and the NC e-stop loop on J19 can
drop it regardless of firmware. Prove that chain first — it is the
whole point of the board.

## Safety notes (always)

- 12 V 8 A brick → carrier XT60 → reverse-polarity FET Q2 → **6 A
  fuse F1**. Never bypass it.
- The e-stop is a **normally-closed** loop: J19 pin1 ↔ pin2 through
  the button. Loop open = relay coil path broken = motor rail dead.
  A cut/unplugged estop wire also estops — on purpose. The IO38 sense
  input (J9) only *reports* the loop state to firmware.
- 3S LiPo max if you ever swap the brick — no undervoltage cutoff.
- Keep clear of the arm sweep; even at the capped 3.7 A / 2.5 A
  (J2/J3 phase, F1 torque envelope) the 4008s can throw the links.
- Hot parts after a stall: motor bell, ESC board, servo case.

## Stage 0 — relay + e-stop proof, NO motors attached

1. Carrier only: ESP32-S3 in its socket. Nothing on J18/J20, J4–J6
   servo headers, or the CAN bus.
2. USB to the DevKit UART port. `python -m soma_arm.cli --port
   /dev/ttyXXX ping` → expect PONG fw **0x000200**.
3. `sense` → STATE: flags must show `MOTOR_EN=0`, `ARMED=0`,
   `ESTOP=0`, `CAN_ONLINE=0` (no ESCs yet), `can_ok_mask=0`.
4. **Multimeter on J18 pin 1 (+12V_MOT) vs GND: must read 0 V**
   even with 12 V on JP1 — the relay is open by default. Same on J20.
   Jumper J19 open → IO38 sense must show `ESTOP` in the next STATE.
5. Try `arm-motors` now: it must NOT close the relay — the latched
   ESTOP blocks phase 1 of the two-phase arm. STATE keeps
   `MOTOR_EN=0`, J18/J20 stay at 0 V.
6. Close J19, `clear-estop`, `arm-motors`: **the relay must now
   CLOSE** — phase 1 needs no ESC heartbeats (the drives are dead
   until the rail is live; that was the W1 deadlock). EVENT
   `MOTOR_EN_ON`, STATE b4 set, **J18/J20 read 12 V**. Then, with no
   ESCs connected, ~1.5 s after K1 closes the boot window expires:
   rail drops, EVENT `MOTOR_EN_OFF` **reason=6 (esc-boot-timeout)**,
   estop latches. `clear-estop` + `arm-motors` re-runs the same
   close→timeout→drop cycle. This is the check that matters most:
   if +12V_MOT never appears, or appears but never times out, power
   down and debug `motor_en_step()`/the K1/Q3/J19 wiring before
   anything else.
7. Press the NC e-stop during a boot window: coil path opens — the
   rail dies instantly regardless of firmware, and STATE must latch
   ESTOP requiring `clear-estop` + a fresh `arm-motors`.
8. Stop sending host frames >0.5 s → watchdog trips (flag b1), estop
   latches. `clear-estop` to recover.

**Do not continue until the relay has proven it closes on command,
drops on boot timeout, and dies on e-stop.**

## Stage 1 — ESC boot under the live rail

9. One B-G431B-ESC1 flashed as node 2, powered **only from J18**
   (`+12V_MOT` — the final wiring; no bench supply, no ST-LINK power
   while testing this path). CANH/CANL to the carrier's TJA1051T/3
   header; both ends ~120 Ω.
10. `arm-motors` → K1 closes, J18 goes live, the ESC boots and must
    answer the 200 ms ping round-robin **within ~1.5 s**: STATE
    `can_ok_mask` bit0 sets, `MOTOR_EN` stays on (phase ARMED).
    `READ_PARAM 0 2 0x0E` → fw version. If the heartbeat never
    appears the rail drops `ESC_BOOT_TIMEOUT` after ~1.5 s — debug
    CAN wiring/termination, then `clear-estop` + `arm-motors`.
11. **One-ESC-missing test:** with only node 2 on the bus (node 3
    unplugged), `arm-motors` → the rail must still close, then drop
    ~1.5 s later reason=6 because the second ESC never heartbeated.
    Repeat the J19 e-stop press with the meter on J18 while armed:
    rail must die instantly, EVENT `MOTOR_EN_OFF` reason=1, and
    `arm-motors` alone won't restore it until `clear-estop` +
    `arm-motors` again — while the loop is open the relay physically
    can't close.
12. Kill the host stream >0.5 s with the rail live → watchdog drops
    MOTOR_EN (reason=2) and NMT ESTOP goes out on CAN.

## Stage 2 — one joint, on the bench

13. ESC powered (motor rail now live via J18/J20 or bench supply),
    rotor free — no cycloidal output load. `mode 2 2` (NMT CALIBRATE)
    — the motor twitches/rotates slowly, stores encoder offset +
    direction; STATUS b2 sets.
14. `mode 2 3` (NMT HOME): the joint creeps toward the hard stop at
    `HOME_SPEED_RADS`, stalls at `HOME_CURRENT_A`, sets output zero at
    the stop + `HOME_STOP_RAD` offset; STATUS b4 (homed) sets.
    **Do this once with your hand ready to kill power — the hard-stop
    offset and homing current are UNVERIFIED.**
15. `enable` → position hold. Small `move-joints` on J2 only
    (±0.1 rad) — verify direction and that `sense` pos tracks in
    **output** radians (0.1 rad out = 4 motor turns — expect to hear
    it spin).
16. 60 s hold → check ESC + motor temperature. Warm is fine;
    too-hot-to-touch is not (lower CURRENT_LIMIT_A).
17. Repeat for J3 (node 3, `CAN_TERM` on if it's the last node).

## Stage 3 — Feetech servos

18. One STS3215 on bus A, id 4. `sense` → pos J4 responds.
    `set_servo_reg`/`READ_PARAM bus=1` for raw access.
19. If no response: 1 Mbps on this wiring is UNVERIFIED — scope the
    line or drop `FT_BAUD` to 500000 both sides and retry.
20. Add J5 (id 5), J6 (id 6), gripper (id 7), then J1 STS3250
    (id 1 — set its id on the bench before installing).
    Verify each moves and reports a sane position.

## Stage 4 — assembled arm

21. All joints powered, e-stop loop closed. `arm-motors` → `enable`.
22. `demo` in sim first, then the same path at `--speed 0.2` on
    hardware. Hand near the e-stop.
23. `sense` every second while moving — `can_ok_mask` 0x03, MOTOR_EN
    stays up, servo temps sane.
24. Only then payload tests: start empty, add load gradually —
    `max-payload` on the CLI gives the per-pose derated limit
    (J4 collapses it at full reach — expected, that's the derating
    doing its job).

## Stage 5 — bench measurements (before any payload test)

Four CLI tools in `software/robot-os/bringup/` close the REPORT_REBUILD
§11 bench items (#4 backlash gate, #6 [U] actuator constants, #8 J1 torque
limit). Run them from `software/robot-os` after Stages 0–4 pass, with
the motors armed (`arm-motors`, `enable`; every tool refuses otherwise).

```bash
cd software/robot-os
PYTHONPATH=. python3 -m bringup.<tool> --port /dev/ttyUSB0 [options]
PYTHONPATH=. python3 -m bringup.<tool> --sim          # dry run on the mock bench
```

Each run is appended to `docs/bringup_results/<YYYY-MM-DD>.json`
(inputs, every raw sample, the fit, the verdict). A tool that wants to
change a firmware constant prints the proposal and asks `[y/N]`; only
`y` edits **both** `firmware/base-node/src/config.h` and
`software/robot-os/soma_arm/config.py`, after which it re-reads both and
fails loudly if the mirror disagrees. `--no-update` never asks. After a
change: re-run `python -m pytest -q`, rebuild + flash the base node
(`uv tool run --no-cache --from platformio==6.1.18 pio run -t upload` in
`firmware/base-node`), and `arm-motors` again so the new servo limits
are written. Commit the results file with the change.

Run order: **servo_load → j1_friction** (j1 uses the servo_load
calibration), then **backlash** and **efficiency** per actuator.

### 5.1 Backlash — `bringup.backlash` (gate: print list "Actuator build actions" 3)

Do this after the 200-rev greased run-in. Gate = `config.BACKLASH_ACCEPT_DEG`
/ `BACKLASH_REJECT_DEG` (checked against `rebuild/PRINT_LIST_REBUILD.md`
by the test suite). Exit code 0 PASS, 2 MARGINAL (rework, not accepted),
1 FAIL.

**locked-motor (default, the print-list method)** — the ESC holds the
motor in position; you load the output.

1. Clamp the module (or the arm with J2 vertical) so the output lever
   is free. Fix a lever to the output flange with a hook at radius
   `r_lever` (0.10–0.20 m).
2. Output sensor: a dial indicator touching the lever at radius
   `r_dial` (`--sensor dial`, reading in mm, + = output turning +) or
   a digital inclinometer on the lever (`--sensor incl`, degrees).
3. `python -m bringup.backlash --port ... --joint J2 --tmax 1.0`.
   Enter `r_lever` / `r_dial`. For every step the tool prints the
   mass to hang and on which side (0 → +T_max → 0 → −T_max → 0 → +T_max,
   4 steps per side); hang it, let it settle, press Enter, type the
   sensor reading.
4. The motor-side encoder is logged at every step and subtracted, so a
   soft position loop does not count as backlash. The tool fits the
   loaded branches (|T| ≥ 0.4 T_max) and reports the zero-torque
   intercept distance (= backlash) and the mesh stiffness.

**locked-output (automatic cross-check)** — `--method locked-output`:
clamp the output link to the bench, motor free. The tool drops the
phase-current clamp to 1.0 A, sweeps the motor ±1.6° (output units)
through the lost motion in 0.02° steps, reads the motor encoder + iq and
reports the dead-band width between the contact intercepts (at the
measured free-running friction torque). The current clamp is restored
to `CURRENT_LIMIT_A` afterwards, even on error. Stiffness here is
motor-side (includes 1/η).

If not PASS: reprint both discs with the slicer XY contour/hole
compensation per the print list and repeat; do not load the joint above
0.25 kg until a unit passes.

### 5.2 Actuator efficiency — `bringup.efficiency` (J2, REPORT_REBUILD #6)

1. J2 module on the bench, output lever with **0.5 kg at 0.20 m**
   (`--mass`, `--radius`). Weigh the lever; enter its self-moment about
   the axis at horizontal (N·m, 0 if negligible).
2. Jog J2 until the lever is level (spirit level), press Enter.
3. The tool holds 5 s (iq logged 3 s), then sweeps ±12° about
   horizontal at 0.10 rad/s in each direction and keeps the samples
   within ±5° of horizontal (speed ramps dropped).
4. Per direction: η = T / (iq·Kt·40) with T = (m g r + M_lever)·cos(θ−θ_h).
   The direction with the larger |iq| is **raise** (η_fwd); for
   **lower** the same ratio is > 1 when the load back-drives
   (η_back = 1/ratio). Hold is reported for reference only (it sits
   inside the static-friction band).
5. If **η_fwd > 0.75** the [U] GEAR_EFF 0.7 under-states what the joint
   delivers at its current clamp. The tool recommends
   `J2_TORQUE_CAP_NM = 3.3 × 0.7 / η_fwd`: the delivered torque at the
   clamp returns to the SF-2 verified 3.3 N·m, and I_cap·Kt·40 =
   cap/0.7 ≤ 4.71 N·m. It warns that the planner cap mirror drops with it
   (0.38 kg at full reach, 3.06 N·m, is then refused) and offers the
   alternative `GEAR_EFF = η_fwd` with the cap unchanged (same current
   clamp). Answer `y` to at most one of them.

### 5.3 Servo load calibration — `bringup.servo_load` (all STS, REPORT_REBUILD #6)

1. Per servo (ids 1, 4, 5, 6, 7 — one at a time, `--ids`): a lever on
   the horn; hook a spring scale at radius `--radius` (default 0.05 m),
   scale anchored to the bench, lever pushing in the servo's + direction.
2. The tool writes torque-limit register 48 to 50/75/100/125 % of the
   configured value, drives the horn 200 counts into the scale (the
   servo stalls at its limit), averages Present_Load (reg 60) and asks
   for the scale reading (N, or `--unit kg`).
3. It fits torque vs register and torque vs Present_Load, prints the
   measured torque at the configured register against the assumed
   register/1000 × stall, and proposes the register that gives the design
   torque if it differs by > 2 counts / 2 %. The configured register is
   written back to the servo when it finishes.

### 5.4 J1 friction/inertia — `bringup.j1_friction` (REPORT_REBUILD #8)

1. Put the arm in an extended pose (J2→TCP horizontal reach ≥ 0.30 m,
   checked by FK — e.g. `move-joints 0 1.05 -1.31 0 0 0`, reach 0.37 m), J1 near 0.
2. `python -m bringup.j1_friction --port ... --swing 60 --cycles 3`.
   J1 runs between ±swing (refused if that leaves ±150°) at the base
   node's goal speed 600 counts/s; Present_Load is logged at 25 Hz.
3. Load units → N·m with the latest servo_load fit for id 1 (else the
   nominal 4.90/1000 [U], flagged). Reported: cruise friction,
   acceleration peak, and **new limit = max(1.5 × peak, 25 % of stall)**
   as a register value; `y` writes it to `FT_TORQUE_LIMIT[J1]` /
   `SERVO_TORQUE_LIMIT[0]`.

### Tests

`python -m pytest -q tests/test_bringup.py` runs every tool against
`bringup/mock_hw.py`: the real host-link frames into a mock base node
that talks to mock ESCs through `can_proto` SDO/PDO frames and to mock
STS servos through `feetech` packets. Each mock has known truth values
(backlash, stiffness, efficiency, friction, register and load-reading
gain errors). The tests check that each tool recovers those values,
gives the right PASS/MARGINAL/FAIL, writes its results file, and edits
temp copies of `config.h`/`config.py` only on `y`.

## If something trips

- Fuse blows → find the short first (usually servo stall or a motor
  phase). The 6 A fuse protects wiring, not parts.
- Watchdog keeps tripping → host streaming too slow; raise the rate
  — never disable it.
- MOTOR_EN won't arm → STATE flags + the `MOTOR_EN_OFF` event arg
  say exactly which condition failed (see `docs/host-protocol.md`).
- CAN errors spam → check both terminations, twisted pair, common
  GND between carrier and ESC boards.
- Relay chatters or won't hold → check the J19 loop wiring and the
  Q3/R11/R12 stage (K1 pad map is UNVERIFIED — confirm against the
  Songle SRD-12VDC-SL-A datasheet if the coil behaves oddly).
