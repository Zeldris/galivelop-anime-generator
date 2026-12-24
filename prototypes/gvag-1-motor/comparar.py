"""PROTOTIPO GVAG-1. python3 -I comparar.py CARPETA_A CARPETA_B : pixeles identicos y diferencia maxima (0-255).
Con la misma carpeta dos veces compara cada N_bis.png con N.png."""
import os
import subprocess
import sys

A, B = sys.argv[1:3]


def raw(p):
    return subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                          capture_output=True, check=True).stdout


pairs = [(f, f.replace("_bis", "")) for f in sorted(os.listdir(A)) if f.endswith("_bis.png")] if A == B else \
    [(f, f) for f in sorted(set(os.listdir(A)) & set(os.listdir(B))) if f.endswith(".png") and "_bis" not in f]
for x, y in pairs:
    a, b = raw(f"{A}/{x}"), raw(f"{B}/{y}")
    if a == b:
        print(x, "identico")
        continue
    n = m = 0
    for i in range(0, len(a), 1 << 16):
        ca, cb = a[i:i + (1 << 16)], b[i:i + (1 << 16)]
        if ca != cb:
            d = [abs(p - q) for p, q in zip(ca, cb)]
            n += sum(1 for v in d if v)
            m = max(m, max(d))
    print(f"{x} distinto: {100 * n / len(a):.4f} % de los valores, diferencia maxima {m}")
