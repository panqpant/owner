"""The road events' sheep and the hidden garden gnome (vault: Road Events and Secrets), in one FBX.

python art/assets/sheep_gnome.py [--preview]
Writes art/export/sheep_gnome.fbx: meshes Traffic_Sheep (3.6 studs tall) and Traffic_Gnome (4.4), feet at z = 0, front +Y.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lib  # noqa: E402
from lib import Mesh  # noqa: E402


def sheep():
    m = Mesh("Traffic_Sheep")
    m.sphere(1.25, (0, -0.1, 2.05), "cream", scale=(1, 1.35, 0.92), segments=14, rings=9)
    for k in range(9):  # woolly lumps: two rows round the body and one along the back
        a = k / 9 * math.tau
        m.sphere(0.55, (math.cos(a) * 0.95, -0.1 + math.sin(a) * 1.3, 2.05 + 0.25 * (k % 2)), "white", segments=8, rings=6)
    for k in range(4):
        m.sphere(0.6, (0.12 * (-1) ** k, -1.1 + k * 0.62, 2.95), "white", segments=8, rings=6)
    m.sphere(0.6, (0, 1.75, 2.75), "charcoal", scale=(0.8, 1.15, 0.95), segments=12, rings=8)  # face
    m.sphere(0.5, (0, 1.45, 3.25), "white", scale=(1.1, 0.9, 0.7), segments=8, rings=6)  # fringe
    for sx in (-1, 1):
        m.sphere(0.3, (sx * 0.62, 1.5, 2.85), "charcoal", scale=(1.3, 0.5, 0.6), rot=(0, sx * 25, 0), segments=8, rings=6)  # ears
        m.sphere(0.17, (sx * 0.27, 2.28, 2.95), "white", segments=8, rings=6)
        m.sphere(0.09, (sx * 0.27, 2.43, 2.95), "black", segments=6, rings=5)
        for y in (-0.95, 0.75):
            m.cyl(0.2, 1.3, (sx * 0.6, y, 0.65), "charcoal", segments=8, bevel=0.03)
    m.sphere(0.32, (0, -1.85, 2.3), "white", segments=8, rings=6)  # tail
    return m.done()


def gnome():
    m = Mesh("Traffic_Gnome")
    for sx in (-1, 1):
        m.sphere(0.42, (sx * 0.4, 0.2, 0.25), "darkbrown", scale=(0.9, 1.4, 0.65), segments=10, rings=7)  # boots
        m.cyl(0.24, 1.0, (sx * 0.95, 0.15, 1.35), "blue", rot=(-20, sx * -22, 0), segments=8, r2=0.18, bevel=0.03)  # arms
        m.sphere(0.22, (sx * 1.1, 0.35, 0.9), "skin", segments=8, rings=6)
    m.cyl(0.95, 1.5, (0, 0, 1.15), "blue", segments=14, r2=0.62, bevel=0.1)  # coat
    m.cyl(0.9, 0.2, (0, 0, 0.95), "black", segments=14, bevel=0.03)  # belt
    m.box((0.36, 0.1, 0.28), (0, 0.9, 0.95), "gold", bevel=0.03)
    m.sphere(0.66, (0, 0, 2.2), "skin", segments=12, rings=9)
    m.sphere(0.62, (0, 0.4, 1.8), "white", scale=(1, 0.6, 1.15), segments=10, rings=8)  # beard
    m.sphere(0.19, (0, 0.72, 2.25), "coral", segments=8, rings=6)  # nose
    for sx in (-1, 1):
        m.sphere(0.24, (sx * 0.2, 0.68, 2.05), "white", scale=(1.3, 0.6, 0.6), rot=(0, sx * 15, 0), segments=8, rings=6)  # moustache
        m.sphere(0.09, (sx * 0.25, 0.6, 2.45), "black", segments=6, rings=5)
    m.cyl(0.8, 0.22, (0, 0, 2.62), "red", segments=14, bevel=0.06)  # the hat and its floppy tip
    m.cyl(0.68, 1.1, (0, -0.05, 3.2), "red", rot=(6, 0, 0), segments=14, r2=0.25, bevel=0.03)
    m.cyl(0.25, 0.65, (0, -0.22, 3.98), "red", rot=(28, 0, 0), segments=10, r2=0.05, bevel=0.02)
    return m.done()


lib.reset()
objs = [sheep(), gnome()]
info = lib.export("sheep_gnome", objs)
print(info)
if "--preview" in sys.argv:
    objs[1].location.x = 4
    print(lib.preview("sheep_gnome", objs))
