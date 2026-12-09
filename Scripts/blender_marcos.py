# -*- coding: utf-8 -*-
"""LA EFIGE · Marcos de puerta y el tabique de la puerta de servicio del Grand Hotel Heinrich (8-XII-2026).

  blender -b --python blender_marcos.py     (después de  marcos_hotel.py medir)

Lee Fuentes_3D/Hotel/Marcos/marcos.json y puertas.json y escribe en Fuentes_3D/Hotel/Marcos:
  · SM_Marco_<alto cm>_<grueso cm>.fbx — uno por medida. Origen en la bisagra de la hoja (como BP_Puerta_Hotel):
    el hueco va de x = 0 a x = 1 m, el muro está centrado en y, z hacia arriba. Chambrana por las dos caras (jambas de
    10 cm × 2,2 cm, dintel, cornisa de 4 cm y plintos de 20 cm) y forro de 8 mm en el hueco. Material «Marco».
  · SM_Tabique_servicio.fbx — el muro que falta en la puerta de servicio bajo la escalera principal (geo_v3: la puerta
    sólo tiene dos machones de 14,1–14,55 y 15,55–15,9). Encima de la puerta hasta el forjado, y el lado este del hueco
    de la bajada al sótano (x 15,8–15,9), escalonado bajo los peldaños del 2.º tramo y bajo la meseta. Origen en la
    bisagra de la puerta de servicio (x 14,55; y 25,33 del plano v3). Material «Pared».
UV en metros por caras (la veta de la madera a lo largo de cada pieza).
"""
import json
import os

import bmesh
import bpy

AQUI = os.path.dirname(os.path.abspath(__file__))
HOTEL = os.path.normpath(os.path.join(AQUI, "..", "..", "Fuentes_3D", "Hotel"))
DIR = os.path.join(HOTEL, "Marcos")
ANCHO = 1.0
FORRO, JAMBA, SALE = 0.008, 0.10, 0.022
CORNISA, CORNISA_SALE, PLINTO, PLINTO_SALE = 0.04, 0.035, 0.20, 0.03


