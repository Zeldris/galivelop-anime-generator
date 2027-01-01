"""Las piedras y los bloques del golpe, sin Blender: cuerpos con aristas que saltan, botan, ruedan y se paran.

Todo se calcula una vez desde la semilla y se guarda por cuartos de fotograma, así que un fotograma suelto sale igual.
"""
import math
import random
from dataclasses import dataclass, field

import lugar

GRAVEDAD, PASO, FPS = 9.8, 1 / 240, 30
CUARTO = 2  # pasos por cuarto de fotograma
REBOTE, ROCE = 0.2, 0.75
FRENA = 2.6  # m/s² en el borde: lo que la arena resiste a que algo ruede
QUIETO = 50  # fotogramas después del golpe en los que todo tiene que estar parado

# El hueco que queda en la pared, en la punta de la columna que cuelga: su borde en el dibujo (u, v), en orden y sin entrantes.
HUECO = [(2336, 700), (2408, 672), (2452, 690), (2484, 745), (2478, 818), (2470, 905), (2452, 948), (2398, 930), (2330, 898), (2332, 812)]
HONDO = 0.24  # metros de roca que se sueltan, como mucho
BLOQUES = 14  # trozos en que se parte
SUELTA = (0.5, 3.4)  # fotogramas después de abrirse el hueco: el trozo de más abajo y el de más arriba
INTENTOS = 400  # empujes que se prueban por trozo hasta dar con uno que caiga bien
REPARTOS = 80
CAE_ANTES = 25  # fotogramas después del golpe en los que todos han dado ya en el suelo


def comprobar(plano):
    """El movimiento y el sitio están calculados para este tamaño y estos fotogramas por segundo: con otros saldría mal sin avisar."""
    for clave, vale in (("fps", FPS), ("size", [lugar.ANCHO, lugar.ALTO])):
        if plano[clave] != vale:
            raise SystemExit(f"ecos: planos.json pide «{clave}» {plano[clave]} y la Escena está hecha para {vale}")


def asoma(tramos):
    """Fotogramas del golpe a que se abra el hueco, con los trozos aún dentro: en cuanto la grieta ha llegado arriba.

    Entero, y con más de medio de margen: lo que aparece se ve desde medio fotograma antes.
    """
    return math.ceil(lugar.llega_a_lo_alto(tramos) + 0.6)


@dataclass
class Cuerpo:
    puntas: list  # vértices respecto al centro
    radio: float
    sale: float  # fotogramas desde el golpe; antes no se ve
    clase: str
    poses: list = field(default_factory=list)  # (centro, cuaternión) cada cuarto de fotograma desde `sale`
    golpes: list = field(default_factory=list)  # (fotogramas desde el golpe, sitio, fuerza)
    parado: float = math.inf
    caras: list = field(default_factory=list)  # de un bloque: cada cara, con los números de sus puntas
    suelta: float = 0.0  # fotogramas desde el golpe en que se despega de la pared

    def en(self, n):
        """Centro y giro `n` fotogramas después del golpe; None si aún no ha salido."""
        if n < self.sale:
            return None
        k = (n - self.sale) * 4
        i = min(int(k), len(self.poses) - 1)
        j = min(i + 1, len(self.poses) - 1)
        (a, q), (b, r) = self.poses[i], self.poses[j]
        t = k - int(k)
        return tuple(x + t * (y - x) for x, y in zip(a, b)), (q if t < 0.5 else r)

    def vertices(self, n):
        pose = self.en(n)
        if pose is None:
            return []
        m = matriz(pose[1])
        return [tuple(c + x for c, x in zip(pose[0], girar(m, p))) for p in self.puntas]


def matriz(q):
    w, x, y, z = q
    return ((1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)),
            (2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)),
            (2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)))


def girar(m, p):
    return tuple(f[0] * p[0] + f[1] * p[1] + f[2] * p[2] for f in m)


def cruz(a, b):
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def _avanzar(q, w):
    a, b, c, d = q
    x, y, z = (k * PASO / 2 for k in w)
    q = (a - b * x - c * y - d * z, b + a * x + y * d - z * c, c + a * y + z * b - x * d, d + a * z + x * c - y * b)
    n = math.sqrt(sum(k * k for k in q))
    return tuple(k / n for k in q)


