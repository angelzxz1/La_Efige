# -*- coding: utf-8 -*-
"""LA EFIGE · La rampa y el patio de carros del Grand Hotel Heinrich (8-XII-2026).

Detrás del ala de servicio, el portón de carros del patio de servicio (G15) baja por una rampa (Rampa_de_carros, de
Blender) a un rectángulo de grava (Patio_de_carros). Este script:
  · Empiedra la rampa (MI_Oakhaven_Empedrado, el de La Cuesta: las ruedas y los cascos necesitan agarre).
  · Abre el camino de carros: grava desde la explanada de delante, por el costado este del hotel (y 26,5…30 m), hasta
    el patio de carros. Es la única entrada al jardín (la verja), así que los carros del carbón y la leña llegan por aquí.
    Tres losas finas de grava, con la grava proyectada desde el mundo (MI_Hotel_Grava_mundo, hija de la del hotel).

  py ".../Scripts/carros_hotel.py"
OJO: importar_hotel.py (colocar) devuelve a la rampa su losa lisa: volver a ejecutar éste después.
"""
import unreal

EMPEDRADO = "/Game/Efige/Materiales/MI_Oakhaven_Empedrado"
GRAVA = "/Game/Efige/Hotel/Materiales/MI_Hotel_HOT_Grava"
GRAVA_MUNDO = "/Game/Efige/Hotel/Materiales/MI_Hotel_Grava_mundo"
ETIQUETA = "OakhavenCarros"
CARPETA = "Oakhaven/Hotel/Jardin/Camino_de_carros"
Z_TERRAZA = 1350.0
GRUESO_CM = 2.0
# tramos del camino: (x0, x1, y0, y1) en m
TRAMOS = [
    (222.0, 232.0, 23.0, 26.6),    # de la explanada al costado este
    (222.0, 274.2, 26.5, 30.0),    # a lo largo del costado este
    (264.6, 274.2, 14.3, 26.6),    # al patio de carros
]

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def grava_mundo():
    mi = unreal.load_asset(GRAVA_MUNDO) if EAL.does_asset_exist(GRAVA_MUNDO) else \
        unreal.AssetToolsHelpers.get_asset_tools().create_asset(GRAVA_MUNDO.rsplit("/", 1)[1], GRAVA_MUNDO.rsplit("/", 1)[0],
                                                                unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, unreal.load_asset(GRAVA))
    MEL.set_material_instance_static_switch_parameter_value(mi, "Proyeccion_mundo", True)
    MEL.update_material_instance(mi)
    EAL.save_asset(GRAVA_MUNDO, only_if_is_dirty=False)
    return mi


def main():
    emp = unreal.load_asset(EMPEDRADO)
    if emp is None:
        raise RuntimeError("Falta MI_Oakhaven_Empedrado (ejecutar antes rampa_hotel.py)")
    grava = grava_mundo()
    rampas = 0
    for a in EAS.get_all_level_actors():
        if unreal.Name(ETIQUETA) in a.tags:
            EAS.destroy_actor(a)
        elif str(a.get_folder_path()).endswith("Rampa_de_carros"):
            c = a.get_component_by_class(unreal.StaticMeshComponent)
            for i in range(c.get_num_materials()):
                c.set_material(i, emp)
            rampas += 1
    cubo = unreal.load_asset("/Engine/BasicShapes/Cube.Cube")
    for k, (x0, x1, y0, y1) in enumerate(TRAMOS, 1):
        a = EAS.spawn_actor_from_object(cubo, unreal.Vector((x0 + x1) * 50, (y0 + y1) * 50, Z_TERRAZA + 1.5 - GRUESO_CM / 2 + 0.5),
                                        unreal.Rotator(0, 0, 0))
        a.set_actor_scale3d(unreal.Vector(x1 - x0, y1 - y0, GRUESO_CM / 100))
        a.set_actor_label("Camino_de_carros_%02d" % k); a.set_folder_path(CARPETA)
        a.tags = [unreal.Name(ETIQUETA)]
        c = a.static_mesh_component
        c.set_material(0, grava); c.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    unreal.log("Oakhaven · carros: rampa empedrada (%d), camino de carros en %d tramos" % (rampas, len(TRAMOS)))


main()
