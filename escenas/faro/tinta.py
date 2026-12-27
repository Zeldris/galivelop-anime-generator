"""Los materiales de grabado: línea clara sobre tinta que engorda con la luz. Y `malla`, que los pone en un objeto.

De día es el mismo material con más luz: las líneas se juntan en papel y la tinta queda donde falta luz.

Las líneas salen de la posición en el mundo, nunca de la pantalla: no nadan cuando se mueve la cámara.
"""
import math

import bpy

import dia
from dia import CIELO, GRIS, HONDO, NOCHE, PAPEL, rgb

# La ola de la transición. Para teñirla de otro proyecto se cambia `canto`, y solo eso.
OLA = {
    "canto": CIELO,
    "espuma": PAPEL, "sombra": "#9fb9c6",  # la espuma y sus trazos
    "hondo": "#0a1c28", "agua": "#0d3a55",  # el cuerpo, en sombra y a la luz
    "linea": "#1f6f97", "brillo": "#dceef6",  # las líneas grabadas, en sombra y a la luz
    "video": "#cfd8dd",  # provisional: hace de vídeo hasta que GVAG-7 saque la máscara
}


def malla(nombre, vertices, caras, material, coleccion, suave=None):
    """Objeto nuevo. `suave`: grados de pliegue por debajo de los que no se ve la arista."""
    datos = bpy.data.meshes.new(nombre)
    datos.from_pydata(vertices, [], caras)
    datos.materials.append(material)
    if suave is not None:
        datos.shade_smooth()
        datos.set_sharp_from_angle(angle=math.radians(suave))
    objeto = bpy.data.objects.new(nombre, datos)
    coleccion.objects.link(objeto)
    return objeto


def poner(material, nombre, x):
    """Cambia un `Nodos.valor` del material."""
    material.node_tree.nodes[nombre].outputs[0].default_value = x


def anochecer(bloques, noche):
    """Pone los `dia.tonos` en los nodos que se llaman como ellos, en materiales y cielo."""
    tonos = dia.tonos(noche)
    for bloque in bloques:
        for nodo in bloque.node_tree.nodes:
            if nodo.name in tonos:
                nodo.outputs[0].default_value = tonos[nodo.name]


