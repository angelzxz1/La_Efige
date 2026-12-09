# -*- coding: utf-8 -*-
"""LA EFIGE · Importa el Grand Hotel Heinrich (FBX exportados de Blender) y lo coloca en L_Oakhaven.

Antes:  blender -b ".../grand_hotel_heinrich_v3_realismo.blend" --python blender_exportar_hotel.py -- "<10 Unreal>/Fuentes_3D/Hotel"
Luego, en el editor:   py ".../Scripts/importar_hotel.py"            (importa, crea instancias y coloca)
                       py ".../Scripts/importar_hotel.py" colocar    (sólo vuelve a colocar los actores)
                       py ".../Scripts/importar_hotel.py" colocar reiniciar   (también lo tocado a mano: todo como en Blender)
                       py ".../Scripts/importar_hotel.py" colores    (vuelve a teñir las instancias con materiales.json)
                       py ".../Scripts/importar_hotel.py" fab        (pone las texturas de Megascans de TEXTURAS_FAB;
                                                                      antes, importar_fab_cache.py si vienen de la caché)
                       py ".../Scripts/importar_hotel.py" hiedra     (sólo el material de la hiedra: HIEDRA_OTONO…)
Todo el hotel llega POR PIEZAS (piezas.json; ver colocar_piezas): un actor por pieza, las piezas iguales comparten
malla. Lo que se mueva, gire, escale, cambie de malla o borre a mano en el editor se respeta al volver a ejecutar
(ver «LO TOCADO A MANO SE RESPETA»). Los árboles muertos de Blender no vienen: arboles.json deja un marcador
(TargetPoint, Oakhaven/Hotel/Arboles_pendientes, con su altura y copa en las etiquetas) donde irá cada árbol de Megascans.
La hiedra seca de Blender tampoco: hiedra.json dice qué trozos de muro cubría y se llenan con matas de la English Ivy de
Quixel (Oakhaven/Hotel/Hiedra; ver «HIEDRA DE QUIXEL»), que también se respetan si se tocan a mano.
Las puertas no van aquí: salen aparte de Blender y las coloca puertas_hotel.py (BP_Puerta_Hotel).

· Mallas en /Game/Efige/Hotel/Mallas (Nanite), sin materiales de Blender, con UV0 en metros (precisión completa).
· Una instancia de M_Oakhaven_Superficie por hueco de material, en /Game/Efige/Hotel/Materiales, con el color
  de Blender (materiales.json) como Tinte y textura blanca. Cuando lleguen los Megascans se cambia la textura
  de la instancia y todo el hotel se actualiza. Si una instancia ya existe NO se toca (respeta lo ajustado a mano).
· Paleta: saturación ≤ 12 % salvo el ladrillo del hotel, el ámbar del farol del porche y el terciopelo de dentro.
· Posición (plano v2): fachada en y 232 (porche de 230 a 232, portón 231), centro del porche en x 0; suelo de
  la planta baja = terraza (plano_v2.TERRAZA["z"]) + 1,50 m. Actores con la etiqueta OakhavenHotel en la carpeta
  Oakhaven/Hotel (el blockout no los borra).
"""
import os, sys, json, colorsys, random, unreal

AQUI = os.path.dirname(os.path.abspath(__file__))
FUENTES = os.path.normpath(os.path.join(AQUI, "..", "..", "Fuentes_3D", "Hotel"))
sys.path.insert(0, os.path.normpath(os.path.join(AQUI, "..", "Blockout")))
import importlib, plano_v2; importlib.reload(plano_v2)

MALLAS = "/Game/Efige/Hotel/Mallas"
MATS = "/Game/Efige/Hotel/Materiales"
MAESTRO = "/Game/Efige/Materiales/M_Oakhaven_Superficie"
BLANCA = "/Engine/EngineResources/WhiteSquareTexture"
ETIQUETA = "OakhavenHotel"
CARPETA = "Oakhaven/Hotel"
FACHADA_Y = 232.0                       # m, norte
SUELO_Z = plano_v2.TERRAZA["z"] + 1.5   # m
YAW = 90.0                              # FBX de Blender (X este, Y norte) → Unreal (X norte, Y este)

SIN_COLISION = {"SM_Hotel_Hiedra_seca", "SM_Hotel_Setos", "SM_Hotel_Realismo", "SM_Hotel_Alas_tablones"}
PLENOS = {"HOT_Ladrillo_rojo_bandas_crema", "HOT_Farol_encendido", "REA_Cortina_terciopelo"}
# El suelo nunca más claro que el cielo: tope de luminancia (lineal) para lo que se pisa o crece a ras de suelo.
SUELO_MAX = {"HOT_Grava": 0.09, "HOT_Cesped_muerto": 0.08, "HOT_Seto_muerto": 0.07, "HOT_Losas_de_piedra": 0.10,
             "REA_Hierba_seca": 0.08, "HOT_Hiedra_seca": 0.08,
             "HOT_Pizarra": 0.045}   # (y la pizarra: oscura, mate, como en el plano v3)
COLOR_FIJO = {"HOT_Ladrillo_rojo_bandas_crema": "#8C3B2B"}   # el rojo del ladrillo (blender_hotel_v3.mat_ladrillo)
# Megascans ya descargados (fab_manifiesto.json → ruta_ue). Las mallas traen UV0 en metros (blender_exportar_hotel.uv_metros):
# el material va por UV con Tiling = 1 / tamano. tamano = metros que cubre una repetición (las superficies de Megascans miden ~2 m).
FAB = "/Game/Fab/Megascans/Surfaces"
TEXTURAS_FAB = {
    "HOT_Ladrillo_rojo_bandas_crema": dict(base=FAB + "/Brick_Wall_Worn_sexkaitb/Medium/sexkaitb_tier_2/Textures/T_sexkaitb_2K",
                                           # 2,55 × 1,275 m (textura 2:1, 17 hiladas → 7,5 cm; ver HILADAS en blender_exportar_hotel.py)
                                           tamano=2.55, proporcion=2.0, desaturacion=0.0, tinte=(1.0, 0.92, 0.9), brillo=1.0, rugosidad=1.0,
                                           bandas=(2.6, 2.3, 1.6)),   # tinte de las hiladas crema cada 1,20 m (material_maestro.py, Bandas)
    "HOT_Pizarra": dict(base=FAB + "/Slate_Roof_tbjjcgor/Medium/tbjjcgor_tier_2/Textures/T_tbjjcgor_2K",
                        tamano=2.0, desaturacion=0.85, tinte=(0.92, 0.95, 1.0), brillo=0.8, rugosidad=1.0, humedad=0.35),
}
# El resto (importar_fab_cache.py): tinte = color de Blender ya con la paleta (tinte()) ÷ luminancia media lineal de la
# textura («lum»), así el tono medio no cambia y la textura sólo pone el detalle. Interiores con menos desaturación.
_GRANITO = FAB + "/Gray_Granite_tgvgdiuv/Medium/tgvgdiuv_tier_2/Textures/T_tgvgdiuv_2K"
_HIERRO = FAB + "/Rusty_Metal_vmghfhro/Medium/vmghfhro_tier_2/Textures/T_vmghfhro_2K"
_PINTURA = FAB + "/Flaked_Paint_Wall_ub1meemn/Medium/ub1meemn_tier_2/Textures/T_ub1meemn_2K"
# (La «Wooden Planks» 3D, vkbhceaqx, NO sirve: su textura es un atlas que no se repite. Las de abajo sí son superficies.)
_TABLONES = FAB + "/Wooden_Planks_ugtnbcko/Medium/ugtnbcko_tier_2/Textures/T_ugtnbcko_2K"          # 4×2 m, tablas en V
_TABLAS = FAB + "/Wood_Planks_throbglfw/Medium/throbglfw_tier_2/Textures/T_throbglfw_2K"            # 2×2 m, tablas en V
_ARENISCA = FAB + "/Rough_Sandstone_Rock_xfhsecm/Medium/xfhsecm_tier_2/Textures/T_xfhsecm_2K"
_BALDOSA = FAB + "/Patterned_Floor_Tiles_ugcoeg0s/Medium/ugcoeg0s_tier_2/Textures/T_ugcoeg0s_2K"
_BALDOSA_SUCIA = FAB + "/Dirty_Floor_Tiles_vdckbav/Medium/vdckbav_tier_2/Textures/T_vdckbav_2K"         # 4×1 m
_PAPEL = FAB + "/Old_Decorative_Wallpaper_uf2vbflaw/Medium/uf2vbflaw_tier_2/Textures/T_uf2vbflaw_2K"     # 1×1 m
# Telas de ScansLibrary: color, normal y rugosidad sueltas (sin ORM) → Rugosidad_sola en el maestro.
_TELA = "/Game/ScansLibrary/Fabric/C_%s/Texture/T_C_%s_"
def _tela(n):
    return {k: _TELA % (n, n) + suf for k, suf in (("Albedo", "Albedo"), ("Normal", "Normal"), ("ORD", "Roughness"))}
