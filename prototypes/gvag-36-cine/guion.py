"""El guion del vídeo: de un segundo t, todos los mandos de escena.py. Sin Blender. Sin argumentos, comprueba los números del plano.

0 a 3,3 la barca va hacia la costa y el faro crece; a 3,3 el haz ciega; a 5,3 la mirada huye al mar vacío y se asienta; de 5,3 a 11,7 emerge el nombre;
a 11,6 la luz llega al GV; a 12,6 todo iluminado; de 12,6 a 16,1, la ola (ola.py).
En mitad del blanco hay un corte escondido (CORTE): la barca pasa de 36 a 80 m del faro, porque el encuadre final pide verlo entero."""
import math
import sys

import numpy as np

import mar
import ola
import plano as P0

FIN, OLA = ola.INICIO, ola.FINAL
CEGA, BLANCO, CORTE = 3.30, 0.21, 3.40              # cuándo ciega el haz, cuánto dura el blanco y dónde va el corte escondido
AGUA_FIN = np.array([.35, .3, .4, .3, .35, .4, .3, .35, .4, .25])
CAM, FARO = P0.CAM.copy(), P0.FARO.copy()
GIRO, ALZA, BAL = (math.degrees(v) for v in (P0.GIRO, P0.ALZA, P0.BALANCEO))
LAMP = np.array([FARO[0], FARO[1], P0.LAMPARA_Z])
OJOS = 2.7
T = np.arange(-2.0, 17.5, 1 / 48)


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

ANTES = T < CORTE

# --- la barca: antes del destello va derecha al faro, con la costa detrás; después se desliza y se para frente al nombre
RUMBO_FIN = GIRO - 9
AL_FARO = 100.0                                   # por dónde se ve el faro al llegar
_u = lambda g: np.array([math.sin(math.radians(g)), math.cos(math.radians(g))])
_lejos = 36.0 + 5.9 * (CORTE - T)
_ida = FARO[:2] - _lejos[:, None] * _u(AL_FARO)
_B = np.array([CAM[:2] - 7.5 * _u(RUMBO_FIN) - 6.5 * _u(RUMBO_FIN + 22), CAM[:2] - 7.5 * _u(RUMBO_FIN), CAM[:2]])
_s = (1 - np.clip(1 - np.clip(T - CORTE, 0, None) / 8.6, 0, 1) ** 1.7)[:, None]
_vuelta = (1 - _s) ** 2 * _B[0] + 2 * _s * (1 - _s) * _B[1] + _s ** 2 * _B[2]
_d = (1 - _s) * (_B[1] - _B[0]) + _s * (_B[2] - _B[1])
XY = np.where(ANTES[:, None], _ida, _vuelta)
RUMBO = np.where(ANTES, AL_FARO - 1.0, np.degrees(np.arctan2(_d[:, 0], _d[:, 1])))

# --- hacia dónde mira: al faro, cada vez más arriba; el destello la aparta de golpe hacia el mar, se asienta y sigue a las letras
_giro = np.where(ANTES, curva(0.30, (0, AL_FARO - 7), (3.3, AL_FARO - 3)), curva(0.10, (3.36, 33), (3.62, 17), (4.1, 7), (5.2, 2.0), (6.2, 3.0), (8.8, 16), (11.7, GIRO)))
_alza = np.where(ANTES, curva(0.30, (0, 14), (1.2, 16.5), (3.3, 26.5)), curva(0.10, (3.40, 24), (3.85, 13), (4.4, 6), (5.2, 4.2), (6.2, 5.5), (8.8, 9.5), (11.7, ALZA)))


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
SALE = np.array([5.30, 5.86, 6.42, 6.94, 7.52, 8.06, 8.60, 9.12, 9.62])
DURA = np.array([2.1] * 3 + [2.3] + [2.1] * 5)
ABAJO = np.array([-.06] * 3 + [1 - 107 / 88] + [-.06] * 5)            # la I, más honda: la piedra le saca 14 m


def _sube(u):
    """Velocidad u(1-u)^2: coge impulso, y el peso la frena durante dos tercios de la subida."""
    u = np.clip(u, 0, 1)
    return 1 - (1 - u) ** 3 * (1 + 3 * u)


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
CRUZA = CEGA + 0.06
_n = np.searchsorted(T, CRUZA)
_ac, _ec = _hacia([*XY[_n], Z[_n]])
# hasta casi el final mira para otro lado: los últimos 60 grados los barre en un cuarto de segundo
_claves = [(-1.0, _ac - 190, -7), (0.0, _ac - 172, -7), (1.6, _ac - 140, -7), (2.85, _ac - 100, -9), (3.12, _ac - 60, -22), (CRUZA, _ac, _ec), (3.6, _ac + 24, -26), (4.3, _ac + 44, -11), (5.2, _ac + 55, -9)]
for _i in range(9):
    _p = _hacia([*cara(_i), 30 if _i < 8 else 40])
    _claves.append((SALE[_i] + 0.75, *_p))
_claves += [(10.65, _hacia([*cara(8), 46])[0] + 0.5, _hacia([*cara(8), 46])[1]), (11.65, *_hacia(PUNTO))]
_az, _el = curva(0.07, *[(t, a) for t, a, _ in _claves]), curva(0.07, *[(t, e) for t, _, e in _claves])
_abre = curva(0.2, (0, 12), (3.4, 12), (4.6, 10), (5.8, 12), (10.4, 12), (11.6, 13))
_todo = curva(0.15, (0, 0.02), (5.3, 0.03), (8.0, 0.10), (10.9, 0.20), (12.1, 1.0))
_dia = curva(0.15, (0, 0.10), (5.3, 0.14), (8.5, 0.32), (10.9, 0.42), (12.1, 1.0))


