"""python3 -I zona.py IMAGEN...: ¿queda oscura y lisa la zona del texto (x 640-1800, y 270-870)?"""
import subprocess
import sys
for f in sys.argv[1:]:
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-vf", "crop=1160:600:640:270", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    px = [b[i:i + 3] for i in range(0, len(b), 3 * 7)]
    y = sorted(.2126 * p[0] + .7152 * p[1] + .0722 * p[2] for p in px)
    mean = [round(sum(p[c] for p in px) / len(px)) for c in range(3)]
    print(f"ZONA {f.split('/')[-1]} color medio #{mean[0]:02x}{mean[1]:02x}{mean[2]:02x}, luz de {y[0]:.0f} a {y[-1]:.0f} (de 255)")
