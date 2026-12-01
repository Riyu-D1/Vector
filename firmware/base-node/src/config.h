/* config.h — SOMA v3 base-node constants. Mirror of
 * software/robot-os/soma_arm/config.py — keep in sync. */
#pragma once

/* CAN bus: classical CAN 2.0B, 1 Mbit/s (spec), TJA1051T/3 on J15.
 * Only J2/J3 are CAN joints now (J1 = STS3250 servo on bus A). */
#define CAN_JOINT_NODES   { 2, 3 }        /* J2, J3 */
#define CAN_N_JOINTS      2

/* Feetech bus A: J1 STS3250 id 1, J4 STS3250 id 4, J5/J6 STS3215 id 5/6,
 * gripper STS3215 id 7 — factory baud, spec flags 1 Mbps UNVERIFIED on this
 * wiring; drop to 500000 if the bus is flaky. */
#define FT_BAUD           1000000L
#define FT_SERVO_IDS      { 1, 4, 5, 6, 7 }
#define FT_N_SERVOS       5
#define FT_CMD_SPEED      600             /* counts/s goal speed (~88 deg/s) */
/* REBUILD: torque ceilings written to each servo's SRAM torque-limit
 * register (48, 0..1000 = 0..100 % of stall) at boot and on every ARM -
 * the register reloads from EEPROM max-torque on power-up, so it is
 * re-asserted rather than trusted.  Order = FT_SERVO_IDS (J1, J4, J5, J6,
 * GRIP).  Each is >= 1.3x the joint's worst static torque in the payload
 * envelope (0.38 kg anywhere / 0.5 kg close-in) and keeps a stalled
 * servo from loading the printed wrist far past its FEA load case:
 *   J1 40 % x 4.90 = 1.96 N·m   J4 22 % x 4.90 = 1.08 (static 0.85)
 *   J5 26 % x 2.94 = 0.76 (0.58) J6 20 % x 2.94 = 0.59 (0.01)
 *   GRIP 15 % x 2.94 = 0.44 N·m -> ~27 N per finger (m1 16T, r 8 mm)
 * Mirror: software/robot-os/soma_arm/config.py SERVO_TORQUE_LIMIT. */
static const uint16_t FT_TORQUE_LIMIT[FT_N_SERVOS] = { 400, 220, 260, 200, 150 };
#define FT_READ_TIMEOUT_MS 8

/* 7 command channels: J1..J6 + GRIP (index 6, gripper jaw) */
#define ARM_N_CHAN        7
#define CH_J1 0
#define CH_J2 1
#define CH_J3 2
#define CH_J4 3
#define CH_J5 4
#define CH_J6 5
#define CH_GRIP 6

/* channel index per CAN slot / servo slot */
static const uint8_t CAN_JOINT_CHAN[CAN_N_JOINTS] = { CH_J2, CH_J3 };
static const uint8_t FT_SERVO_CHAN[FT_N_SERVOS]   = {
    CH_J1, CH_J4, CH_J5, CH_J6, CH_GRIP };

/* joint limits (rad) — from sim/STATUS-sim.md joint ranges
 * (J1 ±150, J2 -120..+70, J3 -180..+30, J4 ±70, J5 ±70,
 * J6 ±180 deg); J1 clipped to ±150 = 2.5 deg clear of the printed
 * yaw hard stop - measured SYMMETRIC engagement beyond +-152.5
 * (fullcheck arm-fullfix; the old "-152.5..+180 free range" note was
 * a sweep-truncation artifact);
 * jaw 0..1.4 rad UNVERIFIED (calibrate on bench). */
static const float Q_MIN[ARM_N_CHAN] = {
    -2.6180f, -2.0944f, -3.1416f, -1.2217f, -1.2217f, -3.1416f, 0.0f };
static const float Q_MAX[ARM_N_CHAN] = {
     2.6180f,  1.2217f,  0.5236f,  1.2217f,  1.2217f,  3.1416f, 1.4f };

/* Driver phase-current caps (A) for J2/J3 — REBUILD envelope, UPGRADE cyclo6 modules
 * (REPORT_REBUILD.md sec. 4/6):
 *   T_out = I_phase x KT_MOTOR_NM_A x GEAR_RATIO x GEAR_EFF <= cap
 *   J2 3.3 N·m -> 3.3/(0.0289*40*0.7) = 4.08 A  (real worst static 3.05:
 *                 0.38 kg at full horizontal reach, +8 % dynamic share)
 *   J3 2.2 N·m -> 2.2/(0.0289*40*0.7) = 2.72 A  (worst static 1.95:
 *                 0.5 kg close-in, +13 %)
 * Sized at the [U] efficiency 0.7 so the arm can LIFT those loads; the
 * motor-driven upper bound (eta -> 1, stall into an obstacle) is
 * I x Kt x 40 = 4.71 / 3.14 N·m - a fault case for the disc contact model:
 * cyclo6 lobe SF 1.69-1.95 there at <= 0.05 mm effective clearance
 * (rebuild/cyclo6/motor_bound.txt); SF >= 2.05 up to the 3.3 cap.
 * Pushed to each ESC via SDO_CURRENT_LIMIT_A at boot; the ESC clamps
 * to the same ceiling itself. Kt / efficiency are [U] — bench-verify. */
#define KT_MOTOR_NM_A     0.0289f   /* Tarot 4008 330KV estimate [U]   */
#define GEAR_RATIO        40.0f     /* printed cycloidal 40:1          */
#define GEAR_EFF          0.7f      /* cycloidal efficiency [U]        */
#define J2_TORQUE_CAP_NM  3.3f      /* REBUILD output caps (cyclo6)    */
#define J3_TORQUE_CAP_NM  2.2f
#define J2_PHASE_LIMIT_A  (J2_TORQUE_CAP_NM / \
                           (KT_MOTOR_NM_A * GEAR_RATIO * GEAR_EFF))
#define J3_PHASE_LIMIT_A  (J3_TORQUE_CAP_NM / \
                           (KT_MOTOR_NM_A * GEAR_RATIO * GEAR_EFF))
static const float PHASE_CURRENT_LIMIT_A[CAN_N_JOINTS] = {
    J2_PHASE_LIMIT_A, J3_PHASE_LIMIT_A };

/* J2/J3 output velocity cap (rad/s) — slow, smooth motion only; the
 * ESC enforces the same limit motor-side (VEL_LIMIT_OUT). */
#define JOINT_VEL_LIMIT_OUT_RADS  0.5f

/* rates */
#define JOINT_LOOP_HZ     100             /* RPDO2 + servo goal update    */
#define STATE_TX_HZ       25              /* LK_STATE telemetry           */
#define FT_TELEM_DIV      5               /* servo telemetry = loop/5 = 20 Hz */
#define HOST_TIMEOUT_MS   500             /* watchdog: no frame -> drop   */
#define CAN_PING_PERIOD_MS 200            /* RPDO1 heartbeat probe        */
#define CAN_ALIVE_MS      400             /* ESC heartbeat freshness      */
#define ESC_BOOT_WINDOW_MS 1500           /* two-phase arm: every ESC must
                                           * heartbeat within this of K1
                                           * closing (motor_en.c param)  */

/* conversions */
#define FT_COUNTS_PER_RAD (4096.0f / 6.283185307f)
#define FT_CENTER         2048

#define FW_VERSION        0x000300u       /* 0.3.0 — REBUILD caps + servo torque limits */
