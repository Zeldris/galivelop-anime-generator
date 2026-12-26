"""El guion del vídeo: de un segundo t, todos los mandos de escena.py. Sin Blender. Sin argumentos, comprueba los números del plano.

Un solo plano: la barca va siempre por la misma recta hacia el faro y solo gira la cabeza de quien mira.
El haz gira a paso de faro; a CEGA nos da de lleno, pasa de largo y sigue hasta pararse (PARA) en el punto del mar del que sale la G; la vista vuelve mientras tanto.
Después emerge el nombre (SALE), la luz llega al GV, todo se ilumina y viene la ola (ola.py), de la que escapan las gaviotas (aves.py)."""
import math
import sys

import numpy as np

import aves
import mar
import ola
import plano as P0
from ola import pchip

COLA = 0.5                                          # lo que la espuma sigue llenando la pantalla después de la ola
FIN, OLA = ola.INICIO, ola.FINAL + COLA
CEGA, OMEGA = 3.75, 45.0                            # cuándo nos da el haz en los ojos y a cuántos grados por segundo gira la linterna
ESPERA = 5 / 12                                     # v4: lo que tarda de más la mirada en irse del faro borroso; lo de detrás se retrasa lo mismo
VUELVE = 2.0                                        # v4: lo que tarda el haz en volver de la P al GV (antes, 1 s)
PARA = CEGA + 3.0 + ESPERA                          # cuándo se queda quieto en el punto de la G
S = PARA + 0.42 - 5.30                              # lo que se retrasan las letras respecto al Previo v2
AGUA_FIN = np.array([.35, .3, .4, .3, .35, .4, .3, .35, .4, .25])
CAM, FARO = P0.CAM.copy(), P0.FARO.copy()
GIRO, ALZA, BAL = (math.degrees(v) for v in (P0.GIRO, P0.ALZA, P0.BALANCEO))
LAMP = np.array([FARO[0], FARO[1], P0.LAMPARA_Z])
OJOS = 2.7
T = np.arange(-2.0, 24.0, 1 / 48)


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

# --- la barca: una sola recta hacia el faro, que acaba en el sitio del encuadre final; la proa no deja de apuntarle
AL_FARO = rumbo_de(FARO[:2] - CAM[:2])
_queda = float(np.hypot(*(FARO[:2] - CAM[:2])))
VEL = 6.2
FRENA = VEL * (FIN - CEGA) / 21.7 - 1               # 21,7 m de frenada, dure lo que dure: hasta CEGA la barca va igual que en la v3b
_f = np.clip((T - CEGA) / (FIN - CEGA), 0, 1)
_frenada = VEL * (FIN - CEGA) / (FRENA + 1)
DIST = _queda + VEL * np.clip(CEGA - T, 0, None) + _frenada * (1 - _f) ** (FRENA + 1)
XY = FARO[:2] - DIST[:, None] * np.array([math.sin(math.radians(AL_FARO)), math.cos(math.radians(AL_FARO))])
RUMBO = AL_FARO + 0.7 * np.sin(0.9 * T + 0.5)            # lo que cabecea de rumbo una barca

# --- la cabeza: al faro, cada vez más arriba; cegada, se aparta y sigue a la luz hasta el mar; luego acompaña a las letras
_antes = T - ESPERA * esc(T, CEGA, CEGA + 1.2)             # lo que sigue está escrito con las horas de la v3b; hasta CEGA no cambia nada
tarda = lambda v: np.interp(_antes, T, v)
_P, _S = PARA - ESPERA, S - ESPERA
_giro = tarda(curva(0.14, (0, AL_FARO + 4), (CEGA + 0.25, AL_FARO + 2.5), (CEGA + 2.35, 3.0), (_P, 0.5), (5.9 + _S, 2.5), (8.8 + _S, 16), (11.7 + _S, GIRO)))
_alza = tarda(curva(0.14, (0, 7.5), (1.0, 8.5), (CEGA + 0.1, 14), (CEGA + 1.0, 12), (CEGA + 2.35, 5.5), (_P + 0.3, 4.5), (6.2 + _S, 5.5), (8.8 + _S, 9.5), (11.7 + _S, ALZA)))


