# -*- coding: utf-8 -*-
"""LA EFIGE · La fuente de la glorieta del Grand Hotel Heinrich, con agua (7-XII-2026, a petición del autor).

Antes (fuera del editor):
  python texturas_agua.py                                   → Fuentes_3D/Texturas/T_Agua_N.png, T_Agua_Vetas.png
  blender -b --python blender_fuente.py                     → Fuentes_3D/Hotel/Fuente/SM_Fuente_{Piedra,Agua,Cae}.fbx
En el editor:
  py ".../Scripts/fuente_hotel.py"            todo: texturas, materiales, mallas y colocación
  py ".../Scripts/fuente_hotel.py" materiales sólo rehace los dos materiales del agua (para afinar)

Qué hace:
  · M_Oakhaven_Agua (opaco): lámina quieta, casi negra, muy lisa; dos normales de ondas que se desplazan en
    direcciones distintas, proyectadas desde el mundo (no repiten igual en las tres láminas). El color lo pone el reflejo.
  · M_Oakhaven_Agua_Cae (translúcido, dos caras): el agua que rebosa de las tazas y el chorro del remate. Dos capas de
    vetas que bajan a distinta velocidad; arriba, junto al borde, la lámina es continua y se rompe al caer; se desvanece
    al llegar al agua.
  · Las mallas en /Game/Efige/Hotel/Fuente; la piedra con MI_Hotel_Fuente_Piedra (hija de la piedra clara del hotel,
    mojada). Sustituye al actor de la fuente seca (Pieza=Jardin/Fuente…): se borra, y importar_hotel.py no la vuelve a
    poner (su registro la da por quitada a mano).
"""
import os
import sys

import unreal

AQUI = os.path.dirname(os.path.abspath(__file__))
FUENTES = os.path.normpath(os.path.join(AQUI, "..", "..", "Fuentes_3D"))
TEX_DIR = "/Game/Efige/Materiales/Texturas"
MATS = "/Game/Efige/Materiales"
MALLAS = "/Game/Efige/Hotel/Fuente"
MI_HOTEL = "/Game/Efige/Hotel/Materiales"
PIEDRA_PADRE = MI_HOTEL + "/MI_Hotel_HOT_Piedra_clara"
CENTRO = (21020.0, 0.0, 1350.0)            # cm: la glorieta (plano: x 0, y 210, +13,5)
YAW = 90.0
ETIQUETAS = ["OakhavenHotel", "OakhavenFuente"]
# Valores de las instancias (afinados con capturas el 7-XII-2026)
PIEDRA = {"Humedad": 0.45, "Brillo": 0.78, "Tamano_mundo_m": 1.5}   # piedra clara del hotel, más oscura y mojada;
# proyectada desde el mundo (triplanar): en un perfil girado las UV se estiran donde el radio cambia deprisa
AGUA = ({"Intensidad_ondas": 0.16, "Ondas_m": 1.3, "Velocidad": 0.8}, {})
CAE = ({"Opacidad": 0.45, "Rotura": 0.65, "Contraste_vetas": 1.3, "Especular": 0.25}, {"Color_agua": (0.30, 0.335, 0.325)})
CARPETA = "Oakhaven/Hotel/Jardin/Fuente"

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
AT = unreal.AssetToolsHelpers.get_asset_tools()


# ── texturas ────────────────────────────────────────────────────────────────
def importar_texturas():
    for nombre, normal in (("T_Agua_N", True), ("T_Agua_Vetas", False)):
        t = unreal.AssetImportTask()
        t.filename = os.path.join(FUENTES, "Texturas", nombre + ".png"); t.destination_path = TEX_DIR
        t.destination_name = nombre; t.replace_existing = True; t.automated = True; t.save = False
        AT.import_asset_tasks([t])
        tex = unreal.load_asset("%s/%s" % (TEX_DIR, nombre))
        if tex is None:
            raise RuntimeError("no se importó %s" % nombre)
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP if normal
                                else unreal.TextureCompressionSettings.TC_GRAYSCALE)
        EAL.save_asset("%s/%s" % (TEX_DIR, nombre), only_if_is_dirty=False)


