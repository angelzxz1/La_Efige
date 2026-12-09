# -*- coding: utf-8 -*-
"""LA EFIGE · Importa las hojas de puerta del Grand Hotel Heinrich y coloca un BP_Puerta_Hotel por hoja.

Antes:  blender_exportar_hotel.py (saca SM_Puerta_*.fbx y puertas.json a Fuentes_3D/Hotel) y crear_bp_puerta.py.
Luego, en el editor:   py ".../Scripts/puertas_hotel.py"            (importa las mallas y coloca las puertas)
                       py ".../Scripts/puertas_hotel.py" colocar    (sólo vuelve a colocar los actores)

· Mallas en /Game/Efige/Hotel/Puertas, con el origen en la BISAGRA (abajo, en el centro del grueso).
· BP_Puerta_Hotel: la hoja gira en yaw alrededor del origen del actor. Funciones que se llaman desde fuera:
  Interactuar (abre/cierra si no está Bloqueada), Abrir, Cerrar, Desbloquear. Variables por instancia:
  Id_puerta, Sala, Nota, Abierta, Bloqueada, Sentido (±1), Angulo_apertura (°), Velocidad (°/s).
· Estado inicial (de plano_v3.VANOS): puerta → libre; cerrada, tapiada (clavada) y oculta (enjalbegada) → Bloqueada.
  Exteriores: el portón y la leñera, libres; el portón de carros y la de proveedores, bloqueadas.
· Actores con la etiqueta OakhavenPuertas en la carpeta Oakhaven/Hotel/Puertas (importar_hotel.py no los toca).
· Puertas DOBLES (9-XII): un solo actor por vano. La primera hoja es Hoja (el origen del actor en su bisagra) y la otra va
  en Hoja2, en su bisagra (segunda_hoja); un solo «[E]» abre o cierra las dos, en espejo. Ver puerta_doble_bp.py.
· Interacción por cercanía (9-XII): cada puerta lleva una caja «Zona» sobre el vano (ajustar_zona: el ancho de las hojas
  + 20 cm, ±1 m a cada lado del muro). Dentro, el aviso dice sólo «[E]»; si al pulsar está Bloqueada, sale su
  Aviso_bloqueada (AVISOS) unos segundos. Las ocultas (enjalbegadas) no tienen zona: no se delatan.
"""
import os, sys, json, unreal

AQUI = os.path.dirname(os.path.abspath(__file__))
FUENTES = os.path.normpath(os.path.join(AQUI, "..", "..", "Fuentes_3D", "Hotel"))
sys.path.insert(0, os.path.normpath(os.path.join(AQUI, "..", "Blockout")))
import importlib, plano_v2; importlib.reload(plano_v2)

MALLAS = "/Game/Efige/Hotel/Puertas"
MATS = "/Game/Efige/Hotel/Materiales"
BP = "/Game/Efige/Blueprints/BP_Puerta_Hotel"
ETIQUETA = "OakhavenPuertas"
CARPETA = "Oakhaven/Hotel/Puertas"
FACHADA_Y = 232.0                        # igual que importar_hotel.py
SUELO_Z = plano_v2.TERRAZA["z"] + 1.5
EXTERIOR_BLOQUEADA = {"EXT_carros_izq", "EXT_carros_der", "EXT_proveedores"}
# Lo que dice una puerta bloqueada al intentar abrirla (por estado; las exteriores, «exterior»)
AVISOS = {"cerrada": "Está cerrada con llave.", "clavada": "Está tapiada.", "exterior": "Está cerrada."}
ZONA_FONDO, ZONA_MARGEN = 100.0, 20.0          # cm: a cada lado del muro; de más a los lados de las hojas
# Puertas dobles: primera hoja → (segunda hoja, id del actor único)
DOBLES = {"EXT_porton_izq": ("EXT_porton_der", "EXT_porton"),
          "EXT_carros_izq": ("EXT_carros_der", "EXT_carros")}