def _oleaje():
    """Altura del agua bajo la barca y sus pendientes hacia delante y hacia la derecha, suavizadas: se mece, no marea."""
    tt = np.arange(-1.5, 23.5, 1 / 8)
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
_en = esc(T, 8.0 + S, FIN - 0.2)


def _acaba(v, fin):
    """El vaivén sigue hasta el final, corregido poco a poco para que en FIN caiga justo en su sitio."""
    return v + _en * (fin - np.interp(FIN, T, v))


Z = _acaba(OJOS + _h, CAM[2])
G_, A_, B_ = _acaba(_giro + 0.12 * _bal, GIRO), _acaba(_alza + 0.35 * _cab, ALZA), _acaba(-0.40 * _bal, BAL)

# --- las letras: cada una frena pesada; la I trae encima la piedra redonda, que sube con ella
SALE = S + np.array([5.30, 5.86, 6.42, 6.94, 7.52, 8.06, 8.60, 9.12, 9.62])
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
_n = np.searchsorted(T, CEGA)
_ac, _ec = _hacia([*XY[_n], Z[_n]])
_ag, _eg = _hacia([*cara(0), 1.0])                       # el punto del agua del que saldrá la G
_ag += 360 * (_ag < _ac)
# hasta CEGA y un rato después gira a paso fijo; luego frena, sin volver atrás, y se queda quieto en PARA
_q = (OMEGA * (PARA - CEGA) - (_ag - _ac)) / OMEGA       # lo que se pierde al frenar: la frenada dura el doble
_fr = np.clip((T - (PARA - 2 * _q)) / (2 * _q), 0, 1)
_az = np.where(T < PARA - 2 * _q, _ac + OMEGA * (T - CEGA), _ag - OMEGA * _q * (1 - _fr) ** 2)
# la caída: baja hacia nosotros al pasar y vuelve a levantarse hacia el fondo
_el = curva(0.05, (0, -7), (CEGA - 1.9, -9), (CEGA - 0.12, _ec), (CEGA + 0.12, _ec), (CEGA + 1.5, -14.5), (PARA, _eg))
_claves = [(SALE[0] + 0.15, 0.0, _eg)]                   # y desde la G, de letra en letra, subiendo con ellas
for _i in range(9):
    _p = _hacia([*cara(_i), 30 if _i < 8 else 40])
    _claves.append((SALE[_i] + 0.75, _p[0] + 360 * (_p[0] < _ac - 180) - _ag, _p[1]))
for _t, _p in ((10.65 + S, _hacia([*cara(8), 46])), (10.65 + VUELVE + S, _hacia(PUNTO))):
    _claves.append((_t, _p[0] + 360 * (_p[0] < _ac - 180) - _ag, _p[1]))
_az = _az + curva(0.07, *[(t, a) for t, a, _ in _claves])
_el = np.where(T < PARA + 0.2, _el, curva(0.05, *[(t, e) for t, _, e in _claves]))
_abre = tarda(curva(0.2, (0, 12), (CEGA, 12), (4.6 + _S, 11), (5.8 + _S, 12), (10.4 + _S, 12), (10.6 + VUELVE + _S, 13)))
_todo = tarda(curva(0.15, (0, 0.02), (5.3 + _S, 0.03), (8.0 + _S, 0.10), (10.9 + _S, 0.20), (12.6 + _S, 1.0)))
_dia = tarda(curva(0.15, (0, 0.10), (5.3 + _S, 0.14), (8.5 + _S, 0.32), (10.9 + _S, 0.42), (12.6 + _S, 1.0)))


_AZ_G = _ag


