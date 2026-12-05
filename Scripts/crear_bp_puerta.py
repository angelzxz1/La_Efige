# -*- coding: utf-8 -*-
"""LA EFIGE · Crea /Game/Efige/Blueprints/BP_Puerta_Hotel (el actor; la lógica se escribe aparte en su grafo).

El origen del actor es la BISAGRA. Componentes: DefaultSceneRoot (bisagra) → Hoja (StaticMesh, la hoja gira en yaw).
Variables (editables por instancia): Id_puerta, Sala, Nota, Abierta, Bloqueada, Clavada, Oculta, Sentido,
Angulo_apertura, Velocidad; interna: Angulo_actual.
Ejecutar:  py ".../Scripts/crear_bp_puerta.py"   (si ya existe, no lo toca)
"""
import unreal

CARPETA = "/Game/Efige/Blueprints"
NOMBRE = "BP_Puerta_Hotel"
RUTA = "%s/%s" % (CARPETA, NOMBRE)
EAL = unreal.EditorAssetLibrary

if EAL.does_asset_exist(RUTA):
    unreal.log("Oakhaven · puertas: %s ya existe" % RUTA)
else:
    f = unreal.BlueprintFactory()
    f.set_editor_property("parent_class", unreal.Actor)
    bp = unreal.AssetToolsHelpers.get_asset_tools().create_asset(NOMBRE, CARPETA, unreal.Blueprint, f)
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    handles = sds.k2_gather_subobject_data_for_blueprint(bp)
    raiz = handles[1] if len(handles) > 1 else handles[0]       # [0] = el actor, [1] = DefaultSceneRoot
    p = unreal.AddNewSubobjectParams(parent_handle=raiz, new_class=unreal.StaticMeshComponent, blueprint_context=bp)
    h, fallo = sds.add_new_subobject(p)
    if not fallo.is_empty():
        raise RuntimeError("No se pudo añadir la hoja: %s" % fallo)
    sds.rename_subobject(h, unreal.Text("Hoja"))
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    EAL.save_asset(RUTA, only_if_is_dirty=False)
    unreal.log("Oakhaven · puertas: creado %s" % RUTA)
