# -*- coding: utf-8 -*-
"""LA EFIGE · La fuente de la glorieta del Grand Hotel Heinrich, con agua (7-XII-2026, a petición del autor).

Sustituye a la «fuente seca» de dos tazas de blender_hotel_v3.py (HOT_Fuente_seca + HOT_Hielo_de_la_fuente): la misma
fuente victoriana de piedra (pilón de 4,5 m, dos tazas, remate), con perfiles de verdad y agua que corre.

  blender -b --python blender_fuente.py -- "<10 Unreal>/Fuentes_3D/Hotel/Fuente"

Escribe tres FBX con el pivote en el centro de la base (z = 0 = suelo de la glorieta), en metros, ejes como el hotel:
  · SM_Fuente_Piedra.fbx  un solo perfil girado (pilón → fuste → taza grande → fuste → taza pequeña → remate).
                          UV0 en metros (U a lo largo del giro, ajustada para que cierre sin costura; V a lo largo del perfil).
  · SM_Fuente_Agua.fbx    las tres láminas quietas (pilón y tazas). UV0 = planta en metros.
  · SM_Fuente_Cae.fbx     el agua que rebosa de cada taza (cortinas que caen en parábola) y el chorro del remate.
                          UV0 en metros (V = metros de caída desde el borde); UV1.y = 0 arriba … 1 abajo (para el desvanecido).
fuente_hotel.py (en el editor) las importa, les pone material y las coloca.
"""
import math
import os
import sys

import bmesh
import bpy

SEG = 72                                   # divisiones del giro
# Perfil (r, z) en metros, con el aire a la DERECHA del sentido de avance (así salen las normales hacia fuera):
# sube por fuera del pilón, entra por el borde, baja por dentro, cruza el fondo, sube por el fuste…
PERFIL = [
    # pilón
    (2.27, 0.00), (2.27, 0.07), (2.23, 0.11), (2.17, 0.14), (2.16, 0.18), (2.16, 0.44), (2.18, 0.47), (2.23, 0.49),
    (2.27, 0.52), (2.28, 0.56), (2.25, 0.59), (2.18, 0.61), (2.06, 0.61), (2.01, 0.58), (1.985, 0.53),
    (1.975, 0.40), (1.965, 0.16), (1.94, 0.13), (1.88, 0.12),
    # basa del fuste
    (0.46, 0.12), (0.46, 0.20), (0.43, 0.23), (0.38, 0.25), (0.37, 0.29), (0.31, 0.33),
    # fuste: jarrón
    (0.24, 0.40), (0.20, 0.50), (0.19, 0.60), (0.21, 0.70), (0.27, 0.80), (0.30, 0.87), (0.28, 0.93), (0.22, 0.99),
    (0.17, 1.05), (0.155, 1.12), (0.20, 1.16), (0.215, 1.19), (0.18, 1.23),
    # taza grande: por debajo, borde, por dentro
    (0.26, 1.27), (0.45, 1.33), (0.66, 1.41), (0.86, 1.49), (1.00, 1.55), (1.07, 1.585), (1.09, 1.62), (1.075, 1.65),
    (1.04, 1.66), (1.00, 1.655), (0.985, 1.63), (0.96, 1.59), (0.80, 1.53), (0.55, 1.48), (0.30, 1.455), (0.16, 1.45),
    # fuste alto
    (0.15, 1.50), (0.12, 1.58), (0.10, 1.68), (0.095, 1.80), (0.12, 1.92), (0.15, 1.98), (0.135, 2.03), (0.10, 2.09),
    (0.085, 2.15), (0.10, 2.21),
    # taza pequeña
    (0.18, 2.25), (0.32, 2.31), (0.46, 2.37), (0.55, 2.42), (0.585, 2.46), (0.575, 2.49), (0.545, 2.50),
    (0.515, 2.49), (0.50, 2.46), (0.40, 2.42), (0.24, 2.395), (0.09, 2.39),
    # remate (piña)
    (0.085, 2.44), (0.105, 2.50), (0.11, 2.56), (0.095, 2.62), (0.06, 2.67), (0.07, 2.70), (0.05, 2.75),
    (0.03, 2.79), (0.018, 2.81),
]
# Láminas de agua quietas: (z, radio) un poco por dentro de la pared, sin tocar el borde.
AGUA = [(0.47, 1.978), (1.605, 0.975), (2.455, 0.505)]
# Rebosaderos: (r del borde, z del borde, z del agua de abajo, velocidad de salida m/s) → parábola de caída libre.
CAIDAS = [(1.095, 1.645, 0.47, 0.42), (0.585, 2.49, 1.605, 0.36)]
CHORRO = (0.016, 2.80, 3.02)                # radio, z de salida, z de arriba
G = 9.81


def _anillo_u(r):
    """U en metros a lo largo del giro, redondeada a metros enteros para que la textura cierre sin costura."""
    return max(1.0, round(2 * math.pi * r))


