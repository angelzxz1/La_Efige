# -*- coding: utf-8 -*-
"""LA EFIGE · Los carpes de Megaplant, en común para borde_oakhaven.py y bosque_pintado.py (7-XII-2026).

Los árboles de Megaplant («Tree_Hornbeam_01», variantes A–D) son mallas ESQUELÉTICAS con Nanite (las ramas son
«Nanite Assemblies»): el modo Follaje no las pinta. Se ponen con un InstancedSkinnedMeshComponent por variante, todos
colgando de un solo actor: miles de árboles en 4 componentes. Sin sombra ni colisión (lo que no deja pasar es el
muro invisible de borde_oakhaven.py).
Necesita r.Nanite.AllowAssemblies=1 y r.Nanite.Foliage=1 (DefaultEngine.ini).
"""
import unreal

ARBOL = "/Game/Megaplant_Library/Tree_Hornbeam/Tree_Hornbeam_01/Tree_Hornbeam_01_%s"
ARBOL_MATS = "/Game/Megaplant_Library/Tree_Hornbeam/Materials/MI_Tree_Hornbeam_01_%s"
VARIANTES = ("A", "B", "C", "D")
MATS = "/Game/Efige/Materiales/Borde"
# Recorte por distancia de cada árbol (m). Más allá, la niebla de niebla_bosque.py ya es opaca: no se dibujan.
# Medido el 8-XII-2026 (Vega 11): 45 600 carpes sin recorte ≈ +5 ms de GPU y +19 ms de hilo de render; con 450 m,
# ≈ +2 y +3. A 500 m se veían las crestas peladas desde el pueblo: 650 m, y el terreno lejano toma el color de las
# copas (material_terreno.py, «Bosque lejano») para que el corte no se note.
CORTE_M = 650

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def materiales():
    """Hijas de los materiales de Megaplant (MI_Oakhaven_Carpe_Corteza / _Hoja), para poder ajustar el color."""
    out = {}
    for parte, nombre in (("Bark", "Corteza"), ("Foliage", "Hoja")):
        ruta = "%s/MI_Oakhaven_Carpe_%s" % (MATS, nombre)
        if EAL.does_asset_exist(ruta):
            mi = unreal.load_asset(ruta)
        else:
            mi = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
                "MI_Oakhaven_Carpe_" + nombre, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            MEL.set_material_instance_parent(mi, unreal.load_asset(ARBOL_MATS % parte))
            EAL.save_asset(ruta, only_if_is_dirty=False)
        out[parte] = mi
    return out


def transform(x_ue, y_ue, z_ue, yaw, esc, inclinacion=(0.0, 0.0)):
    """Transform de Unreal (cm) para un carpe; el tronco se hunde 30 cm para que no flote en las laderas."""
    return unreal.Transform(location=unreal.Vector(x_ue, y_ue, z_ue - 30),
                            rotation=unreal.Rotator(roll=inclinacion[0], pitch=inclinacion[1], yaw=yaw),
                            scale=unreal.Vector(esc, esc, esc))


def recortar(c):
    """Recorte por distancia de un InstancedSkinnedMeshComponent (empieza a quitar árboles al 85 % de CORTE_M)."""
    c.set_editor_property("instance_end_cull_distance", int(CORTE_M * 100))
    c.set_editor_property("instance_start_cull_distance", int(CORTE_M * 85))


def poner(etiqueta, nombre, carpeta, filas):
    """Crea un actor `nombre` (carpeta del Outliner, etiqueta) con un InstancedSkinnedMeshComponent por variante.
    filas = {"A": [Transform, …], …}. Devuelve el número de árboles."""
    actor = EAS.spawn_actor_from_class(unreal.Actor, unreal.Vector(0, 0, 0))
    actor.set_actor_label(nombre); actor.set_folder_path(carpeta)
    actor.tags = [unreal.Name(etiqueta)]
    mats = materiales()
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    L = unreal.SubobjectDataBlueprintFunctionLibrary
    raiz = sds.k2_gather_subobject_data_for_instance(actor)[0]
    total = 0
    for v in VARIANTES:
        ts = filas.get(v, [])
        if not ts:
            continue
        h, _ = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=raiz, new_class=unreal.InstancedSkinnedMeshComponent))
        c = (getattr(L, "get_associated_object", None) or L.get_object)(L.get_data(h))
        sds.rename_subobject(h, unreal.Text("Carpe_" + v))
        sk = unreal.load_asset(ARBOL % v)
        c.set_editor_property("skinned_asset", sk)
        for i, m in enumerate(sk.materials):
            nombre_mat = str(m.get_editor_property("material_interface").get_name())
            c.set_material(i, mats["Bark"] if "Bark" in nombre_mat else mats["Foliage"])
        c.set_editor_property("cast_shadow", False)
        c.set_collision_profile_name("NoCollision")
        recortar(c)
        c.add_instances(ts, [0] * len(ts), False, True)
        total += len(ts)
    return total