class Nodos:
    """Un material, o el cielo, y los atajos para montar sus nodos."""

    def __init__(self, nombre, mezclado=False, cielo=False):
        self.material = (bpy.data.worlds if cielo else bpy.data.materials).new(nombre)
        self.material.use_nodes = True
        self.nodos, self.enlaces = self.material.node_tree.nodes, self.material.node_tree.links
        self.nodos.clear()
        self.salida = self.nuevo("OutputWorld" if cielo else "OutputMaterial")
        if mezclado:
            self.material.surface_render_method = "BLENDED"

    def nuevo(self, tipo):
        return self.nodos.new("ShaderNode" + tipo)

    def conectar(self, entrada, x):
        if isinstance(x, bpy.types.NodeSocket):
            self.enlaces.new(x, entrada)
        elif x is not None:
            entrada.default_value = x

    def valor(self, nombre, x=0.0):
        """Un número que cambia con el fotograma: se pone con `poner`."""
        nodo = self.nuevo("Value")
        nodo.name = nombre
        nodo.outputs[0].default_value = x
        return nodo.outputs[0]

    def tono(self, nombre):
        """Un color de `dia.TONOS`: lo pone `anochecer`."""
        nodo = self.nuevo("RGB")
        nodo.name = nombre
        return nodo.outputs[0]

    def mat(self, operacion, a, b=None, c=None, tope=False):
        nodo = self.nuevo("Math")
        nodo.operation, nodo.use_clamp = operacion, tope
        for entrada, x in zip(nodo.inputs, (a, b, c)):
            self.conectar(entrada, x)
        return nodo.outputs[0]

    def vec(self, operacion, a, b=None, salida="Vector"):
        nodo = self.nuevo("VectorMath")
        nodo.operation = operacion
        self.conectar(nodo.inputs[0], a)
        self.conectar(nodo.inputs[1], b)
        return nodo.outputs[salida]

    def mezcla(self, f, a, b, modo="MIX"):
        nodo = self.nuevo("Mix")
        nodo.data_type, nodo.blend_type = "RGBA", modo
        for i, x in ((0, f), (6, a), (7, b)):
            self.conectar(nodo.inputs[i], x)
        return nodo.outputs[2]

    def rampa(self, f, paradas):
        nodo = self.nuevo("ValToRGB")
        self.conectar(nodo.inputs[0], f)
        puntos = nodo.color_ramp.elements
        puntos[0].position, puntos[0].color = paradas[0]
        puntos[1].position, puntos[1].color = paradas[-1]
        for sitio, color in paradas[1:-1]:
            puntos.new(sitio).color = color
        return nodo.outputs[0]

    def ruido(self, v, escala, detalle=3.0, aspereza=0.5, estira=None, w=None):
        """`w`: cuarta dimensión, para que el dibujo cambie con el tiempo sin moverse de sitio."""
        nodo = self.nuevo("TexNoise")
        if w is not None:
            nodo.noise_dimensions = "4D"
            self.conectar(nodo.inputs["W"], w)
        self.conectar(nodo.inputs["Vector"], self.vec("MULTIPLY", v, estira) if estira else v)
        nodo.inputs["Scale"].default_value = escala
        nodo.inputs["Detail"].default_value = detalle
        nodo.inputs["Roughness"].default_value = aspereza
        return nodo.outputs[0]

    def geometria(self, salida="Position"):
        return self.nuevo("NewGeometry").outputs[salida]

    def local(self, salida="Object"):
        return self.nuevo("TexCoord").outputs[salida]

    def xyz(self, v):
        nodo = self.nuevo("SeparateXYZ")
        self.conectar(nodo.inputs[0], v)
        return nodo.outputs

    def junta(self, x, y, z):
        nodo = self.nuevo("CombineXYZ")
        for entrada, v in zip(nodo.inputs, (x, y, z)):
            self.conectar(entrada, v)
        return nodo.outputs[0]

    def atributo(self, nombre):
        nodo = self.nuevo("Attribute")
        nodo.attribute_name = nombre
        return nodo.outputs["Fac"]

    def onda(self, s):
        """Triángulo de 0 a 1 que se repite cada unidad."""
        return self.mat("ABSOLUTE", self.mat("MULTIPLY_ADD", self.mat("FRACT", s), 2.0, -1.0))

    def alrededor(self, vueltas):
        """Ángulo alrededor de la torre, en número de líneas."""
        x, y, _ = self.xyz(self.geometria())
        return self.mat("MULTIPLY", self.mat("ARCTAN2", x, self.mat("MULTIPLY", y, -1.0)), vueltas / math.tau)

    def luz(self):
        """Luz que recibe un blanco mate: (color, cantidad)."""
        mate, color, cantidad = self.nuevo("BsdfDiffuse"), self.nuevo("ShaderToRGB"), self.nuevo("RGBToBW")
        mate.inputs["Color"].default_value = (0.8, 0.8, 0.8, 1)
        self.enlaces.new(mate.outputs[0], color.inputs[0])
        self.enlaces.new(color.outputs[0], cantidad.inputs[0])
        return color.outputs[0], cantidad.outputs[0]

    def liso(self, color):
        emision = self.nuevo("Emission")
        self.conectar(emision.inputs[0], color)
        self.enlaces.new(emision.outputs[0], self.salida.inputs[0])
        return self.material

    def sumado(self, color, fuerza):
        """Luz que se suma a lo que hay detrás."""
        emision, claro, suma = self.nuevo("Emission"), self.nuevo("BsdfTransparent"), self.nuevo("AddShader")
        self.conectar(emision.inputs[0], color)
        self.conectar(emision.inputs[1], fuerza)
        self.enlaces.new(emision.outputs[0], suma.inputs[0])
        self.enlaces.new(claro.outputs[0], suma.inputs[1])
        self.enlaces.new(suma.outputs[0], self.salida.inputs[0])
        return self.material

    def calado(self, color, hay):
        """Liso, y solo donde `hay` es 1. Con 0 o 1 y nada en medio, el canto sale limpio y sin ruido."""
        emision, claro, mezcla = self.nuevo("Emission"), self.nuevo("BsdfTransparent"), self.nuevo("MixShader")
        self.conectar(emision.inputs[0], color)
        self.conectar(mezcla.inputs[0], hay)
        self.enlaces.new(claro.outputs[0], mezcla.inputs[1])
        self.enlaces.new(emision.outputs[0], mezcla.inputs[2])
        self.enlaces.new(mezcla.outputs[0], self.salida.inputs[0])
        return self.material

    def grietas(self, v, escala):
        """Distancia a la pared más cercana de un panal irregular."""
        nodo = self.nuevo("TexVoronoi")
        nodo.voronoi_dimensions, nodo.feature = "2D", "DISTANCE_TO_EDGE"
        self.conectar(nodo.inputs["Vector"], v)
        nodo.inputs["Scale"].default_value = escala
        return nodo.outputs["Distance"]

    def grabado(self, s, fuerza, fondo, grano, papel=PAPEL, junta=None):
        """`s` cruza las líneas; `fuerza` y `fondo` ajustan la luz; `grano` la rompe; `junta` corta la línea."""
        color, luz = self.luz()
        luz = self.mat("MULTIPLY_ADD", luz, fuerza, fondo)
        grano = self.mat("MULTIPLY", self.mat("SUBTRACT", self.ruido(self.geometria(), 7.0, 4, 0.65), 0.5), grano)
        luz = self.mat("MAXIMUM", self.mat("ADD", luz, grano), 0.0)
        linea = self.mat("MULTIPLY_ADD", self.mat("SUBTRACT", luz, self.onda(s)), 5.0, 0.5, tope=True)
        if junta is not None:
            linea = self.mat("MULTIPLY", linea, junta)
        llena = self.mat("MINIMUM", luz, 1.0)
        noche = self.valor("noche")
        clara = self.mezcla(llena, self.mezcla(noche, rgb(papel), rgb(papel, 0.35)), rgb(papel))
        oscura = self.mezcla(llena, rgb(NOCHE, 0.9), self.tono("trazo"))
        # El color de la luz sin su cantidad: el haz tiñe de azul lo que toca. De día el papel queda limpio.
        medida = self.mat("MAXIMUM", self.mat("DIVIDE", luz, fuerza), 0.05)
        tinte = self.vec("MINIMUM", self.vec("DIVIDE", color, self.junta(medida, medida, medida)), (1.0, 1.0, 1.0))
        tinte = self.mezcla(noche, (1, 1, 1, 1), tinte)
        return self.liso(self.mezcla(1.0, self.mezcla(linea, oscura, clara), tinte, "MULTIPLY"))


