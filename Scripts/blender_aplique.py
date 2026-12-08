# -*- coding: utf-8 -*-
"""LA EFIGE · El aplique de pared del Grand Hotel Heinrich (8-XII-2026).

  blender -b --python blender_aplique.py              → Fuentes_3D/Hotel/Luces/SM_Aplique.fbx

Aplique de gas convertido a eléctrico, como los de un hotel de 1886: placa ovalada de latón, un brazo que sale y sube
en curva, la copa y una tulipa de vidrio opalino (cerrada abajo, abierta arriba).
Pivote en el centro de la placa, en la pared; Blender: sale hacia −Y, Z arriba. Materiales: Laton, Tulipa.
La luz (PointLight) la pone luces_hotel.py en el centro de la tulipa: LUZ_EN, en metros, en este mismo sistema.
"""
import math
import os

import bmesh
import bpy

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.normpath(os.path.join(AQUI, "..", "..", "Fuentes_3D", "Hotel", "Luces"))
LUZ_EN = (0.0, -0.20, 0.13)     # centro de la tulipa (m)


def material(me, nombre):
    m = bpy.data.materials.get(nombre) or bpy.data.materials.new(nombre)
    if nombre not in [x.name for x in me.materials]:
        me.materials.append(m)
    return me.materials.find(nombre)


def torno(bm, perfil, seg, cx, cy, cz, mat):
    """Sólido de revolución alrededor de un eje vertical en (cx, cy); perfil [(r, z)] de abajo arriba."""
    anillos = []
    for r, z in perfil:
        anillos.append([bm.verts.new((cx + r * math.cos(2 * math.pi * i / seg), cy + r * math.sin(2 * math.pi * i / seg), cz + z))
                        for i in range(seg)])
    for a, b in zip(anillos, anillos[1:]):
        for i in range(seg):
            f = bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i])); f.material_index = mat
    return anillos


def main():
    os.makedirs(SALIDA, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new("SM_Aplique"); ob = bpy.data.objects.new("SM_Aplique", me)
    bpy.context.scene.collection.objects.link(ob)
    laton, tulipa = material(me, "Laton"), material(me, "Tulipa")
    bm = bmesh.new()

    # placa ovalada (8 × 14 cm, 1 cm), contra la pared (y = 0 … −0.01)
    seg = 32
    atras = [bm.verts.new((0.04 * math.cos(2 * math.pi * i / seg), 0.0, 0.07 * math.sin(2 * math.pi * i / seg))) for i in range(seg)]
    delante = [bm.verts.new((0.034 * math.cos(2 * math.pi * i / seg), -0.012, 0.064 * math.sin(2 * math.pi * i / seg))) for i in range(seg)]
    for i in range(seg):
        f = bm.faces.new((atras[i], delante[i], delante[(i + 1) % seg], atras[(i + 1) % seg])); f.material_index = laton
    f = bm.faces.new(list(reversed(delante))); f.material_index = laton

    # brazo: tubo de 1 cm que sale de la placa y sube en curva hasta debajo de la copa
    n, r = 16, 0.006
    pasos = 12
    camino = []
    for k in range(pasos + 1):
        t = k / pasos
        a = t * math.pi / 2
        camino.append((0.0, -0.012 - 0.188 * math.sin(a), -0.02 + 0.10 * (1 - math.cos(a))))
    anillos = []
    for k, (x, y, z) in enumerate(camino):
        if k == 0:
            d = (0, -1, 0)
        else:
            px, py, pz = camino[k - 1]; d = (x - px, y - py, z - pz)
        l = math.sqrt(sum(c * c for c in d)); d = tuple(c / l for c in d)
        u = (1, 0, 0)                                    # perpendicular fija (el brazo va en el plano YZ)
        v = (d[1] * u[2] - d[2] * u[1], d[2] * u[0] - d[0] * u[2], d[0] * u[1] - d[1] * u[0])
        anillos.append([bm.verts.new((x + r * (u[0] * math.cos(2 * math.pi * i / n) + v[0] * math.sin(2 * math.pi * i / n)),
                                      y + r * (u[1] * math.cos(2 * math.pi * i / n) + v[1] * math.sin(2 * math.pi * i / n)),
                                      z + r * (u[2] * math.cos(2 * math.pi * i / n) + v[2] * math.sin(2 * math.pi * i / n))))
                        for i in range(n)])
    for a, b in zip(anillos, anillos[1:]):
        for i in range(n):
            f = bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])); f.material_index = laton

    cx, cy = 0.0, -0.20
    # copa de latón (del brazo a la tulipa)
    torno(bm, [(0.004, 0.075), (0.02, 0.08), (0.032, 0.09), (0.036, 0.10), (0.03, 0.105)], 24, cx, cy, 0.0, laton)
    # tulipa de vidrio opalino: cerrada abajo, abre arriba (12 cm)
    perfil = [(0.0, 0.10), (0.025, 0.101), (0.04, 0.11), (0.05, 0.13), (0.055, 0.16), (0.065, 0.20), (0.072, 0.215)]
    anillos = torno(bm, perfil, 32, cx, cy, 0.0, tulipa)
    # el borde de arriba, con un poco de grueso hacia dentro
    dentro = [bm.verts.new((cx + (0.068) * math.cos(2 * math.pi * i / 32), cy + 0.068 * math.sin(2 * math.pi * i / 32), 0.21))
              for i in range(32)]
    top = anillos[-1]
    for i in range(32):
        f = bm.faces.new((top[i], top[(i + 1) % 32], dentro[(i + 1) % 32], dentro[i])); f.material_index = tulipa

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
    bpy.ops.export_scene.fbx(filepath=os.path.join(SALIDA, "SM_Aplique.fbx"), use_selection=True, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_UNITS", object_types={"MESH"}, use_mesh_modifiers=True,
                             mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y")
    print("APLIQUE ok %d caras" % len(me.polygons))


if __name__ == "__main__":
    main()
