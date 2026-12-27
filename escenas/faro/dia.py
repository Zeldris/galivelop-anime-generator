"""Del día a la noche: cada color y la luz, según `noche` (0 de día, 1 de noche). Solo biblioteca estándar.

De día, tinta sobre papel; de noche, línea clara sobre oscuro. En algún momento la línea tiene que cruzar el tono de su
fondo: aquí lo hace deprisa y pasando por azules, no por gris.
"""
NOCHE, TINTA, PAPEL, HONDO, CIELO = "#0d171e", "#13212b", "#fbfcfd", "#0072a8", "#1aa6df"
GRIS = "#c9d3d9"

# Paradas (noche, color). `alto` y `bajo` son el cielo, que se apaga antes arriba que junto al horizonte.
TONOS = {
    "alto": ((0, PAPEL), (0.12, "#cfe6f0"), (0.35, "#3f93bd"), (0.6, "#164a66"), (0.85, "#10222e"), (1, NOCHE)),
    "bajo": ((0, PAPEL), (0.2, "#e2f1f8"), (0.5, "#86c6e2"), (0.8, "#1d5f80"), (1, NOCHE)),
    "contorno": ((0, TINTA), (0.3, TINTA), (0.5, "#a9d3e6"), (1, "#c4d0d7")),
    "trazo": ((0, TINTA), (1, "#4b5c66")),  # la tinta entre líneas, a plena luz
    "piedra": ((0, "#dccdb2"), (0.35, "#c3c2ba"), (1, "#b4c0c7")),  # el granito de la torre, a la luz
    "piedra_sombra": ((0, "#83786a"), (0.35, "#5c6568"), (1, "#16232c")),
    "agua": ((0, "#7cc8e8"), (0.3, "#2f9ccb"), (0.6, "#0d4c6b"), (1, "#0b151b")),
    "raya": ((0, HONDO), (0.3, "#035a86"), (0.6, "#2f86ad"), (1, "#2f86ad")),  # los trazos del agua
    "pantalla": ((0, "#8ad3f2"), (0.3, "#62bce4"), (0.6, "#2d7597"), (1, "#163545")),  # la de la consola, apagada de noche
    "pluma": ((0, "#e4ebef"), (0.5, "#a9bac4"), (1, "#5f7582")),  # las gaviotas
}
# Hacia dónde alumbra, cuánta luz da y cuánta llega de todas partes: el sol baja y acaba de luna.
SOL, LUNA = (0.85, 0.55, -1.0), (0.75, 0.95, -0.55)
FUERZA = (2.9, 2.9)
AMBIENTE = 0.42  # de día; de noche, el color del cielo


def _lineal(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _canales(hexa):
    return tuple(int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5))


def rgb(hexa, k=1.0):
    return tuple(_lineal(c) * k for c in _canales(hexa)) + (1.0,)


def entre(f, a, b):
    """De `a` a `b`, exacto en los dos extremos."""
    return tuple(i * (1 - f) + j * f for i, j in zip(a, b))


def tono(nombre, noche):
    """El color en ese momento, lineal. Se mezcla como se ve, para que cambie a ritmo parejo."""
    paradas = TONOS[nombre]
    i = next(i for i in range(1, len(paradas)) if noche <= paradas[i][0])
    (x0, uno), (x1, otro) = paradas[i - 1:i + 1]
    return tuple(map(_lineal, entre((noche - x0) / (x1 - x0), _canales(uno), _canales(otro)))) + (1.0,)


def tonos(noche):
    """Lo que `tinta.anochecer` pone en los nodos, por nombre de nodo."""
    return {"noche": noche, "ambiente": entre(noche, (AMBIENTE,) * 3 + (1.0,), rgb(NOCHE)),
            **{nombre: tono(nombre, noche) for nombre in TONOS}}


def sol(noche):
    """(hacia dónde alumbra, fuerza)."""
    return entre(noche, SOL, LUNA), entre(noche, FUERZA[:1], FUERZA[1:])[0]
