# -*- coding: utf-8 -*-
"""LA EFIGE · Bosque de niebla (8-XII-2026, a petición del autor; referencias en La_Efige 5.8/Referencias/).

Lo que se ve de Oakhaven hacia fuera es un bosque de niebla: el borde del bosque se ve, y a partir de ahí todo se
funde en la niebla y las nubes se apoyan en las crestas. La niebla es también la optimización: lo que tapa no se dibuja.

  py ".../Scripts/niebla_bosque.py"           monta todo y guarda el nivel
  py ".../Scripts/niebla_bosque.py" sin_jirones   igual, pero quita los jirones (LocalFogVolume) y no los pone

Qué hace (los valores están en NIEBLA, arriba, para ajustarlos):
  · Niebla_gris (ExponentialHeightFog): capa alta que se traga las laderas lejanas + capa baja pegada al valle,
    y niebla volumétrica cerca (para que las lámparas tengan halo en la niebla).
  · Nubes (VolumetricCloud): la base baja hasta las crestas.
  · Jirones: LocalFogVolume colgados sobre las copas, en un anillo por el bosque (etiqueta OakhavenNiebla).
  · Carpes: recorte por distancia de cada árbol (CORTE_M, en carpes.py); más allá, el terreno tiene el color de
    las copas (material_terreno.py, «Bosque lejano») y la niebla se lo traga.
  · Hojas: MI_Oakhaven_Carpe_Hoja más oscura y apagada (paleta de la biblia §10.5).
Si se vuelve a ejecutar Blockout/construir_oakhaven.py, la niebla vuelve a la de antes: ejecuta esto después.
"""
import importlib
import math
import os
import random
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import carpes  # noqa: E402
importlib.reload(carpes)   # el editor guarda el módulo entre ejecuciones

NIEBLA = {
    # capa 1: la que se traga lo lejano. Casi sin caída con la altura: si no, las crestas quedaban limpias.
    # Tiene que ser opaca ANTES de carpes.CORTE_M (650 m): así los árboles no aparecen de golpe, salen de la niebla.
    # Extinción ≈ densidad/10 por metro: 0,1 → 63 % a 100 m, 95 % a 300 m, 99,8 % a 650 m.
    "densidad": 0.10, "caida": 0.02, "inicio_m": 0.0,
    "color": (0.34, 0.37, 0.36),            # gris verdoso, saturación ~8 %, del tono del cielo
    # capa 2: bruma baja del valle
    "densidad_2": 0.02, "caida_2": 1.0, "altura_2_m": 0.0,
    # volumétrica: sólo cerca (es la cara; el resto lo hace la de altura)
    "volumetrica": True, "vol_distancia_m": 60.0, "vol_extincion": 1.0, "vol_albedo": (225, 230, 228),
    # nubes: la base sobre las crestas (el terreno llega a ~143 m)
    "nubes_base_km": 0.16, "nubes_grosor_km": 1.6,
    # jirones sobre las copas
    "jirones": 22, "jiron_radio_m": (380.0, 470.0), "jiron_tam_m": (60.0, 95.0), "jiron_altura_m": (25.0, 45.0),
    "jiron_extincion": 0.012, "jiron_caida": 2.0,
    # hojas: «BaseColor Tint» (el de Megaplant era azulado y de lejos el bosque salía plateado), «BaseColor Controls»
    # (brillo, saturación, contraste; Megaplant: 0,95, 1,7, 1,1), especular y transluciencia
    "hoja_tinte": (0.30, 0.42, 0.20), "hoja_controles": (0.60, 0.90, 1.0), "hoja_especular": 0.15, "hoja_trans": 0.30,
}
ETIQUETA = "OakhavenNiebla"
CARPETA = "Oakhaven/Luz/Jirones"
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
MEL = unreal.MaterialEditingLibrary


