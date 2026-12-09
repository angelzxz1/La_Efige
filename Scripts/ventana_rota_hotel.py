# -*- coding: utf-8 -*-
"""LA EFIGE · La ventana rota de la 102 (P9), en Unreal (8-XII-2026).

Importa Fuentes_3D/Hotel/Ventana_rota/SM_Vidrio_roto_102.fbx (blender_ventana_rota.py) a /Game/Efige/Hotel/Ventana_rota,
con MI_Vidrio_roto (hija de M_Oakhaven_Vidrio, más opaca y sucia; translúcido, por eso sin Nanite) y sin colisión, y lo coloca con el
transform de la carpintería de esa ventana (Ventana_19_01: la única ventana de la 102, al este; la malla está en su
mismo sistema). Etiqueta OakhavenVentanaRota, carpeta Oakhaven/Hotel/Fachada/Ventana. Se puede volver a ejecutar.
  py ".../Scripts/ventana_rota_hotel.py"
"""
import os

import unreal

AQUI = os.path.dirname(os.path.abspath(__file__))
FBX = os.path.normpath(os.path.join(AQUI, "..", "..", "Fuentes_3D", "Hotel", "Ventana_rota", "SM_Vidrio_roto_102.fbx"))
MALLA = "/Game/Efige/Hotel/Ventana_rota/SM_Vidrio_roto_102"
VIDRIO = "/Game/Efige/Hotel/Ventana_rota/MI_Vidrio_roto"
PADRE = "/Game/Efige/Materiales/M_Oakhaven_Vidrio"
# Vidrio viejo y sucio: con la opacidad del limpio (0,12) los trozos no se ven, ni en el marco ni en el suelo.
SUCIO = dict(Opacidad_frente=0.4, Opacidad_canto=0.85, Rugosidad=0.35, color=(0.16, 0.17, 0.155))
MARCO = "Ventana_19_01"
ETIQUETA = "OakhavenVentanaRota"
CARPETA = "Oakhaven/Hotel/Fachada/Ventana"
EAL = unreal.EditorAssetLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def vidrio_sucio():
    MEL = unreal.MaterialEditingLibrary
    if EAL.does_asset_exist(VIDRIO):
        mi = unreal.load_asset(VIDRIO)
    else:
        mi = unreal.AssetToolsHelpers.get_asset_tools().create_asset(VIDRIO.rsplit("/", 1)[1], VIDRIO.rsplit("/", 1)[0],
                                                                     unreal.MaterialInstanceConstant,
                                                                     unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, unreal.load_asset(PADRE))
    for k, v in SUCIO.items():
        if k == "color":
            MEL.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(*v, 1))
        else:
            MEL.set_material_instance_scalar_parameter_value(mi, k, v)
    MEL.update_material_instance(mi)
    EAL.save_asset(VIDRIO, only_if_is_dirty=False)
    return mi


def importar():
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True); ui.set_editor_property("import_as_skeletal", False)
    ui.set_editor_property("import_materials", False); ui.set_editor_property("import_textures", False)
    ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
    sm = ui.get_editor_property("static_mesh_import_data")
    sm.set_editor_property("combine_meshes", True); sm.set_editor_property("auto_generate_collision", False)
    sm.set_editor_property("generate_lightmap_u_vs", False); sm.set_editor_property("build_nanite", False)
    t = unreal.AssetImportTask()
    t.filename = FBX; t.destination_path = MALLA.rsplit("/", 1)[0]; t.destination_name = MALLA.rsplit("/", 1)[1]
    t.replace_existing = True; t.automated = True; t.save = False; t.options = ui
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    malla = unreal.load_asset(MALLA)
    if malla is None:
        raise RuntimeError("No se importó %s" % MALLA)
    malla.set_material(0, vidrio_sucio())
    bs = malla.get_editor_property("body_setup")
    if bs:
        bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
        malla.set_editor_property("body_setup", bs)
    EAL.save_asset(MALLA, only_if_is_dirty=False)
    return malla


def colocar(malla):
    actores = EAS.get_all_level_actors()
    for a in actores:
        if a.actor_has_tag(ETIQUETA):
            EAS.destroy_actor(a)
    marco = next((a for a in actores if a.get_actor_label() == MARCO), None)
    if marco is None:
        raise RuntimeError("No está %s (la carpintería de la ventana de la 102)" % MARCO)
    a = EAS.spawn_actor_from_object(malla, marco.get_actor_location(), marco.get_actor_rotation())
    a.set_actor_scale3d(marco.get_actor_scale3d())
    a.set_actor_label("Ventana_102_vidrio_roto")
    a.tags = [ETIQUETA]
    a.set_folder_path(CARPETA)
    c = a.static_mesh_component
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    c.set_editor_property("cast_shadow", False)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    unreal.log("Oakhaven · ventana rota de la 102: colocada en %s" % a.get_actor_location())


colocar(importar())
