"""A vertical (9:16) promo clip from the real Hub: ride off the spawn, hit the practice ramp, slow-motion
launch, the courier lands in the fountain, WIPEOUT. Same models and city as the game. ~7.5 s.

Run:  python marketing/build_clip.py            (Blender's Python module + Pillow + ffmpeg; ~30-60 min)
      python marketing/build_clip.py --test     (four stills at low resolution, to check framing)
Writes export/marketing/clip_wipeout.mp4.
"""

import math
import os
import random
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)
sys.path.insert(0, ART)
sys.path.insert(0, HERE)

import lib  # noqa: E402  (imports bpy)
import bpy  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

import build_thumbnails as bt  # noqa: E402
import courier as courier_mod  # noqa: E402

OUT = os.path.join(lib.EXPORT, "marketing")
FRAMES = os.path.join(OUT, "_clip_frames")
FONT = os.path.join(ART, "fonts", "FredokaOne-Regular.ttf")
FPS = 24
TEST = "--test" in sys.argv
W, H = (360, 640) if TEST else (540, 960)  # rendered at this size: plenty for a phone, ~2x faster...
OW, OH = (W, H) if TEST else (1080, 1920)  # ...and upscaled before the captions go on, so the text is sharp

# ---------------------------------------------------------------- the stunt (Blender studs; the Hub ramp
# sits at (0, 0) rising toward -Y, the spawn is at (0, 80), the fountain at (0, -80))
SPEED = 36.0  # studs/s along the road
G = 30.0  # stylised gravity: a readable arc, not Roblox's 196
START_Y, RAMP_BASE, RAMP_LIP, RAMP_TOP = 78.0, 13.1, -13.1, 7.19
PITCH = math.degrees(math.atan2(RAMP_TOP, RAMP_BASE - RAMP_LIP))
T_RAMP = (START_Y - RAMP_BASE) / SPEED
T_LIP = T_RAMP + math.hypot(RAMP_BASE - RAMP_LIP, RAMP_TOP) / SPEED
SEAT = 2.7  # the rider sits this high above the road
# the courier: from the lip, into the fountain's basin off-centre (clear of the bowls; checked)
C_LAND = Vector((9.0, -82.0, 1.0))
C_T = 1.7
C_FROM = Vector((0.0, RAMP_LIP, RAMP_TOP + SEAT))
C_V = Vector(((C_LAND.x - C_FROM.x) / C_T, (C_LAND.y - C_FROM.y) / C_T, (C_LAND.z - C_FROM.z + 0.5 * G * C_T * C_T) / C_T))
# the scooter: a lower, shorter arc, then a skid that stops short of the fountain rim
V_VZ = 14.0
V_T = (V_VZ + math.sqrt(V_VZ**2 + 2 * G * RAMP_TOP)) / G
V_LAND = Vector((-2.0, RAMP_LIP - SPEED * math.cos(math.radians(PITCH)) * V_T, 0.0))
V_REST = Vector((-3.5, -61.0, 0.0))
# the parcel (a TV): off to the left, a bounce on the plaza
P_LAND = Vector((-11.0, -52.0, 0.0))
P_T = 1.45

SLOW_FROM, SLOW_TO, SLOW = T_LIP + 0.25, T_LIP + 1.05, 0.35  # slow motion over the top of the jump
T_END = T_LIP + C_T + 2.6


def sim_time(t):
    """Clip time -> story time: everything between SLOW_FROM and SLOW_TO plays at SLOW speed."""
    real_slow = (SLOW_TO - SLOW_FROM) / SLOW
    if t <= SLOW_FROM:
        return t
    if t <= SLOW_FROM + real_slow:
        return SLOW_FROM + (t - SLOW_FROM) * SLOW
    return SLOW_TO + (t - SLOW_FROM - real_slow)


CLIP_SECONDS = T_END + (SLOW_TO - SLOW_FROM) * (1 / SLOW - 1) + 1.4  # + the end card
FRAME_COUNT = int(CLIP_SECONDS * FPS)


def ride_pos(s):
    """Where the scooter is (and its pitch) before the lip."""
    if s <= T_RAMP:
        return Vector((0, START_Y - SPEED * s, 1.8)), 0.0
    along = (s - T_RAMP) * SPEED
    frac = min(1.0, along / math.hypot(RAMP_BASE - RAMP_LIP, RAMP_TOP))
    return Vector((0, RAMP_BASE - (RAMP_BASE - RAMP_LIP) * frac, RAMP_TOP * frac + 1.8)), PITCH


def ballistic(p0, v, t):
    return p0 + v * t + Vector((0, 0, -0.5 * G * t * t))


