"""Ruido de gradiente en 3D con numpy, para dar forma a las mallas."""
import numpy as np


def _azar(i, j, k, semilla):
    h = (i * 374761393 + j * 668265263 + k * 2147483647 + semilla * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return h ^ (h >> 16)


def simple(p, semilla=0):
    """Una octava, entre -1 y 1 más o menos. `p` es (n, 3)."""
    base = np.floor(p).astype(np.int64)
    f = p - base
    s = f * f * f * (f * (f * 6 - 15) + 10)
    total = np.zeros(len(p))
    for di in (0, 1):
        for dj in (0, 1):
            for dk in (0, 1):
                h = _azar(base[:, 0] + di, base[:, 1] + dj, base[:, 2] + dk, semilla)
                g = np.stack([(h & 1023), (h >> 10) & 1023, (h >> 20) & 1023], 1) / 511.5 - 1
                peso = np.ones(len(p))
                for eje, d in enumerate((di, dj, dk)):
                    peso = peso * (s[:, eje] if d else 1 - s[:, eje])
                total += peso * np.einsum("ij,ij->i", g, f - (di, dj, dk))
    return total * 1.3


def fractal(p, octavas=4, semilla=0, caida=0.5):
    total, peso = np.zeros(len(p)), 1.0
    for o in range(octavas):
        total += peso * simple(p * 2.03 ** o + 17.3 * o, semilla + o)
        peso *= caida
    return total


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)
