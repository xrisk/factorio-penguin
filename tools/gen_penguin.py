#!/usr/bin/env python3
"""
Parametric penguin sprite generator for the Factorio `penguin-character` mod.

Draws a top-down/3-4-view penguin at an arbitrary facing orientation and waddle
phase using ImageMagick `-draw` primitives (no PIL needed). One renderer drives
every animation state; sheets are assembled rows=directions, cols=frames
(line_length = frame_count), matching the base game's layout.

Direction convention (verified against base game): index 0 = North (facing away),
increasing clockwise. orientation = index / direction_count ; theta = orientation*2pi.

Usage:
    gen_penguin.py contact   # write preview contact sheets to /tmp for inspection
    gen_penguin.py build     # write final animation sheets into ../penguin-character/graphics
"""
import math, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
GFX = os.path.normpath(os.path.join(HERE, "..", "penguin-character", "graphics"))

FW, FH = 72, 92          # frame size (px), scale=0.5 in-game
CX, CY = 36, 46          # frame center == body center
KV = 0.55                # vertical foreshorten for the 3/4 camera

BLACK   = "rgb(20,20,22)"
WHITE   = "rgb(248,248,248)"
ORANGE  = "rgb(255,155,26)"
ORANGE_D= "rgb(201,118,0)"
GREEN   = "rgb(60,214,92)"
GREEN_D = "rgb(28,140,54)"
EYE     = "rgb(15,15,18)"
NAPE    = "rgb(34,34,38)"

def vec(theta):
    """screen facing unit vector; theta=0 -> north(away), +x=east, +y=toward viewer."""
    return math.sin(theta), -math.cos(theta)

def f2(v): return f"{v:.2f}"

# ---- MVG primitive helpers (append strings to an ops list) -------------------
def ellipse(ops, color, cx, cy, rx, ry):
    ops.append(f"fill {color} stroke none ellipse {f2(cx)},{f2(cy)} {f2(rx)},{f2(ry)} 0,360")

def circle(ops, color, cx, cy, r):
    ellipse(ops, color, cx, cy, r, r)

def polygon(ops, color, pts, outline=None, ow=1.0):
    s = " ".join(f"{f2(x)},{f2(y)}" for x, y in pts)
    if outline:
        ops.append(f"fill {color} stroke {outline} stroke-width {f2(ow)} polygon {s}")
    else:
        ops.append(f"fill {color} stroke none polygon {s}")

def capsule(ops, color, x0, y0, x1, y1, w):
    ops.append(f"stroke {color} stroke-width {f2(w)} stroke-linecap round fill none "
               f"line {f2(x0)},{f2(y0)} {f2(x1)},{f2(y1)}")

# ---- shared layout (so body + belly-mask stay pixel-aligned) -----------------
def layout(theta, phase, motion):
    fx, fy = vec(theta)
    sway = motion.get("sway", 0.0) * math.sin(phase)
    bob  = motion.get("bob", 0.0) * (0.5 - 0.5 * math.cos(2 * phase))
    lean = motion.get("lean", 0.0) * math.sin(phase)
    X0, Y0 = CX + sway, CY - bob
    # head leans toward facing during a "peck"
    HCx = X0 + lean * fx * 6
    HCy = (Y0 - 16) + lean * fy * KV * 6
    toward = fy  # +1 south(front), -1 north(back)
    belly_vis = max(0.0, 0.18 + 0.82 * (0.5 + 0.5 * fy))
    BCx = X0 + fx * 7
    BCy = Y0 + 4 + fy * KV * 6
    brx = 10.5 * max(0.30, belly_vis)
    bry = 17.0 * max(0.42, 0.5 + 0.5 * fy)
    return dict(fx=fx, fy=fy, X0=X0, Y0=Y0, HCx=HCx, HCy=HCy,
                toward=toward, belly_vis=belly_vis, BCx=BCx, BCy=BCy, brx=brx, bry=bry,
                foot=motion.get("foot", 0.0), phase=phase)

