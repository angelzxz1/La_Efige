# -*- coding: utf-8 -*-
"""LA EFIGE · La ventana rota de la 102 (P9) del Grand Hotel Heinrich (8-XII-2026).

  blender -b --python blender_ventana_rota.py        → Fuentes_3D/Hotel/Ventana_rota/SM_Vidrio_roto_102.fbx

La ventana de la 102 da al este (plano v3: VENT P1, sala P9, 1,00 × 1,10 m, a 0,85 del suelo). De ahí sale la corriente
que mueve la puerta de la 105 (guion 6.x, susto 27). En el modelo era sólo la carpintería (SM_Hotel_Ventana_19), sin
cristal, y se leía como una ventana vacía. Ésta es la rotura, en el MISMO sistema que esa pieza (así se coloca con su
transform): ancho en Y (−0,5…0,5), fondo en X (+X = fuera), Z arriba desde el alféizar; vidrio en x = −0,01.

  · Arriba a la izquierda (vista desde fuera): sólo quedan dientes de vidrio en el marco.
  · Arriba a la derecha: entera (sucia, como las demás): la rotura se lee mejor al lado de un cristal sano.
  · Abajo a la izquierda: un trozo grande colgando de la esquina de abajo y un diente arriba.
  · Abajo a la derecha: vacía del todo. Por ahí entra el aire.
  · Dentro: los cristales en el suelo de la 102 (cayeron hacia dentro: la rompieron desde fuera) y unos pocos en el
    travesaño de abajo.
Un solo material, Vidrio (→ MI_Hotel_HOT_Vidrio, de dos caras). ventana_rota_hotel.py lo importa y lo coloca.
"""
import math
import os
import random

import bmesh
import bpy

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.normpath(os.path.join(AQUI, "..", "..", "Fuentes_3D", "Hotel", "Ventana_rota"))
X_VIDRIO = -0.01                 # plano del vidrio (entre los −0,05 y +0,03 del parteluz)
METIDO = 0.012                   # cuánto entra el vidrio en el marco (que no se vea el canto)
SUELO = -0.835                   # el suelo de la 102 desde el alféizar (la tarima está a +1 cm del forjado)
# hojas (y0, y1, z0, z1), vista desde fuera: y crece hacia la derecha
HOJAS = {"arr_izq": (-0.43, -0.025, 0.585, 1.03), "arr_der": (0.025, 0.43, 0.585, 1.03),
         "abj_izq": (-0.43, -0.025, 0.07, 0.515), "abj_der": (0.025, 0.43, 0.07, 0.515)}


def borde(y0, y1, z0, z1, n):
    """n puntos por el perímetro de la hoja (ensanchada METIDO), en el sentido de las agujas, desde abajo a la izquierda."""
    y0, y1, z0, z1 = y0 - METIDO, y1 + METIDO, z0 - METIDO, z1 + METIDO
    lados = [((y0, z0), (y0, z1)), ((y0, z1), (y1, z1)), ((y1, z1), (y1, z0)), ((y1, z0), (y0, z0))]
    largo = [math.dist(a, b) for a, b in lados]; total = sum(largo)
    pts = []
    for i in range(n):
        s = total * i / n
        for (a, b), l in zip(lados, largo):
            if s <= l:
                t = s / l; pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)); break
            s -= l
    return pts


def dientes(bm, mat, hoja, queda, rnd, n=48):
    """Vidrio que queda pegado al marco: un anillo entre el borde y un agujero de dientes. queda(ángulo) → fracción
    (0 = nada, 1 = hasta el centro) que sobrevive en esa dirección."""
    y0, y1, z0, z1 = hoja
    cy, cz = (y0 + y1) / 2, (z0 + z1) / 2
    fuera = borde(y0, y1, z0, z1, n)
    dentro = []
    for i, (y, z) in enumerate(fuera):
        ang = math.atan2(z - cz, y - cy)
        f = max(0.0, min(0.97, queda(ang) + rnd.uniform(-0.08, 0.08)))
        if i % 2:                                     # dientes: uno sí, uno no, más hondo
            f = max(0.0, f - rnd.uniform(0.05, 0.25))
        f = max(f, METIDO * 1.2 / max(1e-3, math.dist((y, z), (cy, cz))))   # siempre algo dentro del marco
        dentro.append((y + (cy - y) * f, z + (cz - z) * f))
    vf = [bm.verts.new((X_VIDRIO, y, z)) for y, z in fuera]
    vd = [bm.verts.new((X_VIDRIO + rnd.uniform(-0.002, 0.002), y, z)) for y, z in dentro]
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((vf[i], vf[j], vd[j], vd[i])); f.material_index = mat


