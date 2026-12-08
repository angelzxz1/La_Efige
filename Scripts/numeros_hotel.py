# -*- coding: utf-8 -*-
"""LA EFIGE · Los números de latón en las puertas de las habitaciones del Grand Hotel Heinrich (8-XII-2026).

Antes: blender_numeros.py (Fuentes_3D/Hotel/Numeros/SM_Num_*.fbx).   Luego, en el editor:
  py ".../Scripts/numeros_hotel.py"

Habitaciones (plano v3, tabla de espacios): 101 P5 · 102 P9 · 103 P10 · 104 P11 · 105 P4 · 106 P3.
La «habitación sin número» (P16, ala sellada) no lleva nada.
La 104: «el número se cayó y dejó la sombra del 4»: el 10 de latón y, donde estuvo el 4, la misma madera un poco más
oscura (MI_Hotel_Sombra_numero, hija de la de la puerta, con menos brillo).

Cada número va en la cara de la hoja que da al pasillo (o al rellano, la 106), centrado, a 1,55 m del suelo; la
cara se busca con una traza (las clavadas tienen las tablas por delante y el número va sobre ellas). Se cuelga del
componente Hoja de su BP_Puerta_Hotel, así que se mueve con ella al abrir.
Etiqueta OakhavenNumeros, carpeta Oakhaven/Hotel/Puertas/Numeros. Se puede volver a ejecutar.
"""
import math
import os

import unreal

AQUI = os.path.dirname(os.path.abspath(__file__))
FUENTES = os.path.normpath(os.path.join(AQUI, "..", "..", "Fuentes_3D", "Hotel", "Numeros"))
MALLAS = "/Game/Efige/Hotel/Numeros"
MATS = "/Game/Efige/Hotel/Materiales"
LATON = MATS + "/MI_Hotel_REA_Laton"
SOMBRA = MATS + "/MI_Hotel_Sombra_numero"
SOMBRA_DE = MATS + "/MI_Hotel_Clavada_tapiada"
ETIQUETA = "OakhavenNumeros"
CARPETA = "Oakhaven/Hotel/Puertas/Numeros"
ALTURA = 155.0          # cm sobre el suelo de la puerta
SEPARACION = 0.05       # cm por delante de la cara (que no parpadee)
PASILLO_X = 24130.0     # eje del pasillo P2
# puerta → (mallas, punto del lado público; None = el eje del pasillo a la altura de la puerta)
PUERTAS = {
    "Puerta_P1_P2_P5": (["SM_Num_101"], None),
    "Puerta_P1_P2_P9": (["SM_Num_102"], None),
    "Puerta_P1_P2_P10": (["SM_Num_103"], None),
    "Puerta_P1_P2_P11": (["SM_Num_104_10", "SM_Num_104_sombra"], None),
    "Puerta_P1_P2_P4": (["SM_Num_105"], None),
    "Puerta_P1_P1_P3": (["SM_Num_106"], (23840.0, 700.0)),     # la 106 se abre desde el rellano (al sur, y menor)
}
TODAS = ["SM_Num_101", "SM_Num_102", "SM_Num_103", "SM_Num_104_10", "SM_Num_104_sombra", "SM_Num_105", "SM_Num_106"]

EAL = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
MEL = unreal.MaterialEditingLibrary


def importar():
    tareas = []
    for nombre in TODAS:
        ui = unreal.FbxImportUI()
        ui.set_editor_property("import_mesh", True); ui.set_editor_property("import_as_skeletal", False)
        ui.set_editor_property("import_materials", False); ui.set_editor_property("import_textures", False)
        ui.set_editor_property("import_animations", False)
        ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
        sm = ui.get_editor_property("static_mesh_import_data")
        sm.set_editor_property("combine_meshes", True); sm.set_editor_property("auto_generate_collision", False)
        sm.set_editor_property("generate_lightmap_u_vs", False); sm.set_editor_property("build_nanite", False)
        t = unreal.AssetImportTask()
        t.filename = os.path.join(FUENTES, nombre + ".fbx"); t.destination_path = MALLAS
        t.destination_name = nombre; t.replace_existing = True; t.automated = True; t.save = False; t.options = ui
        tareas.append(t)
    AT.import_asset_tasks(tareas)
    sombra = material_sombra()
    for nombre in TODAS:
        m = unreal.load_asset("%s/%s" % (MALLAS, nombre))
        if m is None:
            raise RuntimeError("No se importó %s" % nombre)
        m.set_material(0, sombra if "sombra" in nombre else unreal.load_asset(LATON))
        EAL.save_asset("%s/%s" % (MALLAS, nombre), only_if_is_dirty=False)


def material_sombra():
    mi = unreal.load_asset(SOMBRA) if EAL.does_asset_exist(SOMBRA) else \
        AT.create_asset(SOMBRA.rsplit("/", 1)[1], MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, unreal.load_asset(SOMBRA_DE))
    MEL.set_material_instance_scalar_parameter_value(mi, "Brillo", 0.45)
    MEL.update_material_instance(mi)
    EAL.save_asset(SOMBRA, only_if_is_dirty=False)
    return mi


def main():
    importar()
    for a in EAS.get_all_level_actors():
        if unreal.Name(ETIQUETA) in a.tags:
            EAS.destroy_actor(a)
    mundo = unreal.EditorLevelLibrary.get_editor_world()
    puertas = {a.get_actor_label(): a for a in EAS.get_all_level_actors() if unreal.Name("OakhavenPuertas") in a.tags}
    hechos = []
    for etiqueta, (mallas, publico) in PUERTAS.items():
        p = puertas.get(etiqueta)
        if p is None:
            unreal.log_warning("Oakhaven · números: falta %s" % etiqueta); continue
        t = p.get_actor_transform()
        c = t.transform_location(unreal.Vector(50, 0, ALTURA))
        n = t.transform_direction(unreal.Vector(0, 1, 0))
        ref = unreal.Vector(publico[0], publico[1], c.z) if publico else unreal.Vector(PASILLO_X, c.y, c.z)
        s = 1.0 if (ref - c).dot(n) > 0 else -1.0
        fuera = n * s
        hit = unreal.SystemLibrary.line_trace_single(mundo, c + fuera * 100, c - fuera * 10, unreal.TraceTypeQuery.ECC_VISIBILITY,
                                                     True, [], unreal.DrawDebugTrace.NONE, False)
        if not hit or hit.to_tuple()[9] != p:
            unreal.log_warning("Oakhaven · números: no encuentro la cara de %s" % etiqueta); continue
        cara = hit.to_tuple()[4] + fuera * SEPARACION
        # la malla mira a +Y local (Blender −Y): girarla para que +Y apunte hacia fuera
        yaw = math.degrees(math.atan2(fuera.y, fuera.x)) - 90.0
        hoja = p.get_component_by_class(unreal.StaticMeshComponent)
        for nombre in mallas:
            a = EAS.spawn_actor_from_object(unreal.load_asset("%s/%s" % (MALLAS, nombre)), cara, unreal.Rotator(0, 0, yaw))
            a.set_actor_label("Numero_%s" % nombre[7:]); a.set_folder_path(CARPETA); a.tags = [unreal.Name(ETIQUETA)]
            sm = a.static_mesh_component
            sm.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
            sm.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            sm.set_editor_property("cast_shadow", False)
            a.attach_to_component(hoja, "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD,
                                  unreal.AttachmentRule.KEEP_WORLD, False)
        hechos.append(etiqueta.split("_")[-1])
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    unreal.log("Oakhaven · números: puestos en %s" % ", ".join(hechos))


main()
