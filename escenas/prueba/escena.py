"""Escena de prueba: un cubo que gira, una luz y la cámara."""
import math

import bmesh
import bpy

cubo = None
vuelta = 1


def montar(plano, nivel):
    global cubo, vuelta
    vuelta = plano["tiempos"]["vuelta"]
    escena = bpy.context.scene

    malla = bpy.data.meshes.new("cubo")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2)
    bm.to_mesh(malla)
    bm.free()
    material = bpy.data.materials.new("cubo")
    material.use_nodes = True
    material.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.8, 0.25, 0.05, 1)
    malla.materials.append(material)
    cubo = bpy.data.objects.new("cubo", malla)
    escena.collection.objects.link(cubo)

    sol = bpy.data.lights.new("sol", "SUN")
    sol.energy = 3
    luz = bpy.data.objects.new("sol", sol)
    luz.rotation_euler = (math.radians(40), math.radians(20), 0)
    escena.collection.objects.link(luz)

    camara = bpy.data.objects.new("camara", bpy.data.cameras.new("camara"))
    camara.location = (0, -8, 4)
    camara.rotation_euler = (math.radians(63.4), 0, 0)
    escena.collection.objects.link(camara)
    escena.camera = camara

    mundo = bpy.data.worlds.new("mundo")
    mundo.use_nodes = True
    fondo = mundo.node_tree.nodes["Background"]
    fondo.inputs["Color"].default_value = (0.05, 0.08, 0.12, 1)
    escena.world = mundo


def fotograma(n):
    cubo.rotation_euler = (0, 0, 2 * math.pi * n / vuelta)