def _set(obj, nombre, valor):
    try:
        obj.set_editor_property(nombre, valor)
        return True
    except Exception as e:  # noqa: BLE001
        unreal.log_warning("Oakhaven · niebla: no se pudo poner %s (%s)" % (nombre, e))
        return False


def niebla(n):
    fogs = [a for a in EAS.get_all_level_actors() if isinstance(a, unreal.ExponentialHeightFog)]
    if not fogs:
        unreal.log_error("Oakhaven · niebla: no hay ExponentialHeightFog (ejecuta antes construir_oakhaven.py)")
        return
    fc = fogs[0].get_component_by_class(unreal.ExponentialHeightFogComponent)
    _set(fc, "fog_density", n["densidad"]); _set(fc, "fog_height_falloff", n["caida"])
    _set(fc, "start_distance", n["inicio_m"] * 100)
    _set(fc, "fog_inscattering_luminance", unreal.LinearColor(*n["color"], 1.0))
    _set(fc, "fog_max_opacity", 1.0)
    d2 = unreal.ExponentialHeightFogData()
    d2.set_editor_property("fog_density", n["densidad_2"]); d2.set_editor_property("fog_height_falloff", n["caida_2"])
    d2.set_editor_property("fog_height_offset", n["altura_2_m"] * 100)
    _set(fc, "second_fog_data", d2)
    _set(fc, "enable_volumetric_fog", n["volumetrica"])
    _set(fc, "volumetric_fog_distance", n["vol_distancia_m"] * 100)
    _set(fc, "volumetric_fog_extinction_scale", n["vol_extincion"])
    _set(fc, "volumetric_fog_albedo", unreal.Color(r=n["vol_albedo"][0], g=n["vol_albedo"][1], b=n["vol_albedo"][2], a=255))


def nubes(n):
    for a in EAS.get_all_level_actors():
        if isinstance(a, unreal.VolumetricCloud):
            nc = a.get_component_by_class(unreal.VolumetricCloudComponent)
            _set(nc, "layer_bottom_altitude", n["nubes_base_km"]); _set(nc, "layer_height", n["nubes_grosor_km"])


def _suelo(w, x, y):
    hit = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(x, y, 40000), unreal.Vector(x, y, -5000),
                                                 unreal.TraceTypeQuery.ECC_VISIBILITY, False, [],
                                                 unreal.DrawDebugTrace.NONE, True)
    t = hit.to_tuple()
    return t[4].z if t[0] else 0.0


def quitar_jirones():
    n = 0
    for a in EAS.get_all_level_actors():
        if unreal.Name(ETIQUETA) in a.tags:
            EAS.destroy_actor(a); n += 1
    return n


def jirones(n):
    quitar_jirones()
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    rnd = random.Random(7)
    puestos = 0
    for i in range(n["jirones"]):
        ang = 2 * math.pi * (i + rnd.uniform(-0.3, 0.3)) / n["jirones"]
        r = rnd.uniform(*n["jiron_radio_m"]) * 100
        x, y = r * math.cos(ang), r * math.sin(ang)
        z = _suelo(w, x, y) + rnd.uniform(*n["jiron_altura_m"]) * 100
        tam = rnd.uniform(*n["jiron_tam_m"])
        a = EAS.spawn_actor_from_class(unreal.LocalFogVolume, unreal.Vector(x, y, z),
                                       unreal.Rotator(roll=0, pitch=0, yaw=rnd.uniform(0, 360)))
        a.set_actor_label("Jiron_%02d" % i); a.set_folder_path(CARPETA); a.tags = [unreal.Name(ETIQUETA)]
        # la esfera de un LocalFogVolume mide 1 m de radio a escala 1 (500 uu en algunas versiones: se ajusta abajo)
        a.set_actor_scale3d(unreal.Vector(tam / 5.0, tam / 5.0, tam / 12.0))   # achatados: bancos, no bolas
        c = a.get_component_by_class(unreal.LocalFogVolumeComponent)
        _set(c, "radial_fog_extinction", n["jiron_extincion"])
        _set(c, "height_fog_extinction", n["jiron_extincion"])
        _set(c, "height_fog_falloff", n["jiron_caida"])
        _set(c, "fog_albedo", unreal.LinearColor(0.85, 0.88, 0.87, 1.0))
        puestos += 1
    return puestos


