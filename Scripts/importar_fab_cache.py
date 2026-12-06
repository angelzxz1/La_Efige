# -*- coding: utf-8 -*-
"""LA EFIGE · Importa al proyecto las superficies de Fab que se descargaron pero no llegaron a añadirse.

Fab deja cada descarga en %LOCALAPPDATA%/Temp/FabLibrary/<id de la ficha>/<nombre>_extracted/Textures/*.png
(una caché que Windows puede limpiar). Este script las importa con la misma estructura que usa Fab:
  /Game/Fab/Megascans/Surfaces/<Nombre>_<id>/Medium/<id>_tier_2/Textures/T_<id>_2K_{B,N,ORM}
y ajusta cada textura (B: sRGB; N: Normalmap; ORM: Masks, lineal). Content/Fab no se versiona: después,
apunta la ruta_ue en 10 Unreal/Fab/fab_manifiesto.json.

Ejecutar en el editor:  py ".../Scripts/importar_fab_cache.py" [clave …]   (se puede repetir: reemplaza)
"""
import os, glob, unreal

CACHE = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Temp", "FabLibrary")
RAIZ = "/Game/Fab/Megascans/Surfaces"
SUPERFICIES = {           # nombre en la caché → carpeta en Unreal
    "gray_granite_tgvgdiuv": "Gray_Granite_tgvgdiuv",
    "rusty_metal_vmghfhro": "Rusty_Metal_vmghfhro",
    "flaked_paint_wall_ub1meemn": "Flaked_Paint_Wall_ub1meemn",
    "wooden_planks_vkbhceaqx": "Wooden_Planks_vkbhceaqx",
    "gravel_road_vgxidjt": "Gravel_Road_vgxidjt",
    "gravel_ground_vi0maebg": "Gravel_Ground_vi0maebg",
    "weathered_wood_slate_roof_sjelciga": "Weathered_Wood_Slate_Roof_sjelciga",
    # 6-XII (Fase 1b del hotel)
    "wooden_planks_ugtnbcko": "Wooden_Planks_ugtnbcko",
    "wood_planks_throbglfw": "Wood_Planks_throbglfw",
    "rough_sandstone_rock_xfhsecm": "Rough_Sandstone_Rock_xfhsecm",
    "patterned_floor_tiles_ugcoeg0s": "Patterned_Floor_Tiles_ugcoeg0s",
    "old_decorative_wallpaper_uf2vbflaw": "Old_Decorative_Wallpaper_uf2vbflaw",
    "dirty_floor_tiles_vdckbav": "Dirty_Floor_Tiles_vdckbav",
}
EAL = unreal.EditorAssetLibrary

hechas = []
import sys
SOLO = set(sys.argv[1:])                     # py importar_fab_cache.py clave1 clave2 … (sin nada: todas)
for clave, carpeta in SUPERFICIES.items():
    if SOLO and clave not in SOLO:
        continue
    pngs = glob.glob(os.path.join(CACHE, "*", clave + "*_extracted", "Textures", "*_2K_*.png"))
    pngs = [p for p in pngs if os.path.basename(p).rsplit("_", 1)[1][:-4] in ("B", "N", "ORM")]
    if len(pngs) != 3:
        unreal.log_warning("Oakhaven · Fab: %s no está completa en la caché (%d texturas)" % (clave, len(pngs))); continue
    ident = clave.rsplit("_", 1)[1]
    destino = "%s/%s/Medium/%s_tier_2/Textures" % (RAIZ, carpeta, ident)
    tareas = []
    for p in pngs:
        t = unreal.AssetImportTask()
        t.filename = p; t.destination_path = destino; t.destination_name = os.path.basename(p)[:-4]
        t.replace_existing = True; t.automated = True; t.save = False
        tareas.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tareas)
    for t in tareas:
        ruta = "%s/%s" % (destino, t.destination_name)
        tex = unreal.load_asset(ruta)
        if tex is None:
            unreal.log_error("Oakhaven · Fab: no se importó %s" % ruta); continue
        suf = t.destination_name.rsplit("_", 1)[1]
        tex.set_editor_property("virtual_texture_streaming", False)       # el maestro usa muestreadores normales
        if suf == "N":
            tex.set_editor_property("srgb", False)
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        elif suf == "ORM":
            tex.set_editor_property("srgb", False)
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        else:
            tex.set_editor_property("srgb", True)
        EAL.save_asset(ruta, only_if_is_dirty=False)
    hechas.append("%s/%s" % (RAIZ, carpeta))
    unreal.log("Oakhaven · Fab: importada %s/%s" % (RAIZ, carpeta))
unreal.log("Oakhaven · Fab: %d superficies importadas" % len(hechas))