# El hotel está reparado: las hojas exteriores llevan pintura nueva, no la carpintería desconchada (importar_hotel.PLANOS)
SUSTITUTOS = {"HOT_Pintura_verde_oscuro": "Puerta_pintura_nueva"}
EAL = unreal.EditorAssetLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def importar():
    tareas = []
    for f in sorted(os.listdir(FUENTES)):
        if not (f.startswith("SM_Puerta_") and f.endswith(".fbx")):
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
        sm.set_editor_property("auto_generate_collision", True)      # caja/convexa: la hoja se mueve
        sm.set_editor_property("generate_lightmap_u_vs", False)
        sm.set_editor_property("build_nanite", False)                 # piezas pequeñas y móviles
        t = unreal.AssetImportTask()
        t.filename = os.path.join(FUENTES, f); t.destination_path = MALLAS; t.destination_name = f[:-4]
        t.replace_existing = True; t.automated = True; t.save = True; t.options = ui
        tareas.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tareas)
    for ruta in EAL.list_assets(MALLAS, recursive=True, include_folder=False):
        if unreal.load_asset(ruta).get_class().get_name() in ("Material", "MaterialInstanceConstant"):
            EAL.delete_asset(ruta)
    hechas = [t.destination_name for t in tareas if EAL.does_asset_exist("%s/%s" % (MALLAS, t.destination_name))]
    unreal.log("Oakhaven · puertas: %d de %d mallas importadas" % (len(hechas), len(tareas)))
    for n in hechas:                                                   # materiales: las mismas instancias del hotel
        ruta = "%s/%s" % (MALLAS, n); sm = unreal.load_asset(ruta); faltan = []
        sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem); bs = sms.get_lod_build_settings(sm, 0)
        bs.set_editor_property("use_full_precision_u_vs", True); sms.set_lod_build_settings(sm, 0, bs)   # UV en metros
        for i, m in enumerate(sm.get_editor_property("static_materials")):
            slot = str(m.get_editor_property("material_slot_name")); mi = "%s/MI_Hotel_%s" % (MATS, SUSTITUTOS.get(slot, slot))
            if EAL.does_asset_exist(mi):
                sm.set_material(i, unreal.load_asset(mi))
            else:
                faltan.append(slot)
        EAL.save_asset(ruta, only_if_is_dirty=False)
        if faltan:
            unreal.log_warning("Oakhaven · puertas: %s sin instancia para %s" % (n, faltan))


def valores_por_defecto(clase):
    cdo = unreal.get_default_object(clase)
    for k, v in (("Sentido", 1.0), ("Angulo_apertura", 95.0), ("Velocidad", 110.0)):
        cdo.set_editor_property(k, v)
    EAL.save_asset(BP, only_if_is_dirty=False)


def segunda_hoja(a, malla, pos2, yaw2, escala_y2=1.0):
    """Pone la otra hoja de una puerta doble en Hoja2 del actor a (cuyo origen es la bisagra de la primera).
    pos2/yaw2: bisagra y yaw que tendría la segunda hoja como actor suelto. Las dos hojas tienen que abrir en sentidos
    contrarios (Sentido de una = −Sentido de la otra): Hoja2 gira Yaw_hoja2 − Angulo_actual."""
    h2 = [c for c in a.get_components_by_class(unreal.StaticMeshComponent) if c.get_name() == "Hoja2"][0]
    h2.set_static_mesh(malla)
    h2.set_mobility(unreal.ComponentMobility.MOVABLE)
    rel = a.get_actor_transform().inverse_transform_location(pos2)
    yaw_rel = yaw2 - a.get_actor_rotation().yaw
    yaw_rel = (yaw_rel + 180.0) % 360.0 - 180.0
    h2.set_relative_location(rel, False, False)
    h2.set_relative_rotation(unreal.Rotator(0, 0, yaw_rel), False, False)
    h2.set_relative_scale3d(unreal.Vector(1, escala_y2, 1))
    a.set_editor_property("Yaw_hoja2", yaw_rel)
    return h2


def ajustar_zona(a, activa=True):
    """Ajusta la caja Zona al vano: el ancho y el alto de las hojas (en el marco del actor), ±ZONA_FONDO de fondo."""
    z = [c for c in a.get_components_by_class(unreal.BoxComponent) if c.get_name() == "Zona"][0]
    if not activa:
        z.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        return z
    t = a.get_actor_transform(); xs, zs = [], []
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        if c.get_name().startswith("Hoja") and c.static_mesh is not None:
            o, e = unreal.SystemLibrary.get_component_bounds(c)[:2]
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for sz in (-1, 1):
                        q = t.inverse_transform_location(o + unreal.Vector(sx * e.x, sy * e.y, sz * e.z))
                        xs.append(q.x); zs.append(q.z)
    x0, x1, z1 = min(xs) - ZONA_MARGEN, max(xs) + ZONA_MARGEN, max(zs)
    z.set_editor_property("box_extent", unreal.Vector((x1 - x0) / 2.0, ZONA_FONDO, z1 / 2.0))
    z.set_relative_location(unreal.Vector((x0 + x1) / 2.0, 0.0, z1 / 2.0), False, False)
    z.set_collision_enabled(unreal.CollisionEnabled.QUERY_ONLY)
    return z


