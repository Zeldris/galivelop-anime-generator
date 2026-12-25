"""El guion del vídeo: de un segundo t, todos los mandos de escena.py. Sin Blender. Sin argumentos, comprueba los números del plano.

0 a 2,6 el faro nos ve; a 4,6 el haz busca; a 9,4 emerge el nombre; a 10,2 el logotipo; a 12,2 todo iluminado; de 12,2 a 15,7, la ola (ola.py)."""
import math

import numpy as np

import mar
import ola
import plano as P0

FIN, OLA = ola.EMPIEZA, ola.ACABA
AGUA_FIN = np.array([.35, .3, .4, .3, .35, .4, .3, .35, .4, .25])
CAM, FARO = P0.CAM.copy(), P0.FARO.copy()
GIRO, ALZA, BAL = (math.degrees(v) for v in (P0.GIRO, P0.ALZA, P0.BALANCEO))
LAMP = np.array([FARO[0], FARO[1], P0.LAMPARA_Z])
OJOS = 2.7
T = np.arange(-2.0, 17.0, 1 / 48)


def pchip(tk, vk, t):
    """Curva por los puntos dados, sin pasarse de ninguno y sin saltos de velocidad; quieta fuera de ellos."""
    tk, vk = np.asarray(tk, float), np.asarray(vk, float)
    h, d = np.diff(tk), np.diff(vk) / np.diff(tk)
    m = np.zeros(len(tk))
    for i in range(1, len(tk) - 1):
        if d[i - 1] * d[i] > 0:
            a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (a + b) / (a / d[i - 1] + b / d[i])
    t = np.clip(t, tk[0], tk[-1])
    i = np.clip(np.searchsorted(tk, t, "right") - 1, 0, len(h) - 1)
    u = (t - tk[i]) / h[i]
    return vk[i] * (1 + 2 * u) * (1 - u) ** 2 + h[i] * m[i] * u * (1 - u) ** 2 + vk[i + 1] * u * u * (3 - 2 * u) + h[i] * m[i + 1] * u * u * (u - 1)


def suave(v, s):
    k = np.arange(-int(4 * s * 48), int(4 * s * 48) + 1) / 48
    g = np.exp(-0.5 * (k / s) ** 2)
    n = len(k) // 2
    return np.convolve(np.pad(v, n, mode="edge"), g / g.sum(), "valid")


def curva(s, *kv):
    """kv = (segundo, valor)...; s = segundos de suavizado."""
    return suave(pchip([k for k, _ in kv], [v for _, v in kv], T), s)