ARRIBA = (0.0, 0.0, 1.0)
_LADO = math.hypot(1, lugar.INCLINA)
HACIA_FUERA = (0.0, -1.0, 0.0)
PIE_HUECO = min(lugar.punto(u, v, lugar.COLUMNA)[2] for u, v in HUECO) - 0.02
CONTRAFUERTE = (-1 / _LADO, 0.0, lugar.INCLINA / _LADO)


def choques(p):
    """(cuánto se mete, normal) de un punto en el suelo, la pared por debajo del hueco, el contrafuerte y el peñasco."""
    x, y, z = p
    if 0 < y - lugar.COLUMNA < 0.05 and z < PIE_HUECO:
        yield y - lugar.COLUMNA, HACIA_FUERA
    if z < 0:
        yield -z, ARRIBA
    dentro = (x - lugar.PIE_CONTRAFUERTE - lugar.INCLINA * z) / _LADO
    if dentro > 0:
        yield dentro, CONTRAFUERTE
    (cx, cy, cz), (rx, ry, rz) = lugar.PENASCO, lugar.RADIOS
    e = ((x - cx) / rx, (y - cy) / ry, (z - cz) / rz)
    lejos = math.sqrt(sum(k * k for k in e))
    if 0 < lejos < 1:
        g = (e[0] / rx, e[1] / ry, e[2] / rz)
        n = math.sqrt(sum(k * k for k in g))
        yield (1 - lejos) * lejos / n, tuple(k / n for k in g)


def _apoyar(c, q, puntas):
    m = matriz(q)
    return (c[0], c[1], -min(girar(m, p)[2] for p in puntas))


def _asentada(cuerpo, q):
    """Con tres puntas abajo, o casi: de canto no se queda."""
    m = matriz(q)
    altos = sorted(girar(m, p)[2] for p in cuerpo.puntas)
    return altos[2] - altos[0] < 0.0012 + 0.12 * cuerpo.radio