# ---------------------------------------------------------------- building and keying
def set_visible(objs, visible, frame):
    for o in objs:
        o.hide_render = not visible
        o.keyframe_insert("hide_render", frame=frame)


def meshes(root):
    return [o for o in root.children_recursive if o.type == "MESH"]


def key(obj, frame, loc, rot):
    obj.location = loc
    obj.rotation_euler = Euler([math.radians(a) for a in rot])
    obj.keyframe_insert("location", frame=frame)
    obj.keyframe_insert("rotation_euler", frame=frame)


def build():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ART, "map", "city.blend"))
    bt.sky("day")
    sc = bpy.context.scene
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"  # a key every frame: no easing between
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 0, FRAME_COUNT - 1

    scooter = bt.vehicle("Vehicle_Scooter", (0, START_Y, 1.8), (0, 0, 180), "e8443a")
    rider, _ = courier_mod.courier("ride", location=(0, START_Y + 0.35, 2.7), rotation=(0, 0, 180), hair="pal")
    flyer, _ = courier_mod.courier("fly", location=(0, 0, -50), rotation=(0, 0, 0), hair="pal")
    tv = bt.parcel("Parcel_TV", (0, START_Y + 1.75, 5.7), (0, 0, 180))
    rnd = random.Random(4)
    drops = []
    for k in range(56):
        m = lib.Mesh(f"Splash{k}")
        m.sphere(rnd.uniform(0.5, 1.1), (0, 0, 0), "white" if k % 3 == 0 else "skyblue", segments=10, rings=7)
        drop = m.done()
        drop.location = (0, 0, -50)
        drops.append((drop, Vector((rnd.uniform(-12, 12), rnd.uniform(-12, 12), rnd.uniform(18, 34)))))

    target = bpy.data.objects.new("CamTarget", None)
    sc.collection.objects.link(target)
    cam_loc, cam_target, lens = (10, START_Y + 16, 6), (0, START_Y, 3), 24
    bt.camera(cam_loc, cam_target, lens, (W, H))
    sc.cycles.samples = 8 if TEST else 10  # denoised: enough for a phone screen
    cam = sc.camera
    track = cam.constraints.new("TRACK_TO")
    track.target, track.track_axis, track.up_axis = target, "TRACK_NEGATIVE_Z", "UP_Y"

    set_visible(meshes(rider), True, 0)
    set_visible(meshes(flyer), False, 0)
    for d, _ in drops:
        set_visible([d], False, 0)
    flipped = False
    splashed = False
    for f in range(FRAME_COUNT):
        s = sim_time(f / FPS)
        # scooter and rider
        if s < T_LIP:
            p, pitch = ride_pos(s)
            m = Matrix.Translation(p) @ Euler((math.radians(pitch), 0, math.pi)).to_matrix().to_4x4()
            key(scooter, f, p, (pitch, 0, 180))
            key(rider, f, m @ Vector((0, -0.35, -0.9)), (pitch, 0, 180))  # as in the thumbnails
            key(tv, f, m @ Vector((0, -1.75, 1.3)), (pitch, 0, 180))  # down in the cargo box
            look = p
        else:
            if not flipped:
                set_visible(meshes(rider), False, f)
                set_visible(meshes(flyer), True, f)
                flipped = True
            t = s - T_LIP
            # the scooter: arc, flip, land, skid to rest on its side
            if t < V_T:
                vp = ballistic(Vector((0, RAMP_LIP, RAMP_TOP + 1.8)), Vector((-2 / V_T, -SPEED * math.cos(math.radians(PITCH)), V_VZ)), t)
                key(scooter, f, vp, (PITCH - 230 * t / V_T, 70 * t / V_T, 180))
            else:
                u = min(1.0, (t - V_T) / 0.7)
                ease = 1 - (1 - u) ** 2
                key(scooter, f, V_LAND.lerp(V_REST, ease) + Vector((0, 0, 1.4)), (-200 + 110 * ease, 70 + 20 * ease, 180 + 25 * ease))
            # the courier: a tumbling arc into the fountain, then floating
            if t < C_T:
                cp = ballistic(C_FROM, C_V, t)
                key(flyer, f, cp, (-30 - 300 * t / C_T, 25 + 90 * t / C_T, 160 + 120 * t / C_T))
            else:
                bob = 0.15 * math.sin((t - C_T) * 5)
                key(flyer, f, C_LAND + Vector((0, 0, bob)), (-80, 10, 290))
                if not splashed:
                    for d, _ in drops:
                        set_visible([d], True, f)
                    splashed = True
                for d, v in drops:
                    dt = t - C_T
                    dp = ballistic(C_LAND, v * 0.8, dt)
                    d.location = dp if dp.z > 0.5 else Vector((0, 0, -50))
                    d.keyframe_insert("location", frame=f)
            # the TV: its own arc, a bounce, rest
            if t < P_T:
                key(tv, f, ballistic(Vector((0, RAMP_LIP + 1.0, RAMP_TOP + 5.7)), (P_LAND - Vector((0, RAMP_LIP + 1.0, RAMP_TOP + 5.7)) + Vector((0, 0, 0.5 * G * P_T * P_T))) / P_T, t), (40 + 400 * t / P_T, 30, 180 + 200 * t / P_T))
            else:
                b = t - P_T
                hop = max(0.0, 3.0 * b - 0.5 * G * b * b) if b < 0.2 else 0.0
                key(tv, f, P_LAND + Vector((-1.5 * min(b, 0.4), -1.0 * min(b, 0.4), 0.9 + hop)), (95, 30, 30))
            look = flyer.location.copy() if t < C_T + 0.5 else C_LAND.lerp(V_REST, 0.3)
        # camera: chase behind and to the side until the lip, then hold beside the plaza and watch
        # (all on the left, clear of the courier's flight to the right; the plaza trees stand at x = +-22)
        if s < T_LIP:
            cpos = Vector((-11, look.y + 15, look.z + 4))
            lens_now = 24
        else:
            hold = Vector((-14, -48, 13))  # close, between the trees, looking down into the basin
            u = min(1.0, (s - T_LIP) / 1.2)
            ease = 1 - (1 - u) ** 3
            cpos = Vector((-11, RAMP_LIP + 15, RAMP_TOP + 6)).lerp(hold, ease)
            lens_now = 24 + 8 * ease
        cam.location = cpos
        cam.keyframe_insert("location", frame=f)
        cam.data.lens = lens_now
        cam.data.keyframe_insert("lens", frame=f)
        target.location = look
        target.keyframe_insert("location", frame=f)


