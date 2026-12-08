# -*- coding: utf-8 -*-
"""LA EFIGE · Material del terreno de Oakhaven (M_Oakhaven_Terreno) y su instancia en el Landscape.

Material automático: no hay que pintar capas. Tres suelos de Megascans (Fab, 2K):
  · Tierra  — Stony Soil (sbygpsp0): la base, tierra pedregosa y oscura («tierra helada», 14-fab-lista-de-compra).
  · Hierba  — Dried Grass (rmcih3p0): hierba muerta; poca en el pueblo, cada vez más hacia las afueras y los pastos.
  · Grava   — Gravel Ground (vi0maebg): manchas de gravilla dentro del pueblo (cunetas, explanadas).
En las pendientes no crece hierba: queda la tierra.

Contra la repetición:
  · Cada textura se lee a dos escalas: la de detalle (<Capa>_Tamano metros por repetición) y otra Escala_lejos veces mayor
    y girada 37°. Se mezclan con una mancha de ruido grande y, a partir de Distancia_lejos_m, manda la grande: de lejos
    no se ve la rejilla de la pequeña.
  · Ruido grande (T_Default_MacroVariation del motor, a Macro_1_m y Macro_2_m metros) que reparte las capas y aclara y
    oscurece el suelo por manchas (Macro_contraste).
  · Los bordes entre capas siguen el relieve de la textura (la oclusión de cada una), no son una línea lisa.
Paleta (biblia: exteriores ≤ 12 % de saturación y el suelo nunca más claro que el cielo #9DA6A5): cada capa con su
<Capa>_Desaturacion, <Capa>_Tinte y <Capa>_Brillo, y Brillo_general encima.

Bosque lejano (grupo «Bosque lejano»): fuera del pueblo (Bosque_radio_m) y de Bosque_desde_m a Bosque_hasta_m de la
cámara, el suelo pasa al color de las copas (Bosque_color, a manchas). Los carpes dejan de dibujarse a carpes.CORTE_M y
así las colinas lejanas siguen pareciendo bosque dentro de la niebla (niebla_bosque.py).

Coordenadas del mundo en metros (X = norte, Y = este); el pueblo está en el origen (el roble), radio Pueblo_radio_m.
Las 20 lecturas de textura van con samplers compartidos (Shared: Wrap), para no pasar del límite de 16.

Ejecutar en el editor:  py ".../Scripts/material_terreno.py"
Rehace el material (mismos nombres de parámetro), crea o actualiza MI_Oakhaven_Terreno y se la pone al Landscape.
"""
import unreal

RUTA = "/Game/Efige/Materiales"
NOMBRE = "M_Oakhaven_Terreno"
INSTANCIA = "MI_Oakhaven_Terreno"
FAB = "/Game/Fab/Megascans/Surfaces"
# capa: (ruta de las texturas sin sufijo, tamaño en m, desaturación, tinte lineal, brillo)
# Color realista y apagado (biblia §10.5, 7-XII-2026; referente Nobsa): tierra parda, pasto entre oliva y pajizo,
# gravilla gris; el suelo sigue más oscuro que el cielo.
CAPAS = {
    "Tierra": (FAB + "/Stony_Soil_sbygpsp0/Medium/sbygpsp0_tier_2/Textures/T_sbygpsp0_2K", 2.0, 0.55, (1.0, 0.94, 0.86), 0.72),
    "Hierba": (FAB + "/Dried_Grass_rmcih3p0/Medium/rmcih3p0_tier_2/Textures/T_rmcih3p0_2K", 2.0, 0.45, (0.78, 0.95, 0.62), 0.68),
    "Grava": (FAB + "/Gravel_Ground_vi0maebg/Medium/vi0maebg_tier_2/Textures/T_vi0maebg_2K", 2.0, 0.7, (0.98, 0.96, 0.92), 0.7),
}
MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
COMPARTIDO = unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS


def construir():
    ruta = "%s/%s" % (RUTA, NOMBRE)
    if EAL.does_asset_exist(ruta):
        m = unreal.load_asset(ruta)
        MEL.delete_all_material_expressions(m)
    else:
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(NOMBRE, RUTA, unreal.Material, unreal.MaterialFactoryNew())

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

    def vector(nombre, valor, px, py, grupo):
        n = nodo(unreal.MaterialExpressionVectorParameter, px, py)
        n.set_editor_property("parameter_name", nombre); n.set_editor_property("group", grupo)
        n.set_editor_property("default_value", unreal.LinearColor(valor[0], valor[1], valor[2], 1.0))
        return n

    def op(clase, a, b=None, px=0, py=0, sa="", sb="", const_b=None):
        n = nodo(clase, px, py)
        con(a, sa, n, "A")
        if b is not None:
            con(b, sb, n, "B")
        elif const_b is not None:
            n.set_editor_property("const_b", const_b)
        return n

    def uno(clase, a, px, py, sa=""):
        n = nodo(clase, px, py); con(a, sa, n, "")
        return n

    def mezcla(a, b, alfa, px, py, sa="", sb="", salfa=""):
        n = nodo(unreal.MaterialExpressionLinearInterpolate, px, py)
        con(a, sa, n, "A"); con(b, sb, n, "B"); con(alfa, salfa, n, "Alpha")
        return n

    def canal(a, c, px, py):                          # un canal (r, g, b) de a
        n = uno(unreal.MaterialExpressionComponentMask, a, px, py)
        for k in "rgba":
            n.set_editor_property(k, k == c)
        return n

    def c2(x, y, px, py):
        n = nodo(unreal.MaterialExpressionConstant2Vector, px, py)
        n.set_editor_property("r", x); n.set_editor_property("g", y)
        return n

    def unir(a, b, px, py, sa="", sb=""):
        n = nodo(unreal.MaterialExpressionAppendVector, px, py)
        con(a, sa, n, "A"); con(b, sb, n, "B")
        return n

    def lineal(a, desde, hasta, px, py, sa=""):
        """saturate((a − desde) / (hasta − desde))"""
        r = op(unreal.MaterialExpressionSubtract, a, None, px, py, sa=sa, const_b=desde)
        r = op(unreal.MaterialExpressionMultiply, r, None, px + 120, py, const_b=1.0 / (hasta - desde))
        return uno(unreal.MaterialExpressionSaturate, r, px + 240, py)

    def lineal_p(a, desde, hasta, px, py, sa=""):
        """Como lineal, con desde y hasta como parámetros (nodos)."""
        r = op(unreal.MaterialExpressionSubtract, a, desde, px, py, sa=sa)
        d = op(unreal.MaterialExpressionSubtract, hasta, desde, px, py + 60)
        r = op(unreal.MaterialExpressionDivide, r, d, px + 120, py)
        return uno(unreal.MaterialExpressionSaturate, r, px + 240, py)

    def textura(nombre, defecto, coord, px, py, tipo, grupo):
        n = nodo(unreal.MaterialExpressionTextureSampleParameter2D, px, py)
        n.set_editor_property("parameter_name", nombre)
        n.set_editor_property("texture", unreal.load_asset(defecto))
        n.set_editor_property("sampler_type", tipo)
        n.set_editor_property("sampler_source", COMPARTIDO)
        n.set_editor_property("group", grupo)
        con(coord, "", n, "UVs")
        return n

    # ── coordenadas: el mundo en metros, y la distancia a la cámara ──
    x0 = -4200
    wp = nodo(unreal.MaterialExpressionWorldPosition, x0, 0)
    xy = uno(unreal.MaterialExpressionComponentMask, wp, x0 + 200, 0)
    xy.set_editor_property("r", True); xy.set_editor_property("g", True)
    xy.set_editor_property("b", False); xy.set_editor_property("a", False)
    metros = op(unreal.MaterialExpressionMultiply, xy, None, x0 + 350, 0, const_b=0.01)
    camara = nodo(unreal.MaterialExpressionCameraPositionWS, x0, 150)
    dist = op(unreal.MaterialExpressionDistance, wp, camara, x0 + 200, 150)
    lejos = lineal_p(dist, op(unreal.MaterialExpressionMultiply, escalar("Distancia_lejos_m", 25.0, x0, 300, "Repeticion"), None, x0 + 150, 300, const_b=100.0),
                     op(unreal.MaterialExpressionMultiply, escalar("Distancia_lejos_fin_m", 120.0, x0, 400, "Repeticion"), None, x0 + 150, 400, const_b=100.0),
                     x0 + 350, 300)
    # la escala grande, girada 37°
    import math
    c, s = math.cos(math.radians(37)), math.sin(math.radians(37))
    giro = unir(op(unreal.MaterialExpressionDotProduct, metros, c2(c, -s, x0 + 350, 550), x0 + 500, 500),
                op(unreal.MaterialExpressionDotProduct, metros, c2(s, c, x0 + 350, 650), x0 + 500, 600), x0 + 650, 550)
    esc_lejos = escalar("Escala_lejos", 4.3, x0 + 500, 700, "Repeticion")

    # ── ruido grande ──
    macro_tex = "/Engine/EngineMaterials/T_Default_MacroVariation"
    def macro(param, defecto, py):
        tam = escalar(param, defecto, x0 + 350, py, "Repeticion")
        uv = op(unreal.MaterialExpressionDivide, metros, tam, x0 + 500, py)
        return textura("Macro", macro_tex, uv, x0 + 650, py, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, "Repeticion")
    ma = macro("Macro_1_m", 190.0, 900)
    mb = macro("Macro_2_m", 47.0, 1150)
    def suma2(a, sa, b, sb, px, py):
        return op(unreal.MaterialExpressionMultiply,
                  op(unreal.MaterialExpressionAdd, a, b, px, py, sa=sa, sb=sb), None, px + 120, py, const_b=0.5)
    ruido_hierba = suma2(ma, "R", mb, "G", x0 + 900, 900)
    ruido_grava = suma2(ma, "G", mb, "B", x0 + 900, 1000)
    ruido_tono = suma2(ma, "B", mb, "R", x0 + 900, 1100)
    ruido_escala = suma2(ma, "R", mb, "B", x0 + 900, 1200)
    # qué escala manda: la mancha de ruido y, de lejos, la grande
    f_escala = uno(unreal.MaterialExpressionSaturate,
                   op(unreal.MaterialExpressionAdd, lineal(ruido_escala, 0.3, 0.7, x0 + 1150, 1200), lejos, x0 + 1450, 1200), x0 + 1600, 1200)

    # ── cada capa: dos escalas → albedo (paleta), normal, ORM ──
    salidas = {}
    for i, (capa, (base, tam, desat, tinte, brillo)) in enumerate(CAPAS.items()):
        py0 = -2400 + i * 1100
        x1 = x0 + 1900
        t = escalar(capa + "_Tamano", tam, x1, py0, capa)
        uv1 = op(unreal.MaterialExpressionDivide, metros, t, x1 + 150, py0)
        uv2 = op(unreal.MaterialExpressionDivide, giro, op(unreal.MaterialExpressionMultiply, t, esc_lejos, x1 + 150, py0 + 100), x1 + 300, py0 + 100)
        lect = {}
        for suf, defecto, tipo in (("Albedo", "/Engine/EngineMaterials/DefaultDiffuse", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR),
                                   ("Normal", "/Engine/EngineMaterials/FlatNormal", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL),
                                   ("ORM", "/Game/Efige/Materiales/T_Oakhaven_ORD_Defecto", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)):
            k = {"Albedo": "_B", "Normal": "_N", "ORM": "_ORM"}[suf]
            defecto = base + k if EAL.does_asset_exist(base + k) else defecto
            j = len(lect)
            a1 = textura("%s_%s" % (capa, suf), defecto, uv1, x1 + 500, py0 + j * 320, tipo, capa)
            a2 = textura("%s_%s" % (capa, suf), defecto, uv2, x1 + 500, py0 + j * 320 + 160, tipo, capa)
            lect[suf] = mezcla(a1, a2, f_escala, x1 + 800, py0 + j * 320, sa="RGB", sb="RGB")
        # paleta: desaturar → tinte → brillo
        des = nodo(unreal.MaterialExpressionDesaturation, x1 + 1000, py0)
        con(lect["Albedo"], "", des, "")
        con(escalar(capa + "_Desaturacion", desat, x1 + 850, py0 - 120, capa), "", des, "Fraction")
        col = op(unreal.MaterialExpressionMultiply, des, vector(capa + "_Tinte", tinte, x1 + 1000, py0 - 150, capa), x1 + 1200, py0)
        col = op(unreal.MaterialExpressionMultiply, col, escalar(capa + "_Brillo", brillo, x1 + 1100, py0 + 100, capa), x1 + 1350, py0)
        orm = lect["ORM"]
        salidas[capa] = dict(col=col, nor=lect["Normal"], orm=orm, alto=canal(orm, "r", x1 + 1000, py0 + 640))

    # ── reparto de capas ──
    x2 = x0 + 3600
    # el pueblo: 1 en el casco, 0 en las afueras
    radio = uno(unreal.MaterialExpressionLength, metros, x2, 1500)
    p_radio = escalar("Pueblo_radio_m", 170.0, x2, 1600, "Reparto")
    afueras = lineal_p(radio, p_radio, op(unreal.MaterialExpressionAdd, p_radio, escalar("Pueblo_borde_m", 140.0, x2, 1800, "Reparto"),
                                          x2 + 150, 1750), x2 + 300, 1600)
    # pendiente: 0 en llano, 1 en ladera
    nv = nodo(unreal.MaterialExpressionVertexNormalWS, x2, 1950)
    nz = canal(nv, "b", x2 + 150, 1950)
    uno_c = nodo(unreal.MaterialExpressionConstant, x2 + 150, 2050)
    uno_c.set_editor_property("r", 1.0)
    ladera = op(unreal.MaterialExpressionSubtract, uno_c, nz, x2 + 300, 1950)
    sin_hierba = lineal_p(ladera, escalar("Ladera_desde", 0.12, x2 + 300, 2100, "Reparto"),
                          escalar("Ladera_hasta", 0.3, x2 + 300, 2200, "Reparto"), x2 + 450, 1950)

    contraste = escalar("Contraste_bordes", 6.0, x2 + 1200, 1600, "Reparto")

    def borde(peso, alto, px, py):
        """Peso con borde por el relieve de la textura: saturate((peso − 0,5 + (alto − 0,5)·0,6) · Contraste_bordes + 0,5)"""
        r = op(unreal.MaterialExpressionAdd, op(unreal.MaterialExpressionSubtract, peso, None, px, py, const_b=0.5),
               op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionSubtract, alto, None, px, py + 80, const_b=0.5), None, px + 120, py + 80, const_b=0.6),
               px + 240, py)
        r = op(unreal.MaterialExpressionMultiply, r, contraste, px + 360, py)
        return uno(unreal.MaterialExpressionSaturate, op(unreal.MaterialExpressionAdd, r, None, px + 480, py, const_b=0.5), px + 600, py)

    # hierba: ruido + afueras, menos en el pueblo y nada en las laderas
    p_h = op(unreal.MaterialExpressionAdd, ruido_hierba,
             op(unreal.MaterialExpressionMultiply, afueras, escalar("Hierba_afueras", 0.45, x2 + 450, 1300, "Reparto"), x2 + 600, 1300), x2 + 750, 1200)
    p_h = op(unreal.MaterialExpressionSubtract, p_h, escalar("Hierba_umbral", 0.55, x2 + 600, 1100, "Reparto"), x2 + 900, 1200)
    p_h = op(unreal.MaterialExpressionAdd, p_h, None, x2 + 1050, 1200, const_b=0.5)
    p_h = op(unreal.MaterialExpressionMultiply, p_h, op(unreal.MaterialExpressionSubtract, uno_c, sin_hierba, x2 + 900, 1400), x2 + 1200, 1200)
    w_h = borde(p_h, salidas["Hierba"]["alto"], x2 + 1350, 1200)
    # grava: manchas sólo dentro del pueblo
    p_g = op(unreal.MaterialExpressionSubtract, ruido_grava, escalar("Grava_umbral", 0.62, x2 + 600, 800, "Reparto"), x2 + 900, 900)
    p_g = op(unreal.MaterialExpressionMultiply, p_g, None, x2 + 1050, 900, const_b=4.0)
    p_g = op(unreal.MaterialExpressionAdd, p_g, None, x2 + 1150, 900, const_b=0.5)
    p_g = op(unreal.MaterialExpressionMultiply, p_g, op(unreal.MaterialExpressionSubtract, uno_c, afueras, x2 + 1000, 1000), x2 + 1250, 900)
    w_g = borde(p_g, salidas["Grava"]["alto"], x2 + 1350, 900)

    # ── mezcla final ──
    x3 = x2 + 2200
    T, H, G = salidas["Tierra"], salidas["Hierba"], salidas["Grava"]
    col = mezcla(mezcla(T["col"], H["col"], w_h, x3, -600), G["col"], w_g, x3 + 200, -600)
    # manchas de tono grandes
    p_contraste = escalar("Macro_contraste", 0.25, x3, -400, "Repeticion")
    tono = mezcla(op(unreal.MaterialExpressionSubtract, uno_c, p_contraste, x3 + 150, -400),
                  op(unreal.MaterialExpressionAdd, uno_c, p_contraste, x3 + 150, -300), ruido_tono, x3 + 300, -400)
    col = op(unreal.MaterialExpressionMultiply, col, tono, x3 + 450, -600)
    col = op(unreal.MaterialExpressionMultiply, col, escalar("Brillo_general", 1.0, x3 + 450, -450, "Paleta"), x3 + 600, -600)
    # Bosque lejano (8-XII-2026): los carpes se dejan de dibujar a carpes.CORTE_M; desde un poco antes, el suelo fuera
    # del pueblo toma el color de las copas, a manchas, para que las colinas lejanas se lean como bosque en la niebla.
    xb = x3 + 750
    b_radio = escalar("Bosque_radio_m", 330.0, xb, -250, "Bosque lejano")
    fuera = lineal_p(radio, b_radio, op(unreal.MaterialExpressionAdd, b_radio, None, xb + 150, -150, const_b=30.0),
                     xb + 300, -250)
    m100 = lambda nombre, v, py: op(unreal.MaterialExpressionMultiply, escalar(nombre, v, xb, py, "Bosque lejano"), None,
                                    xb + 150, py, const_b=100.0)
    cerca_lejos = lineal_p(dist, m100("Bosque_desde_m", 470.0, -50), m100("Bosque_hasta_m", 620.0, 50), xb + 300, -50)
    w_bosque = op(unreal.MaterialExpressionMultiply, fuera, cerca_lejos, xb + 600, -150)
    copas = vector("Bosque_color", (0.030, 0.042, 0.028), xb, 150, "Bosque lejano")
    # manchas de copa: más claras y más oscuras con el ruido (copas sueltas a 50 m, masas a 190 m)
    var = op(unreal.MaterialExpressionAdd, op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionMultiply,
             canal(mb, "r", xb, 450), canal(ma, "g", xb, 520), xb + 150, 450), None, xb + 300, 450, const_b=1.6), None,
             xb + 450, 450, const_b=0.35)
    copas = op(unreal.MaterialExpressionMultiply, copas, var, xb + 600, 150)
    col = mezcla(col, copas, w_bosque, xb + 800, -600)
    MEL.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
    nor = mezcla(mezcla(T["nor"], H["nor"], w_h, x3, 0), G["nor"], w_g, x3 + 200, 0)
    MEL.connect_material_property(nor, "", unreal.MaterialProperty.MP_NORMAL)
    orm = mezcla(mezcla(T["orm"], H["orm"], w_h, x3, 400), G["orm"], w_g, x3 + 200, 400)
    rug = op(unreal.MaterialExpressionMultiply, canal(orm, "g", x3 + 300, 450), escalar("Rugosidad", 1.0, x3 + 300, 550, "Paleta"), x3 + 450, 450)
    MEL.connect_material_property(uno(unreal.MaterialExpressionSaturate, rug, x3 + 600, 450), "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(canal(orm, "r", x3 + 300, 650), "", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)

    MEL.recompile_material(m)
    EAL.save_asset(ruta, only_if_is_dirty=False)
    unreal.log("Oakhaven · terreno: %s · %d parámetros" % (ruta, len(MEL.get_scalar_parameter_names(m)) + len(MEL.get_texture_parameter_names(m))))
    return m


def instancia(m):
    ruta = "%s/%s" % (RUTA, INSTANCIA)
    mi = unreal.load_asset(ruta) if EAL.does_asset_exist(ruta) else \
        unreal.AssetToolsHelpers.get_asset_tools().create_asset(INSTANCIA, RUTA, unreal.MaterialInstanceConstant,
                                                                 unreal.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property("parent", m)
    MEL.update_material_instance(mi)
    EAL.save_asset(ruta, only_if_is_dirty=False)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    n = 0
    for ls in [a for a in eas.get_all_level_actors() if isinstance(a, unreal.LandscapeProxy)]:
        ls.set_editor_property("landscape_material", mi); n += 1
    unreal.log("Oakhaven · terreno: %s puesta en %d landscape(s)" % (ruta, n))


instancia(construir())
