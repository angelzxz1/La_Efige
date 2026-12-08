# -*- coding: utf-8 -*-
"""LA EFIGE · Bosque pintado a mano con el modo Follaje (7-XII-2026, a petición del autor).

El modo Follaje sólo pinta mallas estáticas, y los carpes de Megaplant son esqueléticos. Así que se pinta con
MARCADORES (conos y cilindros baratos) y este script cambia cada marcador por un carpe de verdad:

  1. py ".../Scripts/bosque_pintado.py" preparar
       Crea en /Game/Efige/Follaje los dos tipos de follaje para el panel del modo Follaje:
         · FT_Carpe        cono verde: carpe adulto (≈ 10–15 m). Escala al pintar 0,8–1,15.
         · FT_Carpe_Joven  cilindro amarillo: carpe joven, de sotobosque. Escala 0,4–0,62.
       La escala del marcador es la del árbol; el giro también. Densidad de partida: un adulto cada ~6 m.
  2. Pinta, borra, aclara (Shift+clic) con el modo Follaje, como con cualquier follaje.
  3. py ".../Scripts/bosque_pintado.py"
       Quita el bosque pintado anterior y lo vuelve a hacer con los marcadores que haya ahora: un actor
       «Bosque_pintado» (Oakhaven/Borde/Bosque_pintado, etiqueta OakhavenBosquePintado) con un
       InstancedSkinnedMeshComponent por variante. Los marcadores se quedan para seguir pintando, pero sin colisión
       ni sombra y «sólo editor»: no llegan al juego. Guarda el nivel.
     py ".../Scripts/bosque_pintado.py" quitar      quita el bosque pintado (los marcadores no se tocan)
     py ".../Scripts/bosque_pintado.py" ocultar     oculta los marcadores en el editor (miden 1 m y quedan bajo las copas)
     py ".../Scripts/bosque_pintado.py" ver         los vuelve a enseñar (hazlo antes de pintar: si no, lo nuevo no se ve)

Cada vez que pintes, vuelve a ejecutar el paso 3. La variante (A–D) sale de la posición del marcador: volver a
convertir sin cambiar nada da los mismos árboles.
Convive con el bosque automático de borde_oakhaven.py; si quieres sólo el pintado: borde_oakhaven.py muro.
"""
import importlib
import os
import random
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import carpes  # noqa: E402
importlib.reload(carpes)   # el editor guarda el módulo entre ejecuciones

ETIQUETA = "OakhavenBosquePintado"
CARPETA = "Oakhaven/Borde/Bosque_pintado"
RUTA = "/Game/Efige/Follaje"
COLOR_MAT = "/Engine/BasicShapes/BasicShapeMaterial"
# tipo: (malla del marcador, color, escala al pintar, densidad por 10×10 m, radio mínimo en cm)
TIPOS = {
    "FT_Carpe": ("/Engine/BasicShapes/Cone", (0.10, 0.45, 0.08), (0.8, 1.15), 2.8, 350.0),
    "FT_Carpe_Joven": ("/Engine/BasicShapes/Cylinder", (0.75, 0.62, 0.05), (0.4, 0.62), 2.0, 200.0),
}

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
AT = unreal.AssetToolsHelpers.get_asset_tools()