def zonas_despues(actores, etiqueta="puertas"):
    """El editor reconstruye los actores recién colocados al acabar el comando y la caja pierde su posición (el tamaño
    no). Por eso las zonas se ajustan otra vez unos fotogramas después, ya con los actores asentados, y se guarda."""
    pendientes = [(a, activa) for a, activa in actores]
    estado = {"fotogramas": 0, "h": None}

    def tic(dt):
        estado["fotogramas"] += 1
        if estado["fotogramas"] < 3:
            return
        unreal.unregister_slate_post_tick_callback(estado["h"])
        for a, activa in pendientes:
            ajustar_zona(a, activa)
        unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
        unreal.log("Oakhaven · %s: zonas ajustadas (%d)" % (etiqueta, len(pendientes)))

    estado["h"] = unreal.register_slate_post_tick_callback(tic)


def colocar():
    for a in EAS.get_all_level_actors():
        if unreal.Name(ETIQUETA) in a.tags:
            EAS.destroy_actor(a)
    clase = unreal.load_asset(BP).generated_class()
    valores_por_defecto(clase)
    puertas = json.load(open(os.path.join(FUENTES, "puertas.json"), encoding="utf-8"))
    por_id = {p["id"]: p for p in puertas}
    segundas = {v[0] for v in DOBLES.values()}

    def posicion(p):
        este, norte, z = p["bisagra"]                     # m, marco del hotel (X este, Y norte, Z planta baja)
        return unreal.Vector((FACHADA_Y + norte) * 100, este * 100, (SUELO_Z + z) * 100)

    n = 0; zonas = []
    for p in puertas:
        if p["id"] in segundas:                           # va en la Hoja2 de su pareja
            continue
        pos = posicion(p)
        a = EAS.spawn_actor_from_class(clase, pos, unreal.Rotator(0, 0, p["yaw"]))
        if a is None:
            unreal.log_error("Oakhaven · puertas: no se pudo colocar %s" % p["id"]); continue
        pid = DOBLES[p["id"]][1] if p["id"] in DOBLES else p["id"]
        a.set_actor_label("Puerta_" + pid)
        a.set_folder_path(CARPETA)
        a.set_editor_property("tags", [unreal.Name(ETIQUETA)])
        a.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        hoja = [c for c in a.get_components_by_class(unreal.StaticMeshComponent) if c.get_name().startswith("Hoja")][0]
        hoja.set_static_mesh(unreal.load_asset("%s/%s" % (MALLAS, p["malla"])))
        hoja.set_mobility(unreal.ComponentMobility.MOVABLE)
        hoja.set_relative_scale3d(unreal.Vector(1, p["escala_y"], 1))
        bloqueada = p["estado"] in ("cerrada", "clavada", "oculta") if p["tipo"] != "exterior" else p["id"] in EXTERIOR_BLOQUEADA
        if p["id"] in DOBLES:
            q = por_id[DOBLES[p["id"]][0]]
            if q["sentido"] != -p["sentido"]:
                unreal.log_warning("Oakhaven · puertas: %s y %s no abren en espejo" % (p["id"], q["id"]))
            segunda_hoja(a, unreal.load_asset("%s/%s" % (MALLAS, q["malla"])), posicion(q), q["yaw"], q["escala_y"])
        a.set_editor_property("Id_puerta", pid)
        a.set_editor_property("Sala", p["sala"])
        a.set_editor_property("Nota", p["nota"])
        a.set_editor_property("Sentido", float(p["sentido"]))
        a.set_editor_property("Abierta", False)
        a.set_editor_property("Bloqueada", bloqueada)
        a.set_editor_property("Aviso_bloqueada", AVISOS.get("exterior" if p["tipo"] == "exterior" else p["estado"], AVISOS["exterior"])
                              if bloqueada else "")
        ajustar_zona(a, activa=(p["estado"] != "oculta"))
        zonas.append((a, p["estado"] != "oculta"))
        n += 1
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    unreal.log("Oakhaven · puertas: colocadas %d (%d hojas, %d dobles) en %s" % (n, len(puertas), len(DOBLES), CARPETA))
    zonas_despues(zonas)


if __name__ == "__main__":
    if (sys.argv[1] if len(sys.argv) > 1 else "") != "colocar":
        importar()
    colocar()
