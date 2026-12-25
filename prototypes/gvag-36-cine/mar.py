"""El mar: tres espectros de oleaje (FFT, Tessendorf) muestreados sobre una malla repartida según la pantalla."""
import math

import numpy as np

import ola

G9 = 9.81


class Cascada:
    def __init__(self, size, lo, hi, n=512, seed=1, wind=(-0.35, -1.0), hs=1.0, spread=4):
        self.size, self.n = size, n
        r = np.random.default_rng(seed)
        k = 2 * math.pi * np.fft.fftfreq(n, size / n)
        self.kx, self.ky = np.meshgrid(k, k)
        self.k = np.hypot(self.kx, self.ky)
        self.k[0, 0] = 1
        lam = 2 * math.pi / self.k
        band = np.clip((lam - lo * 0.8) / (lo * 0.4), 0, 1) * np.clip((hi * 1.2 - lam) / (hi * 0.4), 0, 1)
        w = np.array(wind) / np.hypot(*wind)
        cos = (self.kx * w[0] + self.ky * w[1]) / self.k
        kp = 2 * math.pi / 62.0
        P = np.exp(-1.25 * (kp / self.k) ** 2) / self.k ** 4 * (0.12 + np.abs(cos) ** spread) * np.where(cos < 0, 0.25, 1) * band
        P[0, 0] = 0
        self.a = np.sqrt(P) * (r.normal(size=P.shape) + 1j * r.normal(size=P.shape))
        h = self.height(0)
        self.a *= hs / (4 * h.std())

    def spec(self, t):
        w = np.sqrt(G9 * self.k)
        neg = np.roll(self.a[::-1, ::-1], (1, 1), (0, 1))
        return self.a * np.exp(1j * w * t) + np.conj(neg) * np.exp(-1j * w * t)

    def height(self, t):
        return np.fft.ifft2(self.spec(t)).real * self.n ** 2

    def fields(self, t, chop=1.1):
        """Altura, desplazamiento horizontal y pliegue (lo que rompe en espuma)."""
        H = self.spec(t) * self.n ** 2
        ix, iy = 1j * self.kx / self.k, 1j * self.ky / self.k
        inv = lambda s: np.fft.ifft2(s).real.astype(np.float32)
        h, dx, dy = inv(H), chop * inv(ix * H), chop * inv(iy * H)
        jxx = 1 + chop * inv(ix * 1j * self.kx * H)
        jyy = 1 + chop * inv(iy * 1j * self.ky * H)
        jxy = chop * inv(ix * 1j * self.ky * H)
        return h, dx, dy, (jxx * jyy - jxy ** 2).astype(np.float32)

    def sample(self, img, X, Y):
        u, v = X / self.size * self.n, Y / self.size * self.n
        i, j = np.floor(u).astype(np.int32), np.floor(v).astype(np.int32)
        a, b = (u - i).astype(np.float32), (v - j).astype(np.float32)
        n = self.n - 1
        return ((img[j & n, i & n] * (1 - a) + img[j & n, (i + 1) & n] * a) * (1 - b)
                + (img[(j + 1) & n, i & n] * (1 - a) + img[(j + 1) & n, (i + 1) & n] * a) * b)


SEA = [Cascada(430, 14, 150, seed=4, hs=2.3, wind=(0.35, 1.0)), Cascada(101, 3.0, 14, seed=5, hs=0.45, wind=(0.35, 1.0)), Cascada(23, 0.35, 3.0, seed=6, hs=0.13, spread=2)]


def _ruido(X, sc, seed):
    r = np.random.default_rng(seed)
    return sum(np.sin(X / (sc * q) + r.uniform(0, 6.28)) / (i + 1.5) for i, q in enumerate((1.0, 0.47, 0.21, 0.09))).astype(np.float32)