def girar(bm, perfil, uv, uv2=None, v_de=None):
    """Gira el perfil 360°. v_de(i) da la V de cada punto del perfil (por defecto, metros acumulados)."""
    if v_de is None:
        acum = [0.0]
        for (r0, z0), (r1, z1) in zip(perfil, perfil[1:]):
            acum.append(acum[-1] + math.hypot(r1 - r0, z1 - z0))
        v_de = lambda i: acum[i]
    filas = []
    for r, z in perfil:
        filas.append([bm.verts.new((r * math.cos(2 * math.pi * k / SEG), r * math.sin(2 * math.pi * k / SEG), z)) for k in range(SEG)])
    for i in range(len(perfil) - 1):
        (r0, z0), (r1, z1) = perfil[i], perfil[i + 1]
        if r0 < 1e-4 and r1 < 1e-4:
            continue
        for k in range(SEG):
            k1 = (k + 1) % SEG
            vs = [filas[i][k], filas[i][k1], filas[i + 1][k1], filas[i + 1][k]]
            try:
                f = bm.faces.new(vs)
            except ValueError:
                continue
            # normal esperada: el aire a la derecha del avance (dz, -dr) girada al ángulo de la cara
            a = 2 * math.pi * (k + 0.5) / SEG
            nr, nz = (z1 - z0), -(r1 - r0)
            esperada = (nr * math.cos(a), nr * math.sin(a), nz)
            f.normal_update()
            if sum(p * q for p, q in zip(f.normal, esperada)) < 0:
                f.normal_flip()
            for lp in f.loops:
                ii = 0 if lp.vert in filas[i] else 1
                fila = filas[i + ii]
                kk = fila.index(lp.vert)
                if kk == 0 and (k == SEG - 1):
                    kk = SEG                      # la última columna cierra en U = 1 vuelta
                rr = (r0 + r1) / 2                # la misma escala de U en las dos filas de la cara (si no, se estira)
                lp[uv].uv = (kk / SEG * _anillo_u(rr), v_de(i + ii))
                if uv2 is not None:
                    lp[uv2].uv = (kk / SEG, (i + ii) / (len(perfil) - 1))
    return filas


def disco(bm, z, r, uv):
    """Lámina plana en anillos (para que la luz y las ondas no hagan triángulos largos). UV = planta en metros."""
    anillos = [r * t for t in (0.0, 0.25, 0.5, 0.75, 1.0)]
    centro = bm.verts.new((0, 0, z))
    prev = None
    for ri in anillos[1:]:
        fila = [bm.verts.new((ri * math.cos(2 * math.pi * k / SEG), ri * math.sin(2 * math.pi * k / SEG), z)) for k in range(SEG)]
        for k in range(SEG):
            k1 = (k + 1) % SEG
            vs = [centro, fila[k], fila[k1]] if prev is None else [prev[k], fila[k], fila[k1], prev[k1]]
            f = bm.faces.new(vs)
            f.normal_update()
            if f.normal.z < 0:
                f.normal_flip()
            for lp in f.loops:
                lp[uv].uv = (lp.vert.co.x, lp.vert.co.y)
        prev = fila


def objeto(nombre, bm, material):
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    me.materials.append(bpy.data.materials.get(material) or bpy.data.materials.new(material))
    ob = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(ob)
    return ob


def exportar(ob, carpeta, suave_por_angulo=None):
    bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    if suave_por_angulo is None:
        bpy.ops.object.shade_smooth()
    else:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(suave_por_angulo))
    bpy.ops.export_scene.fbx(filepath=os.path.join(carpeta, ob.name + ".fbx"), use_selection=True, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_UNITS", object_types={"MESH"}, use_mesh_modifiers=True,
                             mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y")


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"; bpy.context.scene.unit_settings.scale_length = 1.0

    # piedra
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
    girar(bm, PERFIL, uv)
    bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if v.co.length < 1e-3], dist=1e-4)
    exportar(objeto("SM_Fuente_Piedra", bm, "Piedra"), carpeta, suave_por_angulo=38)

    # agua quieta
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
    for z, r in AGUA:
        disco(bm, z, r, uv)
    exportar(objeto("SM_Fuente_Agua", bm, "Agua"), carpeta)

    # agua que cae: cortinas en parábola y el chorro
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); uv2 = bm.loops.layers.uv.new("Desvanecido")
    for r0, z0, z1, vel in CAIDAS:
        n = 14
        perfil = []
        for i in range(n + 1):
            d = (z0 - z1) * (i / n) ** 1.3            # más filas arriba, donde se curva
            t = math.sqrt(2 * d / G)
            perfil.append((r0 + vel * t, z0 - d))
        # el aire está fuera y dentro: la cara mira hacia fuera (bajar con r creciente → derecha = fuera)
        girar(bm, perfil, uv, uv2, v_de=lambda i, p=perfil: z0 - p[i][1])
    rc, zc0, zc1 = CHORRO
    perfil = [(rc, zc0 + (zc1 - zc0) * i / 6) for i in range(7)] + [(0.0, zc1 + 0.01)]
    girar(bm, perfil, uv, uv2, v_de=lambda i, p=perfil: zc1 - p[i][1])
    bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if math.hypot(v.co.x, v.co.y) < 1e-4], dist=1e-4)
    exportar(objeto("SM_Fuente_Cae", bm, "Agua_cae"), carpeta)
    print("FUENTE exportada en", carpeta)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    main(argv[0] if argv else os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Fuentes_3D", "Hotel", "Fuente")))