def _al_sol(g, cantidad):
    """De 0, en sombra, a 1, a plena luz. Los topes cambian con el día: la luna que roza una cara no la alumbra."""
    noche = g.valor("noche")
    nada, toda = g.mat("MULTIPLY_ADD", noche, -0.33, 0.43), g.mat("MULTIPLY_ADD", noche, -0.30, 0.94)
    return g.mat("DIVIDE", g.mat("SUBTRACT", cantidad, nada), g.mat("SUBTRACT", toda, nada), tope=True)


def _granito(nombre="sillar", hilada=0.078, largo=0.19, juntas=1.0, claro=1.0):
    """Sillares pequeños a matajunta sobre caras planas: `u` corre a lo largo de la cara y `z` sube, y nada se estira.

    El grabado son las propias juntas, rectas: finas a la luz y más cargadas en la sombra, con un trazo en medio.
    """
    g = Nodos(nombre)
    sitio, normal = g.geometria(), g.geometria("True Normal")
    u = g.vec("DOT_PRODUCT", sitio, g.vec("NORMALIZE", g.vec("CROSS_PRODUCT", (0.0, 0.0, 1.0), normal)), "Value")
    z = g.xyz(sitio)[2]
    nx, ny, _ = g.xyz(normal)
    cara = g.mat("FLOOR", g.mat("MULTIPLY_ADD", g.mat("ARCTAN2", nx, g.mat("MULTIPLY", ny, -1.0)), 8 / math.tau, 0.3))
    v = g.mat("DIVIDE", z, hilada)
    fila = g.mat("FLOOR", v)
    corre = g.nuevo("TexWhiteNoise")  # cada hilada, corrida a su aire
    g.conectar(corre.inputs["Vector"], g.junta(fila, cara, 0.0))
    u = g.mat("ADD", g.mat("DIVIDE", u, largo), g.mat("MULTIPLY", corre.outputs["Value"], 7.0))

    def raya(x, mide, ancho):
        """1 en los enteros de `x`, y 0 a `ancho` de ellos."""
        x = g.mat("FRACT", x)
        lejos = g.mat("MULTIPLY", g.mat("MINIMUM", x, g.mat("SUBTRACT", 1.0, x)), mide)
        return g.mat("SUBTRACT", 1.0, g.mat("DIVIDE", lejos, ancho), tope=True)

    color, cantidad = g.luz()
    luz = _al_sol(g, cantidad)
    sombra = g.mat("SUBTRACT", 1.0, luz)
    azar = g.nuevo("TexWhiteNoise")
    g.conectar(azar.inputs["Vector"], g.junta(g.mat("FLOOR", u), fila, cara))
    grano = g.mat("MULTIPLY_ADD", g.ruido(sitio, 5.0, 4, 0.65), 0.34, -0.17)
    tono = g.mat("ADD", g.mat("MULTIPLY_ADD", azar.outputs["Value"], 0.24, 0.84 * claro), grano)
    piedra = g.mezcla(luz, g.tono("piedra_sombra"), g.tono("piedra"))
    piedra = g.vec("MULTIPLY", piedra, g.junta(tono, tono, tono))
    junta = g.mat("MAXIMUM", raya(v, hilada, 0.013), g.mat("MULTIPLY", raya(u, largo, 0.012), 0.8))
    junta = g.mat("MULTIPLY", junta, g.mat("MULTIPLY_ADD", sombra, 0.30, 0.38 * juntas))
    trazo = g.mat("MULTIPLY", raya(g.mat("ADD", v, 0.5), hilada, 0.012), g.mat("MULTIPLY", sombra, 0.38))
    visto = g.mezcla(g.mat("MAXIMUM", junta, trazo), piedra, g.tono("trazo"))
    # De noche, el color de la luz sin su cantidad: el haz tiñe de azul lo que toca.
    medida = g.mat("MAXIMUM", cantidad, 0.05)
    tinte = g.vec("MINIMUM", g.vec("DIVIDE", color, g.junta(medida, medida, medida)), (1.0, 1.0, 1.0))
    tinte = g.mezcla(g.valor("noche"), (1, 1, 1, 1), tinte)
    return g.liso(g.mezcla(1.0, visto, tinte, "MULTIPLY"))