# ── ayudas del grafo ────────────────────────────────────────────────────────
class Grafo:
    def __init__(self, m):
        self.m = m

    def nodo(self, cls, x, y, **props):
        n = MEL.create_material_expression(self.m, cls, x, y)
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n

    def con(self, a, b, entrada="", salida=""):
        if not MEL.connect_material_expressions(a, salida, b, entrada):
            raise RuntimeError("no conecta %s[%s] → %s[%s]" % (a.get_name(), salida, b.get_name(), entrada))
        return b

    def escalar(self, nombre, v, x, y, grupo="Agua"):
        return self.nodo(unreal.MaterialExpressionScalarParameter, x, y, parameter_name=nombre, default_value=v, group=grupo)

    def color(self, nombre, c, x, y, grupo="Agua"):
        return self.nodo(unreal.MaterialExpressionVectorParameter, x, y, parameter_name=nombre,
                         default_value=unreal.LinearColor(c[0], c[1], c[2], 1.0), group=grupo)

    def c2(self, a, b, x, y):
        return self.nodo(unreal.MaterialExpressionConstant2Vector, x, y, r=a, g=b)

    def op(self, cls, a, b, x, y):
        n = self.nodo(cls, x, y)
        self.con(a, n, "A"); self.con(b, n, "B")
        return n

    def uno(self, cls, fuente, x, y, **props):
        n = self.nodo(cls, x, y, **props)
        return self.con(fuente, n, "")

    def mascara(self, fuente, canales, x, y):
        return self.uno(unreal.MaterialExpressionComponentMask, fuente, x, y, r="r" in canales, g="g" in canales,
                        b="b" in canales, a="a" in canales)

    def textura(self, tex, uv, x, y, tipo):
        n = self.nodo(unreal.MaterialExpressionTextureSample, x, y, texture=tex, sampler_type=tipo)
        return self.con(uv, n, "UVs")


def _material(nombre):
    ruta = "%s/%s" % (MATS, nombre)
    if EAL.does_asset_exist(ruta):
        m = unreal.load_asset(ruta)
        MEL.delete_all_material_expressions(m)
    else:
        m = AT.create_asset(nombre, MATS, unreal.Material, unreal.MaterialFactoryNew())
    return m, ruta


