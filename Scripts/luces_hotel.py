# -*- coding: utf-8 -*-
"""LA EFIGE · Los apliques del pasillo de las habitaciones y del rellano del Grand Hotel Heinrich (8-XII-2026).

Antes: blender_aplique.py (Fuentes_3D/Hotel/Luces/SM_Aplique.fbx).   Luego, en el editor:
  py ".../Scripts/luces_hotel.py"

Luz de lámpara: ámbar (2300 K, el único color pleno que permite la biblia además del ladrillo y la tinta) y caída a
cero en 4 m (§10.5): cada aplique alumbra su tramo y entre uno y otro queda penumbra. Tulipa de vidrio opalino que
brilla (M_Oakhaven_Tulipa; el parámetro Brillo a 0 la apaga).
  · Pasillo P2: cuatro, alternando paredes, entre las puertas.
  · Rellano P1: dos (guion 2.x: el ventanal «devuelve a Damian y a las dos lámparas»).
  · El farol del porche (biblia: «encendido hasta las nueve», la única luz cálida de fuera): su vidrio pasa a
    M_Oakhaven_Tulipa (Brillo 8) y lleva una PointLight dentro, etiqueta OakhavenFarolPorche. Lo apagará el reloj del
    juego a las nueve (Brillo 0 y luz oculta) cuando exista.
Cada aplique se pone en la pared que encuentra una traza desde el punto dado hacia la dirección dada, a 1,80 m del
suelo. La luz va en el centro de la tulipa; la tulipa y el brazo no dan sombra (si no, taparían su propia luz).
Etiqueta OakhavenLuces (para el apagador general de la norma, cuando exista), carpeta Oakhaven/Hotel/Luces.
"""
import math
import os

import unreal

AQUI = os.path.dirname(os.path.abspath(__file__))
FBX = os.path.normpath(os.path.join(AQUI, "..", "..", "Fuentes_3D", "Hotel", "Luces", "SM_Aplique.fbx"))
MALLA = "/Game/Efige/Hotel/Luces/SM_Aplique"
TULIPA = "/Game/Efige/Materiales/M_Oakhaven_Tulipa"
LATON = "/Game/Efige/Hotel/Materiales/MI_Hotel_REA_Laton"
ETIQUETA = "OakhavenLuces"
CARPETA = "Oakhaven/Hotel/Luces"
SUELO_P1 = 1851.0
ALTURA = 180.0
LUZ_EN = unreal.Vector(0, 20, 13)       # cm, en ejes del aplique (blender_aplique.LUZ_EN, Y cambiada de signo)
LUZ = dict(temperatura=2300.0, candelas=12.0, radio=400.0, fuente=4.0)
# (nombre, punto dentro de la sala (x, y), dirección hacia la pared (x, y))
APLIQUES = [
    ("Aplique_P2_1", (24130, -450), (-1, 0)),
    ("Aplique_P2_2", (24130, 550), (1, 0)),
    ("Aplique_P2_3", (24130, 1500), (-1, 0)),
    ("Aplique_P2_4", (24130, 1850), (1, 0)),
    ("Aplique_P1_1", (23760, 720), (0, -1)),
    ("Aplique_P1_2", (23940, 720), (0, -1)),
]

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def material_tulipa():
    if EAL.does_asset_exist(TULIPA):
        m = unreal.load_asset(TULIPA); MEL.delete_all_material_expressions(m)
    else:
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_Oakhaven_Tulipa", "/Game/Efige/Materiales", unreal.Material,
                                                                    unreal.MaterialFactoryNew())
    m.set_editor_property("two_sided", True)
    base = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -500, -100)
    base.set_editor_property("constant", unreal.LinearColor(0.80, 0.76, 0.66, 1))
    luz = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -700, 150)
    luz.set_editor_property("parameter_name", "Color_luz"); luz.set_editor_property("default_value", unreal.LinearColor(1.0, 0.55, 0.22, 1))
    brillo = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -700, 300)
    brillo.set_editor_property("parameter_name", "Brillo"); brillo.set_editor_property("default_value", 6.0)
    mul = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -400, 200)
    MEL.connect_material_expressions(luz, "", mul, "A"); MEL.connect_material_expressions(brillo, "", mul, "B")
    rug = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -400, 350); rug.set_editor_property("r", 0.35)
    MEL.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(rug, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(m)
    EAL.save_asset(TULIPA, only_if_is_dirty=False)
    return m


def importar():
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True); ui.set_editor_property("import_as_skeletal", False)
    ui.set_editor_property("import_materials", False); ui.set_editor_property("import_textures", False)
    ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
    sm = ui.get_editor_property("static_mesh_import_data")
    sm.set_editor_property("combine_meshes", True); sm.set_editor_property("auto_generate_collision", False)
    sm.set_editor_property("generate_lightmap_u_vs", False); sm.set_editor_property("build_nanite", False)
    t = unreal.AssetImportTask()
    t.filename = FBX; t.destination_path = MALLA.rsplit("/", 1)[0]; t.destination_name = MALLA.rsplit("/", 1)[1]
    t.replace_existing = True; t.automated = True; t.save = False; t.options = ui
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    malla = unreal.load_asset(MALLA)
    if malla is None:
        raise RuntimeError("No se importó %s" % MALLA)
    tul = material_tulipa()
    for i, s in enumerate(malla.static_materials):
        nombre = str(s.material_slot_name)
        malla.set_material(i, tul if "Tulipa" in nombre else unreal.load_asset(LATON))
    EAL.save_asset(MALLA, only_if_is_dirty=False)
    return malla