def recorte():
    """Aplica el recorte por distancia de carpes.py a los bosques que ya están puestos."""
    n = 0
    for a in EAS.get_all_level_actors():
        if a.get_actor_label() in ("Bosque_pintado", "Bosque_carpes"):
            for k in a.get_components_by_class(unreal.InstancedSkinnedMeshComponent):
                carpes.recortar(k); n += 1
    return n


def hojas(n):
    ruta = carpes.MATS + "/MI_Oakhaven_Carpe_Hoja"
    mi = unreal.load_asset(ruta)
    b, s, c = n["hoja_controles"]
    MEL.set_material_instance_vector_parameter_value(mi, "BaseColor Controls", unreal.LinearColor(b, s, c, 0.0))
    MEL.set_material_instance_vector_parameter_value(mi, "BaseColor Tint", unreal.LinearColor(*n["hoja_tinte"], 1.0))
    t = n["hoja_trans"]
    MEL.set_material_instance_vector_parameter_value(mi, "Translucency Tint", unreal.LinearColor(t, t, t * 0.7, 1.0))
    for p in ("Specular Leaves", "Constant Specular Leaves", "Specular"):
        MEL.set_material_instance_scalar_parameter_value(mi, p, n["hoja_especular"])
    MEL.update_material_instance(mi)
    if not unreal.EditorAssetLibrary.save_asset(ruta, only_if_is_dirty=False):
        unreal.log_warning("Oakhaven · niebla: no se pudo guardar %s (¿sólo lectura por LFS?)" % ruta)


def main(con_jirones=True):
    with unreal.ScopedSlowTask(5, "Oakhaven · bosque de niebla") as tarea:
        tarea.make_dialog(False)
        tarea.enter_progress_frame(1, "Niebla"); niebla(NIEBLA)
        tarea.enter_progress_frame(1, "Nubes"); nubes(NIEBLA)
        tarea.enter_progress_frame(1, "Jirones")
        nj = jirones(NIEBLA) if con_jirones else (quitar_jirones() and 0)
        tarea.enter_progress_frame(1, "Recorte de los carpes"); nc = recorte()
        tarea.enter_progress_frame(1, "Hojas"); hojas(NIEBLA)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    unreal.log("Oakhaven · bosque de niebla: niebla y nubes ajustadas, %d jirones, recorte a %d m en %d componentes de carpes"
               % (nj, carpes.CORTE_M, nc))


if len(sys.argv) > 1 and sys.argv[1] == "probar":
    # py niebla_bosque.py probar densidad=0.05 caida=0.2 …   prueba valores de NIEBLA sin guardar (niebla, nubes, jirones)
    for kv in sys.argv[2:]:
        k, v = kv.split("=")
        NIEBLA[k] = tuple(float(x) for x in v.split(",")) if "," in v else float(v)
    NIEBLA["volumetrica"] = bool(NIEBLA["volumetrica"])
    niebla(NIEBLA); nubes(NIEBLA)
    for a in EAS.get_all_level_actors():
        if unreal.Name(ETIQUETA) in a.tags:
            c = a.get_component_by_class(unreal.LocalFogVolumeComponent)
            _set(c, "radial_fog_extinction", NIEBLA["jiron_extincion"]); _set(c, "height_fog_extinction", NIEBLA["jiron_extincion"])
    unreal.log("Oakhaven · niebla (prueba, sin guardar): %s" % " ".join(sys.argv[2:]))
else:
    main(con_jirones=not (len(sys.argv) > 1 and sys.argv[1] == "sin_jirones"))
