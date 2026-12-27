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
    "piedra": ((0, "#d3bf9c"), (0.35, "#bdbab0"), (1, "#b4c0c7")),  # el granito de la torre, a la luz
    "piedra_sombra": ((0, "#6f6355"), (0.35, "#5c6568"), (1, "#16232c")),
    "madera": ((0, "#bfb6a8"), (0.35, "#a5a39c"), (1, "#7f8c94")),  # la del muelle, gastada y más gris que la torre
    "madera_sombra": ((0, "#47413b"), (0.35, "#3f4344"), (1, "#101c24")),
    "carcasa": ((0, "#4d555b"), (0.35, "#38444c"), (1, "#2c3a44")),  # la de la consola, casi negra
    "carcasa_sombra": ((0, "#1d2328"), (1, "#0f1a21")),
    "linea": ((0, "#98a4ab"), (0.35, "#9db4c0"), (1, "#a9bac4")),  # la que separa sus piezas, clara también de día
    "agua_sombra": ((0, "#1a6690"), (0.3, "#145f83"), (0.6, "#072e42"), (1, "#060d12")),  # bajo el muelle
    "agua": ((0, "#7cc8e8"), (0.3, "#2f9ccb"), (0.6, "#0d4c6b"), (1, "#0b151b")),
    "raya": ((0, HONDO), (0.3, "#035a86"), (0.6, "#2f86ad"), (1, "#2f86ad")),  # los trazos del agua
    # El agua de día, de lo hondo al horizonte; cada tono es también el valle del siguiente y la cresta del anterior.
    "agua_0": ((0, HONDO), (0.3, "#035a86"), (0.6, "#072e42"), (1, "#060d12")),
    "agua_1": ((0, "#2595c8"), (0.3, "#1878a6"), (0.6, "#0a3e58"), (1, "#0b151b")),
    "agua_2": ((0, "#58b5de"), (0.3, "#2f9ccb"), (0.6, "#0d4c6b"), (1, "#0b151b")),
    "agua_3": ((0, "#8fd0ea"), (0.3, "#4aaed6"), (0.6, "#125a7d"), (1, "#0b151b")),
    "agua_4": ((0, "#bfe4f3"), (0.3, "#63bbdd"), (0.6, "#176a91"), (1, "#0b151b")),
    "reflejo_rocas": ((0, "#9ab6c5"), (0.3, "#5d9ab6"), (0.6, "#14506e"), (1, "#0b151b")),
    # La ola de la transición, del fondo del tubo al agua fina de la cresta, y su espuma, de la sombra al sol.
    "ola_0": ((0, "#04496d"), (1, "#050e15")),
    "ola_1": ((0, "#005f8e"), (1, "#08202e")),
    "ola_2": ((0, HONDO), (1, "#0c3347")),
    "ola_3": ((0, "#2595c8"), (1, "#124c68")),
    "ola_4": ((0, "#58b5de"), (1, "#1f6d92")),
    "ola_5": ((0, "#9ad8ee"), (1, "#3f9cc4")),
    "ola_linea": ((0, "#063a56"), (1, "#03090d")),
    "espuma_0": ((0, "#6fb3d2"), (1, "#2c617c")),
    "espuma_1": ((0, "#a5cfe2"), (1, "#5b91ab")),
    "espuma_2": ((0, "#d6e9f2"), (1, "#a3c6d6")),
    "espuma_3": ((0, PAPEL), (1, "#e3f1f7")),
    "pantalla": ((0, "#3fb3e6"), (0.3, "#3aa9dc"), (1, "#2f86ad")),  # la de la consola, encendida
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