def simular(cuerpo, c, v, w, q=(1.0, 0.0, 0.0, 0.0), suelta=0.0, enterrada=False):
    """`suelta`: fotogramas que sigue quieto tras aparecer. `enterrada`: sale de la grieta; no toca el suelo hasta asomar."""
    c, v, w = list(c), list(v), list(w)
    inercia = 0.4 * (0.85 * cuerpo.radio) ** 2
    espera = round(suelta * 4) * CUARTO
    dentro = enterrada
    pasos = round((QUIETO - cuerpo.sale) * 4) * CUARTO
    for paso in range(pasos + 1):
        if paso < espera:
            if paso % CUARTO == 0:
                cuerpo.poses.append((tuple(c), q))
            continue
        v[2] -= GRAVEDAD * PASO
        tocan = []
        # Casi todo el tiempo está en el aire o solo tiene debajo el suelo: lo demás no se mira.
        solo_suelo = c[0] < lugar.PIE_CONTRAFUERTE - cuerpo.radio and c[1] < lugar.COLUMNA - cuerpo.radio and math.dist(c, lugar.PENASCO) > 0.55 + cuerpo.radio
        if c[2] < cuerpo.radio or not solo_suelo:
            m = matriz(q)
            brazos = [girar(m, p) for p in cuerpo.puntas]
            if dentro:
                dentro = v[2] > 0 and min(r[2] for r in brazos) + c[2] < 0
            if dentro:
                pass
            elif solo_suelo:
                tocan = [(-c[2] - r[2], ARRIBA, r) for r in brazos if c[2] + r[2] < 0]
            else:
                tocan = [(hondo, n, r) for r in brazos for hondo, n in choques([a + b for a, b in zip(c, r)])]
        peor = {}
        for hondo, n, r in tocan:
            vp = [a + b for a, b in zip(v, cruz(w, r))]
            vn = sum(a * b for a, b in zip(vp, n))
            if vn < 0:
                if vn < -0.9 and (not cuerpo.golpes or cuerpo.sale + paso * PASO * FPS - cuerpo.golpes[-1][0] > 2):
                    cuerpo.golpes.append((cuerpo.sale + paso * PASO * FPS, (c[0] + r[0], c[1] + r[1], max(c[2] + r[2], 0)), -vn))
                rn = cruz(r, n)
                j = -(1 + (REBOTE if vn < -0.25 else 0)) * vn / (1 + sum(k * k for k in rn) / inercia)
                roza = [a - vn * b for a, b in zip(vp, n)]
                rapido = math.sqrt(sum(k * k for k in roza))
                impulso = [j * k for k in n]
                if rapido > 1e-6:
                    t = [k / rapido for k in roza]
                    rt = cruz(r, t)
                    f = min(ROCE * j, rapido / (1 + sum(k * k for k in rt) / inercia))
                    impulso = [a - f * b for a, b in zip(impulso, t)]
                v = [a + b for a, b in zip(v, impulso)]
                w = [a + b / inercia for a, b in zip(w, cruz(r, impulso))]
            if hondo > peor.get(n, 0):
                peor[n] = hondo
        for n, hondo in peor.items():
            c = [a + hondo * b for a, b in zip(c, n)]
        if paso % CUARTO == 0:  # ya fuera de lo que toca: si no, una china se vería hundida entera
            cuerpo.poses.append((tuple(c), q))
        if tocan:  # la arena frena lo que rueda
            rapido = math.hypot(*w)
            frena = max(1 - FRENA / cuerpo.radio * PASO / rapido, 0) * 0.998 if rapido > 1e-9 else 0
            w = [k * frena for k in w]
        c = [a + b * PASO for a, b in zip(c, v)]
        q = _avanzar(q, w)
        # Desde hace seis fotogramas solo tiembla en el sitio: se da por parado entonces.
        if paso % CUARTO == 0 and paso - espera > 24 * CUARTO and not dentro and c[2] < cuerpo.radio:
            antes, giro = cuerpo.poses[-24]
            if math.dist(antes, c) < 0.003 and 1 - abs(sum(a * b for a, b in zip(giro, q))) < 6e-4 and _asentada(cuerpo, giro):
                del cuerpo.poses[-23:]
                c, q = antes, giro
                break
    else:
        return False
    cuerpo.poses.append((_apoyar(c, q, cuerpo.puntas), q))
    cuerpo.parado = cuerpo.sale + (len(cuerpo.poses) - 1) / 4
    return True


def _puntas(radio, azar, cuantas):
    """Puntos de una piedra partida: repartidos por un elipsoide aplastado, con saltos de tamaño."""
    eje = (azar.uniform(0.8, 1.0), azar.uniform(0.6, 0.9), azar.uniform(0.4, 0.68))
    salida, paso = [], math.pi * (3 - math.sqrt(5))
    for k in range(cuantas):
        z = 1 - 2 * (k + 0.5) / cuantas
        a, r = k * paso + azar.uniform(-0.5, 0.5), math.sqrt(1 - z * z)
        largo = radio * azar.uniform(0.78, 1.0)
        salida.append((largo * eje[0] * r * math.cos(a), largo * eje[1] * r * math.sin(a), largo * eje[2] * z))
    return salida


def _giro_al_azar(azar):
    q = [azar.gauss(0, 1) for _ in range(4)]
    n = math.sqrt(sum(k * k for k in q))
    return tuple(k / n for k in q)


def sobre_suelo(cuerpo, tramos, otras):
    """¿Acaba en un sitio donde el dibujo tiene suelo libre?"""
    c = cuerpo.poses[-1][0]
    if c[1] < 1.2:
        return True  # pasa bajo la cámara y ya no se ve
    u, v = lugar.en_dibujo((c[0], c[1], 0))
    if v < lugar.filo(u) + 14 + lugar.FOCAL * cuerpo.radio / c[1] * 0.5 or any(a < u < b and x < v < y for a, x, b, y in lugar.DIBUJADAS):
        return False
    if lugar.a_la_grieta((c[0], c[1], 0), tramos) < cuerpo.radio * 0.6:
        return False
    return all(math.dist(c, o.poses[-1][0]) > 0.8 * (cuerpo.radio + o.radio) for o in otras if cuerpo.radio > 0.012)


