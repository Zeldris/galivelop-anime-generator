"""Saca los contornos de GALIVELOP con el peso 800 de la tipografía variable, con la libfreetype del sistema.

python3 -I contornos.py BigShouldersDisplay.ttf > contornos.json"""
import ctypes as C
import json
import sys

ft = C.CDLL("libfreetype.so.6")
V2 = C.c_long * 2
MOVE = C.CFUNCTYPE(C.c_int, C.POINTER(V2), C.c_void_p)
CONIC = C.CFUNCTYPE(C.c_int, C.POINTER(V2), C.POINTER(V2), C.c_void_p)
CUBIC = C.CFUNCTYPE(C.c_int, C.POINTER(V2), C.POINTER(V2), C.POINTER(V2), C.c_void_p)


class Funcs(C.Structure):
    _fields_ = [("move", MOVE), ("line", MOVE), ("conic", CONIC), ("cubic", CUBIC), ("shift", C.c_int), ("delta", C.c_long)]


class Outline(C.Structure):
    _fields_ = [("nc", C.c_short), ("np", C.c_short), ("points", C.POINTER(V2)), ("tags", C.c_void_p),
                ("contours", C.c_void_p), ("flags", C.c_int)]


# FT_GlyphSlotRec hasta `outline`
class Slot(C.Structure):
    _fields_ = [("library", C.c_void_p), ("face", C.c_void_p), ("next", C.c_void_p), ("glyph_index", C.c_uint),
                ("g0", C.c_void_p), ("g1", C.c_void_p), ("metrics", C.c_long * 8), ("lin_h", C.c_long), ("lin_v", C.c_long),
                ("advance", V2), ("format", C.c_int), ("bitmap", C.c_byte * 40), ("bl", C.c_int), ("bt", C.c_int),
                ("outline", Outline)]


class Face(C.Structure):
    _fields_ = [("num_faces", C.c_long), ("face_index", C.c_long), ("face_flags", C.c_long), ("style_flags", C.c_long),
                ("num_glyphs", C.c_long), ("family", C.c_char_p), ("style", C.c_char_p), ("nfs", C.c_int), ("sizes", C.c_void_p),
                ("ncm", C.c_int), ("charmaps", C.c_void_p), ("g0", C.c_void_p), ("g1", C.c_void_p), ("bbox", C.c_long * 4),
                ("upem", C.c_ushort), ("asc", C.c_short), ("desc", C.c_short), ("height", C.c_short), ("maw", C.c_short),
                ("mah", C.c_short), ("up", C.c_short), ("ut", C.c_short), ("glyph", C.POINTER(Slot))]


lib, face = C.c_void_p(), C.POINTER(Face)()
assert ft.FT_Init_FreeType(C.byref(lib)) == 0
assert ft.FT_New_Face(lib, sys.argv[1].encode(), 0, C.byref(face)) == 0
assert ft.FT_Set_Var_Design_Coordinates(face, 1, (C.c_long * 1)(800 << 16)) == 0
out = {"upem": face.contents.upem, "letras": []}
pen = 0
for ch in "GALIVELOP":
    assert ft.FT_Load_Char(face, C.c_ulong(ord(ch)), 1 | 2) == 0      # NO_SCALE | NO_HINTING
    s = face.contents.glyph.contents
    rings = []
    last = [(0, 0)]

    def mv(p, _):
        rings.append([(p[0][0], p[0][1])]); return 0

    def ln(p, _):
        rings[-1].append((p[0][0], p[0][1])); return 0

    def cn(c, p, _):
        a = rings[-1][-1]
        for i in range(1, 9):
            t = i / 8
            rings[-1].append(tuple((1 - t) ** 2 * a[k] + 2 * t * (1 - t) * c[0][k] + t * t * p[0][k] for k in (0, 1)))
        return 0

    def cb(c, d, p, _):
        return 1
    f = Funcs(MOVE(mv), MOVE(ln), CONIC(cn), CUBIC(cb), 0, 0)
    assert ft.FT_Outline_Decompose(C.byref(s.outline), C.byref(f), None) == 0
    adv = s.metrics[4]
    out["letras"].append({"c": ch, "x": pen, "adv": adv, "contornos": [[(round(x, 1), round(y, 1)) for x, y in r] for r in rings]})
    pen += adv
out["ancho"] = pen
json.dump(out, sys.stdout)