def _filo():
    """Los perfiles finos de la piedra: oscuros sobre la cara con luz; de noche, claros sobre la que está en sombra."""
    g = Nodos("filo")
    en_sombra = g.mezcla(0.45, g.tono("contorno"), g.tono("piedra_sombra"))
    return g.liso(g.mezcla(_al_sol(g, g.luz()[1]), en_sombra, g.tono("trazo")))


def _hierro():
    """Liso: en barras de dos píxeles, cualquier rayado hierve."""
    g = Nodos("hierro")
    return g.liso(g.tono("trazo"))


def _alrededor(nombre, lineas, fuerza, fondo):
    g = Nodos(nombre)
    return g.grabado(g.alrededor(lineas), fuerza, fondo, 0.3, GRIS)


def _roca():
    g = Nodos("roca")
    sitio = g.geometria()
    cruza = g.vec("NORMALIZE", g.vec("CROSS_PRODUCT", g.geometria("True Normal"), (0.25, 0.35, 1.0)))
    s = g.mat("MULTIPLY", g.vec("DOT_PRODUCT", sitio, cruza, "Value"), 20.0)
    s = g.mat("ADD", s, g.mat("MULTIPLY", g.ruido(sitio, 2.2, 3), 2.2))
    return g.grabado(s, 1.25, -0.27, 1.0, "#eef3f6")


