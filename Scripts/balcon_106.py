# -*- coding: utf-8 -*-
"""LA EFIGE · La puerta-ventana del balcón de la 106, que se abre (8-XII-2026).

Antes: blender_balcon_106.py (Fuentes_3D/Hotel/Balcon_106). En el editor:
  py ".../Scripts/balcon_106.py"            importa, coloca y deja las hojas cerradas
  py ".../Scripts/balcon_106.py" probar     las deja abiertas en el editor (para mirarlas; en juego las abre el jugador)

· Quita la pieza fija (Ventana_16_01, la única Ventana_16) y pone en su transform SM_Balcon106_cerco (fijo, sin colisión).
  Si se vuelve a ejecutar importar_hotel.py, la pieza vieja vuelve: hay que pasar este script otra vez.
· Un solo BP_Puerta_Hotel doble (9-XII): Hoja = la izquierda, Hoja2 = la derecha, en espejo (escala Y −1), las dos con
  SM_Balcon106_hoja. Un «[E]» abre o cierra las dos a la vez, hacia dentro de la 106, 85°.
· Las cortinas de esa ventana (Cortina_12_01/02) se recogen 45 cm hacia los lados: si no, la hoja abierta las cruzaba.
Etiqueta OakhavenBalcon106, carpeta Oakhaven/Hotel/Fachada/Balcon_106.
"""
import os
import sys

import unreal

AQUI = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.normpath(os.path.join(AQUI, "..", "..", "Fuentes_3D", "Hotel", "Balcon_106"))
MALLAS = "/Game/Efige/Hotel/Balcon_106"
MATS = {"Pintura": "/Game/Efige/Hotel/Materiales/MI_Hotel_HOT_Pintura_verde_oscuro",
        "Vidrio": "/Game/Efige/Hotel/Materiales/MI_Hotel_HOT_Vidrio"}
BP = "/Game/Efige/Blueprints/BP_Puerta_Hotel"
VIEJA = "Ventana_16_01"
CORTINAS = {"Cortina_12_01": -45.0, "Cortina_12_02": 45.0}      # cm en Y (hacia fuera del hueco)
ETIQUETA = "OakhavenBalcon106"
CARPETA = "Oakhaven/Hotel/Fachada/Balcon_106"
# Del transform de Ventana_16_01 (X 23223, Y 1440, Z 1852, yaw 90): la hoja va de ±0,66 al centro; su cara de dentro en
# X 23226 (el cerco va de 23216 a 23230). (dy de la bisagra, yaw, escala Y de la hoja, Sentido)
HOJAS = {"izq": (-65.9, 90.0, 1.0, -1.0), "der": (65.9, -90.0, -1.0, 1.0)}
CARA_DENTRO = 3.0                  # cm de la cara de dentro de la hoja respecto al centro del cerco (X)
ANGULO = 85.0
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
EAL = unreal.EditorAssetLibrary


def importar():
    for nombre in ("SM_Balcon106_cerco", "SM_Balcon106_hoja"):
        ui = unreal.FbxImportUI()
        ui.set_editor_property("import_mesh", True); ui.set_editor_property("import_as_skeletal", False)
        ui.set_editor_property("import_materials", False); ui.set_editor_property("import_textures", False)
        ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
        sm = ui.get_editor_property("static_mesh_import_data")
        sm.set_editor_property("combine_meshes", True)
        sm.set_editor_property("auto_generate_collision", nombre.endswith("hoja"))     # la hoja: caja, para la traza
        sm.set_editor_property("generate_lightmap_u_vs", False); sm.set_editor_property("build_nanite", False)
        t = unreal.AssetImportTask()
        t.filename = os.path.join(DIR, nombre + ".fbx"); t.destination_path = MALLAS; t.destination_name = nombre
        t.replace_existing = True; t.automated = True; t.save = False; t.options = ui
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
        malla = unreal.load_asset("%s/%s" % (MALLAS, nombre))
        if malla is None:
            raise RuntimeError("No se importó %s" % nombre)
        for i, s in enumerate(malla.static_materials):
            n = str(s.material_slot_name)
            malla.set_material(i, unreal.load_asset(MATS["Vidrio" if "Vidrio" in n else "Pintura"]))
        EAL.save_asset("%s/%s" % (MALLAS, nombre), only_if_is_dirty=False)


