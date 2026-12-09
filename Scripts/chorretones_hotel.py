# -*- coding: utf-8 -*-
"""LA EFIGE · Los chorretones bajo los alféizares del Grand Hotel Heinrich (8-XII-2026).

En Blender (REA_Chorreton) son una mancha de alfa: oscura arriba, bajo la piedra del alféizar, que se deshace hacia
abajo en hilos de ruido. Al exportar se perdió el alfa y en Unreal salían como 24 rectángulos negros opacos.

Ahora son de M_Oakhaven_Chorreton: modulado (multiplica lo que hay detrás: oscurece el ladrillo sin taparlo), sin
luz propia. La opacidad es la de Blender:
  · de arriba abajo, (altura relativa en la pieza)^1,1 (en Blender 2,2; en Unreal se veía poco) → fuerte bajo el alféizar, nada abajo. La altura sale de la
    caja del actor (ObjectPositionWS ± ObjectBounds/2), así vale para las dos mallas y cualquier tamaño;
  · por hilos: ruido estirado en vertical (UV0 en metros: ~35 hilos por metro de ancho, ~2,6 por metro de alto),
    recortado de 0,42 a 0,70;
  · por 0,85 (Fuerza), hacia el Tono (0,24 · 0,21 · 0,18: multiplica el ladrillo).
MI_Hotel_REA_Chorreton pasa a ser hija de M_Oakhaven_Chorreton (las mallas no cambian). importar_hotel.py llama a
chorreton() para mantenerlo al volver a importar.
  py ".../Scripts/chorretones_hotel.py"
"""
import unreal

RUTA = "/Game/Efige/Materiales/M_Oakhaven_Chorreton"
MI = "/Game/Efige/Hotel/Materiales/MI_Hotel_REA_Chorreton"
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary


def material():
    if EAL.does_asset_exist(RUTA):
        m = unreal.load_asset(RUTA); MEL.delete_all_material_expressions(m)
    else:
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_Oakhaven_Chorreton", "/Game/Efige/Materiales",
                                                                    unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MODULATE)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", False)

    def e(clase, x, y, **props):
        n = MEL.create_material_expression(m, clase, x, y)
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n

    def c(a, sa, b, sb):
        MEL.connect_material_expressions(a, sa, b, sb)

    def p(nombre, v, x, y):
        return e(unreal.MaterialExpressionScalarParameter, x, y, parameter_name=nombre, default_value=v, group="Chorreton")

    # ── altura relativa dentro de la pieza (0 abajo, 1 arriba) ──
    wp = e(unreal.MaterialExpressionWorldPosition, -1600, -200)
    op = e(unreal.MaterialExpressionObjectPositionWS, -1600, -80)
    ob = e(unreal.MaterialExpressionObjectBounds, -1600, 40)
    wz = e(unreal.MaterialExpressionComponentMask, -1400, -200, r=False, g=False, b=True, a=False); c(wp, "", wz, "")
    oz = e(unreal.MaterialExpressionComponentMask, -1400, -80, r=False, g=False, b=True, a=False); c(op, "", oz, "")
    bz = e(unreal.MaterialExpressionComponentMask, -1400, 40, r=False, g=False, b=True, a=False); c(ob, "", bz, "")
    rel = e(unreal.MaterialExpressionSubtract, -1250, -150); c(wz, "", rel, "A"); c(oz, "", rel, "B")
    div = e(unreal.MaterialExpressionDivide, -1100, -100); c(rel, "", div, "A"); c(bz, "", div, "B")
    alt = e(unreal.MaterialExpressionAdd, -950, -100, const_b=0.5); c(div, "", alt, "A")
    alt_s = e(unreal.MaterialExpressionSaturate, -820, -100); c(alt, "", alt_s, "")
    caida = e(unreal.MaterialExpressionPower, -680, -100); c(alt_s, "", caida, "Base"); c(p("Caida", 1.1, -820, 0), "", caida, "Exp")

    # ── hilos: ruido estirado en vertical ──
    uv = e(unreal.MaterialExpressionTextureCoordinate, -1600, 250)
    esc = e(unreal.MaterialExpressionMultiply, -1400, 250, const_b=0.0); c(uv, "", esc, "A")
    k = e(unreal.MaterialExpressionConstant2Vector, -1600, 360, r=22.0, g=1.8); c(k, "", esc, "B")
    ruido = e(unreal.MaterialExpressionNoise, -1200, 250, scale=1.0, quality=2, levels=2, output_min=0.0, output_max=1.0,
              noise_function=unreal.NoiseFunction.NOISEFUNCTION_GRADIENT_ALU)
    pos3 = e(unreal.MaterialExpressionAppendVector, -1300, 250)
    c(esc, "", pos3, "A"); c(e(unreal.MaterialExpressionConstant, -1400, 360, r=0.0), "", pos3, "B")
    c(pos3, "", ruido, "World Position")   # (el pin se llama así aunque reciba UV)
    # recorte 0,42 → 0,70 (map range): saturate((n − 0,42) / 0,28)
    menos = e(unreal.MaterialExpressionSubtract, -1000, 250, const_b=0.42); c(ruido, "", menos, "A")
    entre = e(unreal.MaterialExpressionDivide, -880, 250, const_b=0.28); c(menos, "", entre, "A")
    hilos = e(unreal.MaterialExpressionSaturate, -760, 250); c(entre, "", hilos, "")

    # ── opacidad y color modulado: lerp(1, Tono, opacidad) ──
    a1 = e(unreal.MaterialExpressionMultiply, -550, 50); c(caida, "", a1, "A"); c(hilos, "", a1, "B")
    a2 = e(unreal.MaterialExpressionMultiply, -420, 50); c(a1, "", a2, "A"); c(p("Fuerza", 0.85, -550, 180), "", a2, "B")
    tono = e(unreal.MaterialExpressionVectorParameter, -420, -150, parameter_name="Tono", group="Chorreton",
             default_value=unreal.LinearColor(0.24, 0.21, 0.18, 1))
    blanco = e(unreal.MaterialExpressionConstant3Vector, -420, -260, constant=unreal.LinearColor(1, 1, 1, 1))
    lerp = e(unreal.MaterialExpressionLinearInterpolate, -220, -150)
    c(blanco, "", lerp, "A"); c(tono, "", lerp, "B"); c(a2, "", lerp, "Alpha")
    MEL.connect_material_property(lerp, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m)
    EAL.save_asset(RUTA, only_if_is_dirty=False)
    return m