_AZ_G = _hacia([*cara(0), 30])[0]


def destello(t):
    """(cuánto ciega, de 0 a 1; luz que vela la imagen; cuánto le cuesta al ojo volver a ver lo oscuro)."""
    d = t - CEGA - BLANCO
    if d > 0:                                              # la luz se va en seguida; lo que tarda es el ojo, que lo ve todo quemado
        k, v = math.exp(-d / 0.28), 14 * math.exp(-d / 0.045)
    else:
        k = v = float(np.clip((t - CEGA + 0.04) / 0.05, 0, 1))
        v *= 14
    return k, v if v > 1e-4 else 0.0, float(esc(t, CEGA + BLANCO + 0.2, CEGA + BLANCO + 0.7) * (1 - esc(t, CEGA + 1.0, CEGA + 2.2)))


def mandos(t):
    en = lambda v: float(np.interp(t, T, v)) if abs(t - CORTE) > 1 / 48 else float(v[np.searchsorted(T, t) - (t < CORTE)])
    u = (t - SALE) / DURA
    alt = ABAJO + (1 - ABAJO) * _sube(u)
    punto = 1 - 88 * (1 - alt[3]) / 112                               # la misma subida, en metros, que la I
    seca = esc(t, SALE + 0.22 * DURA, SALE + 0.95 * DURA)
    agua = 1 + (AGUA_FIN[:9] - 1) * seca
    agua = np.append(agua, 1 + (AGUA_FIN[9] - 1) * esc(t, SALE[3] + 0.6, SALE[3] + 2.2))
    empuje = np.clip((u + 0.12) / 0.25, 0, 1) * np.exp(-np.clip(u - 0.13, 0, None) / 0.17)        # el agua que levanta al romper
    empuje = np.where(u > 2.5, 0, empuje)
    a, e = math.radians(en(_az)), math.radians(en(_el))
    d = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])
    lejos = min(LAMP[2] / max(-d[2], 1e-3), 260.0)
    mira = PUNTO if t >= 11.9 else LAMP + d * lejos
    m = dict(t=t, barca=[en(XY[:, 0]), en(XY[:, 1]), en(G_), en(A_), en(B_), en(Z), en(RUMBO)], alturas=[*alt, punto], agua=list(agua), empuje=list(empuje), mira=[float(v) for v in mira],
                abre=en(_abre), todo=en(_todo), dia=en(_dia), logo=float(esc(t, 10.95, 11.7)))
    m["ciega"], m["vela"], m["pupila"] = destello(t)
    m["rastro"] = [_AZ_G - 6, max(math.degrees(a) - 3, _AZ_G - 5.5), float(esc(t, SALE[0] + 0.9, SALE[1] + 0.9)) * (1 - 0.85 * en(_todo))]      # la luz tenue de las letras que el haz ya ha pasado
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
    ya = int(np.searchsorted(tt, CORTE)) - 1               # el salto que tapa el blanco no es movimiento
    v[ya] = v[ya + 1]
    for n, x in zip(("x", "y", "giro", "alza", "balanceo", "z", "rumbo"), range(7)):
        print(f"{n:9} de {b[:, x].min():8.2f} a {b[:, x].max():8.2f}  velocidad máx {abs(v[:, x]).max():6.2f}/s; desde 5,3 s {abs(v[tt[:-1] > 5.3, x]).max():6.2f}/s")
    R = []
    ok = lambda que, x, lo, hi: (R.append(lo <= x <= hi), print(f"{'bien' if R[-1] else 'MAL '} {que}: {x:.2f} (de {lo} a {hi})"))
    todos = np.arange(0, OLA + 1e-6, 1 / 12)
    vela = np.array([destello(t)[1] * 2 ** (3.2 * destello(t)[0]) for t in todos])
    ok("barca, m/s", np.hypot(v[:, 0], v[:, 1]).max(), 3, 6.2)
    ok("la barca vira, °/s", abs(v[:, 6]).max(), 0, 8)
    ok("la mirada huye, °/s", abs(v[:, 2]).max(), 30, 75)
    ok("la mirada con las letras, °/s", np.hypot(v[:, 2], v[:, 3])[tt[:-1] > 5.3].max(), 0, 8)
    ok("el faro crece antes del destello, veces", np.hypot(*(b[0, :2] - FARO[:2])) / np.hypot(*(b[ya, :2] - FARO[:2])), 1.45, 3)
    ok("lo más cerca del faro, m", np.hypot(b[:, 0] - FARO[0], b[:, 1] - FARO[1]).min(), 32, 40)
    ok("blanco total, s", (vela > 5).sum() / 12, 0.2, 0.34)
    ok("destellos", int((np.diff((vela > 1).astype(int)) > 0).sum()), 1, 1)
    ok("el corte cae en blanco", min(vela[ya], vela[ya + 1]), 16, 1e9)
    ok("mar vacío, de asentarse a la primera letra, s", SALE[0] - next(t for t, q in zip(tt, abs(v[:, 2])) if t > CEGA + 0.4 and q < 12), 0.5, 2)
    ok("lo que tarda una letra, s", DURA.min(), 2, 3)
    ok("nombre entero e iluminado antes de que la ola lo toque, s", next(t for t in todos if ola.reloj(t) > ola.HUNDE.min()) - next(t for t in todos if mandos(t)["todo"] > 0.9), 1.2, 3)
    ok("espuma del último fotograma", ola.pantalla(ola.reloj(todos[-1])), 1, 1)
    ok("duración, s", len(todos) / 12, 15, 17.1)
    print("final", np.round(M[-1]["barca"], 4), "error", np.abs(np.array(M[-1]["barca"])[[0, 1, 5, 2, 3, 4]] - [*CAM, GIRO, ALZA, BAL]).max())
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
    sys.exit(not all(R))
