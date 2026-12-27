"""Los materiales de grabado: línea clara sobre tinta que engorda con la luz. Y `malla`, que los pone en un objeto.

De día es el mismo material con más luz: las líneas se juntan en papel y la tinta queda donde falta luz.

Las líneas salen de la posición en el mundo, nunca de la pantalla: no nadan cuando se mueve la cámara.
"""
import functools
import math

import bpy

import dia
from dia import CIELO, GRIS, HONDO, NOCHE, PAPEL, rgb

# La ola de la transición. Para teñirla de otro proyecto se cambia `canto`, y solo eso.
OLA = {
    "canto": CIELO,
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
        """Un número que cambia con el fotograma: se pone con `poner`. Uno por nombre: Blender renombraría el segundo."""
        if nombre in self.nodos:
            return self.nodos[nombre].outputs[0]
        nodo = self.nuevo("Value")
        nodo.name = nombre
        nodo.outputs[0].default_value = x
        return nodo.outputs[0]

    def tono(self, nombre):
        """Un color de `dia.TONOS`: lo pone `anochecer`. Uno por nombre, como `valor`."""
        if nombre in self.nodos:
            return self.nodos[nombre].outputs[0]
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

    def raya(self, x, mide, ancho):
        """1 en los enteros de `x`, y 0 a `ancho` de ellos; `mide` es lo que hay entre dos."""
        x = self.mat("FRACT", x)
        lejos = self.mat("MULTIPLY", self.mat("MINIMUM", x, self.mat("SUBTRACT", 1.0, x)), mide)
        return self.mat("SUBTRACT", 1.0, self.mat("DIVIDE", lejos, ancho), tope=True)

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

    def grietas(self, v, escala, dimensiones="2D"):
        """Distancia a la pared más cercana de un panal irregular."""
        nodo = self.nuevo("TexVoronoi")
        nodo.voronoi_dimensions, nodo.feature = dimensiones, "DISTANCE_TO_EDGE"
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

    luz = _al_sol(g, g.luz()[1])
    sombra = g.mat("SUBTRACT", 1.0, luz)
    azar = g.nuevo("TexWhiteNoise")
    g.conectar(azar.inputs["Vector"], g.junta(g.mat("FLOOR", u), fila, cara))
    grano = g.mat("MULTIPLY_ADD", g.ruido(sitio, 5.0, 4, 0.65), 0.34, -0.17)
    tono = g.mat("ADD", g.mat("MULTIPLY_ADD", azar.outputs["Value"], 0.24, 0.84 * claro), grano)
    piedra = g.mezcla(luz, g.tono("piedra_sombra"), g.tono("piedra"))
    piedra = g.vec("MULTIPLY", piedra, g.junta(tono, tono, tono))
    junta = g.mat("MAXIMUM", g.raya(v, hilada, 0.013), g.mat("MULTIPLY", g.raya(u, largo, 0.012), 0.8))
    junta = g.mat("MULTIPLY", junta, g.mat("MULTIPLY_ADD", sombra, 0.30, 0.38 * juntas))
    trazo = g.mat("MULTIPLY", g.raya(g.mat("ADD", v, 0.5), hilada, 0.012), g.mat("MULTIPLY", sombra, 0.38))
    visto = g.mezcla(g.mat("MAXIMUM", junta, trazo), piedra, g.tono("trazo"))
    return g.liso(visto)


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


def _movido(g, sitio, segundos, estira, ritmo, detalle=2.0):
    """Ruido centrado en cero que cambia con los segundos."""
    return g.mat("SUBTRACT", g.ruido(sitio, 1.0, detalle, 0.5, estira, g.mat("MULTIPLY", segundos, ritmo)), 0.5)


def _canto_neto(g, x, gana=16.0):
    """De 0 a 1 según el signo de `x`, con un canto de `1 / gana` de ancho."""
    return g.mat("MULTIPLY_ADD", x, gana, 0.5, tope=True)


def _espuma_de_dia(g, sitio, segundos, color, espuma, al_pie):
    """La espuma de día, sobre `color`: encaje con huecos y un canto oscuro que la despega del agua.

    `espuma`, de 0 a 1, lo cerca que se está de lo que rompe el agua; `al_pie`, de 0 a 1, su línea de sombra.
    """
    hondo, claro = g.tono("agua_0"), g.tono("agua_2")
    borde = _movido(g, sitio, segundos, (1.1, 1.6, 1), 0.10, 3.0)
    fuera = g.mat("MULTIPLY_ADD", borde, g.mat("MULTIPLY", espuma, 2.0), g.mat("SUBTRACT", espuma, 0.24))
    color = g.mezcla(_canto_neto(g, g.mat("ADD", fuera, 0.10)), color, hondo)
    otro = _movido(g, sitio, segundos, (1.3, 1.3, 1), 0.10)
    corre = g.junta(g.mat("MULTIPLY", borde, 1.1), g.mat("MULTIPLY", otro, 1.1), 0.0)
    red = g.grietas(g.vec("MULTIPLY", g.vec("ADD", sitio, corre), (1.0, 0.75, 1.0)), 2.7)
    # Los huecos crecen hacia la orilla, donde la ola ya se retira; el frente va macizo.
    hueco = _canto_neto(g, g.mat("SUBTRACT", red, g.mat("MULTIPLY_ADD", fuera, -0.22, 0.27)), 30.0)
    color = g.mezcla(_canto_neto(g, fuera), color, g.mezcla(hueco, rgb(PAPEL), claro))
    return g.mezcla(al_pie, color, hondo)


def _mar_de_dia(g, sitio, segundos):
    """El agua de día: cinco azules planos, de lo hondo al horizonte. La ola sube o baja uno o dos tonos según le dé el sol."""
    corte, movido = functools.partial(_canto_neto, g), functools.partial(_movido, g, sitio, segundos)

    lejos, cerca = g.atributo("lejos"), g.atributo("cerca")
    fino = movido((0.45, 3.4, 1), 0.15)
    ancho = movido((0.09, 0.32, 1), 0.10)
    ola = g.mat("ADD", g.mat("MULTIPLY", g.atributo("sol"), 0.62), g.mat("MULTIPLY", g.atributo("cresta"), 0.55))
    ola = g.mat("MULTIPLY", g.mat("MULTIPLY_ADD", fino, 3.2, ola), cerca)
    # Los pasos de la distancia no son rayas rectas: los rompe el mismo dibujo, que a lo lejos se calma.
    tono = g.mat("ADD", g.mat("MULTIPLY_ADD", lejos, 3.6, 0.95), g.mat("MULTIPLY", ancho, 1.6))
    tono = g.mat("ADD", tono, ola)
    tonos = [g.tono(f"agua_{i}") for i in range(5)]
    color = tonos[0]
    for i in range(1, 5):
        color = g.mezcla(corte(g.mat("SUBTRACT", tono, i - 0.1), 13.0), color, tonos[i])

    # El reflejo de las rocas: franjas tendidas, más rotas cuanto más lejos de ellas.
    franja = g.mat("ADD", movido((0.5, 7.5, 1), 0.22), g.mat("MULTIPLY", g.atributo("sol"), 0.10))
    cuanto = g.atributo("rocas")
    hay = g.mat("SUBTRACT", g.mat("MULTIPLY", cuanto, 0.55), g.mat("ADD", franja, 0.45))
    hay = g.mat("MINIMUM", hay, g.mat("SUBTRACT", cuanto, 0.1))  # donde no llega el reflejo, nada
    color = g.mezcla(corte(hay), color, g.tono("reflejo_rocas"))

    # Destellos de papel, pocos y del lado del sol.
    x, _, _ = g.xyz(sitio)
    lado = g.mat("MULTIPLY_ADD", x, -0.03, -0.1, tope=True)
    brillo = g.mat("ADD", g.mat("MULTIPLY", ola, 0.5), g.mat("ADD", ancho, lado))
    color = g.mezcla(g.mat("MULTIPLY", corte(g.mat("SUBTRACT", brillo, 1.02)), cerca), color, rgb(PAPEL))

    # Al pie de la roca, la espuma y, sobre ella, su sombra, que va la última.
    al_pie = corte(g.mat("SUBTRACT", 0.05, g.atributo("orilla")), 40.0)
    return _espuma_de_dia(g, sitio, segundos, color, g.atributo("espuma"), al_pie)


def _mar():
    """El agua. De día, la de `_mar_de_dia`, con la misma espuma en las rocas y en los pilotes.

    De noche, trazos largos y finos que `segundos` cambia despacio, espuma en anillos junto a las rocas y, al pie de los
    pilotes, rota.
    """
    g = Nodos("mar")
    sitio, segundos = g.geometria(), g.valor("segundos")
    trazo = g.ruido(sitio, 1.0, 2, 0.55, (0.30, 2.6, 1), g.mat("MULTIPLY", segundos, 0.15))
    mancha = g.ruido(sitio, 1.0, 2, 0.5, (0.11, 0.30, 1), g.mat("MULTIPLY", segundos, 0.12))
    rojo, _, azul = g.xyz(g.luz()[0])  # solo la luz del haz: la luna es blanca y el haz no
    luz = g.mat("MULTIPLY", g.mat("SUBTRACT", azul, rojo), 2.6, tope=True)
    luz = g.mat("MAXIMUM", luz, g.atributo("haz"), tope=True)  # la del haz que gira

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
    # Con `penumbra`, la espuma espera apagada a que la alumbre el haz.
    apagada = g.mat("MULTIPLY", g.valor("penumbra"), g.mat("MULTIPLY_ADD", luz, -0.5, 0.5))
    blanco = g.mezcla(apagada, rgb(PAPEL), rgb("#5f8aa0"))
    agua = g.mezcla(g.mat("MAXIMUM", llena, anillo), g.mezcla(linea, oscura, clara), blanco)

    # De noche queda solo el dibujo de arriba, tal cual.
    anochecido = g.mat("MULTIPLY_ADD", noche, 2.2, -0.2, tope=True)
    agua = g.mezcla(anochecido, _mar_de_dia(g, sitio, segundos), agua)

    # Bajo el muelle, su sombra; y delante de cada pilote, su reflejo, roto en trazos.
    roto = g.ruido(sitio, 1.0, 2, 0.5, (0.7, 5.0, 1), g.mat("MULTIPLY", segundos, 0.25))
    sombra = g.mat("MULTIPLY", g.mat("SUBTRACT", g.atributo("sombra"), roto), 9.0, tope=True)
    agua = g.mezcla(g.mat("MULTIPLY", sombra, 0.8), agua, g.tono("agua_sombra"))

    # Al pie de los pilotes, de noche: hilos finos cortados a trozos y algo de encaje pegado al palo; sin el haz, en
    # penumbra. De día, la misma espuma que la de las rocas.
    pie = g.atributo("pie")
    hilo = g.onda(g.mat("ADD", g.mat("MULTIPLY", pie, 3.5), g.mat("MULTIPLY", rota, 2.4)))
    hilo = g.mat("MULTIPLY", g.mat("SUBTRACT", g.mat("MULTIPLY", pie, 0.85), hilo), 9.0, tope=True)
    corte = g.ruido(sitio, 1.0, 2, 0.5, (4.0, 8.0, 1), g.mat("MULTIPLY", segundos, 0.2))
    hilo = g.mat("MULTIPLY", hilo, g.mat("MULTIPLY_ADD", corte, 12.0, -4.4, tope=True))
    encaje = g.mat("MULTIPLY", g.mat("SUBTRACT", g.mat("MULTIPLY", pie, 0.74), rota), 14.0, tope=True)
    apagada = g.mat("MULTIPLY", noche, g.mat("SUBTRACT", 1.0, luz))
    blanca = g.mat("MULTIPLY", g.mat("MAXIMUM", hilo, encaje), g.mat("MULTIPLY_ADD", apagada, -0.7, 1.0))
    de_noche = g.mezcla(blanca, agua, rgb(PAPEL))
    al_palo = _canto_neto(g, g.mat("SUBTRACT", pie, 0.93), 30.0)
    de_dia = _espuma_de_dia(g, sitio, segundos, agua, pie, al_palo)
    return g.liso(g.mezcla(g.mat("SUBTRACT", 1.0, anochecido), de_noche, de_dia))  # de noche, factor 0: ni un píxel


def _lente():
    g = Nodos("lente")
    return g.liso(g.mezcla(g.valor("linterna"), rgb("#5f8294"), rgb(PAPEL)))


def _cristal():
    g = Nodos("cristal", mezclado=True)
    return g.sumado(rgb("#bfe6f7"), g.mat("MULTIPLY_ADD", g.valor("linterna"), 0.31, 0.03))


def _haz():
    """Más denso por el centro, con el borde nítido y rayos finos que salen de la linterna."""
    g = Nodos("haz", mezclado=True)
    lejos = g.mat("DIVIDE", g.atributo("lejos"), 24.0, tope=True)
    color = g.rampa(lejos, [(0.0, rgb("#eaf7ff")), (0.15, rgb("#7fd0f3")), (0.5, rgb(CIELO))])
    caida = g.rampa(lejos, [(x, (k, k, k, 1)) for x, k in ((0.0, 0.85), (0.125, 0.42), (0.5, 0.16), (1.0, 0.09))])
    rayo = g.mat("MULTIPLY_ADD", g.onda(g.mat("MULTIPLY", g.atributo("giro"), 90.0)), 3.0, -0.8, tope=True)
    fuerza = g.mat("MULTIPLY_ADD", rayo, 0.45, 0.55)
    return g.sumado(color, g.mat("MULTIPLY", g.mat("MULTIPLY", fuerza, caida), g.valor("intensidad")))


RAYOS_DEL_HAZ = 1.3  # cuánto se marcan sus rayos


def _bruma():
    """El haz que gira, según la luz que `bruma.py` suma en cada punto: celeste donde es poca y casi blanco donde es mucha.

    Se mezcla con lo de detrás en vez de sumarse: nunca se quema, y en una capa aparte lleva su alfa.
    """
    g = Nodos("bruma", mezclado=True)
    luz, hebra = g.atributo("luz"), g.atributo("hebra")
    # Rayos finos que salen de la lente, cada uno de su ancho, como los trazos del grabado.
    rayo = g.mat("SUBTRACT", g.ruido(g.junta(hebra, 0.0, 0.0), 6.5, 2.0, 0.6), 0.5)
    rayo = g.mat("MULTIPLY", rayo, g.mat("MULTIPLY", g.atributo("neta"), RAYOS_DEL_HAZ))
    luz = g.mat("MULTIPLY", luz, g.mat("ADD", rayo, 1.0))
    hay = g.mat("SUBTRACT", 1.0, g.mat("EXPONENT", g.mat("MULTIPLY", luz, -1.0)), tope=True)
    color = g.rampa(hay, [(0.0, rgb(CIELO)), (0.35, rgb("#4bbbe8")), (0.7, rgb("#a6dff7")), (1.0, rgb("#f4fbff"))])
    return g.calado(color, hay)


def _halo():
    g = Nodos("halo", mezclado=True)
    dentro = g.mat("SUBTRACT", 1.0, g.vec("LENGTH", g.local(), salida="Value"), tope=True)
    return g.sumado(rgb("#a8def7"), g.mat("MULTIPLY", g.mat("POWER", dentro, 3.2), g.valor("intensidad")))


def _contorno():
    g = Nodos("contorno")
    g.material.use_backface_culling = True
    return g.liso(g.tono("contorno"))


def _px(g, x, ancho=2.0):
    """De 0 a 1 en `ancho` px alrededor de 0."""
    return g.mat("MULTIPLY_ADD", x, 1 / ancho, 0.5, tope=True)


def _pasos(g, tono, colores, ancho=0.10):
    """Tonos planos: de `colores[i - 1]` a `colores[i]` al pasar `tono` de `i`."""
    color = colores[0]
    for i, otro in enumerate(colores[1:], 1):
        color = g.mezcla(_canto_neto(g, g.mat("SUBTRACT", tono, i), 1 / ancho), color, otro)
    return color


class _Ola(Nodos):
    """El agua de la ola, en milésimas de su altura: `s` corre por la cresta y `q` sube con el agua."""

    def __init__(self, nombre):
        super().__init__(nombre)
        self.s, self.q, self.segundos = self.atributo("s"), self.atributo("q"), self.valor("segundos")

    def sobre(self, estira, corre=0.0, ritmo=0.0, detalle=2.0, lejos=0.0):
        """Ruido centrado en cero sobre el agua; `corre`: milésimas por segundo que sube con ella."""
        q = self.mat("MULTIPLY_ADD", self.segundos, -corre, self.q)
        sitio = self.junta(self.mat("ADD", self.s, lejos), q, 0.0)
        return self.mat("SUBTRACT", self.ruido(sitio, 1.0, detalle, 0.55, (*estira, 1.0),
                                               self.mat("MULTIPLY", self.segundos, ritmo)), 0.5)

    def red(self, escala, aplasta, corre, dobla):
        """Distancia al hilo más cercano de un encaje de espuma, estirado con el agua."""
        q = self.mat("MULTIPLY_ADD", self.segundos, -corre, self.q)
        x = self.mat("MULTIPLY_ADD", self.sobre((0.009, 0.004), corre), dobla, self.s)
        y = self.mat("MULTIPLY_ADD", self.sobre((0.009, 0.004), corre, lejos=700.0), dobla, q)
        return self.grietas(self.junta(x, self.mat("MULTIPLY", y, aplasta), 0.0), escala)

    def hay_agua(self):
        """Mayor que 0 donde hay agua: el labio se rompe en flecos, ventanas y gotas, y la cola, en jirones."""
        # Unos trozos cuelgan mucho más que otros; cerca del filo, cuanto más menudo el ruido, más redondo lo que suelta.
        cuelga = self.mat("MULTIPLY", self.sobre((0.0060, 0.0002), 0, 0.3, 2.0), 620.0)
        fleco = self.mat("MULTIPLY_ADD", self.sobre((0.020, 0.0065), -260.0, 0.3, 3.0), 560.0, cuelga)
        gota = self.mat("MULTIPLY_ADD", self.sobre((0.060, 0.030), -260.0, 0.3, 2.0, 900.0), 260.0, fleco)
        labio = self.mat("ADD", self.atributo("filo"), self.mat("ADD", gota, -150.0))
        cola = self.mat("MULTIPLY_ADD", self.sobre((0.004, 0.007), 0, 0.2, 4.0), 700.0, self.atributo("cola"))
        cola = self.mat("SUBTRACT", cola, 190.0)
        return self.mat("MINIMUM", labio, cola)


def _agua():
    """Por dentro, la cara y el tubo: tonos planos rotos a lo largo del agua, algo de línea y encaje. Por fuera, el labio."""
    g = _Ola("agua")
    tonos = [g.tono(f"ola_{i}") for i in range(6)]
    blanca = [g.tono(f"espuma_{i}") for i in range(4)]
    largo = g.sobre((0.0085, 0.0011), 900.0, 0.25, 3.0)
    fino = g.sobre((0.030, 0.0022), 900.0, 0.25, 2.0)

    # La cara.
    tono = g.mat("ADD", g.atributo("tono"), g.mat("MULTIPLY_ADD", largo, 2.3, g.mat("MULTIPLY", fino, 1.5)))
    cara = _pasos(g, g.mat("ADD", tono, 0.6), tonos)
    # La línea sigue al agua que sube y engorda donde falta luz; donde sobra, no hay.
    linea = g.onda(g.mat("MULTIPLY_ADD", g.sobre((0.004, 0.0009), 0, 0.2), 5.0, g.mat("DIVIDE", g.s, 23.0)))
    falta = g.mat("MULTIPLY_ADD", tono, -0.13, g.mat("MULTIPLY_ADD", fino, 0.7, 0.33))
    cara = g.mezcla(g.mat("MULTIPLY", g.mat("SUBTRACT", falta, linea), 7.0, tope=True), cara, g.tono("ola_linea"))
    # Hilos de espuma que suben por la cara hasta la cresta.
    cuanto = g.mat("ADD", g.atributo("encaje"), g.mat("MULTIPLY_ADD", largo, 1.7, g.mat("MULTIPLY", fino, 1.4)))
    hilo = g.mat("MULTIPLY", g.red(0.024, 0.13, 900.0, 60.0), 41.0)
    encaje = g.mat("SUBTRACT", g.mat("MULTIPLY_ADD", cuanto, 9.0, -6.0), hilo)
    # El filo del labio, visto por dentro: blanco, con dedos que se meten en el agua.
    dedos = g.mat("MULTIPLY_ADD", g.sobre((0.020, 0.0030), 0, 0.3, 4.0, 300.0), 480.0, 95.0)
    filo = g.mat("SUBTRACT", dedos, g.mat("ADD", g.atributo("filo"), 0.0))
    encaje = g.mat("MAXIMUM", encaje, g.mat("MULTIPLY", filo, 0.3))
    cara = g.mezcla(_px(g, encaje), cara, g.mezcla(_canto_neto(g, g.mat("ADD", fino, 0.04)), blanca[3], blanca[2]))

    # El labio que cae: hebras de espuma y, entre ellas, agua.
    hay = g.hay_agua()
    hebra = g.mat("MULTIPLY", g.sobre((0.008, 0.0011), -260.0, 0.3, 4.0), 9.0)
    hebra = g.mat("MULTIPLY_ADD", g.sobre((0.035, 0.0040), -260.0, 0.3, 3.0), 5.0, hebra)
    # Donde la lámina es fina, cerca de cada roto, la luz la atraviesa; el filo mismo es espuma.
    fina = g.mat("MULTIPLY_ADD", hay, -1 / 260.0, 1.0, tope=True)
    orla = g.mat("MULTIPLY_ADD", g.sobre((0.05, 0.02), -260.0, 0.3, 2.0), 90.0, hay)
    orla = g.mat("MULTIPLY_ADD", orla, -1 / 14.0, 2.6, tope=True)
    labio = g.mat("MULTIPLY_ADD", fina, -1.3, g.mat("ADD", hebra, 4.6))
    labio = g.mat("MULTIPLY_ADD", g.atributo("luz"), -0.9, g.mat("MULTIPLY_ADD", orla, 3.5, labio))
    labio = _pasos(g, labio, [tonos[2], tonos[3], tonos[4], tonos[5], *blanca[2:]])

    dentro = g.geometria("Backfacing")
    color = g.mezcla(dentro, cara, labio)
    color = g.mezcla(_px(g, g.mat("SUBTRACT", 3.0, hay)), color, rgb(OLA["canto"]))
    return g.calado(color, g.mat("GREATER_THAN", hay, 0.0))


class _Borbotones(Nodos):
    """La espuma rota, en milésimas de la altura de la ola: un sólido que rueda, y la superficie lo corta."""

    def __init__(self, nombre):
        super().__init__(nombre)
        self.sitio = self.junta(self.atributo("s"), self.atributo("t"), self.atributo("q"))

    def ruidos(self, escala, detalle=3.0, lejos=0.0):
        sitio = self.vec("ADD", self.sitio, (lejos, 0.0, 0.0)) if lejos else self.sitio
        return self.mat("SUBTRACT", self.ruido(sitio, escala, detalle, 0.55), 0.5)

    def hay(self):
        """Mayor que 0 donde hay espuma: la cola se rompe en jirones, y cada borbotón, por su filo."""
        cola = self.mat("MULTIPLY_ADD", self.ruidos(0.0050, 5.0), 420.0, self.atributo("cola"))
        muerde = self.mat("MULTIPLY_ADD", self.ruidos(0.045, 3.0, 350.0), -1.5, -0.16)
        return self.mat("MINIMUM", cola, self.mat("ADD", self.atributo("borde"), muerde))


def _espuma():
    """Tonos planos: las masas de luz y sombra son de la malla; el dibujo solo les rompe el borde."""
    g = _Borbotones("espuma")
    # Vetas que se retuercen, como las del agua batida, y grano que muerde los bordes.
    corre = g.junta(*(g.ruidos(0.007, 2.0, 700.0 * i) for i in range(3)))
    sitio = g.vec("MULTIPLY", g.vec("ADD", g.sitio, g.vec("MULTIPLY", corre, (240.0,) * 3)), (0.022, 0.008, 0.008))
    veta = g.mat("SUBTRACT", g.ruido(sitio, 1.0, 3.0, 0.6), 0.5)
    pliegue = g.mat("MULTIPLY_ADD", g.mat("ABSOLUTE", veta), -9.0, 1.0, tope=True)
    roza = g.mat("MULTIPLY_ADD", veta, 1.3, g.mat("MULTIPLY", g.ruidos(0.060, 2.0, 700.0), 1.0))
    roza = g.mat("MULTIPLY_ADD", pliegue, -0.4, roza)
    # En lo hondo, encaje: hilos claros que rodean huecos, más finos cuanto menos espuma.
    tono = g.mat("ADD", g.atributo("tono"), roza)
    hueco = g.grietas(g.vec("ADD", g.sitio, g.vec("MULTIPLY", corre, (110.0,) * 3)), 0.027, "3D")
    grueso = g.mat("MULTIPLY_ADD", g.ruidos(0.012, 2.0, 1500.0), 0.50, 0.085)
    hilo = g.mat("MULTIPLY", g.mat("SUBTRACT", grueso, hueco), 14.0, tope=True)
    tono = g.mat("MULTIPLY_ADD", hilo, g.mat("MULTIPLY_ADD", tono, -0.8, 2.5, tope=True), tono)
    color = _pasos(g, tono, [g.tono("ola_4"), *[g.tono(f"espuma_{i}") for i in range(4)]])
    return g.calado(color, g.mat("GREATER_THAN", g.hay(), 0.0))


def _canto_de(nombre):
    """La línea que rodea la ola: rota por donde se rompe ella."""
    g = _Ola("agua_canto") if nombre == "agua" else _Borbotones("espuma_canto")
    hay = g.hay_agua() if nombre == "agua" else g.hay()
    return g.calado(rgb(OLA["canto"]), g.mat("GREATER_THAN", hay, 0.0))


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


def _de_madera(g, claro, veta, luz, hasta=0.12):
    """El color de la madera: `veta`, de 0 a 1, la oscurece; cada pieza tiene su tono y `claro` separa piso, canto y pilote."""
    azar = g.nuevo("ObjectInfo").outputs["Random"]
    manchas = g.mat("MULTIPLY_ADD", g.ruido(_corrido(g, g.local()), 1.6, 2), hasta * 2, -hasta)
    tono = g.mat("ADD", g.mat("MULTIPLY_ADD", azar, 0.2, claro - 0.1), manchas)
    madera = g.mezcla(luz, g.tono("madera_sombra"), g.tono("madera"))
    return g.mezcla(veta, g.vec("MULTIPLY", madera, g.junta(tono, tono, tono)), g.tono("trazo"))


def _trama(g, s, ancho, luz):
    """El rayado de la sombra: un trazo entre veta y veta, que engorda según falta luz."""
    falta = g.mat("SUBTRACT", 1.0, g.mat("MULTIPLY", luz, 2.0), tope=True)
    grueso = g.mat("MULTIPLY_ADD", falta, 0.016, 0.008)
    return g.mat("MULTIPLY", g.raya(g.mat("ADD", s, 0.5), ancho, grueso), g.mat("MULTIPLY", falta, 0.6))


def _madera(nombre, claro, ancho, estira, fuerza=0.55, sol=1.0):
    """Vetas finas y a trozos, a lo largo de la pieza (de lo que `estira` deje más largo): entre dos hay `ancho`."""
    g = Nodos(nombre)
    sitio = _corrido(g, g.local())
    x, _, z = g.xyz(sitio)
    cruza = z if estira[0] < estira[2] else x
    s = g.mat("ADD", g.mat("DIVIDE", cruza, ancho), g.mat("MULTIPLY", g.ruido(sitio, 1.0, 2, 0.5, estira), 3.0))
    trozo = g.mat("MULTIPLY_ADD", g.ruido(g.vec("ADD", sitio, (5.0, 9.0, 3.0)), 1.0, 1, 0.5, estira), 6.0, -2.7, tope=True)
    luz = g.mat("MULTIPLY", _al_sol(g, g.luz()[1]), sol)
    veta = g.mat("MULTIPLY", g.mat("MULTIPLY", g.raya(s, ancho, 0.016), trozo), fuerza)
    veta = g.mat("MAXIMUM", veta, _trama(g, s, ancho, luz))
    return g.liso(_de_madera(g, claro, veta, luz))


def _corte(nombre, plano, claro, lejos=0.16, fuerza=0.42):
    """El corte: anillos finos y a trozos, de un corazón que casi siempre cae fuera, y alguna grieta que sale de él."""
    g = Nodos(nombre)
    sitio = g.local()
    ejes = g.xyz(sitio)
    azar = g.nuevo("ObjectInfo").outputs["Random"]
    otro, tercero = (g.mat("FRACT", g.mat("MULTIPLY", azar, k)) for k in (7.0, 13.0))
    u = g.mat("ADD", ejes[plano[0]], g.mat("MULTIPLY_ADD", azar, lejos * 2, -lejos))
    v = g.mat("ADD", ejes[plano[1]], g.mat("MULTIPLY_ADD", otro, lejos, lejos * 0.4))
    radio = g.mat("ADD", g.vec("LENGTH", g.junta(u, v, 0.0), salida="Value"),
                  g.mat("MULTIPLY", g.ruido(_corrido(g, sitio), 5.0, 2), 0.09))
    trozo = g.mat("MULTIPLY_ADD", g.ruido(_corrido(g, sitio), 7.0, 1), 5.0, -2.2, tope=True)
    anillo = g.mat("MULTIPLY", g.raya(g.mat("DIVIDE", radio, 0.05), 0.05, 0.012), trozo)
    giro = g.mat("MULTIPLY_ADD", g.mat("ARCTAN2", u, v), 5 / math.tau, tercero)
    hondo = g.mat("MULTIPLY_ADD", g.ruido(_corrido(g, sitio), 4.0, 1), 8.0, -4.1, tope=True)
    grieta = g.mat("MULTIPLY", g.raya(giro, 0.2, 0.012), hondo)
    cantidad = g.luz()[1]
    veta = g.mat("MAXIMUM", g.mat("MULTIPLY", anillo, fuerza), g.mat("MULTIPLY", grieta, 0.8))
    return g.liso(_de_madera(g, claro, veta, _al_sol(g, cantidad)))


def _pilote(nombre="pilote", claro=0.86, sol=1.0):
    """Vetas de arriba abajo; la parte que moja el agua, más oscura, con su marca."""
    g = Nodos(nombre)
    sitio = g.local()
    x, y, z = g.xyz(sitio)  # la vuelta y la altura, las de la pieza: la marca sigue a ras de agua
    otro = _corrido(g, sitio)
    vuelta = g.mat("MULTIPLY", g.mat("ARCTAN2", x, g.mat("MULTIPLY", y, -1.0)), 10 / math.tau)
    s = g.mat("MULTIPLY_ADD", g.ruido(otro, 1.0, 2, 0.5, (4, 4, 0.9)), 2.4, vuelta)
    trozo = g.mat("MULTIPLY_ADD", g.ruido(otro, 1.0, 1, 0.5, (5, 5, 2.5)), 6.0, -2.5, tope=True)
    borde = g.mat("MULTIPLY_ADD", g.ruido(otro, 7.0, 2), 0.14, 0.12)  # hasta dónde moja
    mojado = g.mat("MULTIPLY_ADD", g.mat("SUBTRACT", borde, z), 60.0, 0.5, tope=True)
    luz = g.mat("MULTIPLY", _al_sol(g, g.luz()[1]), sol)
    veta = g.mat("MULTIPLY", g.mat("MULTIPLY", g.raya(s, 0.15, 0.017), trozo),
                 g.mat("MULTIPLY_ADD", luz, -0.2, 0.7))
    veta = g.mat("MAXIMUM", veta, _trama(g, s, 0.15, luz))
    veta = g.mat("MAXIMUM", veta, g.mat("MULTIPLY", mojado, 0.62))
    return g.liso(_de_madera(g, claro, veta, luz))


def _maroma():
    """Los cordones, al sesgo."""
    g = Nodos("maroma")
    s = g.mat("MULTIPLY", g.vec("DOT_PRODUCT", g.geometria(), (1.0, 0.4, 0.7), "Value"), 13.0)
    luz = _al_sol(g, g.luz()[1])
    cordon = g.mat("MULTIPLY", g.raya(s, 0.077, 0.022), g.mat("MULTIPLY_ADD", luz, -0.3, 0.85))
    return g.liso(_de_madera(g, 1.12, cordon, luz, 0.0))


def _carcasa(nombre="carcasa", claro=1.0):
    """La de la consola: lisa, más clara donde le da la luz."""
    g = Nodos(nombre)
    luz = _al_sol(g, g.luz()[1])
    base = g.mezcla(g.mat("MULTIPLY", luz, claro), g.tono("carcasa_sombra"), g.tono("carcasa"))
    return g.liso(base)


def _de_tono(nombre, tono):
    g = Nodos(nombre)
    return g.liso(g.tono(tono))


def _pantalla():
    """Encendida, con dos reflejos al sesgo."""
    g = Nodos("pantalla")
    x, _, z = g.xyz(g.local())
    s = g.mat("MULTIPLY_ADD", z, -0.55, x)

    def banda(centro, medio):
        return g.mat("LESS_THAN", g.mat("ABSOLUTE", g.mat("SUBTRACT", s, centro)), medio)

    reflejo = g.mat("MAXIMUM", banda(0.12, 0.13), banda(0.37, 0.045))
    return g.liso(g.mezcla(g.mat("MULTIPLY", reflejo, 0.2), g.tono("pantalla"), rgb(PAPEL)))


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
        "lente": _lente(), "cristal": _cristal(), "haz": _haz(), "bruma": _bruma(), "halo": _halo(), "contorno": _contorno(),
        "agua": _agua(), "agua_canto": _canto_de("agua"), "espuma": _espuma(), "espuma_canto": _canto_de("espuma"),
        "gota": _de_tono("gota", "espuma_3"), "canto": Nodos("canto").liso(rgb(OLA["canto"])),
        "video": Nodos("video").liso(rgb(OLA["video"])),
        # El muelle: el piso, claro; la testa y los pilotes, medios; lo de debajo, oscuro.
        "tabla": _madera("tabla", 1.36, 0.11, (5, 0.35, 5), 0.5), "testa": _corte("testa", (0, 2), 0.84),
        "viga": _madera("viga", 0.7, 0.07, (0.5, 5, 5), 0.6, 0.6), "pilote": _pilote(), "maroma": _maroma(),
        "pilote_detras": _pilote("pilote_detras", 0.6, 0.35), "cabeza": _corte("cabeza", (0, 1), 1.05, 0.05),
        "empunadura": _carcasa("empunadura", 0.35), "mando": Nodos("mando").liso(rgb("#0a1116")),
        "panel": _carcasa("panel", 0.3), "ranura": _de_tono("ranura", "carcasa_sombra"), "linea": _de_tono("linea", "linea"),
        "carcasa": _carcasa(), "pantalla": _pantalla(), "pluma": _pluma(), "pico": _pico(),
    }
