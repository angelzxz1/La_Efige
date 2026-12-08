# -*- coding: utf-8 -*-
"""LA EFIGE · Pasos según el suelo y el agua de la fuente del Grand Hotel Heinrich (8-XII-2026).

La biblia hace de la grava el «sonido firma» del hotel. Este script monta lo que no es lógica:
  · Materiales físicos /Game/Efige/Audio/PM_<Superficie>, uno por Surface Type (los nombres están en
    Config/DefaultEngine.ini, [/Script/Engine.PhysicsSettings]): 1 Grava, 2 Piedra, 3 Madera, 4 Tierra, 5 Metal,
    6 Hojas, 7 Barro; 0 (por defecto) suena a piedra lisa / hormigón.
  · Se los pone a las instancias de material (PHYS_MATERIAL) y, en el nivel, a los componentes cuyos materiales caen
    todos en la misma superficie (las cajas del blockout tienen colisión simple: el material físico va en el cuerpo).
    El Landscape, tierra.
  · BP_Pasos (/Game/Efige/Blueprints; la lógica está en su grafo, no aquí): un componente que da un paso cuando un pie
    de la animación toca el suelo y lo hace sonar según la superficie de debajo. Aquí se le dan los sonidos (Sonidos: andar ×N,
    correr ×N, caer ×N, en el orden de las superficies), los umbrales del pie y la atenuación, y se añade a
    BP_ThirdPersonCharacter.
  · La fuente de la glorieta: un AmbientSound con el agua corriendo en bucle («Forest Stream 2 Water», sin pájaros:
    comprobado, no hay tonos en 2–9 kHz), con su atenuación.

Sonidos: «Essential Footsteps SFX» y «Essential Ambience SFX» de Sound Kajiya (Fab, gratis, licencia personal;
Content/Essential_Foosteps_SK y Content/Essential_Ambience_SK, fuera de git, apuntados en fab_manifiesto.json).

  py ".../Scripts/sonido_hotel.py"
OJO: importar_hotel.py y los scripts que vuelven a poner piezas quitan los materiales físicos de los componentes:
volver a ejecutar éste después.
"""
import unreal

AUDIO = "/Game/Efige/Audio"
BP_PASOS = "/Game/Efige/Blueprints/BP_Pasos"
PERSONAJE = "/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter"
PIES = "/Game/Essential_Foosteps_SK/CUE"
AGUA = "/Game/Essential_Ambience_SK/CUE/Forest/Ambience_Forest_Stream_2_Water_Cue"
ETIQUETA = "OakhavenSonido"
CARPETA = "Oakhaven/Hotel/Jardin/Fuente"
FUENTE = (21020.0, 0.0, 1350.0 + 120.0)     # la glorieta (fuente_hotel.py), a media altura del agua que cae