esc = lambda t, a, b: np.clip((t - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((t - a) / (b - a), 0, 1))
rumbo_de = lambda d: math.degrees(math.atan2(d[0], d[1]))

# --- la barca: viene de pasar junto al faro, vira a la derecha y se va parando frente al nombre
RUMBO_FIN = GIRO - 9
_r = math.radians(RUMBO_FIN)
_B = np.array([(-91.5, -294.0), (-106.0, -301.0), CAM[:2] - 10 * np.array([math.sin(_r), math.cos(_r)]), CAM[:2]])
_s = 1 - np.clip(1 - T / 11.6, 0, None) ** 1.6
_s = suave(_s, 0.25)
_s = np.where(T > 12.19, 1.0, _s)[:, None]
XY = (1 - _s) ** 3 * _B[0] + 3 * _s * (1 - _s) ** 2 * _B[1] + 3 * _s ** 2 * (1 - _s) * _B[2] + _s ** 3 * _B[3]
_d = (1 - _s) ** 2 * (_B[1] - _B[0]) + 2 * _s * (1 - _s) * (_B[2] - _B[1]) + _s ** 2 * (_B[3] - _B[2])
RUMBO = np.degrees(np.unwrap(np.arctan2(_d[:, 0], _d[:, 1])))
RUMBO += 360 * round((RUMBO_FIN - RUMBO[-1]) / 360)

# --- hacia dónde mira: al faro, tras el haz hacia la izquierda, y vuelve a la derecha con las letras
_giro = curva(0.30, (0, 33), (1.5, 31), (2.5, 24), (4.4, 3), (5.3, 3), (7.6, 17), (10.2, GIRO))
_alza = curva(0.30, (0, 23), (1.6, 21.5), (2.6, 14), (4.3, 5), (5.2, 6), (7.4, 10.5), (9.8, ALZA))


def _oleaje():
    """Altura del agua bajo la barca y sus pendientes hacia delante y hacia la derecha, suavizadas: se mece, no marea."""
    tt = np.arange(-1.5, 16.5, 1 / 8)
    xy = np.stack([np.interp(tt, T, XY[:, k]) for k in (0, 1)], 1)
    g = np.radians(np.interp(tt, T, _giro))
    out = np.zeros((len(tt), 5))
    for n, t in enumerate(tt):
        f, r = np.array([math.sin(g[n]), math.cos(g[n])]), np.array([math.cos(g[n]), -math.sin(g[n])])
        q = np.array([xy[n], xy[n] + 4 * f, xy[n] - 4 * f, xy[n] + 4 * r, xy[n] - 4 * r])
        for c in mar.SEA[:2]:
            out[n] += c.sample(c.height(t), q[:, 0], q[:, 1])
    h, a, b = out[:, 0], (out[:, 1] - out[:, 2]) / 8, (out[:, 3] - out[:, 4]) / 8
    return [suave(np.interp(T, tt, v), s) for v, s in ((h, 0.35), (np.degrees(np.arctan(a)), 0.55), (np.degrees(np.arctan(b)), 0.6))] + [np.interp(T, tt, h)]


_h, _cab, _bal, AGUA_REAL = _oleaje()
_en = esc(T, 8.0, FIN)


def _acaba(v, fin):
    """El vaivén sigue hasta el final, corregido poco a poco para que en FIN caiga justo en su sitio."""
    return v + _en * (fin - np.interp(FIN, T, v))


Z = _acaba(OJOS + _h, CAM[2])
G_, A_, B_ = _acaba(_giro + 0.12 * _bal, GIRO), _acaba(_alza + 0.35 * _cab, ALZA), _acaba(-0.40 * _bal, BAL)

# --- las letras: cada una frena pesada; la I trae encima la piedra redonda, que sube con ella
SALE = np.array([4.60, 5.12, 5.60, 6.02, 6.46, 6.84, 7.20, 7.55, 7.90])
DURA = np.array([1.5, 1.5, 1.5, 1.7, 1.5, 1.5, 1.5, 1.5, 1.5])
ABAJO = np.array([-.06] * 3 + [1 - 107 / 88] + [-.06] * 5)            # la I, más honda: la piedra le saca 14 m


def _sube(u):
    """Velocidad u(1-u)^3: arranca suave, en seguida a tope, y frena durante el resto."""
    u = np.clip(u, 0, 1)
    return 1 - (1 - u) ** 4 * (1 + 4 * u)


# --- el haz: rumbo y caída desde la linterna, siempre en el sentido de las agujas del reloj hasta la P; luego vuelve al punto de la I
def _hacia(p):
    d = np.asarray(p, float) - LAMP
    return rumbo_de(d), math.degrees(math.atan2(d[2], math.hypot(d[0], d[1])))


def cara(i):
    x, y, a = P0.sitio(P0.LETRAS[i]["x"])
    return np.array([x + P0.HONDO / 2 * math.sin(a), y - P0.HONDO / 2 * math.cos(a)])


_x, _y, _a = P0.sitio(P0.LETRAS[3]["x"])
_a += math.radians(-7)
PUNTO = np.array([_x + P0.HONDO / 2 * math.sin(_a), _y - P0.HONDO / 2 * math.cos(_a), P0.PUNTO_Z])
CRUZA = 1.6
_c = np.array([*(np.interp(CRUZA, T, XY[:, k]) for k in (0, 1)), np.interp(CRUZA, T, Z)])
_ac, _ec = _hacia(_c)
_claves = [(-1.0, _ac - 118, -9), (0.0, _ac - 80, -14), (1.05, _ac - 27, _ec + 5), (CRUZA, _ac, _ec), (2.1, _ac + 24, -24), (2.8, _ac + 54, -13), (3.7, _ac + 88, -9)]
for _i in range(9):
    _p = _hacia([*cara(_i), 30 if _i < 8 else 40])
    _claves.append((SALE[_i] + 0.50, *_p))
_claves += [(8.90, _hacia([*cara(8), 46])[0] + 0.5, _hacia([*cara(8), 46])[1]), (10.15, *_hacia(PUNTO))]
_az, _el = curva(0.10, *[(t, a) for t, a, _ in _claves]), curva(0.10, *[(t, e) for t, _, e in _claves])
_abre = curva(0.2, (0, 12), (1.8, 12), (3.2, 10), (5.0, 12), (8.5, 12), (10.0, 13))
_todo = curva(0.15, (0, 0.02), (4.6, 0.03), (6.5, 0.14), (9.7, 0.20), (11.3, 1.0))
_dia = curva(0.15, (0, 0.10), (4.6, 0.14), (7.5, 0.32), (9.7, 0.42), (11.3, 1.0))


def mandos(t):
    en = lambda v: float(np.interp(t, T, v))
    u = (t - SALE) / DURA
    alt = ABAJO + (1 - ABAJO) * _sube(u)
    punto = 1 - 88 * (1 - alt[3]) / 112                               # la misma subida, en metros, que la I
    seca = esc(t, SALE + 0.5 * DURA, SALE + DURA + 1.2)
    agua = 1 + (AGUA_FIN[:9] - 1) * seca
    agua = np.append(agua, 1 + (AGUA_FIN[9] - 1) * esc(t, SALE[3] + 0.8, SALE[3] + 2.6))
    empuje = np.clip((u + 0.12) / 0.25, 0, 1) * np.exp(-np.clip(u - 0.13, 0, None) / 0.32)        # el agua que levanta al romper
    empuje = np.where(u > 2.5, 0, empuje)
    a, e = math.radians(en(_az)), math.radians(en(_el))
    d = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])
    lejos = min(LAMP[2] / max(-d[2], 1e-3), 260.0)
    mira = PUNTO if t >= 11 else LAMP + d * lejos
    m = dict(t=t, barca=[en(XY[:, 0]), en(XY[:, 1]), en(G_), en(A_), en(B_), en(Z), en(RUMBO)], alturas=[*alt, punto], agua=list(agua), empuje=list(empuje), mira=[float(v) for v in mira],
                abre=en(_abre), todo=en(_todo), dia=en(_dia), logo=float(esc(t, 9.45, 10.25)))
    return ola.mandos(m) if t > FIN else m