# ---- body layer --------------------------------------------------------------
def body_ops(theta, phase, motion, gun=False):
    L = layout(theta, phase, motion)
    fx, fy = L["fx"], L["fy"]
    X0, Y0 = L["X0"], L["Y0"]
    HCx, HCy = L["HCx"], L["HCy"]
    perp = (math.cos(theta), math.sin(theta))
    ops = []

    # feet (behind body; bottoms peek out below)
    fa = L["foot"]
    fL, fR = math.sin(phase) * fa, math.sin(phase + math.pi) * fa
    ellipse(ops, ORANGE, X0 - 7 + fL * 2.2, 80 - max(0, fL) * 2.0, 5.0, 3.0)
    ellipse(ops, ORANGE, X0 + 7 + fR * 2.2, 80 - max(0, fR) * 2.0, 5.0, 3.0)

    # body
    ellipse(ops, BLACK, X0, Y0, 18, 26)

    # nape highlight when facing away, to give the black blob some form
    if fy < -0.15:
        circle(ops, NAPE, HCx, HCy - 4, 9.0 * min(1.0, -fy + 0.3))

    # belly (white)
    if L["belly_vis"] > 0.18:
        ellipse(ops, WHITE, L["BCx"], L["BCy"], L["brx"], L["bry"])

    # eyes
    toward = L["toward"]
    def eye(ex, ey):
        circle(ops, WHITE, ex, ey, 2.7)
        circle(ops, EYE, ex + fx * 1.0, ey + fy * KV * 1.0, 1.5)
    if toward > 0.05:                       # front: two eyes
        for sgn in (-1, 1):
            ex = HCx + fx * 3 + perp[0] * 6 * sgn
            ey = HCy + fy * KV * 3 + perp[1] * KV * 6 * sgn
            eye(ex, ey)
    elif toward > -0.35:                     # side/3-4: single near eye
        eye(HCx + fx * 5, HCy + fy * KV * 5)
    # else facing away: no eyes

    # beak
    vb = max(0.0, 0.5 + 0.5 * fy + 0.35 * abs(fx))
    if vb > 0.22:
        w = 4.5 * min(1.1, max(0.35, vb))
        bcx, bcy = HCx + fx * 5, HCy + fy * KV * 5 + 2
        tipx, tipy = HCx + fx * 13, HCy + fy * KV * 13 + 2
        pl = (bcx + perp[0] * w, bcy + perp[1] * KV * w)
        pr = (bcx - perp[0] * w, bcy - perp[1] * KV * w)
        polygon(ops, ORANGE, [(tipx, tipy), pl, pr], outline=ORANGE_D, ow=0.8)

    # water pistol (toy, green) held toward facing
    if gun:
        HPx = X0 + fx * 14 + 2
        HPy = Y0 + 7 + fy * KV * 12
        bx1 = HPx + fx * 15
        by1 = HPy + fy * KV * 15
        capsule(ops, BLACK, X0 + fx * 7, Y0 + 5, HPx, HPy, 5.5)   # flipper holding it
        capsule(ops, GREEN_D, HPx - fx * 4, HPy - fy * KV * 4, HPx + fx * 2, HPy + fy * KV * 2, 8.5)  # tank
        capsule(ops, GREEN_D, HPx, HPy, bx1, by1, 8.0)            # barrel outline
        capsule(ops, GREEN, HPx, HPy, bx1, by1, 5.5)              # barrel
        capsule(ops, GREEN, HPx, HPy, HPx, HPy + 6, 5.0)         # grip
        circle(ops, ORANGE, bx1, by1, 2.6)                        # nozzle
    return ops

# ---- belly mask layer (team color) ------------------------------------------
def mask_ops(theta, phase, motion):
    L = layout(theta, phase, motion)
    ops = []
    if L["belly_vis"] > 0.18:
        # inset slightly so a white belly rim remains on the body layer
        ellipse(ops, WHITE, L["BCx"], L["BCy"], L["brx"] - 1.0, L["bry"] - 1.5)
    return ops

# ---- rendering ---------------------------------------------------------------
def render_frame(ops, path):
    mvg = " ".join(ops)
    subprocess.run(["magick", "-size", f"{FW}x{FH}", "xc:none",
                    "-draw", mvg, "-depth", "8", "PNG32:" + path], check=True)

def hcat(paths, out):
    subprocess.run(["magick"] + paths + ["+append", "PNG32:" + out], check=True)

def vcat(paths, out):
    subprocess.run(["magick"] + paths + ["-append", "PNG32:" + out], check=True)

