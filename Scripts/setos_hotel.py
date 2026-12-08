# -*- coding: utf-8 -*-
"""LA EFIGE · El boj seco del jardín del Grand Hotel Heinrich (8-XII-2026).

Los setos y los arbustos recortados de Blender (Oakhaven/Hotel/Setos/Seto y …/Arbusto) se quedan con su forma de jardín
victoriano; este script los viste de boj seco y les da colisión:
  · Matas: el Boxwood de Quixel (Fab, calidad media; https://www.fab.com/listings/ae90090d-cafb-4431-a74f-8cded15f93e1)
    repartido por la superficie de cada pieza (trazas desde su caja hacia el centro), de cara afuera, algo hundido, con
    giro y tamaño al azar (semilla fija: sale siempre igual). Todas van en UN actor, «Setos_boj», con un
    InstancedStaticMeshComponent por variante (no miles de actores sueltos).
  · Copias de Oakhaven en /Game/Efige/Hotel/Boj (SM_Hotel_Boj_<V>): sólo LOD0, con Nanite, y MI_Hotel_Boj_seco, hija de
    M_Oakhaven_Follaje. Boj seco: sin el verde de Quixel; cada hoja, al azar entre paja y pardo rojizo (BOJ_SECO).
    La hoja con opacidad (T_wfypfa3ha_2K_B-O) se importa de Fuentes_3D/Hotel/Boj_Quixel (Fab la trae sin alfa).
  · El núcleo de las piezas (lo que se ve entre las matas) pasa a ramaje pardo oscuro (MI_Hotel_HOT_Seto_muerto).
  · Colisión: las piezas paran al jugador con su propia forma (son pocas y de pocos triángulos). Las matas, no.

  py ".../Scripts/setos_hotel.py"          los viste (quita antes lo que puso)
  py ".../Scripts/setos_hotel.py" quitar   quita las matas
OJO: importar_hotel.py (colocar / colores) deja los setos sin colisión y el núcleo gris: volver a ejecutar éste después.
"""
import colorsys
import math
import os
import random
import sys

import unreal

AQUI = os.path.dirname(os.path.abspath(__file__))
FUENTE_HOJA = os.path.normpath(os.path.join(AQUI, "..", "..", "Fuentes_3D", "Hotel", "Boj_Quixel", "T_wfypfa3ha_2K_B-O.png"))
FAB = "/Game/Fab/Megascans/Plants/Boxwood_wfypfa3ha/Medium/wfypfa3ha_tier_2"
DESTINO = "/Game/Efige/Hotel/Boj"
MI_RUTA = DESTINO + "/MI_Hotel_Boj_seco"
FOLLAJE = "/Game/Efige/Materiales/M_Oakhaven_Follaje"
NUCLEO = "/Game/Efige/Hotel/Materiales/MI_Hotel_HOT_Seto_muerto"
CARPETAS = ("Oakhaven/Hotel/Setos/Seto", "Oakhaven/Hotel/Setos/Arbusto")
ETIQUETA = "OakhavenBojSeco"
CARPETA = "Oakhaven/Hotel/Setos"
SEMILLA = 11

# Variantes (caja en cm: C 72×79, D 79×79, E 81×123, F 63×60, G 47×78, H 49×49, A 48×69, I 30×47). B (16 cm) no sirve.
VARIANTES = {"C": 3, "D": 3, "F": 3, "H": 3, "G": 2, "A": 2, "E": 1, "I": 1}   # peso al azar
ESPACIO_M = 0.42          # distancia entre matas sobre la caja de cada pieza
ESCALA = (0.75, 1.15)
HUNDIR = 0.45             # fracción de la altura de la mata que queda dentro de la pieza
ARRIBA = 0.35             # cuánto se inclinan las matas hacia arriba (0 = sólo la normal)
CORTE_M = 250             # recorte por distancia (la niebla ya lo tapa al 95 % a 300 m)

# Paleta (biblia §10.5): boj seco, pajizo y pardo rojizo, apagado (≤ 30 %), más oscuro que el cielo.
HOJA_LUM = 0.083          # luminancia lineal media de T_wfypfa3ha_2K_B-O (píxeles opacos)
BOJ_SECO = (24.0, 40.0)   # tonos (grados): pardo rojizo, paja
BOJ_SAT = 0.30
BOJ_LUM = 0.075
NUCLEO_COLOR = (0.030, 0.024, 0.018)   # ramaje seco por dentro

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def _lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _color(tono):
    """Color lineal de tono `tono` (grados), saturación BOJ_SAT y luminancia BOJ_LUM."""
    lo, hi = 0.0, 1.0
    for _ in range(40):
        v = (lo + hi) / 2
        lin = [_lin(c) for c in colorsys.hsv_to_rgb(tono / 360, BOJ_SAT, v)]
        if 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2] < BOJ_LUM:
            lo = v
        else:
            hi = v
    return lin