def destello(t):
    """(cuánto ciega, de 0 a 1; luz que vela la imagen; cuánto le cuesta al ojo volver a ver lo oscuro; desenfoque, de 0 a 1)."""
    d = t - CEGA
    ang = abs(d) * OMEGA                                   # lo que le falta al haz para darnos: el deslumbre crece con él
    if d <= 0.13:
        k = math.exp(-(max(ang - 4.0, 0) / 8.0) ** 2)               # antes de cegar, la linterna crece y se quema
        v = 14 * k ** 10
    else:                                                  # el haz ya ha pasado: la luz se va antes que la quemadura del ojo
        k = 0.88 * math.exp(-(d - 0.13) / 0.75) + 0.12 * math.exp(-(d - 0.13) / 0.1)
        v = 14 * math.exp(-(d - 0.13) / 0.033)
    k *= 1 - float(esc(t, CEGA + 1.2, CEGA + 2.6))
    borra = float(esc(t, CEGA - 0.2, CEGA)) * (1 - float(np.clip((t - CEGA - 0.7) / 1.8, 0, 1)) ** 2.6)      # grande hasta el final: a medias, los destellos del mar ya parecen nítidos
    borra = borra if borra > 1e-3 else 0.0
    return k if k > 1e-3 else 0.0, v if v > 1e-3 else 0.0, float(esc(t, CEGA + 1.0, CEGA + 1.6) * (1 - esc(t, CEGA + 1.8, CEGA + 3.0))) * 0.6, borra


def mandos(t):
    en = lambda v: float(np.interp(t, T, v))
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
    mira = LAMP + d * lejos
    m = dict(t=t, barca=[en(XY[:, 0]), en(XY[:, 1]), en(G_), en(A_), en(B_), en(Z), en(RUMBO)], alturas=[*alt, punto], agua=list(agua), empuje=list(empuje), mira=[float(v) for v in mira],
                abre=en(_abre), todo=en(_todo), dia=en(_dia), logo=float(esc(t, 9.8 + VUELVE + S, 10.7 + VUELVE + S)))
    m["ciega"], m["vela"], m["pupila"], m["borra"] = destello(t)
    m["rastro"] = [_AZ_G - 6, max(en(_az) - 3, _AZ_G - 5.5), float(esc(t, SALE[0] + 0.9, SALE[1] + 0.9)) * (1 - 0.85 * en(_todo))]      # la luz tenue de las letras que el haz ya ha pasado
    return ola.mandos(m) if t > FIN else m


def pon(m):
    """Lleva la cámara de plano.py a estos mandos, para usar plano.pantalla."""
    b = m["barca"]
    P0.CAM[:] = b[0], b[1], b[5]
    P0.GIRO, P0.ALZA, P0.BALANCEO = (math.radians(v) for v in b[2:5])


def comprueba_aves(todo=False):
    """Cada gaviota: cuándo levanta, cuándo sale del cuadro, cuánto le saca a la ola y lo grande que llega a verse. Devuelve (peor ventaja en metros mientras se la ve, las que quedan en cuadro al llegar la pared rota, mayores tamaños)."""
    tt = np.arange(ola.INICIO, OLA, 1 / 12)
    M = [mandos(t) for t in tt]
    peor, dentro, tam = 1e9, 0, []
    for j in range(15):
        px, sale, vent = 0.0, None, 1e9
        for t, m in zip(tt, M):
            pon(m)
            p, *_, esc_ = aves.ave(j, t)
            r = ola.reloj(t)
            q = P0.pantalla(p)
            ve = q[2] > 1 and 0 < q[0] < 1920 and 0 < q[1] < 1080
            if ve and r < 15.3:                      # después, todo es espuma
                y, h, vu, ro = ola.cresta(np.array([p[0]]), r)
                pared = [np.interp(p[2], ola.puntos(np.array([p[0]]), r)[:11, 0, 1], ola.puntos(np.array([p[0]]), r)[:11, 0, 0]) if p[2] < h[0] else 1e3]
                vent = min(vent, pared[0] - p[1])
                px = max(px, 2.5 * esc_ * 400 / q[2])
                sale = t
        peor, dentro = min(peor, vent), dentro + ((sale or 0) > ola.INICIO + 4.75)
        tam.append(px)
        if todo:
            print(f"gaviota {j:2} levanta {aves.BANDADA[j]['ts']:5.2f} última vez en cuadro {sale or 0:5.2f} ventaja mínima {vent:6.0f} m  envergadura máx {px:4.1f} px de 640")
    return peor, dentro, np.sort(tam)[::-1]