def preparar():
    for nombre, (malla, color, escala, densidad, radio) in TIPOS.items():
        mi_nombre = "MI_Marcador_" + nombre[3:]
        mi_ruta = "%s/%s" % (RUTA, mi_nombre)
        mi = unreal.load_asset(mi_ruta) if EAL.does_asset_exist(mi_ruta) else \
            AT.create_asset(mi_nombre, RUTA, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, unreal.load_asset(COLOR_MAT))
        MEL.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(*color, 1.0))
        MEL.update_material_instance(mi); EAL.save_asset(mi_ruta, only_if_is_dirty=False)

        ruta = "%s/%s" % (RUTA, nombre)
        ft = unreal.load_asset(ruta) if EAL.does_asset_exist(ruta) else \
            AT.create_asset(nombre, RUTA, unreal.FoliageType_InstancedStaticMesh, None)
        ft.set_editor_property("mesh", unreal.load_asset(malla))
        ft.set_editor_property("override_materials", [mi])
        ft.set_editor_property("density", densidad)
        ft.set_editor_property("radius", radio)
        ft.set_editor_property("scaling", unreal.FoliageScaling.UNIFORM)
        ft.set_editor_property("scale_x", unreal.FloatInterval(*escala))
        ft.set_editor_property("random_yaw", True)
        ft.set_editor_property("align_to_normal", False)       # los árboles crecen rectos, también en las laderas
        ft.set_editor_property("cast_shadow", False)
        EAL.save_asset(ruta, only_if_is_dirty=False)
        unreal.log("Oakhaven · bosque pintado: %s listo (%s)" % (ruta, malla.rsplit("/", 1)[1]))
    unreal.log("Oakhaven · bosque pintado: abre el modo Follaje (Shift+3) y arrastra FT_Carpe y FT_Carpe_Joven "
               "desde %s al panel" % RUTA)


def _marcadores():
    """Componentes de follaje del nivel cuya malla es la de un marcador: [(componente, tipo)]."""
    mallas = {unreal.load_asset(m).get_path_name(): t for t, (m, *_r) in TIPOS.items()}
    out = []
    for ifa in EAS.get_all_level_actors():
        if not isinstance(ifa, unreal.InstancedFoliageActor):
            continue
        for c in ifa.get_components_by_class(unreal.FoliageInstancedStaticMeshComponent):
            sm = c.get_editor_property("static_mesh")
            if sm and sm.get_path_name() in mallas:
                out.append((c, mallas[sm.get_path_name()]))
    return out


def _variante(loc):
    """Variante fija para cada sitio (la misma al volver a convertir)."""
    return random.Random("%d,%d" % (round(loc.x / 10), round(loc.y / 10))).choice(carpes.VARIANTES)


def quitar():
    n = 0
    for a in EAS.get_all_level_actors():
        if unreal.Name(ETIQUETA) in a.tags:
            EAS.destroy_actor(a); n += 1
    return n


def ver_marcadores(visibles):
    for c, _t in _marcadores():
        c.set_visibility(visibles)


def convertir():
    quitar()
    filas = {v: [] for v in carpes.VARIANTES}
    cuenta = {t: 0 for t in TIPOS}
    for c, tipo in _marcadores():
        for i in range(c.get_instance_count()):
            t = c.get_instance_transform(i, True)
            loc, rot, esc = t.translation, t.rotation.rotator(), t.scale3d.z
            filas[_variante(loc)].append(carpes.transform(loc.x, loc.y, loc.z, rot.yaw, esc))
            cuenta[tipo] += 1
        # los marcadores: para pintar, no para el juego
        c.set_collision_profile_name("NoCollision")
        c.set_editor_property("cast_shadow", False)
        c.set_editor_property("hidden_in_game", True)
        c.set_editor_property("is_editor_only", True)
    total = carpes.poner(ETIQUETA, "Bosque_pintado", CARPETA, filas) if any(filas.values()) else 0
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    unreal.log("Oakhaven · bosque pintado: %d carpes (%s; %s). Para ocultar los marcadores: «bosque_pintado.py ocultar» (y «ver»)"
               % (total, ", ".join("%s %d" % kv for kv in cuenta.items()),
                  ", ".join("%s %d" % (v, len(t)) for v, t in filas.items())))


MODO = sys.argv[1] if len(sys.argv) > 1 else ""
if MODO == "preparar":
    preparar()
elif MODO == "quitar":
    unreal.log("Oakhaven · bosque pintado: %d actores quitados" % quitar())
elif MODO == "ver":
    ver_marcadores(True)
elif MODO == "ocultar":
    ver_marcadores(False)
else:
    convertir()