def _cortar(caras, n, d):
    """La parte de un cuerpo sin entrantes, dado por sus caras, donde n·p <= d; con la cara del corte."""
    salida, corte = [], []
    for cara in caras:
        altos, nueva = [sum(a * b for a, b in zip(n, p)) - d for p in cara], []
        for k, p in enumerate(cara):
            q, a, b = cara[k - 1], altos[k - 1], altos[k]
            if (a > 0) != (b > 0):
                cruce = tuple(x + a / (a - b) * (y - x) for x, y in zip(q, p))
                nueva.append(cruce)
                corte.append(cruce)
            if b <= 0:
                nueva.append(p)
        if len(nueva) > 2:
            salida.append(nueva)
    if len(corte) > 2:
        medio = [sum(x) / len(corte) for x in zip(*corte)]
        eje = cruz(n, (0.0, 0.0, 1.0) if abs(n[2]) < 0.8 else (1.0, 0.0, 0.0))
        otro = cruz(n, eje)
        salida.append(sorted(corte, key=lambda p: math.atan2(sum((a - m) * e for a, m, e in zip(p, medio, otro)),
                                                             sum((a - m) * e for a, m, e in zip(p, medio, eje)))))
    return salida


def area(cara):
    suma = [0.0, 0.0, 0.0]
    for p, q in zip(cara[1:], cara[2:]):
        suma = [s + x for s, x in zip(suma, cruz([a - b for a, b in zip(p, cara[0])], [a - b for a, b in zip(q, cara[0])]))]
    return math.hypot(*suma) / 2


def de_frente(caras):
    """La cara que da a la cámara, la que enseña el dibujo; None si no queda."""
    return next((c for c in caras if all(abs(p[1] - lugar.COLUMNA) < 1e-9 for p in c)), None)


def _rumbo(azar):
    v = [azar.gauss(0, 1) for _ in range(3)]
    n = math.hypot(*v)
    return [x / n for x in v]


def en_fila(trozos):
    """Cuántas parejas de trozos pegados son casi del mismo tamaño: seguidos parecen una escalera, no roca rota."""
    datos = []
    for caras in trozos:
        frente = de_frente(caras)
        datos.append((area(frente), [sum(x) / len(frente) for x in zip(*frente)]))
    return sum(max(a, b) < 1.7 * min(a, b) and math.dist(p, q) < 1.6 * math.sqrt(max(a, b))
               for k, (a, p) in enumerate(datos) for b, q in datos[:k])


def partir(azar):
    """Varios repartos de la roca del hueco en BLOQUES trozos desiguales; delante, los que menos parecen una escalera."""
    return sorted((_reparto(azar) for _ in range(REPARTOS)), key=en_fila)


def _reparto(azar):
    borde = [lugar.punto(u, v, lugar.COLUMNA) for u, v in HUECO]
    fondo = [(x, y + HONDO, z) for x, y, z in borde]
    lados = [[borde[k - 1], borde[k], fondo[k], fondo[k - 1]] for k in range(len(borde))]
    trozos = [[borde, fondo, *lados]]
    while len(trozos) < BLOQUES:
        # Nunca por la mitad, y con tres medianos ya se parten los de en medio: quedan tamaños muy desiguales.
        trozos.sort(key=lambda c: -area(de_frente(c)))
        caras = trozos.pop(0 if len(trozos) < 5 else azar.choice((3, 3, 4)))
        frente = de_frente(caras)
        medio = [sum(x) / len(frente) for x in zip(*frente)]
        largo = max(frente, key=lambda p: math.dist(p, medio))
        # Más o menos a lo ancho, con el corte inclinado hacia dentro.
        giro = math.atan2(largo[2] - medio[2], largo[0] - medio[0]) + azar.uniform(-0.6, 0.6)
        n = (math.cos(giro), azar.uniform(-0.45, 0.45), math.sin(giro))
        alto = sorted(sum(a * b for a, b in zip(n, p)) for p in frente)
        d = alto[0] + (alto[-1] - alto[0]) * azar.choice((0.3, 0.36, 0.42, 0.6, 0.66))
        trozos += [_cortar(caras, n, d), _cortar(caras, [-x for x in n], -d)]
    return sorted(trozos, key=lambda c: -area(de_frente(c)))


