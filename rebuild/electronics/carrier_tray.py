"""rebuild/electronics/carrier_tray.py - printed electronics tray for the
soma-carrier v1.3 board (135 x 115 mm, 4x M3 at (4,4)/(131,4)/(4,111)/(131,111)
from order/pcb13_fix) + the two B-G431B-ESC1 boards (30 x 41 mm [S ST UM2516]).

Audit finding: the carrier does not fit anywhere on the base - the base
plate is 140 x 200 mm with the 92 x 92 mm J1 drum in the middle, leaving
two 54 mm strips (y 46..100); nothing in the CAD/BOM located the board or
the ESCs.  This tray sits on the desk against the base plate's +y edge and
bolts to the plate top with two tabs (2x M3 into heat-set inserts pressed
into Ø4.6 x 5.7 pockets drilled in the plate strip at x = +-40, y = 92).
Frame: same as the arm assembly (plate top z 17.3, plate edge y = +100,
desk z = 3.3).  Prints flat (floor down) on the A1, PETG-CF, 4 walls 25 %.
"""
import os
from build123d import Box, Cylinder, Pos, export_stl, export_step, Align
H = os.path.dirname(os.path.abspath(__file__))
MIN = (Align.MIN, Align.MIN, Align.MIN)
def box(x0, x1, y0, y1, z0, z1):
    return Pos(x0, y0, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=MIN)
def cyl(x, y, d, z0, z1):
    return Pos(x, y, z0) * Cylinder(d / 2, z1 - z0, align=(Align.CENTER, Align.CENTER, Align.MIN))

Z0 = 3.3                      # desk
FLOOR, WALL, WH = 3.0, 2.4, 30.0
X0, X1 = -75.0, 75.0          # 150 wide (along x, centred on the arm)
Y0, Y1 = 100.5, 100.5 + 176.0 # 0.5 off the plate edge; 176 deep (fits the 256 bed)
PCB_X0, PCB_Y0 = -67.5, Y0 + 52.0          # board origin (its (0,0) corner)
PCB_HOLES = [(4, 4), (131, 4), (4, 111), (131, 111)]
STANDOFF_D, STANDOFF_H = 8.0, 8.0          # PCB underside 8 mm above the floor
INSERT = (4.6, 5.7)                        # M3 heat-set pocket (BOM line)
ESC = (31.0, 42.0)                         # pocket per ESC board (+0.5/side)

t = box(X0, X1, Y0, Y1, Z0, Z0 + FLOOR)
t += box(X0, X1, Y0, Y1, Z0, Z0 + WH) - box(X0 + WALL, X1 - WALL, Y0 + WALL, Y1 - WALL, Z0 + FLOOR, Z0 + WH + 1)
for hx, hy in PCB_HOLES:
    x, y = PCB_X0 + hx, PCB_Y0 + hy
    t += cyl(x, y, STANDOFF_D, Z0 + FLOOR - 0.01, Z0 + FLOOR + STANDOFF_H)
    t -= cyl(x, y, INSERT[0], Z0 + FLOOR + STANDOFF_H - INSERT[1], Z0 + FLOOR + STANDOFF_H + 0.1)
for cx in (-37.0, 37.0):                  # ESC bays in front of the board (y Y0+4 .. Y0+48)
    t += box(cx - ESC[0] / 2 - 2, cx + ESC[0] / 2 + 2, Y0 + 3, Y0 + 3 + ESC[1] + 4, Z0 + FLOOR - 0.01, Z0 + FLOOR + 4)
    t -= box(cx - ESC[0] / 2, cx + ESC[0] / 2, Y0 + 5, Y0 + 5 + ESC[1], Z0 + FLOOR + 1.5, Z0 + FLOOR + 5)
for sx in (-40.0, 40.0):                  # tabs onto the base plate top (z 17.3), M3 clearance
    t += box(sx - 8, sx + 8, 84.0, Y0 + WALL, 17.3, 21.3)
    t -= cyl(sx, 92.0, 3.4, 17.0, 22.0)
t -= box(-20, 20, Y0 - 1, Y0 + WALL + 1, Z0 + 12, Z0 + WH + 1)    # cable notch toward the base (servo bus, CAN, motor rail)
t -= box(X1 - WALL - 1, X1 + 1, Y1 - 60, Y1 - 30, Z0 + 10, Z0 + 22) # side port: XT60 / USB-C / e-stop leads
export_stl(t, os.path.join(H, "carrier_tray.stl"), tolerance=0.05)
export_step(t, os.path.join(H, "carrier_tray.step"))
b = t.bounding_box()
print("carrier_tray vol %.1f cc  bbox %.1f x %.1f x %.1f" % (t.volume / 1000, b.size.X, b.size.Y, b.size.Z))