# superficie → (índice del Surface Type, carpeta del paquete de pasos, prefijo de sus cues)
SUPERFICIES = [
    ("Defecto", 0, "Concrete", "Footstep_Concrete_Boots"),
    ("Grava", 1, "Gravel", "Footstep_Gravel_Boots"),
    ("Piedra", 2, "Concrete", "Footstep_Concrete_Boots"),
    ("Madera", 3, "Wood", "Footstep_Wood_Boots"),
    ("Tierra", 4, "Dirt", "Footstep_Dirt_Boots"),
    ("Metal", 5, "Metal", "Footstep_Metal_Boots"),
    ("Hojas", 6, "Leaves", "Footstep_FootstepLeaves_Boots"),
    ("Barro", 7, "Slush", "Footstep_Slush_Boots"),
]
H = "/Game/Efige/Hotel/Materiales/"
MATERIALES = {
    "Grava": [H + "MI_Hotel_HOT_Grava", H + "MI_Hotel_Grava_mundo"],
    "Piedra": ["/Game/Efige/Materiales/MI_Oakhaven_Empedrado", H + "MI_Hotel_HOT_Losas_de_piedra",
               H + "MI_Hotel_HOT_Baldosa_del_porche", H + "MI_Hotel_HOT_Granito_pulido", H + "MI_Hotel_HOT_Piedra_clara",
               H + "MI_Hotel_Fuente_Piedra", H + "MI_Hotel_INT_Suelo_piedra", H + "MI_Hotel_INT_Suelo_baldosa",
               H + "MI_Hotel_INT_Suelo_baldosa_sucia"],
    "Madera": [H + "MI_Hotel_HOT_Tablones_viejos", H + "MI_Hotel_INT_Suelo_madera"],
    "Tierra": ["/Game/Efige/Materiales/MI_Oakhaven_Terreno", H + "MI_Hotel_HOT_Tierra", H + "MI_Hotel_HOT_Cesped_muerto",
               H + "MI_Hotel_INT_Suelo_tierra", H + "MI_Hotel_REA_Hierba_seca"],
    "Metal": [H + "MI_Hotel_HOT_Hierro_forjado", "/Game/Efige/Hotel/Verja/MI_Hotel_Porton_hierro"],
    "Hojas": [H + "MI_Hotel_REA_Hoja_boj_seca"],
}
# el paso suena cuando el tobillo (foot_l / foot_r), medido sobre el suelo que tiene debajo (un trazo por pie: vale en
# cuestas y bordillos), baja de Pie_bajo cm después de haber subido de Pie_alto. Los umbrales van de los de andar
# (2 m/s) a los de correr (8 m/s) según la velocidad: andando el pie apenas sube 15 cm, corriendo 50 y no baja de 9
# Entre_pasos: segundos mínimos entre dos pasos (en las juntas de las piezas el trazo da a veces un falso apoyo)
PASOS = dict(Pie_bajo=11.0, Pie_alto=15.0, Pie_bajo_correr=12.0, Pie_alto_correr=20.0, Entre_pasos=0.2, Velocidad_correr=500.0,
             Volumen=1.0)

EAL = unreal.EditorAssetLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
AT = unreal.AssetToolsHelpers.get_asset_tools()


def _asset(ruta, clase, fabrica):
    if EAL.does_asset_exist(ruta):
        return unreal.load_asset(ruta)
    return AT.create_asset(ruta.rsplit("/", 1)[1], ruta.rsplit("/", 1)[0], clase, fabrica)


def materiales_fisicos():
    pms = {}
    for nombre, n, _c, _p in SUPERFICIES[1:]:
        ruta = "%s/PM_%s" % (AUDIO, nombre)
        pm = _asset(ruta, unreal.PhysicalMaterial, unreal.PhysicalMaterialFactoryNew())
        tipo = getattr(unreal.PhysicalSurface, "SURFACE_TYPE%d" % n, None)
        if tipo is not None:
            pm.set_editor_property("surface_type", tipo)
        else:   # los Surface Type recién nombrados en DefaultEngine.ini no llegan a Python hasta reiniciar el editor
            unreal.log_warning("Oakhaven · sonido: PM_%s sin Surface Type (reiniciar el editor y volver a ejecutar)" % nombre)
        EAL.save_asset(ruta, only_if_is_dirty=False)
        pms[nombre] = pm
    por_mi = {}
    for nombre, rutas in MATERIALES.items():
        for r in rutas:
            mi = unreal.load_asset(r) if EAL.does_asset_exist(r) else None
            if mi is None:
                unreal.log_warning("Oakhaven · sonido: falta %s" % r)
                continue
            mi.set_editor_property("phys_material", pms[nombre])
            EAL.save_asset(r, only_if_is_dirty=False)
            por_mi[mi.get_path_name()] = pms[nombre]
    return pms, por_mi


def atenuacion(nombre, interior, caida, lpf):
    ruta = "%s/%s" % (AUDIO, nombre)
    att = _asset(ruta, unreal.SoundAttenuation, unreal.SoundAttenuationFactory())
    s = att.get_editor_property("attenuation")
    s.set_editor_property("attenuate", True)
    s.set_editor_property("spatialize", True)
    s.set_editor_property("attenuation_shape", unreal.AttenuationShape.SPHERE)
    s.set_editor_property("attenuation_shape_extents", unreal.Vector(interior, 0, 0))
    s.set_editor_property("falloff_distance", caida)
    s.set_editor_property("distance_algorithm", unreal.AttenuationDistanceModel.NATURAL_SOUND)
    if lpf:
        s.set_editor_property("attenuate_with_lpf", True)
        s.set_editor_property("lpf_radius_min", interior)
        s.set_editor_property("lpf_radius_max", interior + caida)
    att.set_editor_property("attenuation", s)
    EAL.save_asset(ruta, only_if_is_dirty=False)
    return att