def _mar():
    """Trazos largos y finos; `segundos` los hace cambiar despacio. Espuma en anillos junto a las rocas; al pie de los pilotes, rota."""
    g = Nodos("mar")
    sitio, segundos = g.geometria(), g.valor("segundos")
    trazo = g.ruido(sitio, 1.0, 2, 0.55, (0.30, 2.6, 1), g.mat("MULTIPLY", segundos, 0.15))
    mancha = g.ruido(sitio, 1.0, 2, 0.5, (0.11, 0.30, 1), g.mat("MULTIPLY", segundos, 0.12))
    rojo, _, azul = g.xyz(g.luz()[0])  # solo la luz del haz: la luna es blanca y el haz no
    luz = g.mat("MULTIPLY", g.mat("SUBTRACT", azul, rojo), 2.6, tope=True)

    grueso = g.mat("ADD", g.mat("MULTIPLY", luz, 0.55), g.mat("MULTIPLY_ADD", g.atributo("cresta"), 0.05, -0.015))
    grueso = g.mat("ADD", grueso, g.mat("MULTIPLY", g.mat("SUBTRACT", mancha, 0.5), 0.42))
    noche = g.valor("noche")
    grueso = g.mat("ADD", grueso, g.mat("MULTIPLY_ADD", noche, -0.09, 0.09))  # de día, más trazos
    grueso = g.mat("MULTIPLY", grueso, g.atributo("cerca"))
    lomo = g.mat("ABSOLUTE", g.mat("MULTIPLY_ADD", trazo, 2.0, -1.0))
    linea = g.mat("MULTIPLY_ADD", g.mat("SUBTRACT", g.mat("MULTIPLY", grueso, 0.5), lomo), 22.0, 0.35, tope=True)
    # A lo lejos los trazos miden menos de un píxel y chispearían: allí queda su tono medio.
    linea = g.mezcla(g.mat("MULTIPLY_ADD", g.atributo("cerca"), 1.5, -0.3, tope=True), (0.022, 0.022, 0.022, 1), linea)
    clara = g.mezcla(g.mat("MULTIPLY", luz, 0.9), g.tono("raya"), rgb("#e6f6fd"))
    oscura = g.mezcla(g.mat("MULTIPLY", luz, 0.7), g.tono("agua"), rgb(HONDO))

    espuma = g.atributo("espuma")
    rota = g.ruido(sitio, 1.0, 5, 0.72, (1.7, 4.2, 1), g.mat("MULTIPLY_ADD", segundos, 0.04, 0.62))
    hasta = g.mat("MULTIPLY", espuma, 0.75)
    llena = g.mat("MULTIPLY", g.mat("SUBTRACT", hasta, rota), 14.0, tope=True)
    anillo = g.onda(g.mat("ADD", g.mat("MULTIPLY", espuma, 4.2), g.mat("MULTIPLY", rota, 3.4)))
    anillo = g.mat("MULTIPLY", g.mat("SUBTRACT", hasta, anillo), 9.0, tope=True)
    agua = g.mezcla(g.mat("MAXIMUM", llena, anillo), g.mezcla(linea, oscura, clara), rgb(PAPEL))

    # Al pie de los pilotes, plana: hilos finos cortados a trozos y algo de encaje pegado al palo. De noche, sin el
    # haz, se queda en penumbra.
    pie = g.atributo("pie")
    hilo = g.onda(g.mat("ADD", g.mat("MULTIPLY", pie, 3.5), g.mat("MULTIPLY", rota, 2.4)))
    hilo = g.mat("MULTIPLY", g.mat("SUBTRACT", g.mat("MULTIPLY", pie, 0.75), hilo), 9.0, tope=True)
    corte = g.ruido(sitio, 1.0, 2, 0.5, (4.0, 8.0, 1), g.mat("MULTIPLY", segundos, 0.2))
    hilo = g.mat("MULTIPLY", hilo, g.mat("MULTIPLY_ADD", corte, 12.0, -4.4, tope=True))
    encaje = g.mat("MULTIPLY", g.mat("SUBTRACT", g.mat("MULTIPLY", pie, 0.82), rota), 14.0, tope=True)
    apagada = g.mat("MULTIPLY", noche, g.mat("SUBTRACT", 1.0, luz))
    blanca = g.mat("MULTIPLY", g.mat("MAXIMUM", hilo, encaje), g.mat("MULTIPLY_ADD", apagada, -0.55, 1.0))
    return g.liso(g.mezcla(blanca, agua, rgb(PAPEL)))


def _lente():
    g = Nodos("lente")
    return g.liso(g.mezcla(g.valor("linterna"), rgb("#5f8294"), rgb(PAPEL)))


def _cristal():
    g = Nodos("cristal", mezclado=True)
    return g.sumado(rgb("#bfe6f7"), g.mat("MULTIPLY_ADD", g.valor("linterna"), 0.31, 0.03))


def _haz():
    """Más denso por el centro, con el borde nítido y rayos finos que salen de la linterna."""
    g = Nodos("haz", mezclado=True)
    g.material.use_backface_culling = True
    lejos = g.mat("DIVIDE", g.xyz(g.local())[2], 24.0, tope=True)
    color = g.rampa(lejos, [(0.0, rgb("#eaf7ff")), (0.15, rgb("#7fd0f3")), (0.5, rgb(CIELO))])
    caida = g.rampa(lejos, [(x, (k, k, k, 1)) for x, k in ((0.0, 0.85), (0.125, 0.42), (0.5, 0.16), (1.0, 0.09))])
    frente = g.vec("DOT_PRODUCT", g.geometria("Normal"), g.geometria("Incoming"), "Value")
    rayo = g.mat("MULTIPLY_ADD", g.onda(g.mat("MULTIPLY", g.atributo("giro"), 90.0)), 3.0, -0.8, tope=True)
    rayo = g.mat("MULTIPLY_ADD", rayo, 0.45, 0.55)
    fuerza = g.mat("MULTIPLY", g.mat("MULTIPLY", frente, 6.0, tope=True), rayo)
    return g.sumado(color, g.mat("MULTIPLY", g.mat("MULTIPLY", fuerza, caida), g.valor("intensidad")))


