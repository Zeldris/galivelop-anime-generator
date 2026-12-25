"""Atajos para montar materiales con nodos."""
import bpy


def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgb(h, k=1.0):
    return tuple(lin(int(h[i:i + 2], 16) / 255) * k for i in (1, 3, 5)) + (1.0,)


class G:
    def __init__(self, name=None, tree=None, blended=False):
        if tree is None:
            self.m = bpy.data.materials.new(name)
            self.m.use_nodes = True
            tree = self.m.node_tree
            tree.nodes.clear()
            if blended:
                self.m.surface_render_method = "BLENDED"
            self.out = tree.nodes.new("ShaderNodeOutputMaterial")
        self.t, self.N, self.L = tree, tree.nodes, tree.links

    def put(self, sock, v):
        if v is None:
            return
        if isinstance(v, bpy.types.NodeSocket):
            self.L.new(v, sock)
        else:
            sock.default_value = v

    def node(self, kind, _out=0, _set=None, **inp):
        n = self.N.new("ShaderNode" + kind)
        for k, v in (_set or {}).items():
            setattr(n, k, v)
        for k, v in inp.items():
            self.put(n.inputs[int(k[1:]) if k[0] == "i" and k[1:].isdigit() else k.replace("_", " ")], v)
        return n if _out is None else n.outputs[_out]

    def math(self, op, a, b=None, c=None, clamp=False):
        n = self.N.new("ShaderNodeMath")
        n.operation, n.use_clamp = op, clamp
        for i, x in enumerate((a, b, c)):
            self.put(n.inputs[i], x)
        return n.outputs[0]

    def add(self, a, b): return self.math("ADD", a, b)
    def sub(self, a, b): return self.math("SUBTRACT", a, b)
    def mul(self, a, b): return self.math("MULTIPLY", a, b)

    def vec(self, op, a, b=None, out="Vector"):
        n = self.N.new("ShaderNodeVectorMath")
        n.operation = op
        self.put(n.inputs[0], a)
        self.put(n.inputs[1], b)
        return n.outputs[out]

    def mix(self, f, a, b, mode="MIX"):
        n = self.N.new("ShaderNodeMix")
        n.data_type, n.blend_type = "RGBA", mode
        for i, v in ((0, f), (6, a), (7, b)):
            self.put(n.inputs[i], v)
        return n.outputs[2]

    def ramp(self, x, a, b, lo=0.0, hi=1.0):
        """x de a..b pasa a lo..hi, suave y sin salirse."""
        n = self.N.new("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP"
        for i, v in enumerate((x, a, b, lo, hi)):
            self.put(n.inputs[i], v)
        return n.outputs[0]

    def noise(self, v, scale=1.0, detail=3.0, rough=0.5, stretch=None, dist=0.0):
        if stretch:
            v = self.vec("MULTIPLY", v, stretch)
        n = self.N.new("ShaderNodeTexNoise")
        self.put(n.inputs["Vector"], v)
        for k, x in (("Scale", scale), ("Detail", detail), ("Roughness", rough), ("Distortion", dist)):
            n.inputs[k].default_value = x
        return n.outputs[0]

    def pos(self): return self.N.new("ShaderNodeNewGeometry").outputs["Position"]
    def geo(self, o): return self.N.new("ShaderNodeNewGeometry").outputs[o]

    def xyz(self, v):
        n = self.N.new("ShaderNodeSeparateXYZ")
        self.put(n.inputs[0], v)
        return n.outputs

    def join(self, x, y, z):
        n = self.N.new("ShaderNodeCombineXYZ")
        for i, v in enumerate((x, y, z)):
            self.put(n.inputs[i], v)
        return n.outputs[0]

    def attr(self, name):
        n = self.N.new("ShaderNodeAttribute")
        n.attribute_name = name
        return n.outputs["Fac"]

    def obj(self):
        """Coordenadas propias de la pieza: no cambian cuando sube, baja o gira."""
        return self.N.new("ShaderNodeTexCoord").outputs["Object"]

    def pieza(self):
        """Los cuatro mandos de cada pieza, en obj.color: giro de la veta, tono, cantidad de veta, agua que le cae."""
        n = self.N.new("ShaderNodeObjectInfo").outputs["Color"]
        v = self.N.new("ShaderNodeSeparateColor")
        self.put(v.inputs[0], n)
        return v.outputs[0], v.outputs[1], v.outputs[2], self.N.new("ShaderNodeObjectInfo").outputs["Alpha"]

    def image(self, path, v, data=True, box=True):
        n = self.N.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(path, check_existing=True)
        if data:
            n.image.colorspace_settings.name = "Non-Color"
        if box:
            n.projection, n.projection_blend = "BOX", 0.35
        self.put(n.inputs[0], v)
        return n.outputs[0]

    def emit(self, color, strength=1.0):
        self.L.new(self.node("Emission", Color=color, Strength=strength), self.out.inputs[0])
        return self.m

    def add_light(self, color, strength):
        a = self.node("AddShader", i0=self.node("Emission", Color=color, Strength=strength), i1=self.node("BsdfTransparent"))
        self.L.new(a, self.out.inputs[0])
        return self.m

    def bump(self, height, dist, strength=1.0, normal=None):
        n = self.N.new("ShaderNodeBump")
        for k, v in (("Strength", strength), ("Distance", dist), ("Height", height), ("Normal", normal)):
            self.put(n.inputs[k], v)
        return n.outputs[0]

    def pbr(self, color, rough, normal=None, **more):
        p = self.node("BsdfPrincipled", None, Base_Color=color, Roughness=rough, Normal=normal, **more)
        self.L.new(p.outputs[0], self.out.inputs[0])
        return self.m