def material():
    bo = FAB + "/Textures/T_wfypfa3ha_2K_B-O"
    if not EAL.does_asset_exist(bo):
        t = unreal.AssetImportTask()
        t.filename = FUENTE_HOJA
        t.destination_path = FAB + "/Textures"; t.destination_name = "T_wfypfa3ha_2K_B-O"
        t.automated = True; t.save = True; t.replace_existing = True
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    texs = {"Albedo": unreal.load_asset(bo), "Normal": unreal.load_asset(FAB + "/Textures/T_wfypfa3ha_2K_N"),
            "ORT": unreal.load_asset(FAB + "/Textures/T_wfypfa3ha_2K_ORT")}
    if not all(texs.values()):
        raise RuntimeError("Falta el Boxwood de Quixel o su hoja con opacidad: %s" % texs)
    mi = unreal.load_asset(MI_RUTA) if EAL.does_asset_exist(MI_RUTA) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        MI_RUTA.rsplit("/", 1)[1], DESTINO, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, unreal.load_asset(FOLLAJE))
    for k, tx in texs.items():
        MEL.set_material_instance_texture_parameter_value(mi, k, tx)
    for param, tono in zip(("Tinte", "Tinte_2"), BOJ_SECO):
        r, g, b = [c / HOJA_LUM for c in _color(tono)]
        MEL.set_material_instance_vector_parameter_value(mi, param, unreal.LinearColor(r, g, b, 1))
    for k, v in (("Desaturacion", 1.0), ("Variacion_mata", 1.0), ("Variacion_hoja", 1.0), ("Rugosidad", 1.5),
                 ("Translucidez", 0.25), ("Recorte", 0.33)):
        MEL.set_material_instance_scalar_parameter_value(mi, k, v)
    MEL.update_material_instance(mi)
    EAL.save_asset(MI_RUTA, only_if_is_dirty=False)
    # el núcleo: ramaje pardo oscuro
    nu = unreal.load_asset(NUCLEO)
    MEL.set_material_instance_vector_parameter_value(nu, "Tinte", unreal.LinearColor(*NUCLEO_COLOR, 1.0))
    MEL.set_material_instance_scalar_parameter_value(nu, "Desaturacion", 0.0)
    MEL.update_material_instance(nu)
    EAL.save_asset(NUCLEO, only_if_is_dirty=False)
    return mi


def mallas(mi):
    sme = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    res = {}
    for v in VARIANTES:
        ruta = "%s/SM_Hotel_Boj_%s" % (DESTINO, v)
        sm = unreal.load_asset(ruta) if EAL.does_asset_exist(ruta) else \
            EAL.duplicate_asset("%s/StaticMeshes/SM_wfypfa3ha_Var%s" % (FAB, v), ruta)
        if sm is None:
            raise RuntimeError("No se pudo copiar la variante %s del boj" % v)
        ns = sm.get_editor_property("nanite_settings")
        if not (sm.get_num_lods() == 1 and ns.enabled and all(sm.get_material(i) == mi for i in range(len(sm.static_materials)))):
            if sm.get_num_lods() > 1:
                sme.remove_lods(sm)
            ns.set_editor_property("enabled", True)
            ns.set_editor_property("shape_preservation", unreal.NaniteShapePreservation.PRESERVE_AREA)
            sm.set_editor_property("nanite_settings", ns)
            for i in range(len(sm.static_materials)):
                sm.set_material(i, mi)
            EAL.save_asset(ruta, only_if_is_dirty=False)
        b = sm.get_bounding_box()
        res[v] = (sm, b.max.z - b.min.z, b.min.z)
    return res


def piezas():
    return [a for a in EAS.get_all_level_actors() if str(a.get_folder_path()) in CARPETAS
            and a.get_component_by_class(unreal.StaticMeshComponent)]