# (8-XII) la grava del jardín: «Roof Gravel», suelta y parda; la «Gravel Road» de antes se leía como asfalto liso
_GRAVA = FAB + "/Roof_Gravel_ugzmbcrn/Medium/ugzmbcrn_tier_2/Textures/T_ugzmbcrn_2K"
_TIERRA = FAB + "/Gravel_Ground_vi0maebg/Medium/vi0maebg_tier_2/Textures/T_vi0maebg_2K"
for _n, _f in {
    "HOT_Piedra_clara":          dict(base=_ARENISCA, lum=0.100, tamano=1.0, desaturacion=1.0, normal=0.3),   # piedra labrada: poco relieve
    "HOT_Zocalo_almohadillado":  dict(base=_GRANITO, lum=0.144, tamano=2.0, desaturacion=1.0),
    "HOT_Granito_pulido":        dict(base=_GRANITO, lum=0.144, tamano=1.0, desaturacion=1.0, rugosidad=0.45, normal=0.3),
    "HOT_Losas_de_piedra":       dict(base=_GRANITO, lum=0.144, tamano=2.0, desaturacion=1.0, humedad=0.3),
    "HOT_Hierro_forjado":        dict(base=_HIERRO, lum=0.067, tamano=1.0, desaturacion=0.9),
    "Enjalbegada":               dict(base=_PINTURA, lum=0.506, tamano=2.0, desaturacion=1.0),
    "HOT_Grava":                 dict(base=_GRAVA, lum=0.119, tamano=2.0, desaturacion=0.7, normal=1.3),
    "HOT_Tablones_viejos":       dict(base=_TABLONES, lum=0.104, tamano=4.0, proporcion=2.0, desaturacion=0.9),
    "Clavada_tapiada":           dict(base=_TABLONES, lum=0.104, tamano=4.0, proporcion=2.0, desaturacion=0.9),
    "Escalera":                  dict(base=_TABLAS, lum=0.140, tamano=2.0, desaturacion=0.6),
    "Forjado":                   dict(base=_TABLAS, lum=0.140, tamano=2.0, desaturacion=0.6),
    "HOT_Baldosa_del_porche":    dict(base=_BALDOSA, lum=0.172, tamano=2.0, desaturacion=0.88),
    "REA_Cortina_terciopelo":    dict(texs=_tela("Red_Velvet_Fabric_wXugVQ"), lum=(0.087, 0.007, 0.010), tamano=0.5,
                                      desaturacion=0.0, rugosidad_sola=True),       # granate: color pleno permitido
    # Interior por sala (blender_exportar_hotel.SALA_MAT). Yeso, pared clara y techo: color plano hasta tener textura.
    "INT_Pared_papel":           dict(base=_PAPEL, lum=0.218, tamano=1.0, desaturacion=0.7),
    "INT_Suelo_madera":          dict(base=_TABLAS, lum=0.140, tamano=2.0, desaturacion=0.6),
    "INT_Suelo_baldosa":         dict(base=_BALDOSA, lum=0.172, tamano=2.0, desaturacion=0.7),
    "INT_Suelo_baldosa_sucia":   dict(base=_BALDOSA_SUCIA, lum=0.100, tamano=4.0, proporcion=4.0, desaturacion=0.8),
    "INT_Suelo_piedra":          dict(base=_GRANITO, lum=0.144, tamano=2.0, desaturacion=1.0, humedad=0.3),
    "INT_Suelo_tierra":          dict(base=_TIERRA, lum=0.103, tamano=2.0, desaturacion=1.0),
    "REA_Sabanas_polvo":         dict(texs=_tela("White_Gray_Linen_Fabric_yqNfTr"), lum=0.443, tamano=0.5,
                                      desaturacion=1.0, rugosidad_sola=True),
    "HOT_Tierra":                dict(base=_TIERRA, lum=0.103, tamano=2.0, desaturacion=1.0),
}.items():
    TEXTURAS_FAB[_n] = _f
EAL = unreal.EditorAssetLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def lin_a_srgb(c):
    return c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055

def srgb_a_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def tinte(nombre, color_lin):
    if nombre in COLOR_FIJO:
        h = COLOR_FIJO[nombre].lstrip("#")
        return [srgb_a_lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)]
    if nombre in PLENOS:
        return color_lin
    r, g, b = [lin_a_srgb(c) for c in color_lin]
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    r, g, b = colorsys.hsv_to_rgb(h, min(s, 0.12), v)
    out = [srgb_a_lin(c) for c in (r, g, b)]
    if nombre in SUELO_MAX:
        lum = 0.2126 * out[0] + 0.7152 * out[1] + 0.0722 * out[2]
        if lum > SUELO_MAX[nombre]:
            out = [c * SUELO_MAX[nombre] / lum for c in out]
    return out


def importar_mallas():
    tareas = []
    for f in sorted(os.listdir(FUENTES)):
        if not f.endswith(".fbx") or f.startswith("SM_Puerta_"):     # las puertas las importa puertas_hotel.py
            continue
        ui = unreal.FbxImportUI()
        ui.set_editor_property("import_mesh", True)
        ui.set_editor_property("import_as_skeletal", False)
        ui.set_editor_property("import_materials", False)
        ui.set_editor_property("import_textures", False)
        ui.set_editor_property("import_animations", False)
        ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
        sm = ui.get_editor_property("static_mesh_import_data")
        sm.set_editor_property("combine_meshes", True)
        sm.set_editor_property("auto_generate_collision", False)
        sm.set_editor_property("generate_lightmap_u_vs", False)
        sm.set_editor_property("build_nanite", True)
        t = unreal.AssetImportTask()
        t.filename = os.path.join(FUENTES, f); t.destination_path = MALLAS; t.destination_name = f[:-4]
        t.replace_existing = True; t.automated = True; t.save = True; t.options = ui
        tareas.append(t)
    if tareas:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tareas)
    hechas = [t.destination_name for t in tareas if EAL.does_asset_exist("%s/%s" % (MALLAS, t.destination_name))]
    unreal.log("Oakhaven · hotel: %d de %d mallas importadas" % (len(hechas), len(tareas)))
    for n in hechas:
        uv_precision_completa("%s/%s" % (MALLAS, n))
    # Los materiales que el importador cree por su cuenta (Interchange) no se usan: se borran.
    for ruta in EAL.list_assets(MALLAS, recursive=True, include_folder=False):
        if unreal.load_asset(ruta).get_class().get_name() in ("Material", "MaterialInstanceConstant"):
            EAL.delete_asset(ruta)
    return hechas


