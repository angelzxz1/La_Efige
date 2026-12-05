# -*- coding: utf-8 -*-
"""LA EFIGE · Material maestro de Oakhaven (M_Oakhaven_Superficie).

Todos los Megascans se usan a través de una instancia de este material, nunca con su material original
(CLAUDE.md, 14-fab-lista-de-compra.md). Lleva la paleta de la biblia en los parámetros:
  · Desaturacion (0–1): exteriores ≤ 12 % de saturación → por defecto 0,85. Las excepciones (ladrillo del
    hotel, verde de los invernaderos y del huerto) bajan este valor en su instancia.
  · Tinte y Brillo: empujan el color hacia los hex de 01_paletas.png; el suelo nunca más claro que el cielo.
  · Humedad (0–1): oscurece y quita rugosidad (pizarra mojada, piedra tras la lluvia).
  · Tiling: repeticiones por unidad de UV.
Texturas de Megascans (importadas por Fab): Albedo (sRGB), Normal y ORD (R = oclusión, G = rugosidad,
B = desplazamiento, sin usar aquí).

Ejecutar en el editor:  py ".../Scripts/material_maestro.py"
Se puede repetir: si el material ya existe, lo rehace con los mismos nombres de parámetro, y las instancias
que cuelguen de él siguen funcionando.
"""
import unreal

RUTA = "/Game/Efige/Materiales"
NOMBRE = "M_Oakhaven_Superficie"
MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary


def _tex(ruta):
    t = unreal.load_asset(ruta)
    if t is None:
        raise RuntimeError("Falta la textura por defecto %s" % ruta)
    return t


def _ord_defecto():
    """Textura blanca lineal (compresión Masks, como el ORD de Megascans) para que el material compile sin assets."""
    ruta = "%s/T_Oakhaven_ORD_Defecto" % RUTA
    if not EAL.does_asset_exist(ruta):
        EAL.duplicate_asset("/Engine/EngineResources/WhiteSquareTexture", ruta)
    t = unreal.load_asset(ruta)
    t.set_editor_property("srgb", False)
    t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
    EAL.save_asset(ruta, only_if_is_dirty=False)
    return ruta


