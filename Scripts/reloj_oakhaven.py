# -*- coding: utf-8 -*-
"""LA EFIGE · Coloca el reloj de Oakhaven en el nivel (9-XII-2026).

El reloj es C++ (Source/La_Efige/…/OakhavenReloj.h: el día, la hora, los tramos y la luz; «la historia mueve el
tiempo»). Este script:
  · crea /Game/Efige/Materiales/MPC_Oakhaven (parámetros Noche 0–1 y Hora 0–24, para el vidrio y lo que lo necesite);
  · coloca un solo «Reloj_Oakhaven» (etiqueta OakhavenReloj, carpeta Oakhaven/Sistemas) con:
      Hora inicial 17,9 (Día 1, 17:54, el autobús);
      las luces de horario: el farol del porche (OakhavenFarolPorche), de 17:30 a 21:00, con su vidrio
      (MI_Hotel_HOT_Farol_encendido, Brillo 8).
Se puede volver a ejecutar: borra el reloj que puso y lo coloca de nuevo.
  py ".../Scripts/reloj_oakhaven.py"
"""
import unreal

MPC = "/Game/Efige/Materiales/MPC_Oakhaven"
FAROL_MI = "/Game/Efige/Hotel/Materiales/MI_Hotel_HOT_Farol_encendido"
ETIQUETA = "OakhavenReloj"
CARPETA = "Oakhaven/Sistemas"
EAL = unreal.EditorAssetLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def coleccion():
    if EAL.does_asset_exist(MPC):
        mpc = unreal.load_asset(MPC)
    else:
        carpeta, nombre = MPC.rsplit("/", 1)
        mpc = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            nombre, carpeta, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    escalares = []
    for nombre, valor in (("Noche", 0.0), ("Hora", 17.9)):
        p = unreal.CollectionScalarParameter()
        p.set_editor_property("parameter_name", nombre)
        p.set_editor_property("default_value", valor)
        escalares.append(p)
    mpc.set_editor_property("scalar_parameters", escalares)
    EAL.save_asset(MPC, only_if_is_dirty=False)
    return mpc


def main():
    for a in EAS.get_all_level_actors():
        if unreal.Name(ETIQUETA) in a.tags:
            EAS.destroy_actor(a)
    clase = unreal.load_class(None, "/Script/La_Efige.OakhavenReloj")
    r = EAS.spawn_actor_from_class(clase, unreal.Vector(0, 0, 3000))
    r.set_actor_label("Reloj_Oakhaven")
    r.set_folder_path(CARPETA)
    r.tags = [unreal.Name(ETIQUETA)]
    r.set_editor_property("HoraInicial", 17.9)
    r.set_editor_property("Parametros", coleccion())
    farol = unreal.OakhavenLuzDeHorario()
    farol.set_editor_property("Etiqueta", "OakhavenFarolPorche")
    farol.set_editor_property("Enciende", 17.5)
    farol.set_editor_property("Apaga", 21.0)
    farol.set_editor_property("MaterialVidrio", unreal.load_asset(FAROL_MI))
    farol.set_editor_property("BrilloEncendido", 8.0)
    r.set_editor_property("LucesDeHorario", [farol])
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    unreal.log("Oakhaven · reloj colocado: %s, hora inicial %.2f, %d luces de horario"
               % (r.get_actor_label(), r.get_editor_property("HoraInicial"), len(r.get_editor_property("LucesDeHorario"))))


main()
