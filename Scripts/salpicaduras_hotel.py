# -*- coding: utf-8 -*-
"""LA EFIGE · Las salpicaduras de la fuente de la glorieta del Grand Hotel Heinrich (8-XII-2026).

El agua que rebosa de las tazas (blender_fuente.py, CAIDAS) cae en parábola y da en la lámina de abajo en un anillo:
  · de la taza grande al pilón:      borde r 1,095 m, z 1,645 → agua a z 0,47, sale a 0,42 m/s → cae a r ≈ 1,30 m
  · de la taza pequeña a la grande:  borde r 0,585 m, z 2,49  → agua a z 1,605, sale a 0,36 m/s → cae a r ≈ 0,74 m
(r = r_borde + v · √(2 · Δz / g)).

NS_Fuente_Salpicadura (/Game/Efige/Hotel/Fuente; hecho en el editor a partir de la plantilla Fountain de Niagara, se
versiona): gotas (3–7 cm, con el borde difuminado) que saltan de un anillo de 1 m de radio a 0,5–1,3 m/s en un cono de 40°
y caen en 0,3–0,6 s; 600 por segundo (unas 270 vivas por anillo), en CPU; M_Oakhaven_Gota (translúcida, iluminada: no brilla en la penumbra; sin sombras).
Se apaga a más de 40 m. Este script pone una por anillo y la escala al radio (el anillo usa la escala del actor; las
gotas, no).

  py ".../Scripts/salpicaduras_hotel.py"
OJO: fuente_hotel.py no las toca, pero si se mueve la fuente (CENTRO) hay que moverlas aquí también.
"""
import math

import unreal

SISTEMA = "/Game/Efige/Hotel/Fuente/NS_Fuente_Salpicadura"
CENTRO = (21020.0, 0.0, 1350.0)            # cm: como en fuente_hotel.py
ETIQUETA = "OakhavenSalpicadura"
CARPETA = "Oakhaven/Hotel/Jardin/Fuente"
G = 9.81
# (nombre, r del borde, z del borde, z del agua de abajo, velocidad de salida) en m, como CAIDAS en blender_fuente.py
CAIDAS = [("Salpicadura_pilon", 1.095, 1.645, 0.47, 0.42), ("Salpicadura_taza", 0.585, 2.49, 1.605, 0.36)]

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def main():
    ns = unreal.load_asset(SISTEMA)
    if ns is None:
        raise RuntimeError("Falta %s" % SISTEMA)
    for a in EAS.get_all_level_actors():
        if unreal.Name(ETIQUETA) in a.tags:
            EAS.destroy_actor(a)
    hechos = []
    for nombre, r0, z0, z1, v in CAIDAS:
        r = r0 + v * math.sqrt(2 * (z0 - z1) / G)
        a = EAS.spawn_actor_from_class(unreal.NiagaraActor, unreal.Vector(CENTRO[0], CENTRO[1], CENTRO[2] + z1 * 100 + 1))
        a.set_actor_label(nombre); a.set_folder_path(CARPETA); a.tags = [unreal.Name(ETIQUETA)]
        a.set_actor_scale3d(unreal.Vector(r, r, 1.0))      # anillo de 1 m → r m
        c = a.get_editor_property("niagara_component")
        c.set_asset(ns)
        c.set_editor_property("auto_activate", True)
        hechos.append("%s r %.2f m" % (nombre, r))
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    unreal.log("Oakhaven · salpicaduras: %s" % "; ".join(hechos))


main()