def construir():
    ruta_ord = _ord_defecto()
    ruta = "%s/%s" % (RUTA, NOMBRE)
    if EAL.does_asset_exist(ruta):
        m = unreal.load_asset(ruta)
        MEL.delete_all_material_expressions(m)
    else:
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(NOMBRE, RUTA, unreal.Material, unreal.MaterialFactoryNew())

    for uso in ("used_with_nanite", "used_with_static_lighting"):   # el hotel y los Megascans van con Nanite
        try:
            m.set_editor_property(uso, True)
        except Exception:
            pass
    x = -1400

    def nodo(clase, px, py):
        return MEL.create_material_expression(m, clase, px, py)

    def escalar(nombre, valor, px, py, grupo):
        n = nodo(unreal.MaterialExpressionScalarParameter, px, py)
        n.set_editor_property("parameter_name", nombre)
        n.set_editor_property("default_value", valor)
        n.set_editor_property("group", grupo)
        return n

    # UV con tiling
    uv = nodo(unreal.MaterialExpressionTextureCoordinate, x - 400, 0)
    tiling = escalar("Tiling", 1.0, x - 400, 120, "Superficie")
    uvt = nodo(unreal.MaterialExpressionMultiply, x - 200, 40)
    MEL.connect_material_expressions(uv, "", uvt, "A")
    MEL.connect_material_expressions(tiling, "", uvt, "B")

    def textura(nombre, defecto, py, tipo):
        n = nodo(unreal.MaterialExpressionTextureSampleParameter2D, x, py)
        n.set_editor_property("parameter_name", nombre)
        n.set_editor_property("texture", _tex(defecto))
        n.set_editor_property("sampler_type", tipo)
        n.set_editor_property("group", "Texturas")
        MEL.connect_material_expressions(uvt, "", n, "UVs")
        return n

    alb = textura("Albedo", "/Engine/EngineMaterials/DefaultDiffuse", -300, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    nor = textura("Normal", "/Engine/EngineMaterials/FlatNormal", 100, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    ord_ = textura("ORD", ruta_ord, 500, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)

    # Color: desaturar → tinte → brillo → humedad
    des = nodo(unreal.MaterialExpressionDesaturation, x + 300, -300)
    MEL.connect_material_expressions(alb, "RGB", des, "")
    fdes = escalar("Desaturacion", 0.85, x + 100, -160, "Paleta")
    MEL.connect_material_expressions(fdes, "", des, "Fraction")

    tinte = nodo(unreal.MaterialExpressionVectorParameter, x + 300, -480)
    tinte.set_editor_property("parameter_name", "Tinte")
    tinte.set_editor_property("default_value", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
    tinte.set_editor_property("group", "Paleta")
    col = nodo(unreal.MaterialExpressionMultiply, x + 550, -360)
    MEL.connect_material_expressions(des, "", col, "A")
    MEL.connect_material_expressions(tinte, "", col, "B")

    brillo = escalar("Brillo", 1.0, x + 550, -200, "Paleta")
    col2 = nodo(unreal.MaterialExpressionMultiply, x + 750, -320)
    MEL.connect_material_expressions(col, "", col2, "A")
    MEL.connect_material_expressions(brillo, "", col2, "B")

    humedad = escalar("Humedad", 0.0, x + 750, -120, "Clima")
    oscuro = nodo(unreal.MaterialExpressionMultiply, x + 950, -260)       # mojado = 60 % del color
    MEL.connect_material_expressions(col2, "", oscuro, "A")
    k = nodo(unreal.MaterialExpressionConstant, x + 950, -160); k.set_editor_property("r", 0.6)
    MEL.connect_material_expressions(k, "", oscuro, "B")
    base = nodo(unreal.MaterialExpressionLinearInterpolate, x + 1150, -320)
    MEL.connect_material_expressions(col2, "", base, "A")
    MEL.connect_material_expressions(oscuro, "", base, "B")
    MEL.connect_material_expressions(humedad, "", base, "Alpha")
    MEL.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)

    # Rugosidad: ORD.G × multiplicador, y la humedad la baja hasta 0,15
    rmul = escalar("Rugosidad", 1.0, x + 300, 640, "Superficie")
    rug = nodo(unreal.MaterialExpressionMultiply, x + 550, 520)
    MEL.connect_material_expressions(ord_, "G", rug, "A")
    MEL.connect_material_expressions(rmul, "", rug, "B")
    k2 = nodo(unreal.MaterialExpressionConstant, x + 750, 640); k2.set_editor_property("r", 0.15)
    rfin = nodo(unreal.MaterialExpressionLinearInterpolate, x + 950, 520)
    MEL.connect_material_expressions(rug, "", rfin, "A")
    MEL.connect_material_expressions(k2, "", rfin, "B")
    MEL.connect_material_expressions(humedad, "", rfin, "Alpha")
    MEL.connect_material_property(rfin, "", unreal.MaterialProperty.MP_ROUGHNESS)

    # Oclusión y normal (con intensidad)
    MEL.connect_material_property(ord_, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    fnor = escalar("Intensidad_normal", 1.0, x + 300, 260, "Superficie")
    nflat = nodo(unreal.MaterialExpressionConstant3Vector, x + 300, 360)
    nflat.set_editor_property("constant", unreal.LinearColor(0, 0, 1, 1))
    nfin = nodo(unreal.MaterialExpressionLinearInterpolate, x + 550, 160)
    MEL.connect_material_expressions(nflat, "", nfin, "A")
    MEL.connect_material_expressions(nor, "RGB", nfin, "B")
    MEL.connect_material_expressions(fnor, "", nfin, "Alpha")
    MEL.connect_material_property(nfin, "", unreal.MaterialProperty.MP_NORMAL)

    MEL.layout_material_expressions(m)
    MEL.recompile_material(m)
    EAL.save_asset(ruta, only_if_is_dirty=False)
    params = [str(p) for p in MEL.get_scalar_parameter_names(m)] + [str(p) for p in MEL.get_vector_parameter_names(m)] \
        + [str(p) for p in MEL.get_texture_parameter_names(m)]
    unreal.log("Oakhaven · material maestro: %s · parámetros %s" % (ruta, params))


construir()