# ---------------------------------------------------------------- speed
def speed_up():
    """Only what the camera can see, rendered as cheaply as a phone screen allows (~4x faster):
    small things far from the Hub are hidden (big buildings and terrain stay for the skyline), the
    scene is kept between frames, and the light paths are trimmed."""
    sc = bpy.context.scene
    size: dict = {}

    def extent(o):
        if o.instance_type == "COLLECTION" and o.instance_collection:
            c = o.instance_collection
            if c.name not in size:
                size[c.name] = max((max(m.dimensions) for m in c.all_objects if m.type == "MESH"), default=0)
            return size[c.name]
        return max(o.dimensions) if o.type == "MESH" else 0

    hidden = 0
    for o in sc.objects:
        if o.parent is not None or o.type not in ("MESH", "EMPTY") or o.animation_data:
            continue
        if o.type == "MESH" and o.location.length < 1:  # whole-map meshes (terrain, roads) sit at the origin
            continue
        far = (Vector((o.location.x, o.location.y)) - Vector((0, -30))).length
        if far > 260 and extent(o) < 18:
            o.hide_render = True
            hidden += 1
    print("hidden", hidden, "small far-away objects", flush=True)
    sc.render.use_persistent_data = True
    c = sc.cycles
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 4, 2, 1, 2
    c.transparent_max_bounces, c.volume_bounces = 4, 0
    c.caustics_reflective = c.caustics_refractive = False
    c.use_adaptive_sampling, c.adaptive_threshold = True, 0.05