def sonidos_de_pasos():
    lista = []
    for modo in ("Walk", "Run", "Land"):
        for _n, _i, carpeta, prefijo in SUPERFICIES:
            hallado = [r for r in EAL.list_assets("%s/%s" % (PIES, carpeta), recursive=False, include_folder=False)
                       if r.rsplit("/", 1)[1].startswith("%s_%s_" % (prefijo, modo)) and "Stop" not in r]
            if not hallado:
                raise RuntimeError("Sin cue %s %s" % (prefijo, modo))
            lista.append(unreal.load_asset(hallado[0].split(".")[0]))
    return lista


def componente_de_pasos(att):
    bp = unreal.load_asset(BP_PASOS)
    clase = unreal.load_object(None, BP_PASOS + ".BP_Pasos_C")
    cdo = unreal.get_default_object(clase)
    cdo.set_editor_property("Sonidos", sonidos_de_pasos())
    cdo.set_editor_property("Superficies", len(SUPERFICIES))
    cdo.set_editor_property("Atenuacion", att)
    for k, v in PASOS.items():
        cdo.set_editor_property(k, v)
    EAL.save_asset(BP_PASOS, only_if_is_dirty=False)
    # el componente, en el personaje (una vez)
    pj = unreal.load_asset(PERSONAJE)
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    handles = sds.k2_gather_subobject_data_for_blueprint(pj)
    BFL = unreal.SubobjectDataBlueprintFunctionLibrary
    nombres = [str(BFL.get_variable_name(BFL.get_data(h))) for h in handles]
    if "Pasos" not in nombres:
        p = unreal.AddNewSubobjectParams(parent_handle=handles[0], new_class=clase, blueprint_context=pj)
        h, fallo = sds.add_new_subobject(p)
        if not fallo.is_empty():
            raise RuntimeError("No se pudo añadir BP_Pasos al personaje: %s" % fallo)
        sds.rename_subobject(h, unreal.Text("Pasos"))
    unreal.BlueprintEditorLibrary.compile_blueprint(pj)
    EAL.save_asset(PERSONAJE, only_if_is_dirty=False)
    return bp, "Pasos" in nombres


def nivel(pms, por_mi, att_fuente):
    n_comp = 0
    for a in EAS.get_all_level_actors():
        if unreal.Name(ETIQUETA) in a.tags:
            EAS.destroy_actor(a)
            continue
        if isinstance(a, unreal.LandscapeProxy):
            a.set_editor_property("default_phys_material", pms["Tierra"])
            continue
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            mats = [c.get_material(i) for i in range(c.get_num_materials())]
            cuales = {por_mi.get(m.get_path_name()) if m else None for m in mats}
            if len(cuales) == 1 and None not in cuales:
                c.set_phys_material_override(cuales.pop())
                n_comp += 1
    agua = unreal.load_asset(AGUA)
    s = EAS.spawn_actor_from_class(unreal.AmbientSound, unreal.Vector(*FUENTE))
    s.set_actor_label("Sonido_fuente"); s.set_folder_path(CARPETA); s.tags = [unreal.Name(ETIQUETA)]
    ac = s.get_editor_property("audio_component")
    ac.set_editor_property("sound", agua)
    ac.set_editor_property("attenuation_settings", att_fuente)
    ac.set_editor_property("volume_multiplier", 1.0)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    return n_comp


def main():
    pms, por_mi = materiales_fisicos()
    att_pasos = atenuacion("ATT_Pasos", 150.0, 1800.0, False)
    att_fuente = atenuacion("ATT_Fuente", 250.0, 3500.0, True)
    _bp, ya = componente_de_pasos(att_pasos)
    n = nivel(pms, por_mi, att_fuente)
    unreal.log("Oakhaven · sonido: %d materiales físicos en %d instancias; %d componentes con material físico; "
               "BP_Pasos en el personaje (%s); fuente sonando" % (len(pms), len(por_mi), n, "ya estaba" if ya else "añadido"))


main()
