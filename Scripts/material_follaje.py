# -*- coding: utf-8 -*-
"""LA EFIGE · Material maestro de follaje de Oakhaven (M_Oakhaven_Follaje).

Hermano de M_Oakhaven_Superficie para las plantas de Megascans (hojas con recorte): la hiedra del hotel y lo que venga.
Las plantas de Megascans se usan siempre a través de una instancia de éste, nunca con su material original (M_MS_Foliage).
  · Enmascarado (recorte por la opacidad), dos caras, modelo de sombreado «Two Sided Foliage» (la luz pasa la hoja).
  · Paleta, como en el de superficie: Desaturacion (0–1, exteriores ≤ 12 % → por defecto 0,85), Tinte, Brillo.
    La hiedra seca de las alas muertas: Desaturacion 1 y Tinte pardo (importar_hotel.py, hiedra_fab).
  · Translucidez (0–1): cuánta luz deja pasar la hoja (color del dorso = color de la hoja × ORT.B × Translucidez).
  · Rugosidad (multiplicador) e Intensidad_normal.
  · Recorte (0–1): umbral de la opacidad.
Sin viento (la hiedra está pegada al muro) y sin proyección triplanar: las plantas traen sus UV.
Texturas de Megascans (importadas por Fab): Albedo («_B», sRGB, opacidad en el alfa), Normal («_N»),
ORT («_ORT»: R = oclusión, G = rugosidad, B = translucidez).

Ejecutar en el editor:  py ".../Scripts/material_follaje.py"
Se puede repetir: rehace el material con los mismos nombres de parámetro y las instancias siguen funcionando.
"""
import unreal

RUTA = "/Game/Efige/Materiales"
NOMBRE = "M_Oakhaven_Follaje"
MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary


def construir():
    ruta = "%s/%s" % (RUTA, NOMBRE)
    if EAL.does_asset_exist(ruta):
        m = unreal.load_asset(ruta)
        MEL.delete_all_material_expressions(m)
    else:
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(NOMBRE, RUTA, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    m.set_editor_property("two_sided", True)
    for uso in ("used_with_nanite", "used_with_instanced_static_meshes", "used_with_static_lighting"):
        try:
            m.set_editor_property(uso, True)
        except Exception:
            pass

    def nodo(clase, px, py):
        return MEL.create_material_expression(m, clase, px, py)

    def con(a, salida, b, entrada=""):
        if not MEL.connect_material_expressions(a, salida, b, entrada):
            raise RuntimeError("No se pudo conectar %s[%s] → %s[%s]" % (a.get_class().get_name(), salida, b.get_class().get_name(), entrada))

    def escalar(nombre, valor, px, py, grupo):
        n = nodo(unreal.MaterialExpressionScalarParameter, px, py)
        n.set_editor_property("parameter_name", nombre); n.set_editor_property("default_value", valor)
        n.set_editor_property("group", grupo)
        return n

    def op(clase, a, b=None, px=0, py=0, sa="", sb=""):
        n = nodo(clase, px, py)
        con(a, sa, n, "A")
        if b is not None:
            con(b, sb, n, "B")
        return n

    def textura(nombre, defecto, px, py, tipo):
        n = nodo(unreal.MaterialExpressionTextureSampleParameter2D, px, py)
        n.set_editor_property("parameter_name", nombre)
        n.set_editor_property("texture", unreal.load_asset(defecto))
        n.set_editor_property("sampler_type", tipo)
        n.set_editor_property("group", "Texturas")
        return n

    x = -1200
    alb = textura("Albedo", "/Engine/EngineMaterials/DefaultDiffuse", x, -600, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    nor = textura("Normal", "/Engine/EngineMaterials/FlatNormal", x, 300, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    ort = textura("ORT", "/Game/Efige/Materiales/T_Oakhaven_ORD_Defecto", x, 800, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)

    # Color: desaturar → tinte → brillo
    des = nodo(unreal.MaterialExpressionDesaturation, x + 400, -600); con(alb, "RGB", des)
    con(escalar("Desaturacion", 0.85, x + 250, -450, "Paleta"), "", des, "Fraction")
    tinte = nodo(unreal.MaterialExpressionVectorParameter, x + 400, -800)
    tinte.set_editor_property("parameter_name", "Tinte"); tinte.set_editor_property("group", "Paleta")
    tinte.set_editor_property("default_value", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
    col = op(unreal.MaterialExpressionMultiply, des, tinte, x + 650, -700)
    col = op(unreal.MaterialExpressionMultiply, col, escalar("Brillo", 1.0, x + 650, -550, "Paleta"), x + 850, -650)
    MEL.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)

    # Opacidad (alfa del albedo) con umbral propio
    recorte = escalar("Recorte", 0.33, x + 400, -300, "Hoja")
    m.set_editor_property("opacity_mask_clip_value", 0.5)
    # (alfa − recorte) + 0,5: el umbral del material queda en 0,5 y se ajusta por instancia sin recompilar
    resta = op(unreal.MaterialExpressionSubtract, alb, recorte, x + 600, -350, sa="A")
    sumar = nodo(unreal.MaterialExpressionAdd, x + 800, -350); con(resta, "", sumar, "A"); sumar.set_editor_property("const_b", 0.5)
    MEL.connect_material_property(sumar, "", unreal.MaterialProperty.MP_OPACITY_MASK)

    # Translucidez: el dorso deja pasar la luz con el color de la hoja
    trans = op(unreal.MaterialExpressionMultiply, col, ort, x + 1000, 700, sb="B")
    trans = op(unreal.MaterialExpressionMultiply, trans, escalar("Translucidez", 0.6, x + 1000, 850, "Hoja"), x + 1200, 750)
    MEL.connect_material_property(trans, "", unreal.MaterialProperty.MP_SUBSURFACE_COLOR)

    rug = op(unreal.MaterialExpressionMultiply, ort, escalar("Rugosidad", 1.0, x + 400, 950, "Hoja"), x + 600, 900, sa="G")
    MEL.connect_material_property(rug, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(ort, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)

    plano = nodo(unreal.MaterialExpressionConstant3Vector, x + 300, 200)
    plano.set_editor_property("constant", unreal.LinearColor(0, 0, 1, 1))
    nfin = nodo(unreal.MaterialExpressionLinearInterpolate, x + 500, 300)
    con(plano, "", nfin, "A"); con(nor, "RGB", nfin, "B")
    con(escalar("Intensidad_normal", 1.0, x + 300, 400, "Hoja"), "", nfin, "Alpha")
    MEL.connect_material_property(nfin, "", unreal.MaterialProperty.MP_NORMAL)

    MEL.layout_material_expressions(m)
    MEL.recompile_material(m)
    EAL.save_asset(ruta, only_if_is_dirty=False)
    params = [str(p) for p in MEL.get_scalar_parameter_names(m)] + [str(p) for p in MEL.get_vector_parameter_names(m)] \
        + [str(p) for p in MEL.get_texture_parameter_names(m)]
    unreal.log("Oakhaven · material de follaje: %s · parámetros %s" % (ruta, params))


construir()