def _tallar(caras, azar):
    """Le da grosor propio y le salta esquinas: por detrás, cortes grandes; en la cara del dibujo, apenas."""
    ancho = math.sqrt(area(de_frente(caras)))
    hondo = min(HONDO * 0.95, ancho * azar.uniform(0.55, 1.0))
    n = (azar.uniform(-0.45, 0.45), 1.0, azar.uniform(-0.45, 0.45))
    frente = de_frente(caras)
    medio = [sum(x) / len(frente) for x in zip(*frente)]
    caras = _cortar(caras, n, sum(a * b for a, b in zip(n, (medio[0], lugar.COLUMNA + hondo, medio[2]))))
    for _ in range(18):
        n = _rumbo(azar)
        if n[1] < -0.55:
            continue
        altos = [sum(a * b for a, b in zip(n, p)) for c in caras for p in c]
        largo = max(altos) - min(altos)
        quita = azar.uniform(0.06, 0.24) * largo if n[1] > 0.35 else min(azar.uniform(0.02, 0.06) * largo, 0.012)
        caras = _cortar(caras, n, max(altos) - quita)
    return caras


def _bloque(caras, sale, suelta):
    puntas, numeros = [], []
    for cara in caras:
        suya = []
        for p in cara:
            k = next((k for k, q in enumerate(puntas) if math.dist(p, q) < 1e-5), len(puntas))
            if k == len(puntas):
                puntas.append(p)
            if k not in suya:
                suya.append(k)
        if len(suya) > 2:
            numeros.append(suya)
    centro = tuple((min(x) + max(x)) / 2 for x in zip(*puntas))
    puntas = [tuple(a - b for a, b in zip(p, centro)) for p in puntas]
    return Cuerpo(puntas, max(math.hypot(*p) for p in puntas), sale, "bloque", caras=numeros, suelta=suelta), centro


def a_la_vista(cuerpo):
    """¿Acaba dentro del cuadro?"""
    u, v = lugar.en_dibujo(cuerpo.poses[-1][0])
    return 0 < u < lugar.ANCHO - 40 and v < lugar.ALTO - 20


def _limpia(cuerpo):
    """¿Sale del hueco sin volver a entrar, sin rozar sus lados y sin meterse en la roca?"""
    lados = [lugar.punto(u, v, lugar.COLUMNA)[0] for u, v in HUECO]
    salio, n = False, cuerpo.suelta
    while n <= cuerpo.parado:
        puntas = cuerpo.vertices(n)
        detras = [x for x, y, _ in puntas if y > lugar.COLUMNA + 0.004]
        if detras and (salio or min(detras) < min(lados) - 0.025 or max(detras) > max(lados) + 0.025):
            return False
        if any(hondo > 0.028 for p in puntas for hondo, _ in choques(p)):
            return False
        salio = salio or not detras
        n += 0.25
    return salio


def _bloques(tramos, azar):
    """Los trozos del primer reparto en el que todos caen bien."""
    for reparto in partir(azar):
        bloques = _soltar(reparto, tramos, azar)
        if bloques:
            return bloques
    raise SystemExit(f"ecos: en ninguno de los {REPARTOS} repartos caen bien todos los bloques; cambia «semilla» en planos.json")


def _soltar(reparto, tramos, azar):
    """Cada trozo prueba empujes al azar, siempre los mismos, hasta uno con el que cae bien; None si a alguno no le vale ninguno."""
    formas, abre = [_tallar(caras, azar) for caras in reparto], asoma(tramos)
    altos = [min(p[2] for p in de_frente(c)) for c in formas]
    salida = []
    for caras, alto in zip(formas, altos):
        sube = (alto - min(altos)) / (max(altos) - min(altos))
        suyo = random.Random(azar.random())
        for _ in range(INTENTOS):
            cuerpo, centro = _bloque(caras, abre, abre + SUELTA[0] + sube * (SUELTA[1] - SUELTA[0]))
            empuje = (suyo.uniform(-1.1, 0.1), suyo.uniform(-2.9, -0.9), suyo.uniform(-0.1, 0.5))
            gira = [suyo.gauss(0, min(0.35 / cuerpo.radio, 4)) for _ in range(3)]
            if (simular(cuerpo, centro, empuje, gira, suelta=cuerpo.suelta - abre) and cuerpo.golpes and cuerpo.golpes[0][0] < CAE_ANTES and a_la_vista(cuerpo)
                    and sobre_suelo(cuerpo, tramos, salida) and _limpia(cuerpo)):
                salida.append(cuerpo)
                break
        else:
            return None
    return salida


