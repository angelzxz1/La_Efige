# -*- coding: utf-8 -*-
"""LA EFIGE · Susto 23 del slice: once pasos de grava bajo la ventana de la 106 (8-XII-2026).

08-vertical-slice, min. 23 (SUSTO 3 · sonoro): «Once pasos de grava fuera, contables. Se paran debajo de la ventana.
Nadie llama. Nadie se va.» Guion 4.3: lentos, espaciados, demasiado pesados para un animal, demasiado regulares.

BP_Susto_Pasos (/Game/Efige/Blueprints; la lógica está en su grafo):
  · Zona: una caja que cubre la 106. Cuando entra el jugador se llama a Empezar (sólo una vez: Hecho).
  · Empezar: espera Retraso s y arranca un temporizador que llama a Paso cada Intervalo s.
  · Paso: suena el paso de grava en Puntos[Indice] (Tono_min…Tono_max: más grave que los de Damian, más pesado);
    después del último, para.
  Empezar es pública: cuando haya un sistema de guion (el autoguardado del min. 22), que la llame él y quitar la Zona.

Este script crea la atenuación, rellena los valores, pone el susto en el nivel y calcula los once puntos: un camino
recto por la explanada de grava que viene del camino de carros (sureste) y acaba a 2 m de la fachada, debajo del
balcón de la 106; los pies alternan a un lado y otro de la línea.

  py ".../Scripts/susto_pasos_hotel.py"
"""
import math

import unreal

BP = "/Game/Efige/Blueprints/BP_Susto_Pasos"
AUDIO = "/Game/Efige/Audio"
PISADA = "/Game/Essential_Foosteps_SK/CUE/Gravel"     # Footstep_Gravel_Boots_Walk_* (los mismos que BP_Pasos)
ETIQUETA = "OakhavenSusto"
CARPETA = "Oakhaven/Hotel/Sustos"
# la 106 (P1_Suelo_P3): x 23250…24000, y 1040…1840, suelo a z 1851
SALA = (23625.0, 1440.0, 1851.0 + 150.0)
SALA_MEDIA = (375.0, 400.0, 150.0)
Z_GRAVA = 1352.0
FIN = (23000.0, 1440.0)            # bajo el balcón de la 106 (fachada a x ≈ 23200)
DESDE = (22700.0, 2130.0)          # hacia el camino de carros
PASOS = 11
LADO = 12.0                        # cm a cada lado de la línea
VALORES = dict(Intervalo=1.35, Retraso=20.0, Volumen=2.0, Tono_min=0.80, Tono_max=0.90)

EAL = unreal.EditorAssetLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def atenuacion():
    ruta = AUDIO + "/AT_Susto_Pasos"
    att = unreal.load_asset(ruta) if EAL.does_asset_exist(ruta) else \
        unreal.AssetToolsHelpers.get_asset_tools().create_asset("AT_Susto_Pasos", AUDIO, unreal.SoundAttenuation,
                                                                 unreal.SoundAttenuationFactory())
    s = att.get_editor_property("attenuation")
    s.set_editor_property("attenuate", True)
    s.set_editor_property("spatialize", True)
    s.set_editor_property("attenuation_shape", unreal.AttenuationShape.SPHERE)
    s.set_editor_property("attenuation_shape_extents", unreal.Vector(300, 0, 0))
    s.set_editor_property("falloff_distance", 2500.0)
    s.set_editor_property("distance_algorithm", unreal.AttenuationDistanceModel.NATURAL_SOUND)
    # se oye a través del muro y del cristal: apagado
    s.set_editor_property("attenuate_with_lpf", True)
    s.set_editor_property("lpf_radius_min", 300.0)
    s.set_editor_property("lpf_radius_max", 1500.0)
    att.set_editor_property("attenuation", s)
    EAL.save_asset(ruta, only_if_is_dirty=False)
    return att


def pisada():
    for r in EAL.list_assets(PISADA, recursive=False, include_folder=False):
        n = r.rsplit("/", 1)[1]
        if n.startswith("Footstep_Gravel_Boots_Walk_") and "Stop" not in n:
            return unreal.load_asset(r.split(".")[0])
    raise RuntimeError("Sin pisada de grava en %s" % PISADA)


def zona(bp):
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    handles = sds.k2_gather_subobject_data_for_blueprint(bp)
    BFL = unreal.SubobjectDataBlueprintFunctionLibrary
    if "Zona" not in [str(BFL.get_variable_name(BFL.get_data(h))) for h in handles]:
        p = unreal.AddNewSubobjectParams(parent_handle=handles[0], new_class=unreal.BoxComponent, blueprint_context=bp)
        h, fallo = sds.add_new_subobject(p)
        if not fallo.is_empty():
            raise RuntimeError("No se pudo añadir la Zona: %s" % fallo)
        sds.rename_subobject(h, unreal.Text("Zona"))


def puntos():
    dx, dy = FIN[0] - DESDE[0], FIN[1] - DESDE[1]
    largo = math.hypot(dx, dy)
    nx, ny = -dy / largo, dx / largo
    out = []
    for k in range(PASOS):
        t = k / (PASOS - 1)
        s = LADO if k % 2 else -LADO
        out.append(unreal.Vector(DESDE[0] + dx * t + nx * s, DESDE[1] + dy * t + ny * s, Z_GRAVA + 2))
    return out, largo / (PASOS - 1)


def main():
    bp = unreal.load_asset(BP)
    zona(bp)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    cdo = unreal.get_default_object(unreal.load_object(None, BP + ".BP_Susto_Pasos_C"))
    cdo.set_editor_property("Sonido", pisada())
    cdo.set_editor_property("Atenuacion", atenuacion())
    for k, v in VALORES.items():
        cdo.set_editor_property(k, v)
    EAL.save_asset(BP, only_if_is_dirty=False)

    for a in EAS.get_all_level_actors():
        if unreal.Name(ETIQUETA) in a.tags:
            EAS.destroy_actor(a)
    a = EAS.spawn_actor_from_class(unreal.load_object(None, BP + ".BP_Susto_Pasos_C"), unreal.Vector(*SALA))
    a.set_actor_label("Susto_23_Once_pasos"); a.set_folder_path(CARPETA); a.tags = [unreal.Name(ETIQUETA)]
    caja = a.get_component_by_class(unreal.BoxComponent)
    caja.set_box_extent(unreal.Vector(*SALA_MEDIA))
    pts, zancada = puntos()
    a.set_editor_property("Puntos", pts)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    unreal.log("Oakhaven · susto 23: %d pasos, zancada %.0f cm, cada %.2f s, tras %.0f s en la 106"
               % (len(pts), zancada, VALORES["Intervalo"], VALORES["Retraso"]))


main()
