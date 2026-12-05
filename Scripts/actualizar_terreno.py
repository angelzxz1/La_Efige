# -*- coding: utf-8 -*-
"""LA EFIGE · Vuelca el heightmap de Blockout/ en el Landscape que ya está en el nivel, sin reimportarlo.

Cuando plano_v2.py cambia el relieve (p. ej. la terraza del hotel), se ejecuta `python plano_v2.py` y luego,
en el editor:   py ".../Scripts/actualizar_terreno.py"

Cómo: importa el PNG de 16 bits como textura G16, lo pinta con un material sin luz en un render target
RGBA32f (R = valor bruto 0–65535) y llama a LandscapeImportHeightmapFromRenderTarget (capa de edición 0).
Ojo: por esta vía va el PNG NORMAL (el render target se lee fila → X del Landscape, al revés que el importador
del editor, que necesitó el TRASPUESTO). Después, comprueba con
`py ".../Blockout/construir_oakhaven.py" comprobar`.
"""
import os, unreal

AQUI = os.path.dirname(os.path.abspath(__file__))
PNG = os.path.normpath(os.path.join(AQUI, "..", "Blockout", "Oakhaven_Heightmap_1009.png"))
CARPETA = "/Game/Efige/Datos/Terreno"
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary


def textura():
    t = unreal.AssetImportTask()
    t.filename = PNG; t.destination_path = CARPETA; t.destination_name = "T_Oakhaven_Altura"
    t.replace_existing = True; t.automated = True; t.save = False
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    tex = unreal.load_asset(CARPETA + "/T_Oakhaven_Altura")
    tex.set_editor_property("srgb", False)
    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_GRAYSCALE)
    tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    tex.set_editor_property("filter", unreal.TextureFilter.TF_NEAREST)
    tex.set_editor_property("never_stream", True)
    EAL.save_asset(CARPETA + "/T_Oakhaven_Altura", only_if_is_dirty=False)
    unreal.log("Oakhaven · terreno: textura %dx%d" % (tex.blueprint_get_size_x(), tex.blueprint_get_size_y()))
    return tex


def material(tex):
    ruta = CARPETA + "/M_Altura_a_RT"
    if EAL.does_asset_exist(ruta):
        return unreal.load_asset(ruta)               # ya compilado en una pasada anterior
    else:
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_Altura_a_RT", CARPETA, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    s = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSample, -600, 0)
    s.set_editor_property("texture", tex)
    s.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
    mul = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 0)
    MEL.connect_material_expressions(s, "R", mul, "A")
    mul.set_editor_property("const_b", 65535.0)
    add = MEL.create_material_expression(m, unreal.MaterialExpressionAdd, -150, 0)
    MEL.connect_material_expressions(mul, "", add, "A")
    add.set_editor_property("const_b", 0.5)          # la importación trunca a uint16: redondeo
    MEL.connect_material_property(add, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m)
    EAL.save_asset(ruta, only_if_is_dirty=False)
    return m


def volcar():
    mundo = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    ls = [a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if isinstance(a, unreal.LandscapeProxy) and a.get_class().get_name() == "Landscape"]
    if len(ls) != 1:
        raise RuntimeError("Hace falta exactamente un Landscape en el nivel (hay %d)" % len(ls))
    tex = textura()
    nuevo = not EAL.does_asset_exist(CARPETA + "/M_Altura_a_RT")
    m = material(tex)
    if nuevo:
        unreal.log_warning("Oakhaven · terreno: material creado; sus shaders se compilan en segundo plano. "
                           "Vuelve a ejecutar este script en unos segundos (no se ha tocado el Landscape).")
        return
    rt = unreal.RenderingLibrary.create_render_target2d(mundo, 1009, 1009, unreal.TextureRenderTargetFormat.RTF_RGBA32F,
                                                        unreal.LinearColor(0, 0, 0, 1), False)
    unreal.RenderingLibrary.clear_render_target2d(mundo, rt, unreal.LinearColor(0, 0, 0, 1))
    unreal.RenderingLibrary.draw_material_to_render_target(mundo, rt, m)
    # (read_render_target_raw_uv satura a 1,0: no sirve para comprobar; se comprueba con construir_oakhaven.py comprobar)
    ok = ls[0].landscape_import_heightmap_from_render_target(rt, False, 0)
    unreal.log("Oakhaven · terreno: volcado %s" % ("HECHO" if ok else "FALLIDO"))


volcar()
