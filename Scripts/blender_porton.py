# -*- coding: utf-8 -*-
"""LA EFIGE · Una hoja del portón de la verja del Grand Hotel Heinrich (8-XII-2026).

El autor (8-XII): el portón está entreabierto y oxidado. Una hoja cerrada; la otra abierta hacia dentro y atascada en la
grava. Las dos son esta misma malla (porton_hotel.py las coloca).

  blender -b --python blender_porton.py -- "<10 Unreal>/Fuentes_3D/Hotel/Porton"

Escribe SM_Porton_hoja.fbx, en metros:
  · pivote en el gozne, abajo (x = 0, z = 0 = canto de abajo de la hoja); la hoja va a lo largo de +X hasta ANCHO;
    el grueso, centrado en y = 0 (simétrica: da igual que el FBX invierta la Y).
  · Hierro forjado victoriano, del mismo aire que la verja (barrotes redondos con lanza): larguero del gozne con bola,
    larguero de cierre, travesaños abajo, a media altura y arriba; el de arriba es un arco que sube hacia el centro del
    portón (las dos hojas juntas forman el arco); entre los dos arcos, una fila de anillas; abajo, barrotes cortos
    intercalados («de perros»). Gozne: dos pernios hacia el pilar.
  · UV0 en metros, proyección por caras (la textura de hierro oxidado se repite cada metro).
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

ANCHO = 1.89            # m (hueco entre pilares 3,80 m: dos hojas y 2 cm de holgura)
ALTO_GOZNE = 1.95       # alto del travesaño de arriba junto al gozne
SUBE = 0.40             # cuánto sube el arco hasta el centro del portón
PASO = 0.125            # distancia entre barrotes
R_BARROTE = 0.009
LANZA = 0.11            # largo de la lanza sobre el arco
G = 0.028               # grueso de la hoja (travesaños y largueros)


def arco(x):
    return ALTO_GOZNE + SUBE * math.sin(0.5 * math.pi * min(max(x / ANCHO, 0.0), 1.0))


def caja(bm, centro, tam, giro_y=0.0):
    """Caja de tamaño tam (x, y, z) en centro, girada giro_y radianes alrededor de Y (para los tramos del arco)."""
    m = Matrix.Translation(Vector(centro)) @ Matrix.Rotation(giro_y, 4, "Y") @ Matrix.Diagonal((*tam, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)


def cilindro(bm, base, largo, r1, r2=None, lados=8, eje="Z"):
    r2 = r1 if r2 is None else r2
    rot = {"Z": Matrix.Identity(4), "X": Matrix.Rotation(math.pi / 2, 4, "Y"), "Y": Matrix.Rotation(-math.pi / 2, 4, "X")}[eje]
    d = {"Z": Vector((0, 0, 1)), "X": Vector((1, 0, 0)), "Y": Vector((0, 1, 0))}[eje]
    m = Matrix.Translation(Vector(base) + d * largo / 2) @ rot
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=lados, radius1=r1, radius2=r2, depth=largo, matrix=m)


def bola(bm, centro, r):
    bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=r, matrix=Matrix.Translation(Vector(centro)))


def anilla(bm, centro, r, grueso=0.008, tramos=12):
    """Anilla en el plano XZ hecha de tramos rectos."""
    for k in range(tramos):
        a0, a1 = 2 * math.pi * k / tramos, 2 * math.pi * (k + 1) / tramos
        p0 = Vector((centro[0] + r * math.cos(a0), 0, centro[2] + r * math.sin(a0)))
        p1 = Vector((centro[0] + r * math.cos(a1), 0, centro[2] + r * math.sin(a1)))
        mid, v = (p0 + p1) / 2, p1 - p0
        caja(bm, mid, (v.length + grueso * 0.6, grueso, grueso), giro_y=-math.atan2(v.z, v.x))


def travesano_arco(bm, z_off, alto, tramos=24):
    """Travesaño que sigue el arco, desplazado z_off (negativo: por debajo)."""
    for k in range(tramos):
        x0, x1 = ANCHO * k / tramos, ANCHO * (k + 1) / tramos
        p0, p1 = Vector((x0, 0, arco(x0) + z_off)), Vector((x1, 0, arco(x1) + z_off))
        mid, v = (p0 + p1) / 2, p1 - p0
        caja(bm, mid, (v.length + 0.004, G, alto), giro_y=-math.atan2(v.z, v.x))


def construir(bm):
    # largueros
    caja(bm, (0.025, 0, (0.0 + arco(0) + 0.08) / 2), (0.05, G + 0.012, arco(0) + 0.08))
    bola(bm, (0.025, 0, arco(0) + 0.08 + 0.035), 0.04)
    cilindro(bm, (0.025, 0, arco(0) + 0.08), 0.012, 0.012)
    caja(bm, (ANCHO - 0.02, 0, (arco(ANCHO) + 0.05) / 2), (0.04, G, arco(ANCHO) + 0.05))
    # travesaños rectos
    for z0, z1 in ((0.0, 0.06), (0.30, 0.34), (0.98, 1.02)):
        caja(bm, (ANCHO / 2, 0, (z0 + z1) / 2), (ANCHO, G, z1 - z0))
    # arcos de arriba y anillas entre ellos
    travesano_arco(bm, 0.0, 0.045)
    travesano_arco(bm, -0.17, 0.035)
    n = int((ANCHO - 0.10) / PASO)
    xs = [0.05 + (ANCHO - 0.10) * (i + 0.5) / n for i in range(n)]
    for x in xs:
        top = arco(x)
        cilindro(bm, (x, 0, 0.06), top - 0.06, R_BARROTE)                       # barrote
        cilindro(bm, (x, 0, top + 0.02), 0.025, R_BARROTE * 1.8, lados=8)       # collarín
        cilindro(bm, (x, 0, top + 0.045), LANZA * 0.25, 0.006, 0.022, lados=4)  # lanza: se abre…
        cilindro(bm, (x, 0, top + 0.045 + LANZA * 0.25), LANZA * 0.75, 0.022, 0.0, lados=4)  # …y acaba en punta
    for a, b in zip(xs[:-1], xs[1:]):
        xm = (a + b) / 2
        anilla(bm, (xm, 0, arco(xm) - 0.085), 0.052)
        cilindro(bm, (xm, 0, 0.06), 0.24, R_BARROTE * 0.85)                     # barrote «de perros»
    # pernios del gozne, hacia el pilar
    for z in (0.22, arco(0) - 0.25):
        cilindro(bm, (-0.06, 0, z), 0.085, 0.018, eje="X")
        cilindro(bm, (-0.06, 0, z - 0.03), 0.09, 0.011)


def uv_por_caras(bm, uv):
    for f in bm.faces:
        n = f.normal
        a = max(range(3), key=lambda i: abs(n[i]))
        for lp in f.loops:
            c = lp.vert.co
            lp[uv].uv = (c.y, c.z) if a == 0 else ((c.x, c.z) if a == 1 else (c.x, c.y))


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"; bpy.context.scene.unit_settings.scale_length = 1.0
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
    construir(bm)
    bm.normal_update()
    uv_por_caras(bm, uv)
    me = bpy.data.meshes.new("SM_Porton_hoja"); bm.to_mesh(me); bm.free()
    me.materials.append(bpy.data.materials.new("Hierro"))
    ob = bpy.data.objects.new("SM_Porton_hoja", me); bpy.context.scene.collection.objects.link(ob)
    bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
    bpy.ops.export_scene.fbx(filepath=os.path.join(carpeta, "SM_Porton_hoja.fbx"), use_selection=True, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_UNITS", object_types={"MESH"}, use_mesh_modifiers=True,
                             mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y")
    print("PORTON: %d triángulos" % sum(len(p.vertices) - 2 for p in me.polygons))


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    main(args[0] if args else os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..",
                                                            "Fuentes_3D", "Hotel", "Porton")))
