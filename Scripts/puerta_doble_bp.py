# -*- coding: utf-8 -*-
"""LA EFIGE · Prepara BP_Puerta_Hotel para puertas y ventanas DOBLES (9-XII-2026).

Añade un segundo componente, Hoja2 (StaticMesh, hijo de la raíz, sin malla por defecto), y la variable Yaw_hoja2.
Una puerta doble es UN actor: el origen en la bisagra de la primera hoja; Hoja2 se coloca por instancia en la bisagra
de la otra (puertas_hotel.py, balcon_106.py). Al abrir, Hoja gira Angulo_actual y Hoja2 gira en espejo:
yaw(Hoja2) = Yaw_hoja2 − Angulo_actual. Las puertas sencillas dejan Hoja2 vacía y no cambia nada.
La lógica (Aplicar_estado y Actualizar) se cablea aparte, en el grafo.
Ejecutar:  py ".../Scripts/puerta_doble_bp.py"   (si Hoja2 ya existe, no la duplica)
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
unreal.log("PUERTA_DOBLE componentes %s" % sorted(c))
if "Hoja2" not in c:
    raiz = [h for n, (h, o) in c.items() if isinstance(o, unreal.SceneComponent) and not isinstance(o, unreal.StaticMeshComponent)][0]
    h, fallo = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=raiz, new_class=unreal.StaticMeshComponent,
                                                                  blueprint_context=bp))
    if not fallo.is_empty():
        raise RuntimeError("No se pudo añadir Hoja2: %s" % fallo)
    sds.rename_subobject(h, unreal.Text("Hoja2"))
    c = componentes()
hoja, hoja2 = c["Hoja"][1], c["Hoja2"][1]
for prop in ("mobility", "body_instance", "can_character_step_up_on", "cast_shadow"):
    hoja2.set_editor_property(prop, hoja.get_editor_property(prop))
unreal.log("PUERTA_DOBLE colision %s / %s" % (hoja.get_collision_profile_name(), hoja2.get_collision_profile_name()))
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
unreal.EditorAssetLibrary.save_asset(RUTA, only_if_is_dirty=False)
unreal.log("PUERTA_DOBLE listo %s" % sorted(componentes()))
