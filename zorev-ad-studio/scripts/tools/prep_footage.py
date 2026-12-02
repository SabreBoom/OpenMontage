"""Prepares every source clip for the Remotion edit: 1080x1920, 30 fps, BT.709, short GOP (fast seeking).

  python3 prep_footage.py            # all clips listed below (skips ones already prepared)

Two versions of each 24 fps product clip (the user's own Higgsfield footage, 720x1280):
  <name>.rt.mp4  retimed: every source frame shown once at 30 fps (plays 1.25x, no judder) - UGC pace
  <name>.rs.mp4  real speed: 24 -> 30 fps by frame blending - for slow mist, rain and galaxy shots
Stock (Mixkit 4K, 16:9) is cropped to a 9:16 window at the given x position (0 = left, 1 = right), then scaled.
Upscaling 720 -> 1080 uses Lanczos plus a light luma unsharp; nothing is AI-upscaled.
"""
import os
import subprocess
import sys

ROOT = os.environ.get("AD_STUDIO") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# the product clips (24 fps 720x1280 originals); override with SOURCE_CLIPS=<dir>
HF = os.environ.get("SOURCE_CLIPS") or "/home/user/OpenMontage/zorev-video-studio/public/source/hf"
OUT = f"{ROOT}/remotion-project/public/footage"
os.makedirs(OUT, exist_ok=True)

HF_CLIPS = ["hearth_orange_pushin", "hearth_hand_mist", "hearth_remote", "hearth_blue_pushin",
            "nova_ceiling_phone", "nova_ceiling_nightstand", "nova_hand_tilt", "nova_focus_hand",
            "nimbus_blue_pushin", "nimbus_color_pushin", "nimbus_oil_button",
            "medusa_macro_desk", "medusa_tap_b", "medusa_touch_pushin"]
# stock id -> 9:16 crop centre (0..1 of the free width)
STOCK = {"m3112": 0.08, "m1724": 0.55, "m22729": 0.45, "m1751": 0.5, "m3978": 0.35}

ENC = ["-an", "-c:v", "libx264", "-preset", "medium", "-crf", "14", "-g", "15", "-pix_fmt", "yuv420p",
       "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart"]
SCALE = "scale=1080:1920:flags=lanczos,unsharp=5:5:0.45:5:5:0"


def run(args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


def prep_hf(name):
    src = f"{HF}/{name}.mp4"
    rt, rs = f"{OUT}/{name}.rt.mp4", f"{OUT}/{name}.rs.mp4"
    if not os.path.exists(rt):
        # every frame once: declare the 24 fps stream as 30 fps
        run(["-r", "30", "-i", src, "-vf", f"{SCALE},setsar=1", "-r", "30", *ENC, rt])
    if not os.path.exists(rs):
        run(["-i", src, "-vf", f"{SCALE},framerate=fps=30:interp_start=0:interp_end=255:scene=100,setsar=1", "-r", "30",
             *ENC, rs])
    print("ok", name)


def prep_stock(sid, cx):
    src = f"{ROOT}/generated-footage/stock/{sid}.mp4"
    out = f"{OUT}/{sid}.rs.mp4"
    if os.path.exists(out):
        return
    # 9:16 window from the 16:9 4K frame: width = ih*9/16
    crop = f"crop=ih*9/16:ih:(iw-ih*9/16)*{cx}:0"
    run(["-i", src, "-vf", f"{crop},scale=1080:1920:flags=lanczos,framerate=fps=30:interp_start=0:interp_end=255:scene=100,setsar=1",
         "-r", "30", *ENC, out])
    print("ok", sid)


if __name__ == "__main__":
    only = set(sys.argv[1:])
    for n in HF_CLIPS:
        if not only or n in only:
            prep_hf(n)
    for s, cx in STOCK.items():
        if not only or s in only:
            prep_stock(s, cx)
