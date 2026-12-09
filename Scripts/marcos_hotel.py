# -*- coding: utf-8 -*-
"""LA EFIGE · Marcos de las puertas interiores y el tabique de la puerta de servicio (8-XII-2026).

Pasos (los rodapiés salen de blender_rodapies.py, que se ejecuta antes del último):
  py ".../Scripts/marcos_hotel.py" medir      → mide en el nivel el grueso del muro y el hueco de cada puerta
                                                (Fuentes_3D/Hotel/Marcos/marcos.json)
  blender -b --python blender_marcos.py       → una malla de marco por medida (SM_Marco_<ancho>_<alto>_<grueso>.fbx)
  py ".../Scripts/marcos_hotel.py"            → importa las mallas, coloca un marco por puerta y el tabique

· Marco: chambrana de madera por las dos caras (jambas de 10 cm, dintel con cornisa y plintos abajo) y un forro de
  1 cm en el hueco. Mismo material que las hojas (MI_Hotel_Puerta_cerrada).
· El ventanal del rellano: forro, repisa, faldón y chambrana (por dentro era ladrillo visto).
· Sin marco: la enjalbegada (G6→G7 es pared hasta MAN-13) y las exteriores, que ya tienen recerco de piedra.
· El tabique de la puerta de servicio (bajo el 2.º tramo de la escalera principal): en el plano v3 la puerta sólo
  tiene dos machones; falta el muro sobre la puerta y el lado este del hueco de la bajada al sótano, por donde se veía
  (y se caía) debajo de la escalera. Se cierra con piezas de muro escalonadas bajo los peldaños.
Etiqueta OakhavenMarcos, carpeta Oakhaven/Hotel/Puertas/Marcos.
"""
import json
import math
import os
import sys

import unreal

AQUI = os.path.dirname(os.path.abspath(__file__))
FUENTES = os.path.normpath(os.path.join(AQUI, "..", "..", "Fuentes_3D", "Hotel"))
DIR = os.path.join(FUENTES, "Marcos")
JSON = os.path.join(DIR, "marcos.json")
MALLAS = "/Game/Efige/Hotel/Puertas/Marcos"
MATERIAL = "/Game/Efige/Hotel/Materiales/MI_Hotel_Puerta_cerrada"
PARED = "/Game/Efige/Hotel/Materiales/MI_Hotel_INT_Pared_papel"
ETIQUETA = "OakhavenMarcos"
CARPETA = "Oakhaven/Hotel/Puertas/Marcos"
VENTANAL = (23250.0, 720.0, 1720.0)              # hueco del ventanal: centro abajo, en la cara de dentro (medido)
FACHADA_Y, ORIGEN_X = 232.0, 9.8                 # importar_hotel.py / blender_exportar_hotel.ORIGEN
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
EAL = unreal.EditorAssetLibrary


def _mundo():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def _ignorar():
    return [a for a in EAS.get_all_level_actors()
            if any(str(t) in ("OakhavenPuertas", "OakhavenNumeros", ETIQUETA, "OakhavenLuces") for t in a.tags)]


def _traza(a, b, ign):
    h = unreal.SystemLibrary.line_trace_single(_mundo(), a, b, unreal.TraceTypeQuery.ECC_VISIBILITY, True, ign,
                                               unreal.DrawDebugTrace.NONE, False)
    return h.to_tuple()[4] if h else None


def _puertas():
    out = []
    for a in EAS.get_all_level_actors():
        if unreal.Name("OakhavenPuertas") not in a.tags:
            continue
        pid = str(a.get_editor_property("Id_puerta"))
        if pid.startswith("EXT_"):
            continue
        out.append((pid, a))
    return sorted(out)


GEO = os.path.normpath(os.path.join(AQUI, "..", "..", "..", "09 Planos", "v3", "geo_v3.json"))
SUELO_Z = 15.0                                    # m: plano_v2.TERRAZA["z"] + 1,5 (importar_hotel.SUELO_Z)


def _hueco(base, f, r, ancho, ign):
    """Desde el centro del hueco: a los lados (ancho), arriba (alto); desde fuera del hueco hacia el muro (grueso)."""
    c = base + f * (ancho / 2.0)
    z1 = unreal.Vector(0, 0, 100)
    iz = _traza(c + z1, c + z1 - f * (ancho / 2 + 20), ign); de = _traza(c + z1, c + z1 + f * (ancho / 2 + 20), ign)
    ar = _traza(c + z1, c + z1 + unreal.Vector(0, 0, 300), ign)
    caras = []
    for lado in (1, -1):
        g = []
        for off in (-25.0, ancho + 25.0):                   # a 25 cm de cada jamba, dentro del muro
            o = base + f * off + z1
            h = _traza(o + r * lado * 150, o, ign)
            if h is not None:
                g.append((h - base).dot(r) * lado)
        caras.append(round(min(g), 1) if g else None)
    return dict(izq=round((iz - base).dot(f), 1) if iz else None, der=round((de - base).dot(f), 1) if de else None,
                alto=round(ar.z - base.z, 1) if ar else None, cara_mas=caras[0], cara_menos=caras[1])


