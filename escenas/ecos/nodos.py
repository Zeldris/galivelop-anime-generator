"""Atajos para escribir materiales con nodos."""
import bpy


class Material:
    def __init__(self, nombre):
        self.material = bpy.data.materials.new(nombre)
        self.material.use_nodes = True
        self.arbol = self.material.node_tree
        self.bsdf = self.arbol.nodes["Principled BSDF"]

    def poner(self, entrada, valor):
        if isinstance(valor, bpy.types.NodeSocket):
            self.arbol.links.new(valor, entrada)
        else:
            entrada.default_value = (*valor, 1) if isinstance(valor, tuple) and len(valor) == 3 and entrada.type == "RGBA" else valor

    def nodo(self, tipo, salida=0, propiedades=None, **entradas):
        n = self.arbol.nodes.new(tipo)
        for k, v in (propiedades or {}).items():
            setattr(n, k, v)
        for k, v in entradas.items():
            self.poner(n.inputs[int(k[1:])] if k[0] == "_" and k[1:].isdigit() else n.inputs[k.replace("_", " ")], v)
        return n.outputs[salida]

    def atributo(self, nombre):
        return self.nodo("ShaderNodeAttribute", "Fac", {"attribute_name": nombre})

    def cuenta(self, que, a, b=0.0):
        return self.nodo("ShaderNodeMath", 0, {"operation": que}, _0=a, _1=b)

    def rango(self, x, a, b, c=0.0, d=1.0):
        return self.nodo("ShaderNodeMapRange", 0, None, _0=x, _1=a, _2=b, _3=c, _4=d)

    def mezcla(self, factor, a, b):
        return self.nodo("ShaderNodeMix", 2, {"data_type": "RGBA"}, _0=factor, _6=a, _7=b)

    def sitio(self, escala=(1, 1, 1)):
        return self.nodo("ShaderNodeMapping", 0, None, Vector=self.nodo("ShaderNodeTexCoord", "Object"), Scale=escala)

    def ruido(self, donde, escala, detalle=6.0, aspereza=0.55):
        return self.nodo("ShaderNodeTexNoise", 0, None, Vector=donde, Scale=escala, Detail=detalle, Roughness=aspereza)

    def relieve(self, altura, distancia, fuerza=1.0, normal=None):
        mas = {"Normal": normal} if normal else {}
        return self.nodo("ShaderNodeBump", 0, None, Height=altura, Distance=distancia, Strength=fuerza, **mas)