def uv_precision_completa(ruta):
    """Las UV en metros llegan a ~70: en media precisión (16 bits) saltarían de 6 en 6 cm. Se guardan en 32 bits."""
    sm = unreal.load_asset(ruta); sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    b = sms.get_lod_build_settings(sm, 0)
    if not b.get_editor_property("use_full_precision_u_vs"):
        b.set_editor_property("use_full_precision_u_vs", True)
        sms.set_lod_build_settings(sm, 0, b)
        EAL.save_asset(ruta, only_if_is_dirty=False)


def instancias(colores, recolorear=False):
    """Crea las instancias que falten. Con recolorear=True vuelve a poner Tinte y Rugosidad en todas (modo «colores»)."""
    maestro = unreal.load_asset(MAESTRO); blanca = unreal.load_asset(BLANCA)
    MEL = unreal.MaterialEditingLibrary; nuevas = 0
    for nombre, d in colores.items():
        ruta = "%s/MI_Hotel_%s" % (MATS, nombre)
        existente = unreal.load_asset(ruta) if EAL.does_asset_exist(ruta) or recolorear else None
        if existente is not None:
            if not recolorear:
                continue
            mi = existente
        else:
            mi = unreal.AssetToolsHelpers.get_asset_tools().create_asset("MI_Hotel_" + nombre, MATS, unreal.MaterialInstanceConstant,
                                                                         unreal.MaterialInstanceConstantFactoryNew())
            if mi is None:
                unreal.log_error("Oakhaven · hotel: no se pudo crear %s" % ruta); continue
            mi.set_editor_property("parent", maestro)
        r, g, b = tinte(nombre, d["color"])
        MEL.set_material_instance_vector_parameter_value(mi, "Tinte", unreal.LinearColor(r, g, b, 1))
        if not recolorear:
            MEL.set_material_instance_texture_parameter_value(mi, "Albedo", blanca)
        MEL.set_material_instance_scalar_parameter_value(mi, "Rugosidad", float(d["rugosidad"]))
        MEL.update_material_instance(mi)
        EAL.save_asset(ruta, only_if_is_dirty=False); nuevas += 1
    unreal.log("Oakhaven · hotel: %d instancias de material nuevas" % nuevas)


def preparar_malla(nombre, ruta=None, colision=True):
    ruta = ruta or "%s/%s" % (MALLAS, nombre)
    sm = unreal.load_asset(ruta)
    faltan = []
    for i, m in enumerate(sm.get_editor_property("static_materials")):
        slot = str(m.get_editor_property("material_slot_name"))
        mi_ruta = "%s/MI_Hotel_%s" % (MATS, slot)
        if EAL.does_asset_exist(mi_ruta):
            sm.set_material(i, unreal.load_asset(mi_ruta))      # (cambiar la copia del struct no basta)
        else:
            faltan.append(slot)
    bs = sm.get_editor_property("body_setup")
    if bs and nombre not in SIN_COLISION and colision:
        bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    EAL.save_asset(ruta, only_if_is_dirty=False)
    if faltan:
        unreal.log_warning("Oakhaven · hotel: %s sin instancia para %s" % (nombre, faltan))
    return sm


def colocar(nombres):
    """Mallas de grupo enteras (de antes de las piezas; hoy ya no sale ninguna). Quita las de antes."""
    for a in EAS.get_all_level_actors():
        t = list(a.tags)
        if unreal.Name(ETIQUETA) in t and not any(unreal.Name(x) in t for x in ("OakhavenPieza", "OakhavenArbolPendiente", "OakhavenRegistro")):
            EAS.destroy_actor(a)
    pos = unreal.Vector(FACHADA_Y * 100, 0, SUELO_Z * 100)
    for n in nombres:
        sm = preparar_malla(n)
        a = EAS.spawn_actor_from_object(sm, pos, unreal.Rotator(0, 0, YAW))
        a.set_actor_label(n.replace("SM_", ""))
        a.set_folder_path(CARPETA)
        a.set_editor_property("tags", [unreal.Name(ETIQUETA)])
        c = a.get_component_by_class(unreal.StaticMeshComponent)
        c.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
        if n in SIN_COLISION:
            c.set_collision_profile_name("NoCollision")
    unreal.log("Oakhaven · hotel: colocados %d actores en %s" % (len(nombres), CARPETA))


# ── PIEZAS (lego) ────────────────────────────────────────────────────────────
# Todo el hotel (estructura, fachada, cubierta, porche, torre, escalinata, tablones, hiedra, jardín, setos, verja,
# faroles, césped y detalles de realismo) llega por piezas (blender_exportar_hotel.exportar_piezas): una malla por pieza distinta en Fuentes_3D/Hotel/Piezas/<Grupo>/, y
# piezas.json con cada copia (pos en m del marco del hotel: x este desde el porche, y norte desde la fachada, z desde
# la planta baja; giro en grados alrededor de Z en Blender; espejo en X). Cada copia es un actor suelto en
# Oakhaven/Hotel/<Grupo>/<familia>: se puede mover, girar, escalar o cambiar de malla sin tocar las demás.
PIEZAS = "/Game/Efige/Hotel/Piezas"
SIN_COLISION_GRUPOS = {"Alas_tablones", "Hiedra", "Setos", "Cesped", "Realismo"}   # (hojas, matas, bajantes, cortinas…: no se pisan ni paran)


def leer_piezas():
    ruta = os.path.join(FUENTES, "piezas.json")
    return json.load(open(ruta, encoding="utf-8")) if os.path.exists(ruta) else None


def importar_piezas(d):
    tareas = []
    for m in d["mallas"]:
        f = os.path.join(FUENTES, "Piezas", m["grupo"], m["nombre"] + ".fbx")
        ui = unreal.FbxImportUI()
        ui.set_editor_property("import_mesh", True); ui.set_editor_property("import_as_skeletal", False)
        ui.set_editor_property("import_materials", False); ui.set_editor_property("import_textures", False)
        ui.set_editor_property("import_animations", False)
        ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
        sm = ui.get_editor_property("static_mesh_import_data")
        sm.set_editor_property("combine_meshes", True); sm.set_editor_property("auto_generate_collision", False)
        sm.set_editor_property("generate_lightmap_u_vs", False); sm.set_editor_property("build_nanite", True)
        t = unreal.AssetImportTask()
        t.filename = f; t.destination_path = "%s/%s" % (PIEZAS, m["grupo"]); t.destination_name = m["nombre"]
        t.replace_existing = True; t.automated = True; t.save = True; t.options = ui
        tareas.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tareas)
    hechas = 0
    for m in d["mallas"]:
        ruta = "%s/%s/%s" % (PIEZAS, m["grupo"], m["nombre"])
        if EAL.does_asset_exist(ruta):
            hechas += 1; uv_precision_completa(ruta)
            preparar_malla(m["nombre"], ruta, colision=m["grupo"] not in SIN_COLISION_GRUPOS)
        else:
            unreal.log_error("Oakhaven · hotel: no se importó %s" % ruta)
    for ruta in EAL.list_assets(PIEZAS, recursive=True, include_folder=False):
        if unreal.load_asset(ruta).get_class().get_name() in ("Material", "MaterialInstanceConstant"):
            EAL.delete_asset(ruta)
    # las mallas de grupo a las que sustituyen las piezas
    for n in d["sustituye"]:
        if EAL.does_asset_exist("%s/%s" % (MALLAS, n)):
            EAL.delete_asset("%s/%s" % (MALLAS, n))
    unreal.log("Oakhaven · hotel: %d de %d mallas de piezas importadas" % (hechas, len(d["mallas"])))


