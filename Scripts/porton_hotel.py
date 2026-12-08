# -*- coding: utf-8 -*-
"""LA EFIGE · El portón de la verja del Grand Hotel Heinrich, entreabierto y oxidado (8-XII-2026, decisión del autor).

Antes (fuera del editor):
  blender -b --python blender_porton.py        → Fuentes_3D/Hotel/Porton/SM_Porton_hoja.fbx
En el editor:
  py ".../Scripts/porton_hotel.py"             importa la hoja y coloca las dos (quita antes las que puso)

Entre los pilares de la verja (x 191 m, y ±1,90 m): la hoja oeste, cerrada y algo vencida; la del este, abierta hacia
dentro ABIERTA_GRADOS y atascada en la grava de la rampa (vencida en el gozne: la punta se hunde en la grava). Queda
un paso de algo más de un metro: hay que colarse.
Una sola malla para las dos (/Game/Efige/Hotel/Verja/SM_Porton_hoja, sin Nanite: son 4.000 triángulos de barrotes) con
MI_Hotel_Porton_hierro, hija del hierro de la verja, algo más oxidada. Colisión con su forma. Actores con la etiqueta
OakhavenPorton en Oakhaven/Hotel/Verja/Porton.
"""
import os

import unreal

AQUI = os.path.dirname(os.path.abspath(__file__))
FBX = os.path.normpath(os.path.join(AQUI, "..", "..", "Fuentes_3D", "Hotel", "Porton", "SM_Porton_hoja.fbx"))
DESTINO = "/Game/Efige/Hotel/Verja"
HIERRO = "/Game/Efige/Hotel/Materiales/MI_Hotel_HOT_Hierro_forjado"
ETIQUETA = "OakhavenPorton"
CARPETA = "Oakhaven/Hotel/Verja/Porton"

X_VERJA = 19100.0          # línea de la verja (cm)
Y_GOZNE = 190.0            # caras de dentro de los pilares
HOLGURA_CM = 3.0           # del canto de abajo al suelo, en el gozne
ABIERTA_GRADOS = 68.0      # la hoja del este, hacia dentro (90 = contra la barandilla de la rampa)
VENCIDA = {"oeste": 0.8, "este": 2.2}   # grados que cae la punta (gozne flojo)
OXIDO = dict(Desaturacion=0.78, Brillo=1.1)

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
AT = unreal.AssetToolsHelpers.get_asset_tools()


def importar():
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True); ui.set_editor_property("import_as_skeletal", False)
    ui.set_editor_property("import_materials", False); ui.set_editor_property("import_textures", False)
    ui.set_editor_property("import_animations", False)
    ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
    d = ui.get_editor_property("static_mesh_import_data")
    d.set_editor_property("combine_meshes", True); d.set_editor_property("auto_generate_collision", False)
    d.set_editor_property("generate_lightmap_u_vs", False); d.set_editor_property("build_nanite", False)
    t = unreal.AssetImportTask()
    t.filename = FBX; t.destination_path = DESTINO; t.destination_name = "SM_Porton_hoja"
    t.replace_existing = True; t.automated = True; t.save = False; t.options = ui
    AT.import_asset_tasks([t])
    for ruta in EAL.list_assets(DESTINO, recursive=True, include_folder=False):
        a = unreal.load_asset(ruta)
        if a and a.get_class().get_name() == "Material":
            EAL.delete_asset(ruta)
    ruta = DESTINO + "/MI_Hotel_Porton_hierro"
    mi = unreal.load_asset(ruta) if EAL.does_asset_exist(ruta) else \
        AT.create_asset("MI_Hotel_Porton_hierro", DESTINO, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, unreal.load_asset(HIERRO))
    for k, v in OXIDO.items():
        MEL.set_material_instance_scalar_parameter_value(mi, k, v)
    MEL.update_material_instance(mi); EAL.save_asset(ruta, only_if_is_dirty=False)
    sm = unreal.load_asset(DESTINO + "/SM_Porton_hoja")
    sm.set_material(0, mi)
    bs = sm.get_editor_property("body_setup")
    if bs:
        bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    EAL.save_asset(DESTINO + "/SM_Porton_hoja", only_if_is_dirty=False)
    return sm


def _suelo(w, x, y):
    hit = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(x, y, 3000), unreal.Vector(x, y, 0),
                                                 unreal.TraceTypeQuery.ECC_VISIBILITY, False, [], unreal.DrawDebugTrace.NONE, True)
    t = hit.to_tuple()
    return t[4].z if t[0] else 1395.0


def colocar(sm):
    for a in EAS.get_all_level_actors():
        if unreal.Name(ETIQUETA) in a.tags:
            EAS.destroy_actor(a)
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    # la hoja va a lo largo de su +X: oeste cerrada → +Y (yaw 90); este cerrada → −Y (yaw −90), abierta hacia +X (norte)
    hojas = (("oeste", -Y_GOZNE, 90.0), ("este", Y_GOZNE, -90.0 + ABIERTA_GRADOS))
    for nombre, y, yaw in hojas:
        z = _suelo(w, X_VERJA, y) + HOLGURA_CM
        a = EAS.spawn_actor_from_object(sm, unreal.Vector(X_VERJA, y, z),
                                        unreal.Rotator(roll=0.0, pitch=-VENCIDA[nombre], yaw=yaw))
        a.set_actor_label("Porton_hoja_" + nombre); a.set_folder_path(CARPETA)
        a.tags = [unreal.Name(ETIQUETA)]
        c = a.static_mesh_component
        c.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
        c.set_collision_profile_name("BlockAll")
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    unreal.log("Oakhaven · portón: 2 hojas (la del este abierta %.0f°)" % ABIERTA_GRADOS)


colocar(importar())
