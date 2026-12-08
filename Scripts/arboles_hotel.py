# -*- coding: utf-8 -*-
"""LA EFIGE · Los árboles muertos del Grand Hotel Heinrich (8-XII-2026).

Pone un árbol muerto de Megascans en cada marcador «Arbol_pendiente_*» (TargetPoint con etiqueta
OakhavenArbolPendiente, Oakhaven/Hotel/Arboles_pendientes; los deja importar_hotel.py desde arboles.json, con la
altura y la copa del árbol de Blender en las etiquetas).

Árboles (Fab, Quixel Megascans, calidad media; 14-fab-lista-de-compra.md):
  · Dead Tree 6 m (qlEtl), alto y blanqueado  https://www.fab.com/listings/c0c4ec3a-8773-4175-9136-4e505acc5140
  · Dead Tree 9 m (rlthg), grueso, hueco       https://www.fab.com/listings/32d7481a-1d30-4d41-a269-b05bde869a9d
Como con la hiedra, se usan COPIAS en /Game/Efige/Hotel/Arboles (SM_Hotel_Arbol_muerto_6m / _9m) con Nanite y con una
instancia de M_Oakhaven_Superficie (MI_Hotel_Arbol_muerto_*), nunca el material de Quixel.
Cada marcador lleva el árbol cuya altura se parece más a la suya, escalado a esa altura (entre ×0,8 y ×1,25), con un
giro al azar (semilla fija: sale siempre igual) y el pie 25 cm enterrado en el suelo que haya debajo.

  py ".../Scripts/arboles_hotel.py"          los pone (quita antes los que puso)
  py ".../Scripts/arboles_hotel.py" quitar   los quita
Los árboles colocados llevan la etiqueta OakhavenArbolMuerto y cuelgan de Oakhaven/Hotel/Arboles_muertos.
"""
import random
import sys

import unreal

FAB = "/Game/Fab/Megascans/3D"
DESTINO = "/Game/Efige/Hotel/Arboles"
MAESTRO = "/Game/Efige/Materiales/M_Oakhaven_Superficie"
# nombre: (malla de Fab, base de las texturas sin sufijo)
ARBOLES = {
    "6m": (FAB + "/Dead_Tree_qlEtl/Medium/qlEtl_tier_2/StaticMeshes/qlEtl_tier_2",
           FAB + "/Dead_Tree_qlEtl/Medium/qlEtl_tier_2/Textures/T_qlEtl_2K"),
    "9m": (FAB + "/Dead_Tree_rlthg/Medium/rlthg_tier_2/StaticMeshes/rlthg_tier_2",
           FAB + "/Dead_Tree_rlthg/Medium/rlthg_tier_2/Textures/T_rlthg_2K"),
}
# Paleta (biblia §10.5): madera muerta, gris pardo apagado; nunca más clara que el cielo (los de Quixel son blanqueados).
PALETA = dict(Desaturacion=0.75, Brillo=0.62, Tinte=(0.92, 0.9, 0.86))
ETIQUETA, MARCA = "OakhavenArbolMuerto", "OakhavenArbolPendiente"
CARPETA = "Oakhaven/Hotel/Arboles_muertos"
ENTERRAR_CM = 25.0

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def material(nombre, base):
    ruta = "%s/MI_Hotel_Arbol_muerto_%s" % (DESTINO, nombre)
    mi = unreal.load_asset(ruta) if EAL.does_asset_exist(ruta) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        "MI_Hotel_Arbol_muerto_" + nombre, DESTINO, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, unreal.load_asset(MAESTRO))
    for param, suf in (("Albedo", "_B"), ("Normal", "_N"), ("ORD", "_ORM")):
        MEL.set_material_instance_texture_parameter_value(mi, param, unreal.load_asset(base + suf))
    MEL.set_material_instance_scalar_parameter_value(mi, "Desaturacion", PALETA["Desaturacion"])
    MEL.set_material_instance_scalar_parameter_value(mi, "Brillo", PALETA["Brillo"])
    MEL.set_material_instance_vector_parameter_value(mi, "Tinte", unreal.LinearColor(*PALETA["Tinte"], 1.0))
    MEL.update_material_instance(mi)
    EAL.save_asset(ruta, only_if_is_dirty=False)
    return mi


