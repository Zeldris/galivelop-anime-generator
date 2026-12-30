"""Separa la fija de tarkor-2 en capas: fondo.png (sin figura ni humo), humo.png (lo que el humo suma al cielo,
desplazado a 128) y figura.png (RGBA, lienzo entero). Otra pose = otra figura.png del mismo lienzo.

    python tarkor_nino_capas.py IMAGEN SALIDA CONFIG.json

Contornos y alturas, en píxeles de la imagen, salen del JSON.
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

F32 = np.float32


def mascara(tam, polis, huecos=()):
    m = Image.new('L', tam, 0)
    d = ImageDraw.Draw(m)
    for p in polis:
        d.polygon(p, fill=255)
    for p in huecos:
        d.polygon(p, fill=0)
    return m


def a01(m):
    return np.asarray(m, F32) / 255


def borroso(x, r):
    return np.asarray(Image.fromarray(np.clip(x, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), F32)


def rellena(a, hueco, saltos, corte):
    """Cada fila se copia de una franja limpia a la derecha, con el color casado en los dos bordes."""
    h, w = hueco.shape
    corr_i, corr_d = np.zeros((h, 3), F32), np.zeros((h, 3), F32)
    donante = a.copy()
    filas = np.where(hueco.any(1))[0]
    lados = {}
    for y in filas:
        xs = np.where(hueco[y])[0]
        x0, x1 = xs[0], xs[-1] + 1
        salto = saltos[0] if y < corte else saltos[1]
        salto = max(salto, x1 - x0 + 64)  # la franja donante nunca pisa el hueco
        donante[y, x0 - 16:x1 + 16] = a[y, x0 - 16 + salto:x1 + 16 + salto]
        corr_i[y] = (a[y, x0 - 16:x0] - donante[y, x0 - 16:x0]).mean(0)
        corr_d[y] = (a[y, x1:x1 + 16] - donante[y, x1:x1 + 16]).mean(0)
        lados[y] = (x0, x1)
    out = a.copy()
    for y in filas:
        x0, x1 = lados[y]
        vec = filas[(filas >= y - 12) & (filas <= y + 12)]
        f = np.linspace(0, 1, x1 - x0, dtype=F32)[:, None]
        out[y, x0:x1] = donante[y, x0:x1] + corr_i[vec].mean(0) * (1 - f) + corr_d[vec].mean(0) * f
    mez = borroso(hueco * 255.0, 3)[..., None] / 255
    return a * (1 - mez) + out * mez


def cielo_limpio(a, fuera, cielo):
    """Polinomio de grado 4 ajustado al cielo sin humo, con el grano de una franja limpia."""
    h = cielo['alto']
    y, x = np.mgrid[0:h, 0:a.shape[1]]
    xn, yn = x / 1344.0 - 1, y / 400.0 - 1
    base = [xn ** i * yn ** j for i in range(5) for j in range(5 - i)]
    usa = (~fuera[:h]) & (y < cielo['hasta_y']) & (x < cielo['hasta_x'])
    sel = np.where(usa.ravel())[0][::37]
    m = np.stack([b.ravel()[sel] for b in base], 1)
    out = a.copy()
    for c in range(3):
        k = np.linalg.lstsq(m, a[:h, :, c].ravel()[sel], rcond=None)[0]
        out[:h, :, c] = sum(ki * b for ki, b in zip(k, base))
    grano = a[:h] - np.stack([borroso(a[:h, :, c], 2) for c in range(3)], 2)
    out[:h] += np.roll(grano, 1100, 1)
    return out


def main():
    imagen, salida = sys.argv[1], sys.argv[2]
    with open(sys.argv[3]) as fich:
        cfg = json.load(fich)
    contorno = [tuple(p) for p in cfg['figura_contorno']]
    huecos = [[tuple(p) for p in h] for h in cfg['figura_huecos']]
    os.makedirs(salida, exist_ok=True)
    im = Image.open(imagen).convert('RGB')
    a = np.asarray(im, F32)
    poli = mascara(im.size, [contorno], huecos)
    dentro = a01(poli.filter(ImageFilter.MinFilter(9)))
    fuera = a01(poli.filter(ImageFilter.MaxFilter(9)))
    hueco = np.asarray(mascara(im.size, [contorno]).filter(ImageFilter.MaxFilter(23))) > 127
    fondo = rellena(a, hueco, cfg['relleno_salto'], cfg['relleno_corte_y'])

    liso = a01(poli.filter(ImageFilter.GaussianBlur(1.0)))
    dif = np.clip((borroso(np.abs(a - fondo).sum(2), .7) - 14) / 30, 0, 1)
    # Contra el cielo (pelo y pieles) el borde sale de la diferencia con el fondo; abajo manda el contorno.
    alto = np.clip((cfg['pelo_contra_cielo_y'] - np.arange(a.shape[0]))[:, None] / 30, 0, 1).astype(F32)
    alfa = liso * (1 - alto) + np.maximum(dentro, fuera * dif) * alto
    Image.fromarray(np.dstack([a, alfa * 255]).clip(0, 255).astype(np.uint8), 'RGBA').save(
        os.path.join(salida, 'figura.png'))

    zona = mascara(im.size, [[tuple(p) for p in cfg['humo_contorno']]])
    cielo = cielo_limpio(fondo, (np.asarray(zona.filter(ImageFilter.MaxFilter(31))) > 0) | hueco, cfg['cielo'])
    peso = a01(zona.filter(ImageFilter.MaxFilter(31)).filter(ImageFilter.GaussianBlur(14)))
    peso = (peso * np.clip((cfg['humo_fin_y'] - np.arange(a.shape[0]))[:, None] / 40, 0, 1))[..., None]
    humo = np.clip(np.rint((fondo - cielo) * peso), -128, 127)
    Image.fromarray(np.clip(fondo - humo, 0, 255).astype(np.uint8)).save(os.path.join(salida, 'fondo.png'))
    Image.fromarray((humo + 128).astype(np.uint8)).save(os.path.join(salida, 'humo.png'))


if __name__ == '__main__':
    main()