def build_sheet(out_path, dirs, frames, motion, gun=False, mask=False, south_only=False):
    """rows = directions (0=N clockwise), cols = frames. south_only tiles the
    south(front) pose across every direction (used for running_with_gun)."""
    tmp = tempfile.mkdtemp(prefix="penguin_")
    rows = []
    for d in range(dirs):
        theta = math.pi if south_only else (d / dirs) * 2 * math.pi
        cols = []
        for f in range(frames):
            phase = (f / frames) * 2 * math.pi
            ops = mask_ops(theta, phase, motion) if mask else body_ops(theta, phase, motion, gun=gun)
            fp = os.path.join(tmp, f"d{d}_f{f}.png")
            render_frame(ops, fp)
            cols.append(fp)
        rp = os.path.join(tmp, f"row{d}.png")
        hcat(cols, rp)
        rows.append(rp)
    vcat(rows, out_path)
    dim = subprocess.run(["magick", "identify", "-format", "%wx%h", out_path],
                         capture_output=True, text=True).stdout
    print(f"  {os.path.basename(out_path)}: {dim}  (dirs={dirs} frames={frames})")

# Animation specs: (frames, motion, gun, dirs, south_only)
RUN_MOTION   = dict(sway=3.0, bob=1.6, foot=2.4)
IDLE_MOTION  = dict(sway=0.6, bob=1.0, foot=0.4)
MINE_MOTION  = dict(sway=0.8, bob=0.6, foot=0.4, lean=1.4)

def cmd_build():
    os.makedirs(GFX, exist_ok=True)
    print("Building sheets ->", GFX)
    build_sheet(os.path.join(GFX, "run.png"),       8, 8, RUN_MOTION)
    build_sheet(os.path.join(GFX, "run_mask.png"),  8, 8, RUN_MOTION, mask=True)
    build_sheet(os.path.join(GFX, "idle.png"),      8, 4, IDLE_MOTION)
    build_sheet(os.path.join(GFX, "idle_mask.png"), 8, 4, IDLE_MOTION, mask=True)
    build_sheet(os.path.join(GFX, "mine.png"),      8, 6, MINE_MOTION)
    build_sheet(os.path.join(GFX, "mine_mask.png"), 8, 6, MINE_MOTION, mask=True)
    build_sheet(os.path.join(GFX, "idlegun.png"),      8, 4, IDLE_MOTION, gun=True)
    build_sheet(os.path.join(GFX, "idlegun_mask.png"), 8, 4, IDLE_MOTION, mask=True)
    build_sheet(os.path.join(GFX, "rungun.png"),      18, 8, RUN_MOTION, gun=True, south_only=True)
    build_sheet(os.path.join(GFX, "rungun_mask.png"), 18, 8, RUN_MOTION, mask=True, south_only=True)
    print("done.")

def cmd_contact():
    tmp = tempfile.mkdtemp(prefix="penguin_contact_")
    # 8 directions static (no gun), then 8 directions with gun
    for tag, gun in (("walk", False), ("gun", True)):
        cols = []
        for d in range(8):
            theta = (d / 8) * 2 * math.pi
            ops = body_ops(theta, 0.0, IDLE_MOTION, gun=gun)
            fp = os.path.join(tmp, f"{tag}_{d}.png")
            render_frame(ops, fp)
            cols.append(fp)
        out = f"/tmp/penguin_contact_{tag}.png"
        subprocess.run(["magick"] + cols + ["+append", "-bordercolor", "gray70",
                        "-border", "2", "-background", "gray40", "-alpha", "remove",
                        "-alpha", "off", "-filter", "point", "-resize", "300%",
                        "PNG32:" + out], check=True)
        print("wrote", out, "(dirs: N NE E SE S SW W NW)")
    # waddle filmstrip: south, 8 frames
    cols = []
    for f in range(8):
        phase = (f / 8) * 2 * math.pi
        ops = body_ops(math.pi, phase, RUN_MOTION)
        fp = os.path.join(tmp, f"film_{f}.png")
        render_frame(ops, fp)
        cols.append(fp)
    out = "/tmp/penguin_contact_film.png"
    subprocess.run(["magick"] + cols + ["+append", "-bordercolor", "gray70",
                    "-border", "2", "-background", "gray40", "-alpha", "remove",
                    "-alpha", "off", "-filter", "point", "-resize", "300%",
                    "PNG32:" + out], check=True)
    print("wrote", out, "(south waddle, 8 frames)")

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "contact"
    {"contact": cmd_contact, "build": cmd_build}[cmd]()