def campo(X, Y, cell, t, shore, frente):
    """Altura, arrastre horizontal, pliegue y rompiente en cualquier punto del mundo; cell = tamaño de la malla ahí (filtra lo que no cabe)."""
    H = np.zeros_like(X)
    DX, DY, fold = np.zeros_like(X), np.zeros_like(X), np.zeros_like(X)
    for c, lam in zip(SEA, (14, 3.0, 0.5)):
        att = np.clip(1.5 * lam / cell - 0.35, 0, 1).astype(np.float32)
        h, dx, dy, j = c.fields(t)
        H += att * c.sample(h, X, Y)
        DX += att * c.sample(dx, X, Y)
        DY += att * c.sample(dy, X, Y)
        fold += att * np.clip(1 - c.sample(j, X, Y), -1, 2) * (1.0 if lam > 1 else 0.3)
    # rompientes: líneas de ola que corren hacia el nombre y dejan espuma detrás; avanzan con el tiempo
    s, rompe = shore(X, Y), np.zeros_like(X)
    lado = np.clip((235 - np.abs(X)) / 60, 0, 1)
    for n, amp in enumerate((0.9, 1.5, 1.5, 1.0)):
        y0 = -20 - 34 * n + (t * 4.0) % 34
        u = Y - frente(X) - (y0 + 6 * _ruido(X, 34.0, 11 + n))
        p = np.clip(0.9 * _ruido(X, 26.0, 31 + n) + 0.1, 0, 1) * lado
        H += amp * lado * (0.35 + 0.65 * p) * np.exp(-np.where(u > 0, u / 2.2, u / 8.0) ** 2)
        rompe = np.maximum(rompe, p * np.where(u > 0, np.exp(-(u / 1.5) ** 2), np.exp(np.minimum(u, 0) / 9.0)))
    near = np.exp(-np.maximum(s, 0) / 4.5)
    # al pie de la piedra el agua se amontona y la espuma tiene bulto
    bulto = near ** 1.5 * (0.5 + 0.6 * np.clip(_ruido(X + 0.7 * Y, 3.1, 51) * _ruido(X - 1.3 * Y, 2.3, 52) * 2 + 0.4, 0, 1))
    H = H * (1 + 0.3 * near) + 0.9 * bulto
    if t > ola.INICIO:
        sube, blanca = ola.delante(X, Y, ola.reloj(t))
        H, rompe = H + sube, np.maximum(rompe, blanca)
    return H, DX, DY, fold, rompe, s


def malla(cam, giro, t, shore, frente, rows=1150, cols=900, medio=math.radians(43), cerca=2.5):
    """Abanico centrado en la cámara: cualquier sitio y giro valen, y el oleaje es siempre el mismo mar. frente(X) = y de la costa."""
    d = np.concatenate([np.geomspace(cerca, 620, rows - 60), np.geomspace(630, 60000, 60)])
    a = giro + np.linspace(-medio, medio, cols)
    X = (cam[0] + np.sin(a)[None] * d[:, None]).astype(np.float32)
    Y = (cam[1] + np.cos(a)[None] * d[:, None]).astype(np.float32)
    cell = np.maximum(np.gradient(d), (a[1] - a[0]) * d)[:, None].astype(np.float32)
    H, DX, DY, fold, rompe, s = campo(X, Y, cell, t, shore, frente)
    calm = np.clip(s / 6, 0, 1)
    V = np.stack([X + DX * calm, Y + DY * calm, H], -1).reshape(-1, 3)
    i = np.arange(rows * cols).reshape(rows, cols)
    Q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    far = np.repeat(d[:, None], cols, 1)
    if t > ola.INICIO:                                     # el color va con la ola de cada sitio, no con lo que la grande levanta
        H = H - ola.delante(X, Y, ola.reloj(t))[0]
    return V.astype(np.float32), Q.astype(np.int32), {"orilla": s.ravel(), "rompe": rompe.ravel(), "pliegue": fold.ravel(), "cresta": H.ravel(), "lejos": far.ravel()}