# ── LO TOCADO A MANO SE RESPETA ──────────────────────────────────────────────
# Cada actor que coloca el script lleva dos etiquetas: «Pieza=<id>» (el id estable de piezas.json: grupo/familia@pos)
# y «Puesta=<malla>|x|y|z|pitch|yaw|roll|sx|sy|sz» (cómo lo dejó). Al volver a ejecutar:
#  · si el actor sigue como lo dejó el script → se borra y se coloca de nuevo (con la malla y el sitio nuevos);
#  · si se ha movido, girado, escalado o se le ha cambiado la malla → NO se toca (y su copia no se vuelve a poner);
#  · si se borró a mano → no vuelve (el registro, un actor Nota «Hotel_Registro_piezas», recuerda lo que se puso).
# Duplicar a mano una pieza también vale: la copia se queda (está «tocada») y el original sigue mandando el script.
# Para que el script vuelva a mandar sobre todo:  py ".../importar_hotel.py" colocar reiniciar
PIEZA, MARCA, REGISTRO = "OakhavenPieza", "OakhavenArbolPendiente", "OakhavenRegistro"


def _etiqueta(a, pref):
    for t in a.tags:
        t = str(t)
        if t.startswith(pref):
            return t[len(pref):]
    return None


def _malla_de_actor(a):
    c = a.get_component_by_class(unreal.StaticMeshComponent)
    return c.static_mesh.get_path_name().split(".")[0] if c and c.static_mesh else "-"


def _puesta(a):
    l = a.get_actor_location(); r = a.get_actor_rotation(); e = a.get_actor_scale3d()
    return "|".join([_malla_de_actor(a)] + ["%.3f" % v for v in (l.x, l.y, l.z, r.pitch, r.yaw, r.roll, e.x, e.y, e.z)])


def _tocado(a):
    p = _etiqueta(a, "Puesta=")
    if p is None:
        return False                     # colocado por una versión anterior del script (ya comprobado: nada tocado)
    antes = p.split("|"); ahora = _puesta(a).split("|")
    if antes[0] != ahora[0]:
        return True
    va, vn = [float(x) for x in antes[1:]], [float(x) for x in ahora[1:]]
    if any(abs(va[i] - vn[i]) > 0.5 for i in range(3)):
        return True
    if any(abs(((va[i] - vn[i]) + 180) % 360 - 180) > 0.05 for i in range(3, 6)):
        return True
    return any(abs(va[i] - vn[i]) > 1e-3 for i in range(6, 9))


def _registro(crear=True):
    for a in EAS.get_all_level_actors():
        if unreal.Name(REGISTRO) in a.tags:
            return a
    if not crear:
        return None
    a = EAS.spawn_actor_from_class(unreal.Note, unreal.Vector(FACHADA_Y * 100, 0, SUELO_Z * 100 + 2000))
    a.set_actor_label("Hotel_Registro_piezas"); a.set_folder_path(CARPETA)
    a.set_editor_property("tags", [unreal.Name(REGISTRO)])
    return a


def leer_arboles():
    ruta = os.path.join(FUENTES, "arboles.json")
    return json.load(open(ruta, encoding="utf-8")) if os.path.exists(ruta) else []


# ── HIEDRA DE QUIXEL ─────────────────────────────────────────────────────────
# English Ivy de Quixel (https://www.fab.com/listings/3b14e8ce-d4fe-4efa-af61-16335108b36f, calidad media), en lugar de la
# hiedra de Blender. hiedra.json (blender_exportar_hotel.exportar_hiedra) trae, por muro, las celdas de HIEDRA_CELDA que
# cubría; aquí se llenan con matas (las grandes donde caben, las pequeñas en los huecos), pegadas a la cara del muro y de
# cara afuera, con un giro y un tamaño al azar (semilla fija: siempre salen igual) y la mitad en espejo.
# Las mallas de Fab no se tocan: se copian a /Game/Efige/Hotel/Hiedra (SM_Hiedra_Quixel_<A…I>) sólo con el LOD0, con
# Nanite (el LOD3 de Quixel son tarjetas para otra textura: manchas negras de lejos) y con MI_Hotel_Hiedra_Quixel, hija de
# M_Oakhaven_Follaje (material_follaje.py). Seca, de otoño: sin el verde de Quixel (Desaturacion 1) y cada hoja teñida al
# azar de óxido u ocre (HIEDRA_OTONO).
# Fab importa la hoja sin opacidad (T_rkEit_2K_B); la que la lleva en el alfa (T_rkEit_2K_B-O) se importa de
# Fuentes_3D/Hotel/Hiedra_Quixel.
HIEDRA_FAB = "/Game/Fab/Megascans/Plants/English_Ivy_rkEit/Medium/rkEit_tier_2"
HIEDRA_MATAS = "ACDEFGHI"           # (B y J son tallos sueltos, no matas)
HIEDRA_MI = MATS + "/MI_Hotel_Hiedra_Quixel"
HIEDRA_MALLAS = "/Game/Efige/Hotel/Hiedra"
FOLLAJE = "/Game/Efige/Materiales/M_Oakhaven_Follaje"
HIEDRA_LUM = 0.196                  # luminancia lineal media de la hoja (T_rkEit_2K_B-O, píxeles opacos)
HIEDRA_SEMILLA = 7
# Otoño (decisión del autor, 7-XII): hojas óxido y ocre. EXCEPCIÓN a la paleta de exteriores (≤ 12 %): la hiedra de las
# alas muertas va al 25 %, más apagada que los colores plenos (con 12 % se veía gris junto al ladrillo).
HIEDRA_OTONO = (14.0, 36.0)         # tonos (grados): óxido, ocre
HIEDRA_SAT = 0.25
HIEDRA_LUM_HOJA = 0.13              # luminancia lineal media de la hoja (más clara que el muro en sombra, menos que el cielo)


def _color_hoja(tono):
    """Color lineal de tono `tono`, saturación HIEDRA_SAT (HSV en sRGB) y luminancia HIEDRA_LUM_HOJA."""
    lo, hi = 0.0, 1.0
    for _ in range(40):
        v = (lo + hi) / 2
        lin = [srgb_a_lin(c) for c in colorsys.hsv_to_rgb(tono / 360, HIEDRA_SAT, v)]
        if 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2] < HIEDRA_LUM_HOJA:
            lo = v
        else:
            hi = v
    return lin