FAROL_MI = "/Game/Efige/Hotel/Materiales/MI_Hotel_HOT_Farol_encendido"
FAROL_LUZ = unreal.Vector(23105, 0, 1762)          # justo bajo la base del farol (2,70 m): dentro, la caja de hierro taparía la luz
FAROL = dict(temperatura=2200.0, candelas=20.0, radio=500.0, fuente=6.0)


def farol_porche():
    mi = unreal.load_asset(FAROL_MI)
    MEL.clear_all_material_instance_parameters(mi)
    MEL.set_material_instance_parent(mi, unreal.load_asset(TULIPA))
    MEL.set_material_instance_scalar_parameter_value(mi, "Brillo", 8.0)
    MEL.update_material_instance(mi)
    EAL.save_asset(FAROL_MI, only_if_is_dirty=False)
    for a in EAS.get_all_level_actors():
        if unreal.Name("OakhavenFarolPorche") in a.tags:
            EAS.destroy_actor(a)
    l = EAS.spawn_actor_from_class(unreal.PointLight, FAROL_LUZ)
    l.set_actor_label("Farol_porche_luz"); l.set_folder_path(CARPETA); l.tags = [unreal.Name("OakhavenFarolPorche")]
    lc = l.point_light_component
    lc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    lc.set_editor_property("use_temperature", True); lc.set_editor_property("temperature", FAROL["temperatura"])
    lc.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS); lc.set_intensity(FAROL["candelas"])
    lc.set_attenuation_radius(FAROL["radio"]); lc.set_editor_property("source_radius", FAROL["fuente"])
    lc.set_editor_property("cast_shadows", True)
    return "farol del porche"


def main():
    malla = importar()
    for a in EAS.get_all_level_actors():
        if unreal.Name(ETIQUETA) in a.tags:
            EAS.destroy_actor(a)
    mundo = unreal.EditorLevelLibrary.get_editor_world()
    hechos = []
    for nombre, (x, y), (dx, dy) in APLIQUES:
        z = SUELO_P1 + ALTURA
        ini = unreal.Vector(x, y, z); fin = unreal.Vector(x + dx * 600, y + dy * 600, z)
        hit = unreal.SystemLibrary.line_trace_single(mundo, ini, fin, unreal.TraceTypeQuery.ECC_VISIBILITY, True, [],
                                                     unreal.DrawDebugTrace.NONE, False)
        if not hit:
            unreal.log_warning("Oakhaven · luces: %s no encuentra pared" % nombre); continue
        t = hit.to_tuple()
        pared, normal = t[4], t[6]
        yaw = math.degrees(math.atan2(normal.y, normal.x)) - 90.0          # +Y del aplique hacia fuera de la pared
        a = EAS.spawn_actor_from_object(malla, pared + normal * 0.1, unreal.Rotator(0, 0, yaw))
        a.set_actor_label(nombre); a.set_folder_path(CARPETA); a.tags = [unreal.Name(ETIQUETA)]
        c = a.static_mesh_component
        c.set_editor_property("cast_shadow", False)
        c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        pos = a.get_actor_transform().transform_location(LUZ_EN)
        l = EAS.spawn_actor_from_class(unreal.PointLight, pos)
        l.set_actor_label(nombre + "_luz"); l.set_folder_path(CARPETA); l.tags = [unreal.Name(ETIQUETA)]
        lc = l.point_light_component
        lc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        lc.set_editor_property("use_temperature", True); lc.set_editor_property("temperature", LUZ["temperatura"])
        lc.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS); lc.set_intensity(LUZ["candelas"])
        lc.set_attenuation_radius(LUZ["radio"]); lc.set_editor_property("source_radius", LUZ["fuente"])
        lc.set_editor_property("cast_shadows", True)
        l.attach_to_actor(a, "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD,
                          unreal.AttachmentRule.KEEP_WORLD, False)
        hechos.append("%s (%s)" % (nombre, t[9].get_actor_label() if t[9] else "?"))
    hechos.append(farol_porche())
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    unreal.log("Oakhaven · luces: %s" % "; ".join(hechos))


main()
