# -*- coding: utf-8 -*-
"""LA EFIGE · Material maestro de Oakhaven (M_Oakhaven_Superficie).

Todos los Megascans se usan a través de una instancia de este material, nunca con su material original
(CLAUDE.md, 14-fab-lista-de-compra.md). Lleva la paleta de la biblia en los parámetros:
  · Desaturacion (0–1): exteriores ≤ 12 % de saturación → por defecto 0,85. Las excepciones (ladrillo del
    hotel, verde de los invernaderos y del huerto) bajan este valor en su instancia.
  · Tinte y Brillo: empujan el color hacia los hex de 01_paletas.png; el suelo nunca más claro que el cielo.
  · Humedad (0–1): oscurece y quita rugosidad (pizarra mojada, piedra tras la lluvia).
  · Tiling: repeticiones por unidad de UV (en U). Proporcion: ancho/alto de la textura en metros, para las que no son
    cuadradas (4×2 m → 2): la V se repite Tiling × Proporcion.
  · Rugosidad_sola (interruptor estático): la textura ORD es sólo rugosidad en gris (telas): rugosidad = R, sin oclusión.
  · Proyeccion_mundo (interruptor estático) y Tamano_mundo_m: para mallas sin UV la textura se proyecta desde el
    mundo por los tres ejes (triplanar); una repetición cubre Tamano_mundo_m metros. El hotel ya no lo usa: trae
    UV0 en metros desde Blender y va por UV con Tiling = 1 / metros por repetición.
    Cuesta 3 lecturas por textura: sólo se enciende en las instancias que lo necesitan.
Texturas de Megascans (importadas por Fab): Albedo (sRGB, «_B»), Normal («_N») y ORD/ORM (R = oclusión, G = rugosidad;
B sin usar).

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

    def con(a, salida, b, entrada=""):
        if not MEL.connect_material_expressions(a, salida, b, entrada):
            raise RuntimeError("No se pudo conectar %s[%s] → %s[%s]" % (a.get_class().get_name(), salida, b.get_class().get_name(), entrada))

    def escalar(nombre, valor, px, py, grupo):
        n = nodo(unreal.MaterialExpressionScalarParameter, px, py)
        n.set_editor_property("parameter_name", nombre)
        n.set_editor_property("default_value", valor)
        n.set_editor_property("group", grupo)
        return n

    def op(clase, a, b=None, px=0, py=0, sa="", sb="", const_b=None):
        n = nodo(clase, px, py)
        con(a, sa, n, "A")
        if b is not None:
            con(b, sb, n, "B")
        elif const_b is not None:
            n.set_editor_property("const_b", const_b)
        return n

    def mascara(a, canales, px, py, salida=""):
        n = nodo(unreal.MaterialExpressionComponentMask, px, py)
        for c in "rgba":
            n.set_editor_property(c, c in canales)
        con(a, salida, n)
        return n

    def unir(a, b, px, py):
        n = nodo(unreal.MaterialExpressionAppendVector, px, py)
        con(a, "", n, "A"); con(b, "", n, "B")
        return n

    def constante(v, px, py):
        n = nodo(unreal.MaterialExpressionConstant, px, py); n.set_editor_property("r", v); return n

    def interruptor(si, no, px, py, nombre="Proyeccion_mundo"):
        n = nodo(unreal.MaterialExpressionStaticSwitchParameter, px, py)
        n.set_editor_property("parameter_name", nombre)
        n.set_editor_property("default_value", False)
        n.set_editor_property("group", "Superficie")
        con(si, "", n, "True"); con(no, "", n, "False")
        return n

    # ── Coordenadas: UV × Tiling, o proyección desde el mundo (triplanar) para mallas sin UV (el hotel de Blender)
    uv = nodo(unreal.MaterialExpressionTextureCoordinate, x - 1600, 0)
    tiling = escalar("Tiling", 1.0, x - 1600, 120, "Superficie")
    prop = escalar("Proporcion", 1.0, x - 1600, 220, "Superficie")        # ancho/alto de la textura en metros (4×2 m → 2)
    tilv = op(unreal.MaterialExpressionMultiply, tiling, prop, x - 1500, 200)
    uvt = op(unreal.MaterialExpressionMultiply, uv, unir(tiling, tilv, x - 1450, 140), x - 1400, 40)

    wp = nodo(unreal.MaterialExpressionWorldPosition, x - 1800, 400)
    tam = escalar("Tamano_mundo_m", 2.0, x - 1800, 520, "Superficie")      # metros que cubre una repetición
    tamcm = op(unreal.MaterialExpressionMultiply, tam, None, x - 1650, 520, const_b=100.0)
    P = op(unreal.MaterialExpressionDivide, wp, tamcm, x - 1500, 420)
    px_, py_, pz_ = (mascara(P, c, x - 1350, 300 + i * 90) for i, c in enumerate("rgb"))
    menos_z = op(unreal.MaterialExpressionMultiply, pz_, None, x - 1200, 480, const_b=-1.0)   # V hacia abajo: textura derecha
    uvX = unir(py_, menos_z, x - 1050, 300)      # caras que miran al norte/sur
    uvY = unir(px_, menos_z, x - 1050, 400)      # caras que miran al este/oeste
    uvZ = unir(px_, py_, x - 1050, 500)          # suelos y tejados poco inclinados

    vn = nodo(unreal.MaterialExpressionVertexNormalWS, x - 1500, 700)
    ab = nodo(unreal.MaterialExpressionAbs, x - 1350, 700); con(vn, "", ab)
    pw = nodo(unreal.MaterialExpressionPower, x - 1200, 700); con(ab, "", pw, "Base"); pw.set_editor_property("const_exponent", 4.0)
    unos = nodo(unreal.MaterialExpressionConstant3Vector, x - 1200, 800); unos.set_editor_property("constant", unreal.LinearColor(1, 1, 1, 1))
    suma = op(unreal.MaterialExpressionDotProduct, pw, unos, x - 1050, 760)
    w = op(unreal.MaterialExpressionDivide, pw, suma, x - 900, 700)
    wX, wY, wZ = (mascara(w, c, x - 750, 650 + i * 90) for i, c in enumerate("rgb"))

    def textura(nombre, defecto, py, tipo):
        """Devuelve (salida UV, salida triplanar) de la textura «nombre» (RGB)."""
        def muestra(coord, dx, dy):
            n = nodo(unreal.MaterialExpressionTextureSampleParameter2D, x + dx, py + dy)
            n.set_editor_property("parameter_name", nombre)
            n.set_editor_property("texture", _tex(defecto))
            n.set_editor_property("sampler_type", tipo)
            n.set_editor_property("group", "Texturas")
            con(coord, "", n, "UVs")
            return n
        s_uv = muestra(uvt, 0, 0)
        sx, sy, sz = muestra(uvX, -400, -150), muestra(uvY, -400, 0), muestra(uvZ, -400, 150)
        mx = op(unreal.MaterialExpressionMultiply, sx, wX, x - 200, py - 150, sa="RGB")
        my = op(unreal.MaterialExpressionMultiply, sy, wY, x - 200, py, sa="RGB")
        mz = op(unreal.MaterialExpressionMultiply, sz, wZ, x - 200, py + 150, sa="RGB")
        tri = op(unreal.MaterialExpressionAdd, op(unreal.MaterialExpressionAdd, mx, my, x - 100, py), mz, x, py + 60)
        return s_uv, (sx, sy, sz), tri

    alb_uv, _, alb_tri = textura("Albedo", "/Engine/EngineMaterials/DefaultDiffuse", -900, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    nor_uv, (nX, nY, nZ), _ = textura("Normal", "/Engine/EngineMaterials/FlatNormal", 1300, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    ord_uv, _, ord_tri = textura("ORD", ruta_ord, 2200, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)

    alb = interruptor(alb_tri, mascara(alb_uv, "rgb", x + 150, -800, "RGB"), x + 300, -900)
    ord_ = interruptor(ord_tri, mascara(ord_uv, "rgb", x + 150, 2300, "RGB"), x + 300, 2200)

    # Color: desaturar → tinte → brillo → humedad
    des = nodo(unreal.MaterialExpressionDesaturation, x + 600, -900)
    con(alb, "", des)
    fdes = escalar("Desaturacion", 0.85, x + 450, -760, "Paleta")
    con(fdes, "", des, "Fraction")
    tinte = nodo(unreal.MaterialExpressionVectorParameter, x + 600, -1080)
    tinte.set_editor_property("parameter_name", "Tinte")
    tinte.set_editor_property("default_value", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
    tinte.set_editor_property("group", "Paleta")
    col = op(unreal.MaterialExpressionMultiply, des, tinte, x + 850, -960)
    # Bandas (interruptor estático, sólo el ladrillo del hotel): hiladas crema cada 1,20 m, contadas por la V de la UV
    # (en metros; blender_exportar_hotel.py lleva las juntas a V ≡ Banda_origen − k·Hilada_m, y la V baja hacia arriba).
    # hilada u = (Banda_origen − V) / Hilada_m; banda si (u − Banda_inicio) mód Banda_periodo < Banda_hiladas.
    vV = mascara(uv, "g", x + 300, -1500)
    origen = escalar("Banda_origen", 0.937354, x + 300, -1400, "Bandas")
    hil = escalar("Hilada_m", 0.075, x + 300, -1320, "Bandas")
    ini = escalar("Banda_inicio", 7.0, x + 300, -1240, "Bandas")
    per = escalar("Banda_periodo", 16.0, x + 300, -1160, "Bandas")
    nb = escalar("Banda_hiladas", 2.0, x + 300, -1080, "Bandas")
    u_ = op(unreal.MaterialExpressionDivide, op(unreal.MaterialExpressionSubtract, origen, vV, x + 450, -1450), hil, x + 550, -1450)
    fr = nodo(unreal.MaterialExpressionFrac, x + 750, -1450)
    con(op(unreal.MaterialExpressionDivide, op(unreal.MaterialExpressionSubtract, u_, ini, x + 650, -1450), per, x + 700, -1400), "", fr)
    umbral = op(unreal.MaterialExpressionDivide, nb, per, x + 750, -1300)
    banda = nodo(unreal.MaterialExpressionSaturate, x + 950, -1400)
    con(op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionSubtract, umbral, fr, x + 850, -1400), None, x + 900, -1400,
           const_b=4000.0), "", banda)
    gris = nodo(unreal.MaterialExpressionDesaturation, x + 750, -1200); con(alb, "", gris)
    con(constante(1.0, x + 650, -1150), "", gris, "Fraction")
    ctinte = nodo(unreal.MaterialExpressionVectorParameter, x + 750, -1100)
    ctinte.set_editor_property("parameter_name", "Banda_tinte"); ctinte.set_editor_property("group", "Bandas")
    ctinte.set_editor_property("default_value", unreal.LinearColor(3.0, 2.5, 1.5, 1.0))
    crema = op(unreal.MaterialExpressionMultiply, gris, ctinte, x + 900, -1200)
    conb = nodo(unreal.MaterialExpressionLinearInterpolate, x + 1050, -1250)
    con(col, "", conb, "A"); con(crema, "", conb, "B"); con(banda, "", conb, "Alpha")
    col = interruptor(conb, col, x + 1150, -1100, "Bandas")
    brillo = escalar("Brillo", 1.0, x + 850, -800, "Paleta")
    col2 = op(unreal.MaterialExpressionMultiply, col, brillo, x + 1050, -920)
    humedad = escalar("Humedad", 0.0, x + 1050, -720, "Clima")
    oscuro = op(unreal.MaterialExpressionMultiply, col2, constante(0.6, x + 1250, -760), x + 1250, -860)   # mojado = 60 % del color
    base = nodo(unreal.MaterialExpressionLinearInterpolate, x + 1450, -920)
    con(col2, "", base, "A"); con(oscuro, "", base, "B"); con(humedad, "", base, "Alpha")
    MEL.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)

    # Rugosidad: ORD.G × multiplicador, y la humedad la baja hasta 0,15
    rmul = escalar("Rugosidad", 1.0, x + 600, 2400, "Superficie")
    # Rugosidad_sola: la textura «ORD» es sólo rugosidad en gris (telas de ScansLibrary): rugosidad = R y sin oclusión
    rsrc = interruptor(mascara(ord_, "r", x + 300, 2450), mascara(ord_, "g", x + 300, 2250), x + 450, 2300, "Rugosidad_sola")
    rug = op(unreal.MaterialExpressionMultiply, rsrc, rmul, x + 800, 2300)
    rfin = nodo(unreal.MaterialExpressionLinearInterpolate, x + 1000, 2300)
    con(rug, "", rfin, "A"); con(constante(0.15, x + 800, 2450), "", rfin, "B"); con(humedad, "", rfin, "Alpha")
    MEL.connect_material_property(rfin, "", unreal.MaterialProperty.MP_ROUGHNESS)
    ao = interruptor(constante(1.0, x + 300, 2100), mascara(ord_, "r", x + 300, 2150), x + 450, 2150, "Rugosidad_sola")
    MEL.connect_material_property(ao, "", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)

    # Normal. UV: lerp(plano, textura, intensidad) en espacio tangente.
    fnor = escalar("Intensidad_normal", 1.0, x + 300, 1000, "Superficie")
    nflat = nodo(unreal.MaterialExpressionConstant3Vector, x + 300, 1100)
    nflat.set_editor_property("constant", unreal.LinearColor(0, 0, 1, 1))
    n_uv = nodo(unreal.MaterialExpressionLinearInterpolate, x + 550, 1050)
    con(nflat, "", n_uv, "A"); con(nor_uv, "RGB", n_uv, "B"); con(fnor, "", n_uv, "Alpha")
    # Triplanar: el relieve de cada proyección se suma a la normal del vértice en el mundo («UDN») y se pasa a tangente.
    cero = constante(0.0, x + 100, 1500)
    pX = unir(cero, mascara(nX, "rg", x + 100, 1400, "RGB"), x + 250, 1400)                                  # (0, n.x, n.y)
    pY = unir(unir(mascara(nY, "r", x + 100, 1550, "RGB"), cero, x + 200, 1550), mascara(nY, "g", x + 100, 1620, "RGB"), x + 300, 1560)  # (n.x, 0, n.y)
    pZ = unir(mascara(nZ, "rg", x + 100, 1700, "RGB"), cero, x + 250, 1700)                                  # (n.x, n.y, 0)
    sX = op(unreal.MaterialExpressionMultiply, pX, wX, x + 400, 1400)
    sY = op(unreal.MaterialExpressionMultiply, pY, wY, x + 400, 1550)
    sZ = op(unreal.MaterialExpressionMultiply, pZ, wZ, x + 400, 1700)
    pert = op(unreal.MaterialExpressionAdd, op(unreal.MaterialExpressionAdd, sX, sY, x + 500, 1450), sZ, x + 600, 1550)
    pert = op(unreal.MaterialExpressionMultiply, pert, fnor, x + 700, 1550)
    nmundo = op(unreal.MaterialExpressionAdd, vn, pert, x + 800, 1500)
    nnorm = nodo(unreal.MaterialExpressionNormalize, x + 900, 1500); con(nmundo, "", nnorm)
    ntan = nodo(unreal.MaterialExpressionTransform, x + 1000, 1500); con(nnorm, "", ntan)
    ntan.set_editor_property("transform_source_type", unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD)
    ntan.set_editor_property("transform_type", unreal.MaterialVectorCoordTransform.TRANSFORM_TANGENT)
    nfin = interruptor(ntan, n_uv, x + 1200, 1200)
    MEL.connect_material_property(nfin, "", unreal.MaterialProperty.MP_NORMAL)

    MEL.layout_material_expressions(m)
    MEL.recompile_material(m)
    EAL.save_asset(ruta, only_if_is_dirty=False)
    params = [str(p) for p in MEL.get_scalar_parameter_names(m)] + [str(p) for p in MEL.get_vector_parameter_names(m)] \
        + [str(p) for p in MEL.get_texture_parameter_names(m)]
    unreal.log("Oakhaven · material maestro: %s · parámetros %s" % (ruta, params))


construir()
