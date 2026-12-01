"""SOMA bench bring-up tools (REPORT_REBUILD.md sec. 11 issues #4, #6, #8).

  python -m bringup.backlash    locked-motor / locked-output backlash vs the print-list gate
  python -m bringup.efficiency  J2 actuator efficiency (0.5 kg at 0.20 m) + torque-cap advice
  python -m bringup.servo_load  STS Present_Load vs spring-scale calibration
  python -m bringup.j1_friction J1 friction/inertia at 600 counts/s -> torque-limit register

Every tool writes docs/bringup_results/<date>.json and only edits the
firmware/base-node/src/config.h <-> soma_arm/config.py mirror after an
explicit operator confirmation.  `--sim` runs against bringup.mock_hw
(protocol-level mock serial link, mock CAN ESCs and mock STS servos).
"""