def material_agua():
    """Lámina quieta. Opaca: con Lumen refleja el cielo y la piedra; el fondo es casi negro (agua honda de pilón)."""
    m, ruta = _material("M_Oakhaven_Agua")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    g = Grafo(m)
    n_tex = unreal.load_asset(TEX_DIR + "/T_Agua_N")
    wp = g.nodo(unreal.MaterialExpressionWorldPosition, -1800, 0)
    xy = g.mascara(wp, "rg", -1600, 0)
    esc = g.escalar("Ondas_m", 0.9, -1800, 150)                # metros que cubre una repetición de las ondas
    cm = g.op(unreal.MaterialExpressionMultiply, esc, g.nodo(unreal.MaterialExpressionConstant, -1800, 250, r=100.0), -1600, 150)
    uv = g.op(unreal.MaterialExpressionDivide, xy, cm, -1400, 50)
    t = g.op(unreal.MaterialExpressionMultiply, g.nodo(unreal.MaterialExpressionTime, -1600, 350),
             g.escalar("Velocidad", 1.0, -1600, 450), -1400, 350)
    uva = g.op(unreal.MaterialExpressionAdd, uv, g.op(unreal.MaterialExpressionMultiply, t, g.c2(0.031, 0.017, -1400, 500), -1200, 450), -1000, 100)
    uvb0 = g.op(unreal.MaterialExpressionMultiply, uv, g.nodo(unreal.MaterialExpressionConstant, -1400, 650, r=1.73), -1200, 600)
    uvb = g.op(unreal.MaterialExpressionAdd, uvb0, g.op(unreal.MaterialExpressionMultiply, t, g.c2(-0.022, 0.029, -1400, 750), -1200, 750), -1000, 650)
    tn = unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL
    na = g.mascara(g.textura(n_tex, uva, -800, 50, tn), "rg", -550, 50)
    nb = g.mascara(g.textura(n_tex, uvb, -800, 450, tn), "rg", -550, 450)
    nxy = g.op(unreal.MaterialExpressionMultiply, g.op(unreal.MaterialExpressionAdd, na, nb, -400, 250),
               g.escalar("Intensidad_ondas", 0.35, -400, 400), -250, 250)
    n = g.uno(unreal.MaterialExpressionNormalize, g.op(unreal.MaterialExpressionAppendVector, nxy,
              g.nodo(unreal.MaterialExpressionConstant, -250, 400, r=1.0), -100, 250), 50, 250)
    MEL.connect_material_property(n, "", unreal.MaterialProperty.MP_NORMAL)
    MEL.connect_material_property(g.color("Color_fondo", (0.030, 0.036, 0.032), 50, -300), "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(g.escalar("Rugosidad", 0.035, 50, -150), "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(g.escalar("Especular", 0.35, 50, -50), "", unreal.MaterialProperty.MP_SPECULAR)
    MEL.recompile_material(m); EAL.save_asset(ruta, only_if_is_dirty=False)
    return m


def material_cae():
    """Agua que cae: translúcida, iluminada como superficie (reflejo), dos caras."""
    m, ruta = _material("M_Oakhaven_Agua_Cae")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("two_sided", True)
    m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE)
    g = Grafo(m)
    vt = unreal.load_asset(TEX_DIR + "/T_Agua_Vetas")
    uv0 = g.nodo(unreal.MaterialExpressionTextureCoordinate, -1800, 0, coordinate_index=0)
    rep = g.op(unreal.MaterialExpressionAppendVector, g.escalar("Vetas_por_m", 1.6, -1800, 150),
               g.escalar("Caida_por_m", 0.7, -1800, 250), -1600, 150)
    uv = g.op(unreal.MaterialExpressionMultiply, uv0, rep, -1400, 50)
    t = g.op(unreal.MaterialExpressionMultiply, g.nodo(unreal.MaterialExpressionTime, -1600, 350),
             g.escalar("Velocidad_caida", 1.8, -1600, 450), -1400, 350)
    uva = g.op(unreal.MaterialExpressionAdd, uv, g.op(unreal.MaterialExpressionMultiply, t, g.c2(0.0, -1.0, -1400, 500), -1200, 450), -1000, 100)
    uvb0 = g.op(unreal.MaterialExpressionMultiply, uv, g.c2(1.37, 0.71, -1400, 650), -1200, 600)
    uvb = g.op(unreal.MaterialExpressionAdd, uvb0, g.op(unreal.MaterialExpressionMultiply, t, g.c2(0.43, -1.45, -1400, 750), -1200, 750), -1000, 650)
    tg = unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE
    va = g.textura(vt, uva, -800, 50, tg); vb = g.textura(vt, uvb, -800, 450, tg)
    vetas = g.uno(unreal.MaterialExpressionSaturate, g.op(unreal.MaterialExpressionMultiply,
                  g.op(unreal.MaterialExpressionMultiply, g.mascara(va, "r", -550, 50), g.mascara(vb, "r", -550, 450), -400, 250),
                  g.escalar("Contraste_vetas", 1.8, -400, 400), -250, 250), -100, 250)
    v1 = g.mascara(g.nodo(unreal.MaterialExpressionTextureCoordinate, -800, 800, coordinate_index=1), "g", -600, 800)
    # arriba lámina entera, se rompe al bajar (Rotura: fracción de la caída en la que ya está rota del todo)
    rot = g.uno(unreal.MaterialExpressionSaturate, g.op(unreal.MaterialExpressionDivide, v1, g.escalar("Rotura", 0.35, -600, 950), -400, 850), -250, 850)
    lam = g.nodo(unreal.MaterialExpressionLinearInterpolate, 0, 400)
    g.con(g.nodo(unreal.MaterialExpressionConstant, -100, 450, r=1.0), lam, "A"); g.con(vetas, lam, "B"); g.con(rot, lam, "Alpha")
    # desvanecido al llegar abajo
    fin = g.uno(unreal.MaterialExpressionSaturate, g.op(unreal.MaterialExpressionMultiply,
                g.uno(unreal.MaterialExpressionOneMinus, v1, -400, 1000), g.nodo(unreal.MaterialExpressionConstant, -400, 1100, r=8.0), -250, 1000), -100, 1000)
    opac = g.op(unreal.MaterialExpressionMultiply, g.op(unreal.MaterialExpressionMultiply, lam, fin, 150, 600),
                g.escalar("Opacidad", 0.55, 150, 750), 300, 600)
    MEL.connect_material_property(opac, "", unreal.MaterialProperty.MP_OPACITY)
    MEL.connect_material_property(g.color("Color_agua", (0.42, 0.46, 0.45), 300, -300), "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(g.escalar("Rugosidad", 0.08, 300, -150), "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(g.escalar("Especular", 0.5, 300, -50), "", unreal.MaterialProperty.MP_SPECULAR)
    MEL.recompile_material(m); EAL.save_asset(ruta, only_if_is_dirty=False)
    return m


# ── mallas ──────────────────────────────────────────────────────────────────
def importar_mallas():
    tareas = []
    for nombre, nanite in (("SM_Fuente_Piedra", True), ("SM_Fuente_Agua", False), ("SM_Fuente_Cae", False)):
        ui = unreal.FbxImportUI()
        ui.set_editor_property("import_mesh", True); ui.set_editor_property("import_as_skeletal", False)
        ui.set_editor_property("import_materials", False); ui.set_editor_property("import_textures", False)
        ui.set_editor_property("import_animations", False)
        ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
        sm = ui.get_editor_property("static_mesh_import_data")
        sm.set_editor_property("combine_meshes", True); sm.set_editor_property("auto_generate_collision", False)
        sm.set_editor_property("generate_lightmap_u_vs", False); sm.set_editor_property("build_nanite", nanite)
        t = unreal.AssetImportTask()
        t.filename = os.path.join(FUENTES, "Hotel", "Fuente", nombre + ".fbx"); t.destination_path = MALLAS
        t.destination_name = nombre; t.replace_existing = True; t.automated = True; t.save = False; t.options = ui
        tareas.append(t)
    AT.import_asset_tasks(tareas)
    for ruta in EAL.list_assets(MALLAS, recursive=True, include_folder=False):
        a = unreal.load_asset(ruta)
        if a and a.get_class().get_name() in ("Material", "MaterialInstanceConstant"):
            EAL.delete_asset(ruta)


def instancia(nombre, carpeta, padre, escalares=None, colores=None, interruptores=None):
    ruta = "%s/%s" % (carpeta, nombre)
    mi = unreal.load_asset(ruta) if EAL.does_asset_exist(ruta) else \
        AT.create_asset(nombre, carpeta, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, unreal.load_asset(padre))
    for k, v in (escalares or {}).items():
        MEL.set_material_instance_scalar_parameter_value(mi, k, float(v))
    for k, v in (interruptores or {}).items():
        MEL.set_material_instance_static_switch_parameter_value(mi, k, bool(v))
    for k, c in (colores or {}).items():
        MEL.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(c[0], c[1], c[2], 1.0))
    MEL.update_material_instance(mi); EAL.save_asset(ruta, only_if_is_dirty=False)
    return mi


