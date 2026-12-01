"""Final delivery file: Ghost Editor's master + the on-screen AI disclosure.

  python3 scripts/santa/finish.py <master.mp4> <out.mp4>

A small, steady "AI-generated · staged skit" label in the top-left safe area
(the people, voices and scenes are AI-generated), then Instagram's delivery
spec: H.264 High, 1080x1920, 30 fps, BT.709, AAC (an AAC mix is copied untouched; the no-music
version's lossless mix gets its one AAC pass here).
"""
import subprocess
import sys

src, out = sys.argv[1], sys.argv[2]
font = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
label = "AI-generated · staged skit"
vf = (f"drawtext=fontfile={font}:text='{label}':x=46:y=262:fontsize=29:fontcolor=white@0.86:"
      "shadowcolor=black@0.55:shadowx=0:shadowy=2,format=yuv420p")
acodec = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=codec_name", "-of",
                         "csv=p=0", src], capture_output=True, text=True).stdout.strip()
audio = ["-c:a", "copy"] if acodec == "aac" else ["-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2"]
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vf", vf, "-c:v", "libx264", "-preset", "slow", "-crf", "16",
                "-profile:v", "high", "-level", "4.2", "-r", "30", "-g", "60", "-colorspace", "bt709",
                "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", *audio,
                "-movflags", "+faststart", out], check=True)
print("->", out)