def colocar(abiertas=False):
    actores = EAS.get_all_level_actors()
    for a in actores:
        if a.actor_has_tag(ETIQUETA):
            EAS.destroy_actor(a)
    por_nombre = {a.get_actor_label(): a for a in actores}
    vieja = por_nombre.get(VIEJA)
    if vieja is not None:
        loc, rot = vieja.get_actor_location(), vieja.get_actor_rotation()
        EAS.destroy_actor(vieja)
    else:                                               # ya quitada en otra pasada: el transform que tenía
        loc, rot = unreal.Vector(23223.0, 1440.0, 1852.0), unreal.Rotator(0, 0, 90.0)

    c = EAS.spawn_actor_from_object(unreal.load_asset("%s/SM_Balcon106_cerco" % MALLAS), loc, rot)
    c.set_actor_label("Balcon106_cerco"); c.set_folder_path(CARPETA); c.tags = [ETIQUETA]
    c.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)

    clase = unreal.load_asset(BP).generated_class()
    hoja_malla = unreal.load_asset("%s/SM_Balcon106_hoja" % MALLAS)
    # Un solo actor (9-XII): Hoja = la izquierda (el origen en su bisagra), Hoja2 = la derecha; «[E] ABRIR» abre las dos
    sys.path.insert(0, AQUI)
    import importlib, puertas_hotel; importlib.reload(puertas_hotel)
    dy, yaw, esc_y, sentido = HOJAS["izq"]
    a = EAS.spawn_actor_from_class(clase, unreal.Vector(loc.x + CARA_DENTRO, loc.y + dy, loc.z), unreal.Rotator(0, 0, yaw))
    a.set_actor_label("Puerta_P3_balcon"); a.set_folder_path(CARPETA); a.tags = [ETIQUETA]
    a.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    h = [k for k in a.get_components_by_class(unreal.StaticMeshComponent) if k.get_name() == "Hoja"][0]
    h.set_static_mesh(hoja_malla); h.set_mobility(unreal.ComponentMobility.MOVABLE)
    h.set_relative_scale3d(unreal.Vector(1, esc_y, 1))
    dy2, yaw2, esc_y2, sentido2 = HOJAS["der"]
    assert sentido2 == -sentido, "las dos hojas tienen que abrir en espejo"
    h2 = puertas_hotel.segunda_hoja(a, hoja_malla, unreal.Vector(loc.x + CARA_DENTRO, loc.y + dy2, loc.z), yaw2, esc_y2)
    if abiertas:
        ang = sentido * ANGULO
        h.set_relative_rotation(unreal.Rotator(0, 0, ang), False, False)
        h2.set_relative_rotation(unreal.Rotator(0, 0, a.get_editor_property("Yaw_hoja2") - ang), False, False)
    a.set_editor_property("Id_puerta", "P3_balcon")
    a.set_editor_property("Sala", "Habitación 106")
    a.set_editor_property("Nota", "puerta-ventana del balcón (dos hojas)")
    a.set_editor_property("Sentido", sentido)
    a.set_editor_property("Angulo_apertura", ANGULO)
    a.set_editor_property("Abierta", False)
    a.set_editor_property("Bloqueada", False)
    puertas_hotel.ajustar_zona(a)
    puertas_hotel.zonas_despues([(a, True)], "balcón de la 106")

    for nombre, dy in CORTINAS.items():                 # una sola vez: se marcan con una etiqueta
        k = por_nombre.get(nombre)
        if k is not None and not k.actor_has_tag("OakhavenCortinaRecogida"):
            k.set_actor_location(k.get_actor_location() + unreal.Vector(0, dy, 0), False, False)
            k.tags = list(k.tags) + [unreal.Name("OakhavenCortinaRecogida")]
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    unreal.log("Oakhaven · balcón de la 106: cerco y dos hojas%s" % (" (abiertas para mirar)" if abiertas else ""))


if __name__ == "__main__":
    modo = sys.argv[1] if len(sys.argv) > 1 else ""
    if modo != "probar":
        importar()
    colocar(abiertas=(modo == "probar"))