def entera(bm, mat, hoja):
    y0, y1, z0, z1 = hoja
    v = [bm.verts.new((X_VIDRIO, y, z)) for y, z in ((y0 - METIDO, z0 - METIDO), (y1 + METIDO, z0 - METIDO),
                                                     (y1 + METIDO, z1 + METIDO), (y0 - METIDO, z1 + METIDO))]
    bm.faces.new(v).material_index = mat


def trozo(bm, mat, centro, tam, rnd, normal="Z", lados=None):
    """Un cristal suelto: polígono irregular de 3–5 lados, plano (en el suelo, normal Z) con algo de inclinación."""
    lados = lados or rnd.choice((3, 3, 4, 4, 5))
    a0 = rnd.uniform(0, 2 * math.pi)
    angs = sorted(a0 + 2 * math.pi * i / lados + rnd.uniform(-0.4, 0.4) for i in range(lados))
    inc_y, inc_x = rnd.uniform(-0.12, 0.12), rnd.uniform(-0.12, 0.12)    # (el cristal pisa sobre otro, o sobre la astilla)
    vs = []
    for a in angs:
        r = tam * rnd.uniform(0.45, 1.0)
        dx, dy = r * math.cos(a), r * math.sin(a)
        vs.append(bm.verts.new((centro[0] + dx, centro[1] + dy, centro[2] + max(0.0, dx * inc_x + dy * inc_y) + 0.001)))
    bm.faces.new(vs).material_index = mat


def main():
    os.makedirs(SALIDA, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new("SM_Vidrio_roto_102"); ob = bpy.data.objects.new("SM_Vidrio_roto_102", me)
    bpy.context.scene.collection.objects.link(ob)
    m = bpy.data.materials.new("Vidrio"); me.materials.append(m)
    rnd = random.Random(102)
    bm = bmesh.new()

    # arriba izquierda: dientes por todo el marco, más largos abajo a la derecha (por donde se apoyaba)
    dientes(bm, 0, HOJAS["arr_izq"], lambda a: 0.22 + 0.18 * max(0.0, math.cos(a + math.pi / 4)), rnd)
    entera(bm, 0, HOJAS["arr_der"])
    # abajo izquierda: el trozo grande cuelga de la esquina de abajo a la izquierda (ángulo −135°) y un diente arriba
    dientes(bm, 0, HOJAS["abj_izq"],
            lambda a: 0.12 + 0.75 * max(0.0, math.cos(a + 3 * math.pi / 4)) ** 2 + 0.25 * max(0.0, math.sin(a)) ** 8, rnd)
    # abajo derecha: nada, sólo un par de astillas metidas en el junquillo
    dientes(bm, 0, HOJAS["abj_der"], lambda a: 0.0, rnd, n=24)

    # en el travesaño de abajo (z 0,07, x −0,07…0,03), por dentro
    for _ in range(6):
        trozo(bm, 0, (rnd.uniform(-0.06, -0.01), rnd.uniform(-0.40, 0.40), 0.07), rnd.uniform(0.008, 0.02), rnd)
    # en el suelo de la 102: un abanico hacia dentro (−X) delante de la ventana, más denso cerca del muro
    for _ in range(70):
        d = 0.03 + abs(rnd.gauss(0, 0.45))                   # distancia a la cara de dentro del muro (x −0,27)
        y = rnd.gauss(0.0, 0.32 + 0.15 * d)
        tam = rnd.uniform(0.006, 0.035) if rnd.random() < 0.85 else rnd.uniform(0.04, 0.09)
        trozo(bm, 0, (-0.27 - d, y, SUELO), tam, rnd)

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(me); bm.free()
    bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(SALIDA, "SM_Vidrio_roto_102.fbx"), use_selection=True, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_UNITS", object_types={"MESH"}, use_mesh_modifiers=True,
                             mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y")
    print("VIDRIO_ROTO ok %d caras" % len(me.polygons))


main()