def malla(nombre, fab, mi):
    """Copia con Nanite y el material de Oakhaven. Devuelve (malla, altura en cm)."""
    ruta = "%s/SM_Hotel_Arbol_muerto_%s" % (DESTINO, nombre)
    if not EAL.does_asset_exist(ruta):
        if not EAL.duplicate_asset(fab, ruta):
            raise RuntimeError("No se pudo copiar %s (¿está descargado de Fab?)" % fab)
    sm = unreal.load_asset(ruta)
    ns = sm.get_editor_property("nanite_settings")
    ns.set_editor_property("enabled", True)
    sm.set_editor_property("nanite_settings", ns)
    for i in range(len(sm.static_materials)):
        sm.set_material(i, mi)
    # colisión: el tronco para al jugador (con su forma; son pocos árboles)
    bs = sm.get_editor_property("body_setup")
    if bs:
        bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    EAL.save_asset(ruta, only_if_is_dirty=False)
    caja = sm.get_bounding_box()
    return sm, caja.max.z - caja.min.z, caja.min.z


def quitar():
    n = 0
    for a in EAS.get_all_level_actors():
        if unreal.Name(ETIQUETA) in a.tags:
            EAS.destroy_actor(a); n += 1
    return n


def _etiqueta(a, prefijo):
    for t in a.tags:
        if str(t).startswith(prefijo):
            return str(t)[len(prefijo):]
    return None


def _suelo(w, loc, ignorar):
    hit = unreal.SystemLibrary.line_trace_single(w, loc + unreal.Vector(0, 0, 1500), loc - unreal.Vector(0, 0, 3000),
                                                 unreal.TraceTypeQuery.ECC_VISIBILITY, False, ignorar,
                                                 unreal.DrawDebugTrace.NONE, True)
    t = hit.to_tuple()
    return t[4].z if t[0] else loc.z


def poner():
    quitar()
    mallas = {}
    for nombre, (fab, base) in ARBOLES.items():
        mallas[nombre] = malla(nombre, fab, material(nombre, base))
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    marcas = sorted([a for a in EAS.get_all_level_actors() if unreal.Name(MARCA) in a.tags], key=lambda a: a.get_actor_label())
    hechos = []
    for m in marcas:
        altura = float((_etiqueta(m, "Altura=") or "8m").rstrip("m")) * 100
        nombre = min(mallas, key=lambda k: abs(mallas[k][1] - altura))
        sm, alto, base_z = mallas[nombre]
        esc = max(0.8, min(1.25, altura / alto))
        rnd = random.Random(m.get_actor_label())
        loc = m.get_actor_location()
        z = _suelo(w, loc, marcas) - ENTERRAR_CM - base_z * esc
        a = EAS.spawn_actor_from_object(sm, unreal.Vector(loc.x, loc.y, z),
                                        unreal.Rotator(roll=rnd.uniform(-3, 3), pitch=rnd.uniform(-3, 3), yaw=rnd.uniform(0, 360)))
        a.set_actor_scale3d(unreal.Vector(esc, esc, esc))
        a.set_actor_label(m.get_actor_label().replace("Arbol_pendiente", "Arbol_muerto"))
        a.set_folder_path(CARPETA)
        a.tags = [unreal.Name(ETIQUETA), unreal.Name("Marcador=" + m.get_actor_label())]
        a.get_component_by_class(unreal.StaticMeshComponent).set_editor_property("mobility", unreal.ComponentMobility.STATIC)
        hechos.append("%s %s ×%.2f" % (a.get_actor_label(), nombre, esc))
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    unreal.log("Oakhaven · árboles del hotel: %d (%s)" % (len(hechos), "; ".join(hechos)))


if len(sys.argv) > 1 and sys.argv[1] == "quitar":
    unreal.log("Oakhaven · árboles del hotel: %d quitados" % quitar())
else:
    poner()