def cajas_a_malla(nombre, cajas, material):
    """cajas: (x0, x1, y0, y1, z0, z1, veta) con veta 'z' (vertical) o 'x' (horizontal)."""
    me = bpy.data.meshes.new(nombre); bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    for x0, x1, y0, y1, z0, z1, veta in cajas:
        v = [bm.verts.new((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        for idx in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            f = bm.faces.new([v[i] for i in idx])
            f.normal_update()
            n = f.normal
            for l in f.loops:
                x, y, z = l.vert.co
                if abs(n.z) > 0.5:
                    a, b = (y, x) if veta == "x" else (x, y)
                elif abs(n.x) > 0.5:
                    a, b = (y, z) if veta == "z" else (z, y)
                else:
                    a, b = (x, z) if veta == "z" else (z, x)
                l[uv].uv = (a, b)                      # V = a lo largo de la pieza
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(ob)
    me.materials.append(bpy.data.materials.get(material) or bpy.data.materials.new(material))
    return ob


def marco(alto, grueso, ancho=ANCHO, nombre=None):
    W, H, T = ancho, alto, grueso
    c = [(0, FORRO, -T / 2, T / 2, 0, H, "z"), (W - FORRO, W, -T / 2, T / 2, 0, H, "z"),
         (0, W, -T / 2, T / 2, H - FORRO, H, "x")]
    for s in (1, -1):
        y0, y1 = sorted((s * T / 2, s * (T / 2 + SALE)))
        yc0, yc1 = sorted((s * T / 2, s * (T / 2 + CORNISA_SALE)))
        yp0, yp1 = sorted((s * T / 2, s * (T / 2 + PLINTO_SALE)))
        c += [(-JAMBA, 0, y0, y1, PLINTO, H + JAMBA, "z"), (W, W + JAMBA, y0, y1, PLINTO, H + JAMBA, "z"),
              (0, W, y0, y1, H, H + JAMBA, "x"),
              (-JAMBA - 0.025, W + JAMBA + 0.025, yc0, yc1, H + JAMBA, H + JAMBA + CORNISA, "x"),
              (-JAMBA - 0.01, 0, yp0, yp1, 0, PLINTO, "z"), (W, W + JAMBA + 0.01, yp0, yp1, 0, PLINTO, "z")]
    return cajas_a_malla(nombre or "SM_Marco_%d_%d" % (round(H * 100), round(T * 100)), c, "Marco")


def tabique():
    """En coordenadas del plano v3 (x este, y sur) y se pasa al marco de la bisagra: (x − 14,55, −(y − 25,33), z)."""
    X0, Y0 = 14.55, 25.33
    v3 = [(14.1, 15.9, 25.28, 25.38, 2.0, 3.25)]                      # sobre la puerta, hasta el forjado
    r, t = 0.175, 0.28
    for j in range(9):                                                 # bajo cada peldaño del 2.º tramo
        y = 27.9 - (j + 1) * t; top = 1.75 + (j + 1) * r
        v3.append((15.8, 15.9, y, y + t + 0.002, -0.3, top - 0.35))
    v3.append((15.8, 15.9, 25.38, 25.42, -0.3, 3.25))                  # el canto contra el muro de la puerta
    v3.append((15.8, 15.9, 27.9, 29.7, -0.3, 1.45))                    # bajo la meseta
    cajas = [(x0 - X0, x1 - X0, -(y1 - Y0), -(y0 - Y0), z0, z1, "z") for x0, x1, y0, y1, z0, z1 in v3]
    return cajas_a_malla("SM_Tabique_servicio", cajas, "Pared")


def ventanal():
    """El ventanal del rellano (VENTANAL del plano v3; P1 «se asoma al ventanal»): hueco de 3,40 × 3,70 m medido en el
    nivel (Y 550–890, Z 1720–2090, cara del muro en X 23250; la carpintería llega a X 23234). Por dentro era ladrillo
    visto. Forro en el derrame, repisa de madera (sale 5 cm), faldón bajo ella y chambrana con cornisa como las puertas.
    Origen: abajo en el centro del hueco, en la cara del muro; Blender x = hacia la sala (X de Unreal), y = a lo ancho."""
    D, M, H = 0.14, 1.70, 3.70                       # fondo del derrame, medio ancho, alto
    c = [(-D, 0, -M, -M + 0.02, 0.03, H - 0.02, "z"), (-D, 0, M - 0.02, M, 0.03, H - 0.02, "z"),   # forro: jambas
         (-D, 0, -M, M, H - 0.02, H, "x"),                                                         # forro: dintel
         (-D, 0.05, -M - 0.06, M + 0.06, 0.0, 0.03, "z"),                                          # repisa
         (0, 0.02, -M, M, -0.12, 0.0, "x"),                                                        # faldón
         (0, SALE, -M - JAMBA, -M, 0.03, H + JAMBA, "z"), (0, SALE, M, M + JAMBA, 0.03, H + JAMBA, "z"),
         (0, SALE, -M, M, H, H + JAMBA, "x"),
         (0, CORNISA_SALE, -M - JAMBA - 0.04, M + JAMBA + 0.04, H + JAMBA, H + JAMBA + CORNISA, "x")]
    return cajas_a_malla("SM_Ventanal_rellano", c, "Marco")


def exportar(ob):
    bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(DIR, ob.name + ".fbx"), use_selection=True, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_UNITS", object_types={"MESH"}, mesh_smooth_type="FACE",
                             add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y")


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    altos = {p["id"]: (2.1 if p["malla"] == "SM_Puerta_tapiada" else int(p["malla"].rsplit("_", 1)[1]) / 100.0)
             for p in json.load(open(os.path.join(HOTEL, "puertas.json"), encoding="utf-8")) if p["malla"].startswith("SM_Puerta_hoja") or p["malla"] == "SM_Puerta_tapiada"}
    medidas = json.load(open(os.path.join(DIR, "marcos.json"), encoding="utf-8"))
    hechos = set()
    for m in medidas:
        if m.get("estado") == "arco":                   # vanos sin hoja: mismo marco, a su ancho y alto
            if m["cara_mas"] is None or m["cara_menos"] is None:
                continue
            w, h, t = m["ancho"] / 100.0, m["alto_plano"] / 100.0, round((m["cara_mas"] + m["cara_menos"]) / 100.0, 2)
            n = "SM_Arco_%d_%d_%d" % (round(w * 100), round(h * 100), round(t * 100))
            if n not in hechos:
                hechos.add(n); exportar(marco(h, t, w, n))
            continue
        h = altos.get(m["id"])
        if h is None or m["cara_mas"] is None or m["cara_menos"] is None:
            print("MARCOS sin medida: %s" % m["id"]); continue
        t = round((m["cara_mas"] + m["cara_menos"]) / 100.0, 2)
        clave = (h, t)
        if clave not in hechos:
            hechos.add(clave); exportar(marco(h, t))
    exportar(tabique())
    exportar(ventanal())
    print("MARCOS ok %s" % sorted(map(str, hechos)))


if __name__ == "__main__":
    main()