def sin_nanite(carpeta="/Game/Efige/Hotel"):
    """Nanite sólo pinta materiales opacos o enmascarados: con vidrio (translúcido) o chorretón (modulado) la pieza
    se pinta mal. A esas mallas se les quita Nanite (son pocas y pequeñas: ventanas, miradores, chorretones).
    importar_hotel.py tiene la misma función (sin_nanite) para después de volver a importar."""
    buenos = (unreal.BlendMode.BLEND_OPAQUE, unreal.BlendMode.BLEND_MASKED)
    n = 0
    for ruta in EAL.list_assets(carpeta, recursive=True, include_folder=False):
        d = EAL.find_asset_data(ruta)
        if str(d.asset_class_path.asset_name) != "StaticMesh":
            continue
        sm = d.get_asset()
        ns = sm.get_editor_property("nanite_settings")
        if not ns.enabled:
            continue
        mats = [s.material_interface for s in sm.get_editor_property("static_materials") if s.material_interface]
        if all(mt.get_base_material().get_editor_property("blend_mode") in buenos for mt in mats):
            continue
        ns.set_editor_property("enabled", False)
        sm.set_editor_property("nanite_settings", ns)
        EAL.save_asset(ruta.split(".")[0], only_if_is_dirty=False)
        n += 1
        unreal.log("Oakhaven · sin Nanite: %s" % sm.get_name())
    unreal.log("Oakhaven · sin Nanite: %d mallas" % n)


def main():
    m = material()
    mi = unreal.load_asset(MI)
    MEL.clear_all_material_instance_parameters(mi)
    MEL.set_material_instance_parent(mi, m)
    MEL.update_material_instance(mi)
    EAL.save_asset(MI, only_if_is_dirty=False)
    unreal.log("Oakhaven · chorretones: %s con %s" % (MI.split("/")[-1], RUTA.split("/")[-1]))
    sin_nanite()


main()