def _halo():
    g = Nodos("halo", mezclado=True)
    dentro = g.mat("SUBTRACT", 1.0, g.vec("LENGTH", g.local(), salida="Value"), tope=True)
    return g.sumado(rgb("#a8def7"), g.mat("MULTIPLY", g.mat("POWER", dentro, 3.2), g.valor("intensidad")))


def _contorno():
    g = Nodos("contorno")
    g.material.use_backface_culling = True
    return g.liso(g.tono("contorno"))


def _ola():
    """En px de la lámina: `s` cruza las líneas y `q` baja por ellas desde el canto."""
    g = Nodos("ola")
    s, q, luz, orilla, resta = (g.atributo(x) for x in ("s", "q", "luz", "orilla", "resta"))
    tiempo = g.mat("MULTIPLY", g.valor("segundos"), 60.0)
    agua = g.junta(s, q, 0.0)

    def paso(x, ancho):
        """De 0 a 1 en `ancho` px alrededor de 0."""
        return g.mat("MULTIPLY_ADD", x, 1 / ancho, 0.5, tope=True)

    def centrado(v, escala, estira, detalle=2.0):
        return g.mat("SUBTRACT", g.ruido(v, escala, detalle, 0.55, estira), 0.5)

    def curvado(v, escala, px):
        """El mismo sitio, corrido unos px: las celdas dejan de tener lados rectos."""
        otro = g.vec("ADD", v, (531.0, 217.0, 0.0))
        corre = g.junta(centrado(v, escala, (1, 1, 1)), centrado(otro, escala, (1, 1, 1)), 0.0)
        return g.vec("ADD", v, g.vec("MULTIPLY", corre, (px, px, 0.0)))

    # El cuerpo: líneas que engordan con la luz.
    temblor = g.mat("MULTIPLY", centrado(agua, 0.01, (1, 0.45, 1)), 5.0)
    luz = g.mat("ADD", luz, g.mat("MULTIPLY", centrado(agua, 0.02, (1, 0.25, 1), 3.0), 0.55))
    onda = g.onda(g.mat("ADD", g.mat("DIVIDE", s, 13.0), temblor))
    linea = g.mat("MULTIPLY_ADD", g.mat("SUBTRACT", luz, onda), 5.0, 0.5, tope=True)
    clara = g.mezcla(g.mat("MULTIPLY_ADD", luz, 1.7, -0.45, tope=True), rgb(OLA["linea"]), rgb(OLA["brillo"]))
    cuerpo = g.mezcla(linea, g.mezcla(g.mat("MAXIMUM", luz, 0.0, tope=True), rgb(OLA["hondo"]), rgb(OLA["agua"])), clara)

    # La espuma de la cresta: maciza en el canto, con dedos que bajan por la cara y encaje que se rompe.
    canto = g.mat("MULTIPLY_ADD", centrado(agua, 0.035, (1, 1, 1), 3.0), 46.0, orilla)
    dedos = g.mat("MULTIPLY_ADD", centrado(agua, 0.03, (1, 0.22, 1), 3.0), 3.6, 0.75)
    hasta = g.mat("SUBTRACT", g.mat("MULTIPLY", g.atributo("espuma"), dedos), canto)
    movida = g.junta(s, g.mat("SUBTRACT", q, tiempo), 0.0)
    red = g.mat("MULTIPLY", g.grietas(curvado(movida, 0.03, 60.0), 0.03), 33.0)
    encaje = g.mat("SUBTRACT", g.mat("MULTIPLY_ADD", hasta, 0.09, 5.5), red)
    encaje = g.mat("MINIMUM", encaje, g.mat("MULTIPLY_ADD", hasta, 0.1, 5.0))

    # El borde de abajo: el agua se abre en un encaje que se deshace en flecos.
    bajo = g.junta(s, resta, 0.0)
    abre = g.mat("MULTIPLY_ADD", centrado(bajo, 0.008, (1, 0.5, 1), 3.0), 330.0, resta)
    celda = g.mat("MULTIPLY", g.grietas(curvado(bajo, 0.016, 110.0), 0.021), 48.0)
    fleco = g.mat("SUBTRACT", g.mat("MULTIPLY_ADD", abre, 0.10, 12.0), celda)
    # Las hebras se cortan, más cuanto más lejos.
    corte = g.mat("MULTIPLY_ADD", centrado(bajo, 0.03, (1, 1, 1)), 60.0, g.mat("MULTIPLY_ADD", abre, 0.22, 17.0))
    fleco = g.mat("MINIMUM", fleco, corte)
    solida = g.mat("SUBTRACT", abre, 40.0)
    queda = g.mat("MAXIMUM", fleco, solida)
    sube = g.mat("MULTIPLY_ADD", centrado(agua, 0.03, (1, 0.16, 1), 3.0), 420.0, g.mat("SUBTRACT", 120.0, abre))
    blanco = g.mat("MULTIPLY", paso(g.mat("SUBTRACT", fleco, 3.0), 1.5), paso(sube, 2.0))

    espuma = g.mat("MAXIMUM", g.mat("MAXIMUM", paso(hasta, 2.0), paso(encaje, 1.5)), blanco)
    trazo = g.mat("MULTIPLY", g.mat("SUBTRACT", g.mat("SUBTRACT", 0.42, luz), onda), 5.0, tope=True)
    color = g.mezcla(espuma, cuerpo, g.mezcla(trazo, rgb(OLA["espuma"]), rgb(OLA["sombra"])))
    filo = g.mat("MAXIMUM", paso(g.mat("SUBTRACT", 7.0, canto), 1.5), paso(g.mat("SUBTRACT", 3.0, queda), 1.5))
    color = g.mezcla(filo, color, rgb(OLA["canto"]))
    hay = g.mat("MULTIPLY", g.mat("GREATER_THAN", canto, 0.0), g.mat("GREATER_THAN", queda, 0.0))
    return g.calado(color, hay)


