# -*- coding: utf-8 -*-
"""LA EFIGE · La Cuesta empedrada y la rampa del portón del Grand Hotel Heinrich (8-XII-2026).

  · Empedrado: «Cobblestone Road» de Quixel (Fab, calidad media, 2 × 2 m;
    https://www.fab.com/listings/f8ec0a06-6a22-4ffa-9af8-490249968c58) a través de MI_Oakhaven_Empedrado, hija de
    M_Oakhaven_Superficie, proyectado desde el mundo (las piezas del blockout no tienen UV de verdad). Piedra gris
    parda, mojada, oscurecida a la luminancia de la grava (los suelos nunca más claros que el cielo).
  · Se pone en todas las piezas de La Cuesta (cuesta_hotel_*, de la plaza a la verja) y de la carretera (carretera_*,
    de la estación a la verja; el autor, 8-XII).
  · El escalón del portón: las calles del blockout van 45 cm por encima del terreno y la grava del jardín no; La Cuesta
    acababa en un escalón de medio metro justo detrás de las hojas. Ahora baja por una rampa empedrada (Rampa_porton)
    hasta la grava, entre las barandillas de dentro (3,90 m de ancho).

  py ".../Scripts/rampa_hotel.py"
OJO: construir_oakhaven.py vuelve a poner La Cuesta con el gris del blockout: volver a ejecutar éste después.
"""
import math

import unreal

FAB = "/Game/Fab/Megascans/Surfaces/Cobblestone_Road_thxqebsaw/Medium/thxqebsaw_tier_2/Textures/T_thxqebsaw_2K"
MAESTRO = "/Game/Efige/Materiales/M_Oakhaven_Superficie"
MI_RUTA = "/Game/Efige/Materiales/MI_Oakhaven_Empedrado"
LUM_TEXTURA = 0.233        # luminancia lineal media de T_thxqebsaw_2K_B
LUM_SUELO = 0.08           # como la grava del hotel (SUELO_MAX en importar_hotel.py)
COLOR = (1.0, 0.97, 0.92)  # algo pardo: la textura es azulada
PARAMS = dict(Desaturacion=0.8, Tamano_mundo_m=2.0, Humedad=0.3, Rugosidad=1.0, Intensidad_normal=1.0)

PREFIJO = "cuesta_hotel_"
EMPEDRADAS = ("cuesta_hotel_", "carretera_")   # La Cuesta y la carretera (el autor, 8-XII: la carretera, empedrada)
ETIQUETA = "OakhavenRampa"
CARPETA = "Oakhaven/Hotel/Verja"
X_DESDE = 19100.0              # línea de la verja: desde aquí se busca dónde acaba La Cuesta
LARGO_CM = 380.0               # largo de la rampa en planta (≈ 13 %)
ANCHO_CM = 390.0
GRUESO_CM = 60.0

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def material():
    texs = {k: unreal.load_asset(FAB + s) for k, s in (("Albedo", "_B"), ("Normal", "_N"), ("ORD", "_ORM"))}
    if not all(texs.values()):
        raise RuntimeError("Falta el Cobblestone Road de Quixel: %s" % texs)
    EAL.save_directory(FAB.rsplit("/", 1)[0], only_if_is_dirty=True, recursive=True)
    mi = unreal.load_asset(MI_RUTA) if EAL.does_asset_exist(MI_RUTA) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        MI_RUTA.rsplit("/", 1)[1], MI_RUTA.rsplit("/", 1)[0], unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, unreal.load_asset(MAESTRO))
    for k, t in texs.items():
        MEL.set_material_instance_texture_parameter_value(mi, k, t)
    MEL.set_material_instance_static_switch_parameter_value(mi, "Proyeccion_mundo", True)
    f = LUM_SUELO / LUM_TEXTURA
    MEL.set_material_instance_vector_parameter_value(mi, "Tinte", unreal.LinearColor(*[c * f for c in COLOR], 1.0))
    for k, v in PARAMS.items():
        MEL.set_material_instance_scalar_parameter_value(mi, k, v)
    MEL.update_material_instance(mi)
    EAL.save_asset(MI_RUTA, only_if_is_dirty=False)
    return mi


def _z(w, x, y, ignorar):
    hit = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(x, y, 4000), unreal.Vector(x, y, -1000),
                                                 unreal.TraceTypeQuery.ECC_VISIBILITY, False, ignorar, unreal.DrawDebugTrace.NONE, True)
    t = hit.to_tuple()
    return t[4].z, (t[9].get_actor_label() if t[9] else None)


def main():
    mi = material()
    n = 0
    for a in EAS.get_all_level_actors():
        if a.get_actor_label().startswith(EMPEDRADAS):
            a.static_mesh_component.set_material(0, mi); n += 1
        elif unreal.Name(ETIQUETA) in a.tags:
            EAS.destroy_actor(a)
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    hojas = [a for a in EAS.get_all_level_actors() if unreal.Name("OakhavenPorton") in a.tags]
    x0, za, qa = X_DESDE, None, None
    while x0 < X_DESDE + 600:                     # el borde de La Cuesta, cada 5 cm
        z, q = _z(w, x0 + 5, 0, hojas)
        if not (q or "").startswith(PREFIJO) or (za is not None and z < za - 10):   # (el canto de la caja cae)
            break
        x0, za, qa = x0 + 5, z, q
    if za is None:
        raise RuntimeError("No encuentro La Cuesta en la verja")
    x1 = x0 + LARGO_CM
    zb, qb = _z(w, x1, 0, hojas)
    X_RAMPA = (x0 - 10, x1)
    L = X_RAMPA[1] - X_RAMPA[0]
    incl = math.degrees(math.atan2(zb - za, L))
    largo = math.hypot(L, zb - za)
    # la cara de arriba de la caja va de (x0, za) a (x1, zb): el centro, medio grueso por debajo, a lo largo de la normal
    nx, nz = -math.sin(math.radians(incl)), math.cos(math.radians(incl))
    cx = (X_RAMPA[0] + X_RAMPA[1]) / 2 - nx * GRUESO_CM / 2
    cz = (za + zb) / 2 - nz * GRUESO_CM / 2
    cubo = unreal.load_asset("/Engine/BasicShapes/Cube.Cube")
    r = EAS.spawn_actor_from_object(cubo, unreal.Vector(cx, 0, cz), unreal.Rotator(roll=0.0, pitch=incl, yaw=0.0))
    r.set_actor_scale3d(unreal.Vector(largo / 100, ANCHO_CM / 100, GRUESO_CM / 100))
    r.set_actor_label("Rampa_porton"); r.set_folder_path(CARPETA); r.tags = [unreal.Name(ETIQUETA)]
    c = r.static_mesh_component
    c.set_material(0, mi); c.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    unreal.log("Oakhaven · rampa: empedrado en %d piezas de La Cuesta y la carretera; rampa del portón desde x %.0f: de %.0f (%s) a %.0f cm (%s), %.1f° (%.0f %%)" % (
        n, x0, za, qa, zb, qb, incl, 100 * math.tan(math.radians(-incl))))


main()
