"""Qué color lineal hay que emitir para que AgX devuelva los colores planos de la marca. Imprime LOGO_AZUL y LOGO_BLANCO."""
import bpy
import numpy as np
import os
import tempfile

s = bpy.context.scene
s.view_settings.view_transform = "AgX"
s.view_settings.look = "AgX - Medium High Contrast"
s.render.image_settings.file_format, s.render.image_settings.color_depth = "PNG", "16"
N = 48
f = os.path.join(tempfile.mkdtemp(), "c.png")


def view(rgb):
    im = bpy.data.images.new("c", N, N, float_buffer=True)
    px = np.ones((N * N, 4), np.float32)
    px[:, :3] = rgb
    im.pixels.foreach_set(px.ravel())
    im.save_render(f, scene=s)
    o = bpy.data.images.load(f)
    o.colorspace_settings.name = "Non-Color"
    q = np.empty(N * N * 4, np.float32)
    o.pixels.foreach_get(q)
    bpy.data.images.remove(im)
    bpy.data.images.remove(o)
    return q.reshape(-1, 4)[:, :3]


r = np.random.default_rng(1)
for name, goal in (("LOGO_AZUL", (0x1a, 0xa6, 0xdf)), ("LOGO_BLANCO", (252, 252, 252))):
    goal = np.array(goal) / 255
    best, w = np.array([0.05, 0.5, 1.0]), 1.0
    for _ in range(60):
        c = best + r.normal(size=(N * N, 3)) * w
        c[0] = best
        c[: N * N // 2] = best * (1 + r.normal(size=(N * N // 2, 3)) * w)
        e = np.abs(view(c) - goal).max(1)
        best, err = c[e.argmin()], e.min()
        w *= 0.88
    print(name, tuple(np.round(best, 5).tolist()), "error máximo /255:", round(err * 255, 2))
