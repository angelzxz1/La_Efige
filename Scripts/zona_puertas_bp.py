# -*- coding: utf-8 -*-
"""LA EFIGE · Interacción por cercanía (9-XII-2026): la zona de cada puerta.

Añade a BP_Puerta_Hotel un BoxComponent «Zona» (hijo de la raíz, perfil Trigger: no bloquea, sólo solapa). No gira con
la hoja: cubre el vano. Su tamaño lo pone puertas_hotel.py por instancia (ancho de la puerta + algo, ±1 m a cada lado).
BP_Interaccion busca la puerta más cercana entre las que solapan con el personaje y muestra «[E]».
Ejecutar:  py ".../Scripts/zona_puertas_bp.py"   (si Zona ya existe, no la duplica)
"""
import unreal

RUTA = "/Game/Efige/Blueprints/BP_Puerta_Hotel"
bp = unreal.load_asset(RUTA)
sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
BFL = unreal.SubobjectDataBlueprintFunctionLibrary


def componentes():
    out = {}
    for h in sds.k2_gather_subobject_data_for_blueprint(bp):
        d = sds.k2_find_subobject_data_from_handle(h)
        o = BFL.get_object(d)
        if isinstance(o, unreal.ActorComponent):
            out[str(BFL.get_variable_name(d))] = (h, o)
    return out


c = componentes()
if "Zona" not in c:
    raiz = c["DefaultSceneRoot"][0]
    h, fallo = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=raiz, new_class=unreal.BoxComponent,
                                                                  blueprint_context=bp))
    if not fallo.is_empty():
        raise RuntimeError("No se pudo añadir Zona: %s" % fallo)
    sds.rename_subobject(h, unreal.Text("Zona"))
    c = componentes()
z = c["Zona"][1]
z.set_collision_profile_name("Trigger")
z.set_editor_property("generate_overlap_events", True)
z.set_editor_property("can_character_step_up_on", unreal.CanBeCharacterBase.ECB_NO)
z.set_editor_property("box_extent", unreal.Vector(70, 100, 110))
z.set_editor_property("relative_location", unreal.Vector(50, 0, 110))
z.set_editor_property("hidden_in_game", True)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
unreal.EditorAssetLibrary.save_asset(RUTA, only_if_is_dirty=False)
unreal.log("ZONA listo %s perfil %s" % (sorted(componentes()), z.get_collision_profile_name()))