def _arcos():
    """Los vanos «arco» del plano v3 (sin hoja): (id, origen, yaw, ancho cm, alto cm). Origen como el de las hojas: en
    un extremo del hueco y en el eje del muro; H → hacia el este (yaw 90), V → hacia el sur (yaw 180)."""
    G = json.load(open(GEO, encoding="utf-8")); out = []
    for nivel in ("SO", "PB", "P1"):
        z0 = G["NIVEL"][nivel][0]
        for v in G["VANOS"][nivel]:
            if v["tipo"] != "arco":
                continue
            x0, x1, y0, y1 = v["cut"]
            if v["o"] == "H":
                e, n, yaw, ancho = x0 - ORIGEN_X, 30.2 - (y0 + y1) / 2, 90.0, x1 - x0
            else:
                e, n, yaw, ancho = (x0 + x1) / 2 - ORIGEN_X, 30.2 - y0, 180.0, y1 - y0
            pos = unreal.Vector((FACHADA_Y + n) * 100, e * 100, (SUELO_Z + z0) * 100)
            out.append(("ARCO_%s_%s_%s" % (nivel, v["a"], v["b"]), pos, yaw, round(ancho * 100), round(v["h"] * 100)))
    return out


def medir():
    ign = _ignorar(); filas = []
    tipos = {p["id"]: p for p in json.load(open(os.path.join(FUENTES, "puertas.json"), encoding="utf-8"))}
    for pid, a in _puertas():
        p = tipos.get(pid, {})
        if p.get("estado") == "oculta":
            continue
        fila = dict(id=pid, estado=p.get("estado", ""))
        fila.update(_hueco(a.get_actor_location(), a.get_actor_forward_vector(), a.get_actor_right_vector(), 100.0, ign))
        filas.append(fila); unreal.log("MARCOS %s" % fila)
    for pid, pos, yaw, ancho, alto in _arcos():
        rot = unreal.Rotator(0, 0, yaw)
        fila = dict(id=pid, estado="arco", ancho=ancho, alto_plano=alto, pos=[pos.x, pos.y, pos.z], yaw=yaw)
        fila.update(_hueco(pos, rot.get_forward_vector(), rot.get_right_vector(), float(ancho), ign))
        filas.append(fila); unreal.log("MARCOS %s" % fila)
    os.makedirs(DIR, exist_ok=True)
    json.dump(filas, open(JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    unreal.log("MARCOS medidas %d huecos → %s" % (len(filas), JSON))


def importar():
    tareas = []
    for f in sorted(os.listdir(DIR)):
        if not f.endswith(".fbx"):
            continue
        ui = unreal.FbxImportUI()
        ui.set_editor_property("import_mesh", True); ui.set_editor_property("import_as_skeletal", False)
        ui.set_editor_property("import_materials", False); ui.set_editor_property("import_textures", False)
        ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
        sm = ui.get_editor_property("static_mesh_import_data")
        sm.set_editor_property("combine_meshes", True); sm.set_editor_property("generate_lightmap_u_vs", False)
        sm.set_editor_property("auto_generate_collision", f.startswith("SM_Tabique"))
        sm.set_editor_property("build_nanite", False)
        t = unreal.AssetImportTask()
        t.filename = os.path.join(DIR, f); t.destination_path = MALLAS; t.destination_name = f[:-4]
        t.replace_existing = True; t.automated = True; t.save = False; t.options = ui
        tareas.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tareas)
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    for t in tareas:
        ruta = "%s/%s" % (MALLAS, t.destination_name); m = unreal.load_asset(ruta)
        if m is None:
            raise RuntimeError("No se importó %s" % ruta)
        mat = unreal.load_asset(PARED if t.destination_name.startswith("SM_Tabique") else MATERIAL)
        for i in range(len(m.static_materials)):
            m.set_material(i, mat)
        bs = sms.get_lod_build_settings(m, 0); bs.set_editor_property("use_full_precision_u_vs", True)
        sms.set_lod_build_settings(m, 0, bs)
        if t.destination_name.startswith("SM_Tabique"):                     # colisión: la de la malla, que es de cajas
            bs_ = m.get_editor_property("body_setup")
            bs_.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        EAL.save_asset(ruta, only_if_is_dirty=False)
    return len(tareas)


def _spawn(malla, pos, rot, nombre, colision):
    a = EAS.spawn_actor_from_object(unreal.load_asset(malla), pos, rot)
    a.set_actor_label(nombre); a.set_folder_path(CARPETA); a.tags = [unreal.Name(ETIQUETA)]
    c = a.static_mesh_component
    c.set_mobility(unreal.ComponentMobility.STATIC)
    if not colision:
        c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    if nombre.startswith("Marco_"):
        # 49 piezas finas: cada una pedía sus tarjetas en la caché de superficie de Lumen (que se sobreasignaba; ver
        # AtlasSize en DefaultEngine.ini) y su rebote no se nota. Fuera de la escena de Lumen (siguen recibiendo luz y sombra).
        c.set_editor_property("affect_dynamic_indirect_lighting", False)
    return a


def colocar():
    for a in EAS.get_all_level_actors():
        if unreal.Name(ETIQUETA) in a.tags:
            EAS.destroy_actor(a)
    medidas = {m["id"]: m for m in json.load(open(JSON, encoding="utf-8"))}
    altos = {p["id"]: (210 if p["malla"] == "SM_Puerta_tapiada" else int(p["malla"].rsplit("_", 1)[1]))
             for p in json.load(open(os.path.join(FUENTES, "puertas.json"), encoding="utf-8"))
             if p["malla"].startswith("SM_Puerta_hoja") or p["malla"] == "SM_Puerta_tapiada"}
    hechos, faltan = 0, []
    for pid, a in _puertas():
        m = medidas.get(pid)
        if m is None or pid not in altos or m["cara_mas"] is None or m["cara_menos"] is None:
            continue
        t = round(m["cara_mas"] + m["cara_menos"])
        malla = "%s/SM_Marco_%d_%d" % (MALLAS, altos[pid], t)
        if not EAL.does_asset_exist(malla):
            faltan.append(pid); continue
        pos = a.get_actor_location() + a.get_actor_right_vector() * ((m["cara_mas"] - m["cara_menos"]) / 2.0)
        _spawn(malla, pos, a.get_actor_rotation(), "Marco_" + pid, False)
        hechos += 1
        if pid == "PB_G10_servicio":
            _spawn("%s/SM_Tabique_servicio" % MALLAS, a.get_actor_location(), a.get_actor_rotation(), "Tabique_servicio", True)
    for m in medidas.values():                                  # los arcos (sin hoja): origen y yaw del plano
        if m.get("estado") != "arco" or m["cara_mas"] is None or m["cara_menos"] is None:
            continue
        t = round(m["cara_mas"] + m["cara_menos"])
        malla = "%s/SM_Arco_%d_%d_%d" % (MALLAS, m["ancho"], m["alto_plano"], t)
        if not EAL.does_asset_exist(malla):
            faltan.append(m["id"]); continue
        rot = unreal.Rotator(0, 0, m["yaw"])
        pos = unreal.Vector(*m["pos"]) + rot.get_right_vector() * ((m["cara_mas"] - m["cara_menos"]) / 2.0)
        _spawn(malla, pos, rot, "Marco_" + m["id"], False)
        hechos += 1
    if EAL.does_asset_exist("%s/SM_Ventanal_rellano" % MALLAS):   # el ventanal del rellano (blender_marcos.ventanal)
        _spawn("%s/SM_Ventanal_rellano" % MALLAS, unreal.Vector(*VENTANAL), unreal.Rotator(0, 0, 0), "Marco_ventanal_rellano", False)
        hechos += 1
    else:
        faltan.append("ventanal")
    muros = {a.get_actor_label(): a for a in EAS.get_all_level_actors() if a.get_actor_label() in ("PB_Muros_01", "P1_Muros_01")}
    for planta in ("PB", "P1"):                                 # rodapiés (blender_rodapies.py): en el marco de los muros
        m, malla = muros.get("%s_Muros_01" % planta), "%s/SM_Rodapie_%s" % (MALLAS, planta)
        if m is None or not EAL.does_asset_exist(malla):
            faltan.append("rodapié " + planta); continue
        r = _spawn(malla, m.get_actor_location(), m.get_actor_rotation(), "Rodapie_" + planta, False)
        r.set_actor_scale3d(m.get_actor_scale3d())
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    unreal.log("MARCOS colocados %d%s" % (hechos, (" · sin malla: %s" % faltan) if faltan else ""))


if __name__ == "__main__":
    modo = sys.argv[1] if len(sys.argv) > 1 else ""
    if modo == "medir":
        medir()
    else:
        importar()
        colocar()
