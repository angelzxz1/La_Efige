# -*- coding: utf-8 -*-
"""LA EFIGE · Rodapiés de las salas del Grand Hotel Heinrich (8-XII-2026).

  blender -b --python blender_rodapies.py      → Fuentes_3D/Hotel/Marcos/SM_Rodapie_PB.fbx y SM_Rodapie_P1.fbx

Lee los muros de la planta baja y la primera (Piezas/Estructura/SM_Hotel_{PB,P1}_Muros.fbx) y, en cada cara vertical
de pared interior (materiales INT_Pared_*) que llega al suelo, pone un rodapié de madera a lo largo de su borde de
abajo: 17 cm de alto y 1,8 cm de vuelo, con un junquillo de 2,5 cm encima. Cada tramo se alarga 1,8 cm por los dos
extremos para que las esquinas salientes queden cerradas. Se saltan los bordes de 55 cm o menos (las mochetas de las
puertas y de los arcos, que ya llevan marco) y los trozos sin muro encima (con_muro: bajo una puerta-ventana). El sótano es de piedra y no lleva rodapié.
Misma referencia que la malla de muros: marcos_hotel.py lo coloca con la transformación de PB_Muros / P1_Muros.
"""
import os

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

AQUI = os.path.dirname(os.path.abspath(__file__))
HOTEL = os.path.normpath(os.path.join(AQUI, "..", "..", "Fuentes_3D", "Hotel"))
ALTO, VUELO, JUNQ_ALTO, JUNQ_VUELO, MIN_TRAMO = 0.17, 0.018, 0.025, 0.011, 0.55
PASO, PRUEBA_Z = 0.05, 0.10   # se mira cada 5 cm si hay muro a 10 cm del suelo: bajo una puerta-ventana (la del
                              # balcón de la 106) la cara sigue por debajo (umbral de 2 cm) pero no hay muro


def caja(bm, uv, a, b, n, z0, z1, d0, d1):
    """Prisma a lo largo de a→b (horizontal), de d0 a d1 por la normal n y de z0 a z1."""
    eje = (b - a).normalized()
    pts = []
    for p in (a, b):
        for d in (d0, d1):
            for z in (z0, z1):
                pts.append(bm.verts.new((p.x + n.x * d, p.y + n.y * d, z)))
    largo = (b - a).length
    for idx in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        f = bm.faces.new([pts[i] for i in idx])
        for l in f.loops:
            co = Vector(l.vert.co)
            s = (co - a).dot(eje)
            l[uv].uv = (co.z + (co - a).dot(n), s)                    # V a lo largo: la veta sigue el rodapié
    return largo


def con_muro(arbol, a, b, n):
    """Trozos de a→b (a ras de suelo) delante de los que hay muro a PRUEBA_Z: desde 5 cm dentro de la sala, un rayo
    contra la cara (−n) de 8 cm. Las coordenadas son las del objeto importado (matrix_world: la del FBX)."""
    largo = (b - a).length; pasos = max(1, int(largo / PASO))
    hay = []
    for i in range(pasos + 1):
        p = a + (b - a) * ((i + 0.5) / (pasos + 1)) + n * 0.05; p.z = PRUEBA_Z   # (en el centro de cada trozo)
        hay.append(arbol.ray_cast(MI @ p, (MI.to_3x3() @ -n).normalized(), 0.08)[0] is not None)
    trozos, ini = [], None
    for i, h in enumerate(hay + [False]):
        if h and ini is None:
            ini = i
        elif not h and ini is not None:
            fin = i - 1
            ta = 0.0 if ini == 0 else ini / (pasos + 1)
            tb = 1.0 if fin == pasos else (fin + 1) / (pasos + 1)
            trozos.append((a + (b - a) * ta, a + (b - a) * tb)); ini = None
    return trozos


def rodapie(nombre_muros, salida):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(HOTEL, "Piezas", "Estructura", nombre_muros + ".fbx"), axis_forward="-Z", axis_up="Y")
    ob = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
    me, mw = ob.data, ob.matrix_world
    global MI; MI = mw.inverted()
    nuevo = bpy.data.meshes.new(salida); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
    total, tramos = 0.0, 0
    dg = bpy.context.evaluated_depsgraph_get(); arbol = BVHTree.FromObject(ob, dg)    # (en el sistema de la malla)
    for p in me.polygons:
        mat = me.materials[p.material_index].name if me.materials else ""
        if not mat.startswith("INT_Pared") or abs(p.normal.z) > 0.1:
            continue
        n = (mw.to_3x3() @ p.normal); n.z = 0; n.normalize()
        vs = [mw @ me.vertices[i].co for i in p.vertices]
        for i in range(len(vs)):
            a, b = vs[i], vs[(i + 1) % len(vs)]
            if abs(a.z) > 0.01 or abs(b.z) > 0.01:
                continue
            a2, b2 = Vector((a.x, a.y, 0)), Vector((b.x, b.y, 0))
            if (b2 - a2).length <= MIN_TRAMO:
                continue
            for a3, b3 in con_muro(arbol, a2, b2, n):
                if (b3 - a3).length <= MIN_TRAMO:
                    continue
                e = (b3 - a3).normalized() * VUELO
                a3, b3 = a3 - e, b3 + e
                total += caja(bm, uv, a3, b3, n, 0.0, ALTO, 0.0, VUELO)
                caja(bm, uv, a3 + e * (1 - JUNQ_VUELO / VUELO), b3 - e * (1 - JUNQ_VUELO / VUELO), n, ALTO, ALTO + JUNQ_ALTO, 0.0, JUNQ_VUELO)
                tramos += 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(nuevo); bm.free()
    nuevo.materials.append(bpy.data.materials.new("Rodapie"))
    o = bpy.data.objects.new(salida, nuevo); bpy.context.scene.collection.objects.link(o)
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=os.path.join(HOTEL, "Marcos", salida + ".fbx"), use_selection=True, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_UNITS", object_types={"MESH"}, mesh_smooth_type="FACE",
                             add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y")
    print("RODAPIE %s: %d tramos, %.1f m" % (salida, tramos, total))


if __name__ == "__main__":
    rodapie("SM_Hotel_PB_Muros", "SM_Rodapie_PB")
    rodapie("SM_Hotel_P1_Muros", "SM_Rodapie_P1")
