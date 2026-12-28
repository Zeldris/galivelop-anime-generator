"""Ensayo: anima Gorhorn por piezas (dedos, pie, pelo, plumas, faldón) sobre la imagen aprobada.

Cada pieza es un recorte en su capa con el hueco rellenado; se deforma por mapeo inverso. Contornos a mano.

    python gorhorn_piezas.py IMAGEN SALIDA [--fotogramas 0,105] [--sol]

Con --sol: manos y pie quietos, una ráfaga que entra por la izquierda y respiración leve.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

FPS, N = 30, 270
F32 = np.float32


def suave(x):
    x = np.clip(x, 0, 1)
    return x * x * x * (x * (6 * x - 15) + 10)


def borroso(x, r):
    return np.asarray(Image.fromarray(np.clip(x, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), F32)


def muestra(img, x, y):
    h, w = img.shape[:2]
    x, y = np.clip(x, 0, w - 1), np.clip(y, 0, h - 1)
    xa, ya = x.astype(int), y.astype(int)
    xb, yb = np.minimum(xa + 1, w - 1), np.minimum(ya + 1, h - 1)
    fx, fy = x - xa, y - ya
    if img.ndim == 3:
        fx, fy = fx[..., None], fy[..., None]
    return (img[ya, xa] * (1 - fx) * (1 - fy) + img[ya, xb] * fx * (1 - fy)
            + img[yb, xa] * (1 - fx) * fy + img[yb, xb] * fx * fy)


class Grupo:
    """Piezas que comparten caja y relleno: el fondo sin ninguna de ellas, y cada una recortada."""

    def __init__(self, a, contornos, margen=50, crece=9, difumina=1.2, umbral=None):
        puntos = np.array([p for c in contornos for p in c])
        h, w = a.shape[:2]
        x0, y0 = np.maximum(puntos.min(0).astype(int) - margen, 0)
        x1, y1 = np.minimum(puntos.max(0).astype(int) + margen, (w, h))
        self.caja = (slice(y0, y1), slice(x0, x1))
        self.img = a[self.caja]
        self.y, self.x = np.mgrid[y0:y1, x0:x1].astype(F32)

        def mascara(c, dilata, radio):
            m = Image.new('L', (int(x1 - x0), int(y1 - y0)), 0)
            ImageDraw.Draw(m).polygon([(x - x0, y - y0) for x, y in c], fill=255)
            if dilata:
                m = m.filter(ImageFilter.MaxFilter(dilata))
            return np.asarray(m.filter(ImageFilter.GaussianBlur(radio)), F32) / 255

        hueco = np.max([mascara(c, crece, 0) for c in contornos], 0) > .5
        z = self.img.copy()
        z[hueco] = z[~hueco].mean(0)
        for r in (32, 16, 8, 4, 2):
            for _ in range(20):
                z = np.where(hueco[..., None], borroso(z, r), z)
        liso = z
        ruido = np.random.default_rng(3).standard_normal(hueco.shape).astype(F32)
        detalle = borroso(128 + 40 * ruido, 1) - 128
        z = np.where(hueco[..., None], z + .15 * detalle[..., None], z)
        mezcla = np.max([mascara(c, crece, 1.5) for c in contornos], 0)[..., None]
        self.fondo = self.img * (1 - mezcla) + z * mezcla
        self.alfas = []
        for c in contornos:
            al = mascara(c, 3, difumina)
            if umbral:
                # Solo el pelo: lo que se distingue del fondo sin grano, suavizado para no picar el borde.
                dif = np.clip((borroso(np.abs(self.img - liso).sum(2), 1) - umbral) / 24, 0, 1)
                al = al * np.clip(borroso(dif * 255, 1) / 160, 0, 1)
            self.alfas.append(al)
        union = np.max(self.alfas, 0)[..., None]
        # En reposo, el fotograma es la imagen aprobada: el fondo solo asoma donde la pieza se ha ido.
        self.union = union

    def pinta(self, out, campos):
        """campos: por pieza, (x, y) de origen en la imagen para cada píxel de la caja y un factor de luz."""
        x0, y0 = self.x[0, 0], self.y[0, 0]
        movida = self.fondo.copy()
        cubre = np.zeros(self.union.shape[:2], F32)
        cambia = np.zeros_like(cubre)
        for alfa, (sx, sy, luz) in zip(self.alfas, campos):
            al = muestra(alfa, sx - x0, sy - y0)[..., None]
            col = muestra(self.img, sx - x0, sy - y0) * np.asarray(luz)[..., None]
            movida = movida * (1 - al) + col * al
            d = np.abs(sx - self.x) + np.abs(sy - self.y)
            zona = np.maximum(al[..., 0], alfa)
            cambia = np.maximum(cambia, np.clip(d / 1.5, 0, 1) * np.clip(zona * 4, 0, 1))
        k = np.asarray(Image.fromarray((cambia * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))
                       .filter(ImageFilter.GaussianBlur(1.5)), F32)[..., None] / 255
        out[self.caja] = out[self.caja] * (1 - k) + movida * k


def v(puntos):
    """Puntos tomados sobre la vista de 2548 de ancho."""
    return [(x * 2688 / 2548, y * 2688 / 2548) for x, y in puntos]


def m(puntos):
    """Puntos tomados sobre el recorte x4 de la mano."""
    return [(1600 + x / 4, 700 + y / 4) for x, y in puntos]


def p(puntos):
    """Puntos tomados sobre el recorte x4 del pie."""
    return [(820 + x / 4, 1270 + y / 4) for x, y in puntos]


# Dedo: contorno, nudillo y yema (en el recorte), retraso en segundos.
DEDOS = [
    ([(300, 500), (330, 600), (300, 760), (265, 920), (225, 995), (140, 995), (115, 940), (150, 800), (185, 690), (240, 570)],
     (285, 600), (165, 960), .36),
    ([(330, 590), (430, 580), (520, 680), (480, 830), (455, 1000), (430, 1140), (390, 1205), (310, 1190), (260, 1100),
      (265, 920), (300, 760)], (420, 650), (340, 1170), .24),
    ([(520, 680), (610, 640), (695, 760), (650, 930), (625, 1100), (575, 1220), (490, 1232), (430, 1140), (455, 1000),
      (480, 830)], (600, 690), (510, 1200), .12),
    ([(695, 760), (800, 710), (875, 800), (825, 990), (775, 1150), (690, 1172), (610, 1140), (625, 1100), (650, 930)],
     (785, 750), (690, 1140), 0.0),
    ([(875, 800), (950, 760), (1005, 830), (970, 960), (905, 1095), (830, 1105), (790, 1100), (825, 990)],
     (930, 800), (860, 1080), .08),
]

PIE = p([(690, 300), (720, 400), (690, 480), (600, 540), (500, 630), (420, 710), (330, 775), (200, 815), (90, 890),
         (30, 1000), (60, 1045), (140, 1064), (340, 1064), (540, 1050), (700, 995), (860, 935), (1020, 905),
         (1220, 865), (1420, 835), (1425, 760), (1370, 560), (1300, 300)])

# Pelo, plumas y tela: contorno, sujeción, punta, empuje en la punta (x, y), retraso en segundos.
TELAS = [
    # mechón izquierdo sobre el pecho
    (v([(1165, 385), (1238, 390), (1268, 520), (1252, 640), (1232, 695), (1205, 650), (1178, 735), (1155, 660), (1158, 500)]),
     v([(1200, 390)])[0], v([(1190, 720)])[0], (22, -5), .25),
    # mechón de las cuentas
    (v([(1345, 270), (1405, 250), (1445, 380), (1455, 520), (1440, 620), (1437, 735), (1412, 700), (1390, 640), (1362, 600),
        (1345, 470)]), v([(1375, 270)])[0], v([(1425, 725)])[0], (20, -3), .45),
    # plumas del hombro izquierdo
    (v([(968, 505), (1005, 440), (1050, 405), (1105, 400), (1110, 480), (1096, 585), (1070, 590), (1045, 545), (1000, 540),
        (968, 522)]), v([(1105, 430)])[0], v([(975, 512)])[0], (6, -20), 0.0),
    # plumas del hombro derecho
    (v([(1610, 370), (1690, 350), (1760, 380), (1835, 495), (1805, 482), (1765, 450), (1735, 465), (1700, 515), (1665, 485),
        (1650, 430)]), v([(1620, 370)])[0], v([(1825, 490)])[0], (9, -18), .7),
    # faldón de cuero
    (v([(1268, 930), (1420, 915), (1442, 965), (1428, 1070), (1422, 1180), (1408, 1315), (1385, 1292), (1372, 1345),
        (1345, 1312), (1308, 1375), (1290, 1345), (1286, 1300), (1266, 1220), (1256, 1100)]),
     v([(1345, 935)])[0], v([(1335, 1360)])[0], (46, -16), .35),
]


def rafaga(t):
    """Viento sin repetición a la vista: entra suave desde el reposo y deja la pieza casi quieta al final."""
    env = suave(t / 1.6) * (1 - .8 * suave((t - 7.4) / 1.6))
    return env * (.62 + .30 * np.sin(2 * np.pi * t / 2.9 - 1.2) + .14 * np.sin(2 * np.pi * t / 1.27 + .6))


def viento_sol(t, x):
    """Brisa mansa, una ráfaga que llega antes a lo de la izquierda, y calma."""
    r = t - (x - 1000) / 1400
    golpe = suave((r - 2.8) / 1.3) * (1 - suave((r - 5.6) / 1.9))
    brisa = suave(t / 1.6) * (1 - .6 * suave((t - 7.4) / 1.6))
    return (brisa * (.24 + .12 * np.sin(2 * np.pi * r / 2.9 - 1.2))
            + golpe * (.82 + .20 * np.sin(2 * np.pi * r / 1.05) + .08 * np.sin(2 * np.pi * r / .47 + 1)))


def respira(img, t):
    """Pecho y hombros suben unos píxeles y vuelven; campo ancho y suave, sin recortes."""
    y0, y1, x0, x1 = 240, 1150, 900, 2050
    y, x = np.mgrid[y0:y1, x0:x1].astype(F32)
    w = np.exp(-(((x - 1460) / 340) ** 4 + ((y - 660) / 260) ** 4))
    aire = .5 - .5 * np.cos(2 * np.pi * max(t - .4, 0) / 4.2)
    sx = x - x0 - (x - 1460) / 340 * 5.0 * aire * w
    sy = y - y0 + 6.5 * aire * w
    img[y0:y1, x0:x1] = muestra(img[y0:y1, x0:x1].copy(), sx, sy)


def pulso(t, entra, sube, quieto, baja):
    return float(suave((t - entra) / sube) * (1 - suave((t - entra - sube - quieto) / baja)))


class Escena:
    def __init__(self, a, sol=False):
        self.a = a
        self.sol = sol
        self.telas = [Grupo(a, [c[0]], umbral=10 if i < 2 else None) for i, c in enumerate(TELAS)]
        self.dedos = Grupo(a, [m(d[0]) for d in DEDOS], crece=11)
        self.pie = Grupo(a, [PIE], crece=11, difumina=1.0)

    def fotograma(self, t):
        out = self.a.copy()
        for g, (_, sujecion, punta, (ex, ey), retraso) in zip(self.telas, TELAS):
            ux, uy = punta[0] - sujecion[0], punta[1] - sujecion[1]
            s = np.clip(((g.x - sujecion[0]) * ux + (g.y - sujecion[1]) * uy) / (ux * ux + uy * uy), 0, 1.15)
            # La punta va con retraso respecto a la sujeción.
            if self.sol:
                f = viento_sol(t - .55 * s, sujecion[0] + .4 * (g.x - sujecion[0])) * s ** 1.5
            else:
                f = rafaga(t - retraso - .55 * s) * s ** 1.5
            g.pinta(out, [(g.x - ex * f, g.y - ey * f, 1 + .10 * np.clip(f, -1, 1))])

        if self.sol:
            respira(out, t)
            return np.rint(np.clip(out, 0, 255)).astype(np.uint8)

        g = self.dedos
        campos = []
        for _, base, yema, retraso in DEDOS:
            (bx, by), (tx, ty) = m([base, yema])
            largo = np.hypot(tx - bx, ty - by)
            ux, uy = (tx - bx) / largo, (ty - by) / largo
            c = pulso(t, 1.4 + retraso, 1.8, 1.0, 2.0)
            s = (g.x - bx) * ux + (g.y - by) * uy
            d = -(g.x - bx) * uy + (g.y - by) * ux
            # Cerrar: desde la primera falange el dedo se escorza (la yema sube) y gira un poco hacia dentro.
            s0, k = .18 * largo, 1 - .30 * c
            s1 = np.where(s < s0, s, s0 + (s - s0) / k)
            giro = -np.radians(4.0) * c * suave((s1 - s0) / (largo - s0))
            d1 = d - s1 * np.sin(giro)
            sombra = 1 - .16 * c * suave((s1 - .45 * largo) / (.55 * largo))
            campos.append((bx + s1 * ux - d1 * uy, by + s1 * uy + d1 * ux, sombra))
        g.pinta(out, campos)

        g = self.pie
        (hx, hy), = p([(1310, 850)])
        ang = np.radians(5.0) * pulso(t, 3.9, 1.5, .8, 1.7)
        # Peso: nada en el talón y el tobillo, entero del empeine a los dedos.
        peso = suave((1100 - g.x) / 120) * suave((g.y - 1350) / 75)
        # Los dedos suben (giro horario en pantalla desde el talón); origen = giro inverso.
        th = -ang * peso
        dx, dy = g.x - hx, g.y - hy
        g.pinta(out, [(hx + np.cos(th) * dx - np.sin(th) * dy, hy + np.sin(th) * dx + np.cos(th) * dy, 1.0)])
        return np.rint(np.clip(out, 0, 255)).astype(np.uint8)


def main():
    imagen, salida = sys.argv[1], sys.argv[2]
    os.makedirs(salida, exist_ok=True)
    lista = [int(x) for x in sys.argv[4].split(',')] if '--fotogramas' in sys.argv else range(N)
    escena = Escena(np.asarray(Image.open(imagen).convert('RGB'), F32), '--sol' in sys.argv)
    for n in lista:
        Image.fromarray(escena.fotograma(n / FPS)).save(os.path.join(salida, f'{n:03d}.png'), compress_level=1)
        if n % 30 == 0:
            print('pieza', n, flush=True)


if __name__ == '__main__':
    main()
