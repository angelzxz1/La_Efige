# -*- coding: utf-8 -*-
"""LA EFIGE · El vidrio de las ventanas del Grand Hotel Heinrich (8-XII-2026).

Hasta hoy los cristales (HOT_Vidrio) eran una superficie opaca más del maestro de Oakhaven. Ahora son vidrio:
M_Oakhaven_Vidrio, translúcido, de las dos caras, con el brillo de la superficie calculado por píxel (Surface
ForwardShading) para que refleje. De frente deja ver (opacidad 0,12); de canto refleja casi todo (0,65, Fresnel).
Así sale sola la regla de luz y cristal (biblia): con la habitación encendida y la noche fuera, lo que domina en el
vidrio es el reflejo del cuarto (espejo); apagada, se ve fuera.

MI_Hotel_HOT_Vidrio pasa a ser hija de M_Oakhaven_Vidrio (las mallas no cambian). importar_hotel.py llama a
vidrio() para mantenerlo al volver a importar.
  py ".../Scripts/vidrios_hotel.py"
"""
import unreal

RUTA = "/Game/Efige/Materiales/M_Oakhaven_Vidrio"
MI = "/Game/Efige/Hotel/Materiales/MI_Hotel_HOT_Vidrio"
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary


def material():
    if EAL.does_asset_exist(RUTA):
        m = unreal.load_asset(RUTA); MEL.delete_all_material_expressions(m)
    else:
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_Oakhaven_Vidrio", "/Game/Efige/Materiales", unreal.Material,
                                                                    unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    m.set_editor_property("two_sided", True)
    m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)

    def p(nombre, v, x, y):
        n = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, x, y)
        n.set_editor_property("parameter_name", nombre); n.set_editor_property("default_value", v); n.set_editor_property("group", "Vidrio")
        return n
    color = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -500, -200)
    color.set_editor_property("parameter_name", "Color"); color.set_editor_property("group", "Vidrio")
    color.set_editor_property("default_value", unreal.LinearColor(0.045, 0.055, 0.055, 1))
    frente, canto = p("Opacidad_frente", 0.12, -700, 100), p("Opacidad_canto", 0.65, -700, 200)
    fres = MEL.create_material_expression(m, unreal.MaterialExpressionFresnel, -700, 320)
    fres.set_editor_property("exponent", 4.0); fres.set_editor_property("base_reflect_fraction", 0.04)
    lerp = MEL.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, -400, 150)
    MEL.connect_material_expressions(frente, "", lerp, "A"); MEL.connect_material_expressions(canto, "", lerp, "B")
    MEL.connect_material_expressions(fres, "", lerp, "Alpha")
    MEL.connect_material_property(color, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(lerp, "", unreal.MaterialProperty.MP_OPACITY)
    MEL.connect_material_property(p("Rugosidad", 0.05, -400, 400), "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(p("Especular", 1.0, -400, 500), "", unreal.MaterialProperty.MP_SPECULAR)
    MEL.recompile_material(m)
    EAL.save_asset(RUTA, only_if_is_dirty=False)
    return m


def main():
    m = material()
    mi = unreal.load_asset(MI)
    MEL.clear_all_material_instance_parameters(mi)
    MEL.set_material_instance_parent(mi, m)
    MEL.update_material_instance(mi)
    EAL.save_asset(MI, only_if_is_dirty=False)
    unreal.log("Oakhaven · vidrio: %s con %s" % (MI.split("/")[-1], RUTA.split("/")[-1]))


main()