def hiedra_material():
    MEL = unreal.MaterialEditingLibrary
    bo = HIEDRA_FAB + "/Textures/T_rkEit_2K_B-O"
    if not EAL.does_asset_exist(bo):
        t = unreal.AssetImportTask()
        t.filename = os.path.join(FUENTES, "Hiedra_Quixel", "T_rkEit_2K_B-O.png")
        t.destination_path = HIEDRA_FAB + "/Textures"; t.destination_name = "T_rkEit_2K_B-O"
        t.automated = True; t.save = True; t.replace_existing = True
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    texs = {"Albedo": unreal.load_asset(bo), "Normal": unreal.load_asset(HIEDRA_FAB + "/Textures/T_rkEit_2K_N"),
            "ORT": unreal.load_asset(HIEDRA_FAB + "/Textures/T_rkEit_2K_ORT")}
    padre = unreal.load_asset(FOLLAJE)
    if not all(texs.values()) or padre is None:
        unreal.log_error("Oakhaven · hotel: faltan la hiedra de Quixel o M_Oakhaven_Follaje (%s, %s)" % (texs, padre)); return None
    mi = unreal.load_asset(HIEDRA_MI) if EAL.does_asset_exist(HIEDRA_MI) else \
        unreal.AssetToolsHelpers.get_asset_tools().create_asset(HIEDRA_MI.rsplit("/", 1)[1], MATS, unreal.MaterialInstanceConstant,
                                                                 unreal.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property("parent", padre)
    for k, tx in texs.items():
        MEL.set_material_instance_texture_parameter_value(mi, k, tx)
    for param, tono in zip(("Tinte", "Tinte_2"), HIEDRA_OTONO):     # otoño: cada hoja, al azar entre los dos tonos
        r, g, b = [c / HIEDRA_LUM for c in _color_hoja(tono)]
        MEL.set_material_instance_vector_parameter_value(mi, param, unreal.LinearColor(r, g, b, 1))
    MEL.set_material_instance_scalar_parameter_value(mi, "Variacion_mata", 1.0)
    MEL.set_material_instance_scalar_parameter_value(mi, "Variacion_hoja", 1.0)
    MEL.set_material_instance_scalar_parameter_value(mi, "Rugosidad", 1.5)          # mate: sin puntos blancos del cielo
    MEL.set_material_instance_scalar_parameter_value(mi, "Desaturacion", 1.0)
    MEL.set_material_instance_scalar_parameter_value(mi, "Translucidez", 0.35)
    MEL.set_material_instance_scalar_parameter_value(mi, "Recorte", 0.33)
    MEL.update_material_instance(mi)
    EAL.save_asset(HIEDRA_MI, only_if_is_dirty=False)
    sme = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    for v in HIEDRA_MATAS:                               # las copias de Oakhaven de las matas (ver arriba)
        ruta = "%s/SM_Hiedra_Quixel_%s" % (HIEDRA_MALLAS, v)
        sm = unreal.load_asset(ruta) if EAL.does_asset_exist(ruta) else \
            EAL.duplicate_asset("%s/StaticMeshes/SM_rkEit_Var%s" % (HIEDRA_FAB, v), ruta)
        if sm is None:
            unreal.log_error("Oakhaven · hotel: no se pudo copiar la mata %s" % v); continue
        ns = sm.get_editor_property("nanite_settings")
        if sm.get_num_lods() == 1 and ns.enabled and sm.get_material(0) == mi:
            continue                                         # ya está hecha
        if sm.get_num_lods() > 1:
            sme.remove_lods(sm)
        ns.set_editor_property("enabled", True)
        ns.set_editor_property("shape_preservation", unreal.NaniteShapePreservation.PRESERVE_AREA)   # las hojas no menguan de lejos
        sm.set_editor_property("nanite_settings", ns)
        sm.set_material(0, mi)
        EAL.save_asset(ruta, only_if_is_dirty=False)
    return mi


HIEDRA_HOLGURA = (-0.08, 0.15)       # (m) dónde puede estar el muro respecto a su cara: más atrás es un hueco, más adelante un estorbo
HIEDRA_MUESTRA = (0.15, 0.5, 0.85)    # por dónde se prueba la mata (fracciones de su caja, a lo ancho y a lo alto)


def _hiedra_muro(world, p, n):
    """Dónde está la superficie del hotel respecto a p, en m a lo largo de la normal n (+ = por delante de p), o None."""
    hit = unreal.SystemLibrary.line_trace_single(world, p + n * 30, p - n * 30, unreal.TraceTypeQuery.ECC_VISIBILITY, True, [],
                                                 unreal.DrawDebugTrace.NONE, True)
    if not hit:
        return None
    t = hit.to_tuple()
    if t[9] is None or unreal.Name(ETIQUETA) not in t[9].tags:
        return None
    return (t[4] - p).dot(n) / 100


def hiedra_entradas():
    """Las matas de hiedra como entradas de colocar_piezas (fab=True: malla de Fab, sitio ya en el mundo).
    Se llama con los muros ya puestos: cada mata se prueba con trazas contra el hotel en 9 puntos de su caja; si alguno cae
    fuera del muro (pasada la esquina, sobre una ventana) se prueba otra más pequeña, y si ninguna cabe, la celda se queda
    sin hiedra. La mata se apoya en el muro que tiene detrás (la mediana de las trazas), no en el recerco más saliente."""
    ruta = os.path.join(FUENTES, "hiedra.json")
    if not os.path.exists(ruta):
        return []
    h = json.load(open(ruta, encoding="utf-8")); C = h["celda"]
    matas = []
    for v in HIEDRA_MATAS:
        r = "%s/SM_Hiedra_Quixel_%s" % (HIEDRA_MALLAS, v)
        sm = unreal.load_asset(r)
        if sm is None:
            unreal.log_error("Oakhaven · hotel: falta %s (¿está descargada la English Ivy de Quixel? ver hiedra_material)" % r); return []
        b = sm.get_bounding_box()
        muestras = [unreal.Vector(b.min.x + fx * (b.max.x - b.min.x), 0, b.min.z + fz * (b.max.z - b.min.z))
                    for fx in HIEDRA_MUESTRA for fz in HIEDRA_MUESTRA]
        matas.append(dict(ruta=r, ancho=(b.max.x - b.min.x) / 100, alto=(b.max.z - b.min.z) / 100, muestras=muestras,
                          ref=unreal.Vector((b.min.x + b.max.x) / 2, 0, (b.min.z + b.max.z) / 2)))   # y = 0: el plano del que cuelga
    matas.sort(key=lambda m: -m["ancho"] * m["alto"])
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    # las tablas de las ventanas no tienen colisión: se les da mientras se prueban las matas
    tablas = [a.get_component_by_class(unreal.StaticMeshComponent) for a in EAS.get_all_level_actors()
              if unreal.Name(PIEZA) in a.tags and str(a.get_folder_path()).startswith("%s/Alas_tablones" % CARPETA)]
    for comp in tablas:
        comp.set_collision_profile_name("BlockAll")
    rnd = random.Random(HIEDRA_SEMILLA)
    base = unreal.Vector(FACHADA_Y * 100, 0, SUELO_Z * 100)
    salida, ids, sin_sitio = [], {}, 0
    for pl in h["planos"]:
        cel = {(c[0], c[1]): c for c in pl["celdas"]}
        sg = pl["signo"]
        cara = sg * sorted(sg * c[3] for c in pl["celdas"])[len(pl["celdas"]) // 2]     # la cara del muro (mediana)
        n = unreal.Vector(0, sg, 0) if pl["eje"] == "x" else unreal.Vector(sg, 0, 0)
        yaw = (0.0 if sg > 0 else 180.0) if pl["eje"] == "x" else (-90.0 if sg > 0 else 90.0)

        def probar(m, s, u, v):
            """La mata m a escala s centrada en (u, v): (rot, esc, loc) si cabe entera sobre el muro; si no, None."""
            rot = unreal.Rotator(roll=0.0, pitch=rnd.uniform(-12, 12), yaw=yaw)   # (pitch: gira sobre la normal del muro)
            esc = unreal.Vector(-s if rnd.random() < 0.5 else s, s, s)
            hx, hy = (cara, u) if pl["eje"] == "x" else (u, cara)
            q = base + unreal.Vector(hy * 100, hx * 100, v * 100)
            tr = unreal.Transform(unreal.Vector(0, 0, 0), rot, esc)
            r0 = unreal.MathLibrary.transform_location(tr, m["ref"])
            dist = []
            for pt in m["muestras"]:
                d = _hiedra_muro(world, q + unreal.MathLibrary.transform_location(tr, pt) - r0, n)
                if d is None or not HIEDRA_HOLGURA[0] <= d <= HIEDRA_HOLGURA[1]:
                    return None
                dist.append(d)
            delante = sorted(dist)[len(dist) // 2] + 0.005             # medio centímetro por delante del muro
            return rot, esc, q + n * (delante * 100) - r0

        hechas = set(); orden = sorted(cel); rnd.shuffle(orden)
        for k in orden:
            if k in hechas:
                continue
            eleccion = None
            for m in matas:                                  # la mayor que quepa (70 % sobre hiedra, la mitad sin cubrir aún)
                s = rnd.uniform(0.8, 1.2)
                nu, nv = max(1, int(round(m["ancho"] * s / C))), max(1, int(round(m["alto"] * s / C)))
                u0, v0 = k[0] - (nu - 1) // 2, k[1] - (nv - 1) // 2
                rect = [(a, b) for a in range(u0, u0 + nu) for b in range(v0, v0 + nv)]
                dentro = [x for x in rect if x in cel]
                if len(dentro) >= 0.7 * len(rect) and sum(1 for x in dentro if x not in hechas) >= 0.5 * len(dentro):
                    sitio = probar(m, s, (u0 + nu / 2) * C, (v0 + nv / 2) * C)
                    if sitio:
                        eleccion = (m, sitio, dentro); break
            for m in (matas[-3:] if eleccion is None else []):   # hueco suelto: una de las pequeñas, a la medida de la celda
                for tam in (1.5, 1.0):
                    sitio = probar(m, tam * C / max(m["ancho"], m["alto"]), (k[0] + 0.5) * C, (k[1] + 0.5) * C)
                    if sitio:
                        eleccion = (m, sitio, [k]); break
                if eleccion:
                    break
            if eleccion is None:                             # ni la pequeña cabe: borde del muro, sin hiedra
                hechas.add(k); sin_sitio += 1; continue
            m, (rot, esc, loc), dentro = eleccion
            hechas.update(dentro)
            i = "Hiedra/Quixel@%.0f,%.0f,%.0f" % (loc.x, loc.y, loc.z)
            ids[i] = ids.get(i, 0) + 1
            salida.append(dict(id=i if ids[i] == 1 else "%s#%d" % (i, ids[i]), fab=True, marca=False, ruta=m["ruta"],
                               loc=loc, rot=rot, escala=esc, grupo="Hiedra"))
    for comp in tablas:
        comp.set_collision_profile_name("NoCollision")
    unreal.log("Oakhaven · hotel: hiedra, %d matas; %d celdas sin sitio (fuera del muro)" % (len(salida), sin_sitio))
    return salida


def colocar_piezas(d, arboles, reiniciar=False):
    """Marco del hotel → mundo: norte = FACHADA_Y + y, este = x, z = SUELO_Z + z. La malla llega de Blender con la Y
    invertida; con el actor a yaw 90 queda bien orientada. Una pieza girada θ en Blender va a yaw 90 − θ.
    Los árboles (arboles.json) quedan como marcadores (TargetPoint) en Oakhaven/Hotel/Arboles_pendientes."""
    base = unreal.Vector(FACHADA_Y * 100, 0, SUELO_Z * 100)
    entradas = [dict(c, marca=False) for c in d["copias"]] + \
               [dict(id="Arboles/" + t["nombre"], marca=True, pos=t["pos"], giro=0.0, espejo=False, grupo="Arboles_pendientes",
                     familia="", malla=None, nombre=t["nombre"], altura=t["altura"], copa=t["copa"]) for t in arboles]
    hiedra = []

    def todas():                                         # la hiedra, al final: se ajusta con trazas a los muros ya puestos
        yield from entradas
        hiedra.extend(hiedra_entradas())
        yield from hiedra
    reg = _registro()
    antes = {_etiqueta_str(t, "Colocada=") for t in reg.tags} - {None}
    intactos, tocados, quitados = {}, {}, 0
    for a in EAS.get_all_level_actors():
        tags = [str(t) for t in a.tags]
        if ETIQUETA not in tags or REGISTRO in tags or (PIEZA not in tags and MARCA not in tags):
            continue
        i = _etiqueta(a, "Pieza=")
        if not reiniciar and _tocado(a):
            tocados[i] = tocados.get(i, 0) + 1
        else:
            intactos[i] = intactos.get(i, 0) + 1
            EAS.destroy_actor(a); quitados += 1
    cuenta, peor, puestas, saltadas, borradas = {}, [], 0, 0, 0
    for c in todas():
        i = c["id"]
        if not reiniciar and not intactos.get(i):
            if tocados.get(i):
                saltadas += 1; continue                  # la dejó alguien a mano en otro sitio
            if i in antes:
                borradas += 1; continue                  # se borró a mano
        if c.get("fab"):                                 # mata de hiedra de Quixel
            sm = unreal.load_asset(c["ruta"])
            a = EAS.spawn_actor_from_object(sm, c["loc"], c["rot"])
            a.set_actor_scale3d(c["escala"])
            cuenta["Hiedra"] = cuenta.get("Hiedra", 0) + 1
            a.set_actor_label("Hiedra_%03d" % cuenta["Hiedra"])
            a.set_folder_path("%s/Hiedra" % CARPETA)
            a.set_editor_property("tags", [unreal.Name(ETIQUETA), unreal.Name(PIEZA), unreal.Name("Pieza=" + i)])
            comp = a.get_component_by_class(unreal.StaticMeshComponent)
            comp.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
            comp.set_collision_profile_name("NoCollision")
            a.set_editor_property("tags", list(a.tags) + [unreal.Name("Puesta=" + _puesta(a))])
            puestas += 1
            continue
        x, y, z = c["pos"]
        loc = base + unreal.Vector(y * 100, x * 100, z * 100)
        if c["marca"]:
            a = EAS.spawn_actor_from_class(unreal.TargetPoint, loc, unreal.Rotator(0, 0, 0))
            a.set_actor_label("Arbol_pendiente_%s" % c["nombre"].rsplit("_", 1)[-1])
            a.set_folder_path("%s/Arboles_pendientes" % CARPETA)
            a.set_editor_property("tags", [unreal.Name(ETIQUETA), unreal.Name(MARCA), unreal.Name("Pieza=" + i),
                                           unreal.Name("Altura=%.1fm" % c["altura"]), unreal.Name("Copa=%.1fm" % c["copa"])])
        else:
            ruta = "%s/%s/%s" % (PIEZAS, c["grupo"], c["malla"])
            sm = unreal.load_asset(ruta)
            if sm is None:
                unreal.log_error("Oakhaven · hotel: falta %s" % ruta); continue
            a = EAS.spawn_actor_from_object(sm, loc, unreal.Rotator(0, 0, YAW - c["giro"]))
            if c["espejo"]:
                a.set_actor_scale3d(unreal.Vector(-1, 1, 1))
            n = c["malla"].replace("SM_Hotel_", ""); cuenta[n] = cuenta.get(n, 0) + 1
            a.set_actor_label("%s_%02d" % (n, cuenta[n]))
            a.set_folder_path("%s/%s/%s" % (CARPETA, c["grupo"], _familia_carpeta(c["familia"])))
            a.set_editor_property("tags", [unreal.Name(ETIQUETA), unreal.Name(PIEZA), unreal.Name("Pieza=" + i)])
            comp = a.get_component_by_class(unreal.StaticMeshComponent)
            comp.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
            if c["grupo"] in SIN_COLISION_GRUPOS:
                comp.set_collision_profile_name("NoCollision")
            # comprobación: la caja del actor tiene que coincidir con la de la pieza en Blender
            o, e = a.get_actor_bounds(False)
            (x0, y0, z0), (x1, y1, z1) = c["caja"]
            esperado = [(FACHADA_Y + y0) * 100, (FACHADA_Y + y1) * 100, x0 * 100, x1 * 100, (SUELO_Z + z0) * 100, (SUELO_Z + z1) * 100]
            real = [o.x - e.x, o.x + e.x, o.y - e.y, o.y + e.y, o.z - e.z, o.z + e.z]
            peor.append((max(abs(p - q) for p, q in zip(esperado, real)), a.get_actor_label()))
        a.set_editor_property("tags", list(a.tags) + [unreal.Name("Puesta=" + _puesta(a))])
        puestas += 1
    ids = {e["id"] for e in entradas + hiedra}
    reg.set_editor_property("tags", [unreal.Name(REGISTRO)] +
                            [unreal.Name("Colocada=" + i) for i in sorted(ids if reiniciar else ids | antes)])
    peor.sort(reverse=True)
    unreal.log("Oakhaven · hotel: %d piezas puestas (%d quitadas antes); %d respetadas por estar tocadas a mano, %d no vuelven "
               "por estar borradas a mano%s; desvío máximo de las cajas %.1f cm (%s)"
               % (puestas, quitados, saltadas, borradas, " (REINICIAR: todo como sale de Blender)" if reiniciar else "",
                  peor[0][0] if peor else 0, ", ".join("%s %.1f" % (l, v) for v, l in peor[:5])))
    huerfanas = [i for i in tocados if i not in ids]
    if huerfanas:
        unreal.log_warning("Oakhaven · hotel: %d piezas tocadas a mano ya no salen de Blender (se quedan): %s" % (len(huerfanas), huerfanas[:10]))


def limpiar_piezas(d):
    """Borra las mallas de piezas que ya no salen de Blender y que ningún actor del nivel usa (las de piezas tocadas a mano
    se quedan)."""
    vale = {"%s/%s/%s" % (PIEZAS, m["grupo"], m["nombre"]) for m in d["mallas"]}
    usadas = {_malla_de_actor(a) for a in EAS.get_all_level_actors() if a.get_component_by_class(unreal.StaticMeshComponent)}
    n = 0
    for ruta in EAL.list_assets(PIEZAS, recursive=True, include_folder=False):
        r = ruta.split(".")[0]
        if r not in vale and r not in usadas:
            if EAL.delete_asset(r):
                n += 1
            else:
                unreal.log_warning("Oakhaven · hotel: no se pudo borrar %s" % r)
    unreal.log("Oakhaven · hotel: %d mallas de piezas que ya no se usan, borradas" % n)


def _etiqueta_str(t, pref):
    t = str(t)
    return t[len(pref):] if t.startswith(pref) else None


def _familia_carpeta(f):
    import re
    return re.sub(r"^(HOT|EXT|CUB)_", "", f)


# Latón: MI_Brass_dim de RealMaterials (procedural, tres capas; no es Megascans ni va por el maestro de Oakhaven).
# La instancia del hotel pasa a ser hija suya; es interior, fuera de la regla del 12 %.
LATON = {"REA_Laton": "/Game/RealMaterials/Materials/MI_Brass_dim",
         "HOT_Letras_doradas": "/Game/RealMaterials/Materials/MI_Brass_dim"}     # (hoy, los herrajes del portón)

# El hotel está reparado (decisión del autor, 6-XII; biblia §10.6): puertas y ventanas, como nuevas. Pintura satinada en color plano, sin
# desconchones. Puerta_pintura_nueva = el verde de la carpintería, sólo para las hojas exteriores (puertas_hotel.py).
PLANOS = {"Puerta_cerrada": dict(color_de="Puerta_cerrada", rugosidad=0.35),
          "Puerta_pintura_nueva": dict(color_de="HOT_Pintura_verde_oscuro", rugosidad=0.35),
          "HOT_Pintura_verde_oscuro": dict(color_de="HOT_Pintura_verde_oscuro", rugosidad=0.35)}   # carpintería de ventanas, también reparada


def planos():
    MEL = unreal.MaterialEditingLibrary; maestro = unreal.load_asset(MAESTRO)
    for nombre, f in PLANOS.items():
        ruta = "%s/MI_Hotel_%s" % (MATS, nombre)
        if EAL.does_asset_exist(ruta):
            mi = unreal.load_asset(ruta)
        else:
            mi = unreal.AssetToolsHelpers.get_asset_tools().create_asset("MI_Hotel_" + nombre, MATS, unreal.MaterialInstanceConstant,
                                                                         unreal.MaterialInstanceConstantFactoryNew())
            mi.set_editor_property("parent", maestro)
        MEL.clear_all_material_instance_parameters(mi)
        r, g, b = tinte(f["color_de"], colores[f["color_de"]]["color"])
        MEL.set_material_instance_vector_parameter_value(mi, "Tinte", unreal.LinearColor(r, g, b, 1))
        MEL.set_material_instance_texture_parameter_value(mi, "Albedo", unreal.load_asset(BLANCA))
        MEL.set_material_instance_scalar_parameter_value(mi, "Rugosidad", f["rugosidad"])
        MEL.update_material_instance(mi)
        EAL.save_asset(ruta, only_if_is_dirty=False)
        unreal.log("Oakhaven · hotel: %s en pintura nueva (color plano)" % nombre)


def laton():
    MEL = unreal.MaterialEditingLibrary
    for nombre, padre in LATON.items():
        ruta = "%s/MI_Hotel_%s" % (MATS, nombre)
        mi, p = unreal.load_asset(ruta), unreal.load_asset(padre)
        if mi is None or p is None:
            unreal.log_warning("Oakhaven · hotel: falta %s o %s" % (ruta, padre)); continue
        MEL.clear_all_material_instance_parameters(mi)
        mi.set_editor_property("parent", p)
        MEL.update_material_instance(mi)
        EAL.save_asset(ruta, only_if_is_dirty=False)
        unreal.log("Oakhaven · hotel: %s con %s" % (nombre, padre.split("/")[-1]))


def vidrio():
    """Los cristales son de M_Oakhaven_Vidrio (translúcido; vidrios_hotel.py lo crea), no del maestro opaco."""
    MEL = unreal.MaterialEditingLibrary
    ruta, padre = "%s/MI_Hotel_HOT_Vidrio" % MATS, unreal.load_asset("/Game/Efige/Materiales/M_Oakhaven_Vidrio")
    mi = unreal.load_asset(ruta)
    if mi is None or padre is None:
        unreal.log_warning("Oakhaven · hotel: falta %s o M_Oakhaven_Vidrio (ejecutar vidrios_hotel.py)" % ruta); return
    MEL.clear_all_material_instance_parameters(mi)
    MEL.set_material_instance_parent(mi, padre)
    MEL.update_material_instance(mi)
    EAL.save_asset(ruta, only_if_is_dirty=False)
    # el farol del porche brilla de verdad: M_Oakhaven_Tulipa (emisivo ámbar; luces_hotel.py lo crea y pone su luz)
    ruta, padre = "%s/MI_Hotel_HOT_Farol_encendido" % MATS, unreal.load_asset("/Game/Efige/Materiales/M_Oakhaven_Tulipa")
    mi = unreal.load_asset(ruta)
    if mi is not None and padre is not None:
        MEL.clear_all_material_instance_parameters(mi)
        MEL.set_material_instance_parent(mi, padre)
        MEL.set_material_instance_scalar_parameter_value(mi, "Brillo", 8.0)
        MEL.update_material_instance(mi)
        EAL.save_asset(ruta, only_if_is_dirty=False)
    # los chorretones bajo los alféizares: M_Oakhaven_Chorreton (modulado, se deshace hacia abajo; chorretones_hotel.py)
    ruta, padre = "%s/MI_Hotel_REA_Chorreton" % MATS, unreal.load_asset("/Game/Efige/Materiales/M_Oakhaven_Chorreton")
    mi = unreal.load_asset(ruta)
    if mi is not None and padre is not None:
        MEL.clear_all_material_instance_parameters(mi)
        MEL.set_material_instance_parent(mi, padre)
        MEL.update_material_instance(mi)
        EAL.save_asset(ruta, only_if_is_dirty=False)


def sin_nanite():
    """Nanite sólo pinta materiales opacos o enmascarados: a las mallas del hotel con vidrio (translúcido) o chorretón
    (modulado) se les quita (ventanas, miradores, la ojiva de la torre, chorretones). Igual que chorretones_hotel.py."""
    buenos = (unreal.BlendMode.BLEND_OPAQUE, unreal.BlendMode.BLEND_MASKED)
    for ruta in EAL.list_assets("/Game/Efige/Hotel", recursive=True, include_folder=False):
        d = EAL.find_asset_data(ruta)
        if str(d.asset_class_path.asset_name) != "StaticMesh":
            continue
        sm = d.get_asset(); ns = sm.get_editor_property("nanite_settings")
        mats = [s.material_interface for s in sm.get_editor_property("static_materials") if s.material_interface]
        if ns.enabled and not all(m.get_base_material().get_editor_property("blend_mode") in buenos for m in mats):
            ns.set_editor_property("enabled", False); sm.set_editor_property("nanite_settings", ns)
            EAL.save_asset(ruta.split(".")[0], only_if_is_dirty=False)
            unreal.log("Oakhaven · hotel: %s sin Nanite (material translúcido)" % sm.get_name())



def texturas_fab():
    """Pone las texturas de Megascans en las instancias del hotel que ya las tienen descargadas."""
    MEL = unreal.MaterialEditingLibrary
    for nombre, f in TEXTURAS_FAB.items():
        rutas = f.get("texs") or {k: f["base"] + suf for k, suf in (("Albedo", "_B"), ("Normal", "_N"), ("ORD", "_ORM"))}
        texs = {k: unreal.load_asset(r) for k, r in rutas.items()}
        if not all(texs.values()):
            unreal.log_warning("Oakhaven · hotel: faltan texturas de %s (%s)" % (nombre, rutas)); continue
        if f.get("rugosidad_sola") and texs["ORD"].get_editor_property("srgb"):     # la rugosidad es un dato, no un color
            texs["ORD"].set_editor_property("srgb", False)
            texs["ORD"].set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
            EAL.save_asset(texs["ORD"].get_path_name().split(".")[0], only_if_is_dirty=False)
        for k, t in texs.items():
            unreal.log("Oakhaven · hotel: %s %s srgb=%s compresión=%s virtual=%s" % (nombre, k, t.get_editor_property("srgb"),
                       t.get_editor_property("compression_settings"), t.get_editor_property("virtual_texture_streaming")))
            if t.get_editor_property("virtual_texture_streaming"):
                t.set_editor_property("virtual_texture_streaming", False)     # el maestro usa muestreadores normales
                EAL.save_asset(t.get_path_name().split(".")[0], only_if_is_dirty=False)
        ruta = "%s/MI_Hotel_%s" % (MATS, nombre)
        mi = unreal.load_asset(ruta) if EAL.does_asset_exist(ruta) else None
        if mi is None:
            unreal.log_warning("Oakhaven · hotel: no existe %s" % ruta); continue
        for k, t in texs.items():
            MEL.set_material_instance_texture_parameter_value(mi, k, t)
        MEL.set_material_instance_static_switch_parameter_value(mi, "Proyeccion_mundo", False)   # UV en metros, no triplanar
        MEL.set_material_instance_scalar_parameter_value(mi, "Tiling", 1.0 / f["tamano"])
        MEL.set_material_instance_scalar_parameter_value(mi, "Tamano_mundo_m", f["tamano"])        # por si se vuelve al triplanar
        MEL.set_material_instance_scalar_parameter_value(mi, "Proporcion", f.get("proporcion", 1.0))
        MEL.set_material_instance_static_switch_parameter_value(mi, "Rugosidad_sola", bool(f.get("rugosidad_sola")))
        MEL.set_material_instance_static_switch_parameter_value(mi, "Bandas", bool(f.get("bandas")))
        if f.get("bandas"):
            MEL.set_material_instance_vector_parameter_value(mi, "Banda_tinte", unreal.LinearColor(*f["bandas"], 1))
        if "lum" in f:                                                   # tinte desde el color de Blender (paleta)
            lum = f["lum"] if isinstance(f["lum"], tuple) else (f["lum"],) * 3    # (r, g, b): por canal, para telas teñidas
            t_ = [c / l for c, l in zip(tinte(nombre, colores[nombre]["color"]), lum)]
        else:
            t_ = list(f["tinte"])
        MEL.set_material_instance_scalar_parameter_value(mi, "Desaturacion", f["desaturacion"])
        MEL.set_material_instance_scalar_parameter_value(mi, "Brillo", f.get("brillo", 1.0))
        MEL.set_material_instance_scalar_parameter_value(mi, "Rugosidad", f.get("rugosidad", 1.0))
        MEL.set_material_instance_scalar_parameter_value(mi, "Humedad", f.get("humedad", 0.0))
        MEL.set_material_instance_scalar_parameter_value(mi, "Intensidad_normal", f.get("normal", 1.0))
        MEL.set_material_instance_vector_parameter_value(mi, "Tinte", unreal.LinearColor(*t_, 1))
        MEL.update_material_instance(mi)
        EAL.save_asset(ruta, only_if_is_dirty=False)
        unreal.log("Oakhaven · hotel: %s con texturas de Fab" % nombre)


modo = sys.argv[1] if len(sys.argv) > 1 else ""
colores = json.load(open(os.path.join(FUENTES, "materiales.json"), encoding="utf-8"))
colores.pop("REA_Niebla", None)
if modo == "fab":
    texturas_fab()
    laton()
    vidrio()
    planos()
    raise SystemExit
if modo == "hiedra":                    # sólo el material y las mallas de la hiedra de Quixel
    hiedra_material()
    raise SystemExit
if modo == "colores":
    instancias(colores, recolorear=True)
    texturas_fab()                      # las que tienen Megascans no se quedan con el color plano
    laton()
    vidrio()
    planos()
    unreal.log("Oakhaven · hotel: colores de las instancias actualizados")
    raise SystemExit
_mundo = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
if _mundo is None or _mundo.get_name() != "L_Oakhaven":      # el hotel sólo se coloca en su nivel
    unreal.log_error("Oakhaven · hotel: abre /Game/Efige/Mapas/L_Oakhaven antes (el nivel abierto es %s)" % (_mundo.get_name() if _mundo else None))
    raise SystemExit
piezas = leer_piezas()
if modo == "colocar":
    nombres = [f[:-4] for f in sorted(os.listdir(FUENTES)) if f.endswith(".fbx") and not f.startswith("SM_Puerta_")]
else:
    instancias(colores)
    texturas_fab()
    laton()
    vidrio()
    planos()
    nombres = importar_mallas()
    if piezas:
        importar_piezas(piezas)
colocar(nombres)
if piezas:
    hiedra_material()
    colocar_piezas(piezas, leer_arboles(), reiniciar="reiniciar" in sys.argv[2:])
    if modo != "colocar":
        limpiar_piezas(piezas)
if modo != "colocar":
    sin_nanite()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
