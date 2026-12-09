# -*- coding: utf-8 -*-
"""LA EFIGE · La puerta-ventana del balcón de la 106 (8-XII-2026).

  blender -b --python blender_balcon_106.py   → Fuentes_3D/Hotel/Balcon_106/SM_Balcon106_cerco.fbx y SM_Balcon106_hoja.fbx

La biblia: sobre el mirador del salón de música, «el balcón de la 106 (puerta-ventana de dos hojas)». En el modelo era
una sola pieza fija (SM_Hotel_Ventana_16: 1,408 × 2,384 m, 14 cm de fondo). Se parte en:
  · SM_Balcon106_cerco (fijo): jambas, cabecero, umbral, el travesaño a 1,83 m y el montante de arriba con su
    vidrio y su parteluz. Mismo sistema que Ventana_16 (se coloca con su transform): x a lo ancho (−0,704…0,704),
    y a lo hondo (+y = dentro de la 106), z desde el umbral.
  · SM_Balcon106_hoja (una hoja; la otra es la misma en espejo): 0,657 × 1,795 m, 6 cm de grueso; montante de
    bisagra de 6 cm, de encuentro de 3,5 cm, peinazo abajo, a 0,90 (como el de la pieza vieja) y arriba; dos vidrios.
    Origen en la BISAGRA, abajo, en la cara de dentro; la hoja va por +x y su grueso por −y (convención de
    BP_Puerta_Hotel: la gira balcon_106.py).
Materiales: Pintura (→ MI_Hotel_HOT_Pintura_verde_oscuro) y Vidrio (→ MI_Hotel_HOT_Vidrio). UV en metros.
"""
import os

import bmesh
import bpy

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.normpath(os.path.join(AQUI, "..", "..", "Fuentes_3D", "Hotel", "Balcon_106"))
ANCHO, ALTO = 0.704, 2.384         # medio ancho y alto del cerco (los de Ventana_16)
CERCO = 0.044                      # jambas del cerco (la hoja empieza en ±0,66)
TRAV = (1.83, 1.91)                # travesaño: debajo, las hojas; encima, el montante fijo
HOJA_L, HOJA_Z = 0.657, (0.032, 1.827)
HOJA_T = 0.06


def _mat(me, nombre):
    m = bpy.data.materials.get(nombre) or bpy.data.materials.new(nombre)
    if nombre not in [x.name for x in me.materials]:
        me.materials.append(m)
    return me.materials.find(nombre)


def caja(bm, uv, x0, x1, y0, y1, z0, z1, mat):
    v = [bm.verts.new((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    for idx in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        f = bm.faces.new([v[i] for i in idx]); f.material_index = mat; f.normal_update(); n = f.normal
        for l in f.loops:
            x, y, z = l.vert.co
            l[uv].uv = (y, z) if abs(n.x) > 0.5 else ((x, y) if abs(n.z) > 0.5 else (x, z))


def vidrio(bm, uv, x0, x1, y, z0, z1, mat):
    v = [bm.verts.new(p) for p in ((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1))]
    f = bm.faces.new(v); f.material_index = mat
    for l in f.loops:
        l[uv].uv = (l.vert.co.x, l.vert.co.z)


def pieza(nombre, hacer):
    me = bpy.data.meshes.new(nombre); ob = bpy.data.objects.new(nombre, me)
    bpy.context.scene.collection.objects.link(ob)
    pin, vid = _mat(me, "Pintura"), _mat(me, "Vidrio")
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
    hacer(bm, uv, pin, vid)
    bm.to_mesh(me); bm.free()
    bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(SALIDA, nombre + ".fbx"), use_selection=True, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_UNITS", object_types={"MESH"}, mesh_smooth_type="FACE",
                             add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y")
    print("BALCON106 %s %d caras" % (nombre, len(me.polygons)))


def cerco(bm, uv, pin, vid):
    a, i = ANCHO, ANCHO - CERCO
    caja(bm, uv, -a, -i, -0.07, 0.07, 0.0, ALTO, pin)                 # jambas
    caja(bm, uv, i, a, -0.07, 0.07, 0.0, ALTO, pin)
    caja(bm, uv, -i, i, -0.07, 0.07, 2.30, ALTO, pin)                 # cabecero
    caja(bm, uv, -i, i, -0.07, 0.07, 0.0, 0.03, pin)                  # umbral
    caja(bm, uv, -i, i, -0.07, 0.07, TRAV[0], TRAV[1], pin)           # travesaño
    caja(bm, uv, -0.03, 0.03, -0.04, 0.05, TRAV[1], 2.30, pin)        # parteluz del montante
    vidrio(bm, uv, -i, i, 0.02, TRAV[1], 2.30, vid)                   # vidrio del montante


def hoja(bm, uv, pin, vid):
    L, (z0, z1), t = HOJA_L, HOJA_Z, HOJA_T
    caja(bm, uv, 0.0, 0.06, -t, 0.0, z0, z1, pin)                     # montante de bisagra
    caja(bm, uv, L - 0.035, L, -t, 0.0, z0, z1, pin)                  # montante de encuentro
    for a, b in ((z0, 0.13), (0.90, 0.97), (1.76, z1)):               # peinazos
        caja(bm, uv, 0.06, L - 0.035, -t, 0.0, a, b, pin)
    for a, b in ((0.13, 0.90), (0.97, 1.76)):                         # vidrios, en el centro del grueso
        vidrio(bm, uv, 0.06, L - 0.035, -t / 2, a, b, vid)


def main():
    os.makedirs(SALIDA, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    pieza("SM_Balcon106_cerco", cerco)
    pieza("SM_Balcon106_hoja", hoja)


main()