def _saltan(tramos, azar, otras):
    suelo = [(a, b) for a, b in tramos if a.p[2] < 1e-6 and a.p[1] < 4.1 and a.ancho > 0.012]
    pesos = [math.dist(a.p, b.p) * a.ancho for a, b in suelo]
    salida = []
    for k in range(190):
        grande = k < 62
        for _ in range(60):
            a, b = azar.choices(suelo, pesos)[0]
            if grande:
                radio = min(max(0.030 * math.exp(azar.gauss(0, 0.55)), 0.014), 0.095)
                sube = azar.uniform(1.2, 2.2) if azar.random() < 0.55 else azar.uniform(2.2, 4.1)
                sube *= 1 - 3.5 * max(radio - 0.05, 0)
            else:
                radio, sube = azar.uniform(0.005, 0.013), azar.triangular(0.8, 4.4, 1.6)
            lado, rumbo = azar.uniform(0.1, 1.15) * (0.6 if radio > 0.05 else 1), azar.uniform(0, 2 * math.pi)
            t = azar.random()
            sitio = [x + t * (y - x) for x, y in zip(a.p, b.p)]
            sitio[2] = -radio * 1.1
            sale = a.llega + azar.uniform(0.3, 1.2) + azar.choice((0, 0, 0, 1.5))
            piedra = Cuerpo(_puntas(radio, azar, 15 if grande else 8), radio, sale, "piedra" if grande else "china")
            giro = [azar.gauss(0, min(9, 0.35 / radio)) for _ in range(3)]
            ok = simular(piedra, sitio, (lado * math.cos(rumbo), lado * math.sin(rumbo) - 0.25, sube), giro, _giro_al_azar(azar), enterrada=True)
            if ok and sobre_suelo(piedra, tramos, otras + salida):
                salida.append(piedra)
                break
    return salida


def _esquirlas(bloques, tramos, azar, otras):
    """Lo que se parte de cada bloque al dar en el suelo."""
    salida = []
    for bloque in bloques:
        contra_suelo = [g for g in bloque.golpes if g[1][2] < 0.02]
        if not contra_suelo:
            continue
        cuando, sitio, fuerza = max(contra_suelo, key=lambda g: g[2])
        for _ in range(round(60 * bloque.radio)):
            for _ in range(60):
                radio = min(max(0.020 * math.exp(azar.gauss(0, 0.6)), 0.008), 0.055)
                rumbo, lado = azar.uniform(0, 2 * math.pi), azar.uniform(0.3, 1.5)
                trozo = Cuerpo(_puntas(radio, azar, 12), radio, cuando, "esquirla")
                donde = (sitio[0] + 0.05 * math.cos(rumbo), sitio[1] + 0.05 * math.sin(rumbo), radio * 1.05)
                if any(True for _ in choques(donde)):
                    continue
                ok = simular(trozo, donde, (lado * math.cos(rumbo), lado * math.sin(rumbo) - 0.2, azar.uniform(0.4, 0.55) * fuerza),
                             [azar.gauss(0, 7) for _ in range(3)], _giro_al_azar(azar))
                if ok and sobre_suelo(trozo, tramos, otras + salida):
                    salida.append(trozo)
                    break
    return salida


def todo(semilla):
    """Todos los cuerpos del golpe, con los bloques delante."""
    azar = random.Random(semilla * 1000 + 17)
    tramos = lugar.grieta(semilla)
    bloques = _bloques(tramos, random.Random(semilla * 100 + 41))
    cuerpos = bloques + _esquirlas(bloques, tramos, azar, bloques)
    return cuerpos + _saltan(tramos, azar, cuerpos)
