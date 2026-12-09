# -*- coding: utf-8 -*-
"""LA EFIGE · Interacción: el aviso con la tecla y abrir/cerrar puertas (8-XII-2026).

La biblia permite, además de los subtítulos, «avisos de interacción». Este script monta lo que no es lógica:
  · WBP_Aviso (/Game/Efige/UI): un texto pequeño, centrado y abajo (80 % de la altura), color hueso apagado y sombra;
    vacío cuando no hay nada que hacer.
  · BP_Interaccion (/Game/Efige/Blueprints; la lógica está en su grafo): un componente del personaje.
      Buscar (cada Intervalo s), por CERCANÍA (9-XII): de las puertas cuya caja «Zona» solapa con el personaje
        (GetOverlappingActors con filtro BP_Puerta_Hotel), la más cercana (FindNearestActor). Si hay una, el aviso dice
        sólo «[E]» (la tecla que tenga asignada Accion, IA_Interact, en el Enhanced Input del jugador: si se reasigna, el
        aviso la sigue). Mientras dura un Mensaje (Mensaje_hasta), sale el mensaje en su lugar.
        (Alcance ya no se usa: era el largo de la traza desde la cámara.)
      Interactuar: llama a Interactuar de la puerta (que abre o cierra si no está Bloqueada); si sigue Bloqueada,
        deja su Aviso_bloqueada («Está cerrada con llave.», «Está tapiada.»…) como Mensaje durante 2,5 s.
  · En BP_ThirdPersonCharacter: el componente «Interaccion» y la salida Started de IA_Interact → Interaccion.Interactuar
    (ese enlace se hizo a mano en el grafo; la salida Triggered sigue con lo que ya tenía, BP_Grabbable).

  py ".../Scripts/interaccion.py"
"""
import unreal

BP = "/Game/Efige/Blueprints/BP_Interaccion"
PERSONAJE = "/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter"
ACCION = "/Game/Input/MyInputs/IA_Interact"
VALORES = dict(Alcance=220.0)
INTERVALO = 0.1                 # s entre búsquedas

EAL = unreal.EditorAssetLibrary


def main():
    clase = unreal.load_object(None, BP + ".BP_Interaccion_C")
    cdo = unreal.get_default_object(clase)
    cdo.set_editor_property("Accion", unreal.load_asset(ACCION))
    for k, v in VALORES.items():
        cdo.set_editor_property(k, v)
    tick = cdo.get_editor_property("primary_component_tick")
    tick.set_editor_property("tick_interval", INTERVALO)
    cdo.set_editor_property("primary_component_tick", tick)
    EAL.save_asset(BP, only_if_is_dirty=False)

    pj = unreal.load_asset(PERSONAJE)
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    handles = sds.k2_gather_subobject_data_for_blueprint(pj)
    BFL = unreal.SubobjectDataBlueprintFunctionLibrary
    nombres = [str(BFL.get_variable_name(BFL.get_data(h))) for h in handles]
    if "Interaccion" not in nombres:
        p = unreal.AddNewSubobjectParams(parent_handle=handles[0], new_class=clase, blueprint_context=pj)
        h, fallo = sds.add_new_subobject(p)
        if not fallo.is_empty():
            raise RuntimeError("No se pudo añadir BP_Interaccion al personaje: %s" % fallo)
        sds.rename_subobject(h, unreal.Text("Interaccion"))
    unreal.BlueprintEditorLibrary.compile_blueprint(pj)
    EAL.save_asset(PERSONAJE, only_if_is_dirty=False)
    unreal.log("Oakhaven · interacción: componente %s en el personaje" % ("ya estaba" if "Interaccion" in nombres else "añadido"))


main()