def cielo():
    """La cámara ve ir de `bajo`, en el horizonte, a `alto`; lo que alumbra es `ambiente`."""
    g = Nodos("cielo", cielo=True)
    _, y, z = g.xyz(g.local("Generated"))
    sube = g.nuevo("MapRange")
    sube.interpolation_type = "SMOOTHSTEP"
    g.conectar(sube.inputs["Value"], g.mat("DIVIDE", z, y))
    sube.inputs["From Max"].default_value = 0.24
    visto = g.mezcla(sube.outputs[0], g.tono("bajo"), g.tono("alto"))
    fondo = g.nuevo("Background")
    g.conectar(fondo.inputs[0], g.mezcla(g.nuevo("LightPath").outputs["Is Camera Ray"], g.tono("ambiente"), visto))
    g.enlaces.new(fondo.outputs[0], g.salida.inputs[0])
    return g.material


def _corrido(g, sitio):
    """El sitio local, corrido a un lugar distinto en cada pieza: si no, todas tendrían el mismo dibujo."""
    azar = g.nuevo("ObjectInfo").outputs["Random"]
    otros = (g.mat("FRACT", g.mat("MULTIPLY", azar, k)) for k in (7.0, 13.0))
    return g.vec("ADD", sitio, g.vec("MULTIPLY", g.junta(azar, *otros), (37.0, 23.0, 29.0)))


def _madera(nombre, lineas, fuerza, fondo, estira=(0.5, 4, 4)):
    """Vetas largas que van con la pieza, a lo largo de su x (o de lo que `estira` deje más largo), y de grueso desigual."""
    g = Nodos(nombre)
    sitio = _corrido(g, g.local())
    x, _, z = g.xyz(sitio)
    cruza = z if estira[0] < estira[2] else x
    s = g.mat("MULTIPLY_ADD", cruza, lineas, g.mat("MULTIPLY", g.ruido(sitio, 1.0, 2, 0.5, estira), 2.6))
    tramo = g.mat("SUBTRACT", g.ruido(sitio, 1.0, 1, 0.5, (estira[0] * 3, estira[1], estira[2] * 2)), 0.5)
    return g.grabado(s, fuerza, g.mat("MULTIPLY_ADD", tramo, 0.5, fondo), 0.35, GRIS)


def _anillos(nombre, plano, lineas, fuerza, fondo):
    """La testa: anillos alrededor de un corazón que cae en otro sitio en cada pieza."""
    g = Nodos(nombre)
    sitio = g.local()
    ejes = g.xyz(sitio)
    azar = g.nuevo("ObjectInfo").outputs["Random"]
    u = g.mat("ADD", ejes[plano[0]], g.mat("MULTIPLY_ADD", azar, 0.34, -0.17))
    v = g.mat("ADD", ejes[plano[1]], g.mat("MULTIPLY_ADD", g.mat("FRACT", g.mat("MULTIPLY", azar, 7.0)), 0.3, -0.12))
    lejos = g.vec("LENGTH", g.junta(u, v, 0.0), salida="Value")
    s = g.mat("MULTIPLY_ADD", lejos, lineas, g.mat("MULTIPLY", g.ruido(sitio, 6.0, 2), 0.9))
    return g.grabado(s, fuerza, fondo, 0.3, GRIS)