if __name__ == "__main__":
    tt = np.arange(0, OLA + 1e-6, 1 / 12)
    M = [mandos(t) for t in tt]
    col = lambda k: np.array([np.atleast_1d(m[k]) for m in M])
    b, fijo = col("barca"), tt <= FIN
    v = np.diff(b, axis=0) * 12
    antes = tt[1:] <= FIN
    for n, x in zip(("x", "y", "giro", "alza", "balanceo", "z", "rumbo"), range(7)):
        print(f"{n:9} de {b[fijo, x].min():8.2f} a {b[fijo, x].max():8.2f}  velocidad máx {abs(v[antes, x]).max():6.2f}/s, a los {tt[:-1][antes][abs(v[antes, x]).argmax()]:.2f} s")
    R = []
    ok = lambda que, x, lo, hi: (R.append(bool(lo <= x <= hi)), print(f"{'bien' if R[-1] else 'MAL '} {que}: {x:.2f} (de {lo} a {hi})"))
    D = np.array([destello(t) for t in tt])
    vela = D[:, 1] * 2 ** (3.2 * D[:, 0])
    az, el = np.interp(tt, T, _az), np.interp(tt, T, _el)
    paso = np.hypot(np.diff(az), np.diff(el))
    en_mov = (tt[1:] < PARA)
    ok("mayor paso de la barca entre fotogramas, m", np.hypot(*np.diff(b[:, :2], axis=0).T).max(), 0, 0.55)
    ok("mayor paso de la mirada, °", np.hypot(v[antes, 2], v[antes, 3]).max() / 12, 0, 5)
    ok("mayor cambio de ese paso de un fotograma al siguiente, °", np.abs(np.diff(v[antes, 2:4], axis=0)).max() / 12, 0, 1.3)
    ok("mayor paso del haz, °", paso.max(), 0, 5)
    ok("mayor cambio del paso del haz, °", np.abs(np.diff(np.diff(az))).max(), 0, 1.2)
    ok("la proa se aparta del faro, °", max(abs(m["barca"][6] - rumbo_de(FARO[:2] - m["barca"][:2])) for m in M), 0, 1.5)
    ok("la barca, fuera de su recta, m", np.abs((b[:, 0] - FARO[0]) * math.cos(math.radians(AL_FARO)) - (b[:, 1] - FARO[1]) * math.sin(math.radians(AL_FARO))).max(), 0, 0.05)
    c = b[:, [0, 1, 5]] - LAMP
    L = np.array([m["mira"] for m in M]) - LAMP
    ang = np.degrees(np.arccos(np.clip((L * c).sum(1) / np.linalg.norm(L, axis=1) / np.linalg.norm(c, axis=1), -1, 1)))
    ok("lo más cerca que pasa el centro del haz de los ojos, °", ang.min(), 0, 1.5)
    ok("cuándo, s", tt[ang.argmin()], CEGA - 0.05, CEGA + 0.05)
    ok("el haz gira siempre en el mismo sentido hasta la G: paso menor, °", np.diff(az)[en_mov].min(), -1e-6, 5)
    ok("y al cegarnos va a paso de faro, °/s", np.diff(az)[np.searchsorted(tt, CEGA)] * 12, OMEGA - 1, OMEGA + 1)
    quieto = (tt >= PARA - 0.02) & (tt <= SALE[0] + 0.02)
    ok("el haz, quieto en el punto de la G antes de que salga, s", np.ptp(tt[quieto]), 0.3, 0.8)
    ok("lo que se mueve en ese rato, °", np.hypot(np.ptp(az[quieto]), np.ptp(el[quieto])), 0, 0.35)
    ok("vuelve el foco antes de que el haz se pare, s", PARA - tt[(D[:, 3] > 0.05) & (tt > CEGA)].max(), 0.3, 1.2)
    ok("blanco total, s", (vela > 5).sum() / 12, 0.24, 0.5)
    ok("destellos", int((np.diff((vela > 1).astype(int)) > 0).sum()), 1, 1)
    ok("barca, m/s", np.hypot(v[:, 0], v[:, 1]).max(), 3, 6.4)
    ok("la mirada con las letras, °/s", np.hypot(v[:, 2], v[:, 3])[(tt[:-1] > SALE[0]) & antes].max(), 0, 8)
    ok("lo que tarda una letra, s", DURA.min(), 2, 3)
    toca = next(t for t in tt if ola.reloj(t) > ola.HUNDE.min())
    ok("nombre entero e iluminado antes de que la ola lo toque, s", toca - next(t for t, m in zip(tt, M) if m["todo"] > 0.9), 1.5, 4)
    ok("la ola, veces lo que duraba", (next(t for t in tt if ola.reloj(t) >= 15.7) - ola.INICIO) / 3.5, 1.6, 1.8)
    pr = [next(t for t in tt if ola.reloj(t) >= r) for r in (13.9, 15.0)]
    ok("la pared rota, veces", (pr[1] - pr[0]) / 1.1, 1, 1.4)
    peor, dentro, tam = comprueba_aves()
    ok("gaviotas: ventaja mínima sobre la pared mientras se las ve, m", peor, 8, 1e9)
    ok("gaviotas en cuadro cuando la ola llega a la barca", dentro, 0, 2)
    ok("gaviotas: la quinta más grande, px de 640", tam[4], 20, 110)
    ok("espuma del último fotograma", ola.pantalla(ola.reloj(tt[-1])), 1, 1)
    ok("duración, s", len(tt) / 12, 18, 22.5)
    ok("error del encuadre final", np.abs(np.array(mandos(FIN)["barca"])[[0, 1, 5, 2, 3, 4]] - [*CAM, GIRO, ALZA, BAL]).max(), 0, 0.15)
    r = np.interp(tt, T, AGUA_REAL)[fijo]
    print("ojos sobre el agua", (b[fijo, 5] - r).min().round(2), "a", (b[fijo, 5] - r).max().round(2), "| al faro, m: de", DIST[np.searchsorted(T, 0)].round(1), "a", DIST[_n].round(1), "al cegar y", DIST[-1].round(1), "| fotogramas", len(tt))
    print("t     mirada | linterna, pie | luz en el agua | ciega vela borra | letras (cuadro 1920x1080)")
    for m in M[:: 3 if "--todo" in sys.argv else 6]:
        pon(m)
        q = P0.pantalla([FARO + [0, 0, 41], FARO + [0, 0, 2]])
        s = " ".join(f"{P0.LETRAS[i]['c']}{'%.0f,%.0f' % tuple(P0.pantalla([*cara(i), 88.8 - 88 * (1 - m['alturas'][i])])[:2])}" for i in range(9) if m["alturas"][i] > 0.02)
        h = P0.pantalla(m["mira"])
        print(f"{m['t']:5.2f} {m['barca'][2]:5.1f},{m['barca'][3]:4.1f} | {q[0, :2].round().astype(int)} {q[1, :2].round().astype(int)} | {h[:2].round().astype(int) if h[2] > 5 else 'detrás'} | {m['ciega']:.2f} {m['vela']:.2f} {m['borra']:.2f} | {s}")
    sys.exit(not all(R))