def pon(m):
    """Lleva la cámara de plano.py a estos mandos, para usar plano.pantalla."""
    b = m["barca"]
    P0.CAM[:] = b[0], b[1], b[5]
    P0.GIRO, P0.ALZA, P0.BALANCEO = (math.radians(v) for v in b[2:5])


if __name__ == "__main__":
    tt = np.arange(0, FIN + 1e-6, 1 / 12)
    M = [mandos(t) for t in tt]
    col = lambda k: np.array([np.atleast_1d(m[k]) for m in M])
    b = col("barca")
    v = np.diff(b, axis=0) * 12
    for n, x in zip(("x", "y", "giro", "alza", "balanceo", "z", "rumbo"), range(7)):
        print(f"{n:9} de {b[:, x].min():8.2f} a {b[:, x].max():8.2f}  velocidad máx {abs(v[:, x]).max():6.2f}/s  cambio máx entre fotogramas {abs(np.diff(v[:, x])).max():5.2f}/s")
    print("final", np.round(M[-1]["barca"], 4), "error", np.abs(np.array(M[-1]["barca"])[[0, 1, 5, 2, 3, 4]] - [*CAM, GIRO, ALZA, BAL]).max())
    print("distancia mínima al faro", np.hypot(b[:, 0] - FARO[0], b[:, 1] - FARO[1]).min().round(1), "m")
    r = np.interp(tt, T, AGUA_REAL)
    print("ojos sobre el agua", (b[:, 5] - r).min().round(2), "a", (b[:, 5] - r).max().round(2))
    L = np.array([m["mira"] for m in M]) - LAMP
    L /= np.linalg.norm(L, axis=1)[:, None]
    c = b[:, [0, 1, 5]] - LAMP
    ang = np.degrees(np.arccos(np.clip((L * c / np.linalg.norm(c, axis=1)[:, None]).sum(1), -1, 1)))
    print("el haz da en la cámara", tt[ang < 6].round(2), "giro máx del haz", (np.degrees(np.arccos(np.clip((L[1:] * L[:-1]).sum(1), -1, 1))) * 12).max().round(), "°/s")
    a = col("alturas")
    print("letra, m/s máx", (np.diff(a, axis=0) * 12 * 88).max(0).round())
    print("t     faro: pie  linterna | haz | letras fuera: x arriba (cuadro 1920x1080)")
    for m in M[::6]:
        pon(m)
        q = P0.pantalla([FARO + [0, 0, 2], FARO + [0, 0, 46]])
        s = " ".join(f"{P0.LETRAS[i]['c']}{'%.0f,%.0f' % tuple(P0.pantalla([*cara(i), 88.8 - 88 * (1 - m['alturas'][i])])[:2])}" for i in range(9) if m["alturas"][i] > 0.02)
        h = P0.pantalla(m["mira"])
        print(f"{m['t']:4.1f} {q[0, :2].round()} {q[1, :2].round()} | {h[:2].round() if h[2] > 0 else 'detrás'} | {s}")