# ---------------------------------------------------------------- overlays, sound, encode
def overlay(path, f):
    """The caption, the WIPEOUT popup (the game's own look) and the end card."""
    from PIL import Image, ImageDraw, ImageFont

    img = Image.open(path).convert("RGBA").resize((OW, OH), Image.LANCZOS)
    d = ImageDraw.Draw(img)
    t = f / FPS
    k = OW / 720

    def text(s, y, size, fill, stroke=None):
        font = ImageFont.truetype(FONT, int(size * k))
        w = d.textlength(s, font=font)
        d.text(((OW - w) / 2, y * k), s, font=font, fill=fill, stroke_width=int((stroke or size / 9) * k), stroke_fill=(24, 22, 30))

    land_t = T_LIP + C_T + (SLOW_TO - SLOW_FROM) * (1 / SLOW - 1)  # when the courier hits the water, in clip time
    end_t = CLIP_SECONDS - 1.4
    if t < end_t:
        text("POV: your FIRST delivery", 120, 54, (255, 255, 255))
        if SLOW_FROM < t < SLOW_FROM + (SLOW_TO - SLOW_FROM) / SLOW and t < land_t:
            text("wait for it...", 200, 40, (255, 210, 63))
        if t > land_t + 0.1:
            pop = min(1.0, (t - land_t - 0.1) / 0.18)
            scale = 0.6 + 0.4 * pop + 0.12 * math.sin(min(1.0, pop) * math.pi)
            text("WIPEOUT!", 190, 120 * scale, (255, 154, 46), 12)  # up in the sky: the basin stays clear
            if t > land_t + 0.5:
                text("24 m flung · into the fountain  +24", 330, 34, (255, 255, 255))
    else:
        img = Image.new("RGBA", (OW, OH), (255, 178, 30, 255))
        d = ImageDraw.Draw(img)
        logo = Image.open(os.path.join(OUT, "logo.png")).convert("RGBA")
        lw = int(OW * 0.86)
        logo = logo.resize((lw, int(logo.height * lw / logo.width)), Image.LANCZOS)
        img.alpha_composite(logo, ((OW - lw) // 2, int(OH * 0.3)))
        text("Deliver ANYTHING.", int(OH * 0.62 / k), 50, (255, 255, 255))
        text("Free on Roblox", int(OH * 0.70 / k), 44, (255, 255, 255))
    img.convert("RGB").save(path)


def audio(out):
    """Engine to the lip, a whoosh in the slow motion, the crash as the scooter lands, a splash and coin
    for the WIPEOUT, music under it all. All of it synthesised for the game (art/audio)."""
    a = os.path.join(lib.EXPORT, "audio")
    slow_len = (SLOW_TO - SLOW_FROM) / SLOW
    land = T_LIP + C_T + (SLOW_TO - SLOW_FROM) * (1 / SLOW - 1)
    v_land = T_LIP + V_T + (SLOW_TO - SLOW_FROM) * (1 / SLOW - 1)
    cues = [("engine.ogg", 0.0, 0.9, T_LIP), ("nearmiss.ogg", SLOW_FROM, 0.9, None), ("crash.ogg", v_land, 1.0, None),
            ("hit.ogg", land, 1.0, None), ("crash.ogg", land + 0.05, 0.6, None), ("coin.ogg", land + 0.15, 0.8, None)]
    args = ["ffmpeg", "-y", "-loglevel", "error"]
    filters = []
    for k, (name, at, vol, dur) in enumerate(cues):
        args += (["-stream_loop", "-1"] if name == "engine.ogg" else []) + ["-i", os.path.join(a, name)]
        trim = f"atrim=0:{dur}," if dur else ""
        filters.append(f"[{k}]{trim}volume={vol},adelay={int(at * 1000)}|{int(at * 1000)}[a{k}]")
    args += ["-i", os.path.join(a, "music.ogg")]
    n = len(cues)
    filters.append(f"[{n}]volume=0.25,atrim=0:{CLIP_SECONDS}[m]")
    mix = "".join(f"[a{k}]" for k in range(n)) + "[m]"
    filters.append(f"{mix}amix=inputs={n + 1}:normalize=0,atrim=0:{CLIP_SECONDS}[out]")
    args += ["-filter_complex", ";".join(filters), "-map", "[out]", out]
    subprocess.run(args, check=True)


def main():
    os.makedirs(FRAMES, exist_ok=True)
    build()
    speed_up()
    sc = bpy.context.scene
    frames = [30, 62, 90, 120, 150, 175] if TEST else range(FRAME_COUNT)
    end_frame = int((CLIP_SECONDS - 1.4) * FPS)
    for f in frames:
        path = os.path.join(FRAMES, f"{f:04d}.png")
        if not TEST and os.path.exists(path):
            continue  # resumable
        if f < end_frame:
            sc.frame_set(f)
            sc.render.filepath = path
            bpy.ops.render.render(write_still=True)
            bt.grade(path)
        else:
            from PIL import Image

            Image.new("RGB", (W, H)).save(path)
        overlay(path, f)
        print("frame", f, "of", FRAME_COUNT, flush=True)
    if TEST:
        from PIL import Image

        sheet = Image.new("RGB", (W * len(frames), H))
        for k, f in enumerate(frames):
            sheet.paste(Image.open(os.path.join(FRAMES, f"{f:04d}.png")), (k * W, 0))
        sheet.save(os.path.join(lib.PREVIEWS, "_clip_test.png"))
        return
    wav = os.path.join(FRAMES, "audio.wav")
    audio(wav)
    mp4 = os.path.join(OUT, "clip_wipeout.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(FRAMES, "%04d.png"), "-i", wav,
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", "-b:a", "160k", "-shortest", mp4], check=True)
    print("wrote", mp4)


if __name__ == "__main__":
    main()