def colision(ps):
    """Las piezas paran al jugador con su forma (colisión compleja como simple)."""
    hechas = set()
    for a in ps:
        c = a.get_component_by_class(unreal.StaticMeshComponent)
        sm = c.static_mesh
        if sm.get_path_name() not in hechas:
            bs = sm.get_editor_property("body_setup")
            if bs and bs.get_editor_property("collision_trace_flag") != unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE:
                bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
                EAL.save_asset(sm.get_path_name().split(".")[0], only_if_is_dirty=False)
            hechas.add(sm.get_path_name())
        c.set_collision_profile_name("BlockAll")


def quitar():
    n = 0
    for a in EAS.get_all_level_actors():
        if unreal.Name(ETIQUETA) in a.tags:
            EAS.destroy_actor(a); n += 1
    return n


def _muestras(o, e, rnd):
    """Puntos sobre las caras de la caja (centro o, semiejes e), salvo la de abajo, cada ESPACIO_M con algo de azar."""
    s = ESPACIO_M * 100
    caras = [(0, 1), (0, -1), (1, 1), (1, -1), (2, 1)]   # (eje, signo)
    for eje, signo in caras:
        u, w = [k for k in range(3) if k != eje]
        nu, nw = max(1, round(2 * e[u] / s)), max(1, round(2 * e[w] / s))
        for i in range(nu):
            for j in range(nw):
                p = [o[0], o[1], o[2]]
                p[eje] = o[eje] + signo * (e[eje] + 30)
                p[u] = o[u] - e[u] + (i + rnd.uniform(0.15, 0.85)) * 2 * e[u] / nu
                p[w] = o[w] - e[w] + (j + rnd.uniform(0.15, 0.85)) * 2 * e[w] / nw
                yield unreal.Vector(*p)


def poner():
    quitar()
    mi = material()
    ms = mallas(mi)
    ps = piezas()
    colision(ps)
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    rnd = random.Random(SEMILLA)
    bolsa = [v for v, k in VARIANTES.items() for _ in range(k)]
    filas = {v: [] for v in VARIANTES}
    up = unreal.Vector(0, 0, 1)
    for a in sorted(ps, key=lambda a: a.get_actor_label()):
        o, e = a.get_actor_bounds(False)
        oc, ec = (o.x, o.y, o.z), (e.x, e.y, e.z)
        for p in _muestras(oc, ec, rnd):
            hit = unreal.SystemLibrary.line_trace_single(w, p, o, unreal.TraceTypeQuery.ECC_VISIBILITY, True, [],
                                                         unreal.DrawDebugTrace.NONE, True)
            t = hit.to_tuple()
            if not t[0] or t[9] != a:
                continue
            punto, n = t[4], t[7]
            if punto.z < o.z - e.z + 8:              # al pie, contra el suelo: no
                continue
            n = (n + up * ARRIBA).normal()
            v = rnd.choice(bolsa)
            sm, alto, base = ms[v]
            esc = rnd.uniform(*ESCALA)
            loc = punto - n * (alto * esc * HUNDIR + base * esc)
            x = n.cross(unreal.Vector(rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))).normal()
            rot = unreal.MathLibrary.make_rot_from_zx(n, x)
            filas[v].append(unreal.Transform(location=loc, rotation=rot, scale=unreal.Vector(esc, esc, esc)))
    actor = EAS.spawn_actor_from_class(unreal.Actor, unreal.Vector(0, 0, 0))
    actor.set_actor_label("Setos_boj"); actor.set_folder_path(CARPETA)
    actor.tags = [unreal.Name(ETIQUETA)]
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    L = unreal.SubobjectDataBlueprintFunctionLibrary
    raiz = sds.k2_gather_subobject_data_for_instance(actor)[0]
    total = 0
    for v, ts in filas.items():
        if not ts:
            continue
        h, _ = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=raiz, new_class=unreal.InstancedStaticMeshComponent))
        c = (getattr(L, "get_associated_object", None) or L.get_object)(L.get_data(h))
        sds.rename_subobject(h, unreal.Text("Boj_" + v))
        c.set_editor_property("static_mesh", ms[v][0])
        c.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
        c.set_collision_profile_name("NoCollision")
        c.set_editor_property("instance_end_cull_distance", int(CORTE_M * 100))
        c.set_editor_property("instance_start_cull_distance", int(CORTE_M * 85))
        c.add_instances(ts, False, True)
        total += len(ts)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    unreal.log("Oakhaven · boj seco: %d matas en %d piezas (%s)" % (
        total, len(ps), ", ".join("%s %d" % (v, len(ts)) for v, ts in filas.items())))


if len(sys.argv) > 1 and sys.argv[1] == "quitar":
    unreal.log("Oakhaven · boj seco: %d actores quitados" % quitar())
else:
    poner()