def preparar(nombre, mi, colision):
    ruta = "%s/%s" % (MALLAS, nombre)
    sm = unreal.load_asset(ruta)
    sm.set_material(0, mi)
    bs = sm.get_editor_property("body_setup")
    if bs:
        bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE if colision
                               else unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
    EAL.save_asset(ruta, only_if_is_dirty=False)
    return sm


def colocar(mallas):
    quitados = 0
    for a in EAS.get_all_level_actors():
        t = [str(x) for x in a.tags]
        if "OakhavenFuente" in t or any(x.startswith("Pieza=Jardin/Fuente@") for x in t):
            EAS.destroy_actor(a); quitados += 1
    loc = unreal.Vector(*CENTRO); rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=YAW)
    for etiqueta, sm, colision, sombra in mallas:
        a = EAS.spawn_actor_from_object(sm, loc, rot)
        a.set_actor_label(etiqueta); a.set_folder_path(CARPETA)
        a.tags = [unreal.Name(x) for x in ETIQUETAS]
        c = a.static_mesh_component
        c.set_editor_property("cast_shadow", sombra)
        if not colision:
            c.set_collision_profile_name("NoCollision")
    unreal.log("Oakhaven · fuente: %d actores de antes quitados, %d puestos" % (quitados, len(mallas)))


def main(modo):
    if modo == "materiales":
        material_agua(); material_cae(); return
    importar_texturas()
    material_agua(); material_cae()
    importar_mallas()
    piedra = instancia("MI_Hotel_Fuente_Piedra", MI_HOTEL, PIEDRA_PADRE, PIEDRA, interruptores={"Proyeccion_mundo": True})
    agua = instancia("MI_Fuente_Agua", MALLAS, MATS + "/M_Oakhaven_Agua", *AGUA)
    cae = instancia("MI_Fuente_Agua_Cae", MALLAS, MATS + "/M_Oakhaven_Agua_Cae", *CAE)
    colocar([("Fuente_piedra", preparar("SM_Fuente_Piedra", piedra, True), True, True),
             ("Fuente_agua", preparar("SM_Fuente_Agua", agua, False), False, False),
             ("Fuente_agua_cae", preparar("SM_Fuente_Cae", cae, False), False, False)])
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    unreal.log("Oakhaven · fuente con agua montada")


main(sys.argv[1] if len(sys.argv) > 1 else "todo")