def _pilote(nombre="pilote", fuerza=0.95, sombra=0.0):
    """Vetas de arriba abajo; la parte que moja el agua, más oscura, con su marca."""
    g = Nodos(nombre)
    sitio = g.local()
    x, y, z = g.xyz(sitio)  # la vuelta y la altura, las de la pieza: la marca sigue a ras de agua
    otro = _corrido(g, sitio)
    vuelta = g.mat("MULTIPLY", g.mat("ARCTAN2", x, g.mat("MULTIPLY", y, -1.0)), 7 / math.tau)
    s = g.mat("MULTIPLY_ADD", g.ruido(otro, 1.0, 2, 0.5, (5, 5, 1.1)), 2.4, vuelta)
    borde = g.mat("MULTIPLY_ADD", g.ruido(otro, 7.0, 2), 0.16, 0.19)  # hasta dónde moja
    seco = g.mat("MULTIPLY_ADD", g.mat("SUBTRACT", z, borde), 60.0, 0.5, tope=True)
    marca = g.mat("SUBTRACT", 1.0, g.mat("MULTIPLY", g.mat("ABSOLUTE", g.mat("SUBTRACT", z, g.mat("ADD", borde, 0.06))), 36.0),
                  tope=True)
    fondo = g.mat("MULTIPLY_ADD", seco, 0.36, -0.36)
    fondo = g.mat("MULTIPLY_ADD", marca, -0.3, fondo)
    return g.grabado(s, fuerza, g.mat("ADD", fondo, sombra), 0.4, GRIS)


def _maroma():
    """Los cordones, al sesgo."""
    g = Nodos("maroma")
    s = g.mat("MULTIPLY", g.vec("DOT_PRODUCT", g.geometria(), (1.0, 0.4, 0.7), "Value"), 17.0)
    return g.grabado(s, 0.85, 0.08, 0.2, GRIS)


def _carcasa():
    g = Nodos("carcasa")
    return g.grabado(g.mat("MULTIPLY", g.xyz(g.geometria())[2], 26.0), 0.8, 0.28, 0.1, GRIS)


def _pantalla():
    g = Nodos("pantalla")
    return g.liso(g.tono("pantalla"))


def _pluma():
    """Las líneas van con la pieza, no con el mundo: se mueve."""
    g = Nodos("pluma")
    _, _, z = g.xyz(g.local())
    linea = g.mat("MULTIPLY", g.mat("GREATER_THAN", g.onda(g.mat("MULTIPLY", z, 38.0)), 0.72), g.mat("LESS_THAN", z, 0.0))
    return g.liso(g.mezcla(linea, g.tono("pluma"), g.tono("trazo")))


def _pico():
    g = Nodos("pico")
    return g.liso(g.tono("trazo"))


def materiales():
    return {
        "sillar": _granito(), "filo": _filo(), "roca": _roca(), "mar": _mar(),
        "hierro": _hierro(), "cupula": _alrededor("cupula", 40, 1.05, 0.12),
        "hueco": Nodos("hueco").liso(rgb("#081015")), "marco": _granito("marco", 9.0, 9.0, 0.0, 1.12),
        "lente": _lente(), "cristal": _cristal(), "haz": _haz(), "halo": _halo(), "contorno": _contorno(),
        "ola": _ola(), "gota": Nodos("gota").liso(rgb(OLA["espuma"])), "canto": Nodos("canto").liso(rgb(OLA["canto"])),
        "video": Nodos("video").liso(rgb(OLA["video"])),
        # El muelle: el piso, claro; la testa y los pilotes, medios; lo de debajo, oscuro.
        "tabla": _madera("tabla", 7.0, 1.0, 0.42, (4, 0.5, 4)), "testa": _anillos("testa", (0, 2), 9.0, 0.8, 0.22),
        "viga": _madera("viga", 11.0, 0.55, -0.12), "pilote": _pilote(), "maroma": _maroma(),
        "pilote_detras": _pilote("pilote_detras", 0.5, -0.1),
        "cabeza": _anillos("cabeza", (0, 1), 14.0, 0.85, 0.05),
        "carcasa": _carcasa(), "pantalla": _pantalla(), "pluma": _pluma(), "pico": _pico(),
    }
