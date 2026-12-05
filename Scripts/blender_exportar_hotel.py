# -*- coding: utf-8 -*-
"""LA EFIGE · Exporta el Grand Hotel Heinrich de Blender a FBX para Unreal.

Uso (sin abrir Blender):
  blender -b "05 Arte/3D/grand_hotel_heinrich_v3_realismo.blend" --python blender_exportar_hotel.py -- <carpeta_salida>

· Una malla por grupo (colección): se juntan sus objetos con los modificadores aplicados y conservan los
  huecos de material con el nombre de Blender (HOT_Ladrillo_rojo_bandas_crema, HOT_Pizarra…). En Unreal,
  cada hueco recibe una instancia de M_Oakhaven_Superficie.
· Origen = centro del porche, a la altura del suelo de la planta baja (la grava queda a −1,5 m).
  Ejes del archivo de Blender: X este, Y norte, Z arriba, metros.
· No se exporta: los suelos de colores y las etiquetas de las plantas de trabajo, los Vecinos de referencia, la biblioteca oculta
  (plantillas de hojas), la niebla ni el terreno plano de Blender (el terreno es el Landscape).
"""
import bpy, sys, os

SALIDA = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else os.path.join(os.path.dirname(bpy.data.filepath), "fbx_hotel")
os.makedirs(SALIDA, exist_ok=True)
ORIGEN = (9.8, 0.0, 0.0)        # centro del porche, suelo de la planta baja

GRUPOS = {   # nombre del FBX: colecciones que entran
    "SM_Hotel_Estructura": ["PB_Planta_baja", "P1_Planta_primera", "SO_Sotano"],   # muros, forjados, escaleras y puertas (sin las etiquetas ni los suelos de trabajo)
    "SM_Hotel_Fachada": ["HOT_Fachada"],
    "SM_Hotel_Cubierta": ["CUB_Cubierta"],
    "SM_Hotel_Porche": ["HOT_Porche"],
    "SM_Hotel_Torre": ["HOT_Torre_del_reloj"],
    "SM_Hotel_Alas_tablones": ["HOT_Alas_muertas:HOT_Ventanas_tapiadas_tablones"],
    "SM_Hotel_Hiedra_seca": ["HOT_Alas_muertas:HOT_Hiedra_seca"],
    "SM_Hotel_Escalinata": ["EXT_Escalinata_y_accesos"],
    "SM_Hotel_Jardin": ["HOT_Jardin", "EXT_Exterior:EXT_Patio_de_carros"],
    "SM_Hotel_Setos": ["HOT_Setos_y_arbustos"],
    "SM_Hotel_Verja": ["HOT_Verja_y_faroles:HOT_Verja_de_hierro", "HOT_Verja_y_faroles:HOT_Pilares_de_la_verja"],
    "SM_Hotel_Faroles": ["HOT_Verja_y_faroles:HOT_Faroles_hierro", "HOT_Verja_y_faroles:HOT_Faroles_postes",
                         "HOT_Verja_y_faroles:HOT_Faroles_vidrio_apagado"],
    "SM_Hotel_Realismo": ["REA_Realismo"],
}
NO_MATERIALES = {"REA_Niebla"}   # piezas de niebla de Blender: no van al juego

# Plano v2 del pueblo: 40 m de grava de la verja (y 191) al portón; en Blender eran ~56 m.
# La verja y sus pilares se adelantan hasta y 191 (Blender Y −41) y todo lo que quedaba al sur se corta.
MOVER = {"HOT_Verja_de_hierro": (0.0, 17.3, 0.0), "HOT_Pilares_de_la_verja": (0.0, 17.3, 0.0)}
CORTE_Y = -41.2                  # Blender Y (fachada = 0, sur negativo); v2 y ≈ 190,8
CORTAR_PLANO = {"HOT_Camino_de_grava", "REA_Cesped_hierba_seca", "HOT_Faroles_hierro", "HOT_Faroles_postes",
                "HOT_Faroles_vidrio_apagado", "HOT_Explanada_de_grava", "HOT_Glorieta_de_carruajes"}


def objetos(spec):
    col, _, solo = spec.partition(":")
    c = bpy.data.collections[col]
    obs = [o for o in c.objects if o.type in ("MESH", "CURVE", "FONT")]    # sólo los suyos, no los de las subcolecciones
    if solo:
        obs = [o for o in obs if o.name == solo]
    obs = [o for o in obs if not o.hide_render and o.type != "FONT"]      # fuera lo oculto: etiquetas y suelos de colores de trabajo
    obs = [o for o in obs if not any(s.material and s.material.name in NO_MATERIALES for s in o.material_slots)]
    def centro_y(o):
        ps = [o.matrix_world @ __import__("mathutils").Vector(v) for v in o.bound_box]
        return (min(p.y for p in ps) + max(p.y for p in ps)) / 2
    # piezas sueltas (árboles, setos) al sur de la verja: fuera enteras; las planas se cortan en juntar()
    return [o for o in obs if o.name in MOVER or o.name in CORTAR_PLANO or centro_y(o) >= CORTE_Y]


def cortar_sur(me):
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    r = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, CORTE_Y, 0), plane_no=(0, 1, 0), clear_inner=True)
    bm.to_mesh(me); bm.free()


def juntar(nombre, obs):
    """Copia cada objeto con sus modificadores aplicados y las junta en una sola malla."""
    dg = bpy.context.evaluated_depsgraph_get()
    copias = []
    for o in obs:
        ev = o.evaluated_get(dg)
        me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
        me.transform(o.matrix_world)
        if o.name in MOVER:
            me.transform(__import__("mathutils").Matrix.Translation(MOVER[o.name]))
        elif o.name in CORTAR_PLANO:
            cortar_sur(me)
        nuevo = bpy.data.objects.new(o.name + "_exp", me)
        bpy.context.scene.collection.objects.link(nuevo)
        copias.append(nuevo)
    bpy.ops.object.select_all(action="DESELECT")
    for c in copias:
        c.select_set(True)
    bpy.context.view_layer.objects.active = copias[0]
    if len(copias) > 1:
        bpy.ops.object.join()
    final = bpy.context.view_layer.objects.active
    final.name = nombre
    final.data.transform(__import__("mathutils").Matrix.Translation([-v for v in ORIGEN]))
    return final


informe = []
for nombre, specs in GRUPOS.items():
    obs = [o for s in specs for o in objetos(s)]
    if not obs:
        informe.append("%s: VACÍO" % nombre); continue
    final = juntar(nombre, obs)
    n_tri = sum(len(p.vertices) - 2 for p in final.data.polygons)
    mats = sorted({s.material.name for s in final.material_slots if s.material})
    bpy.ops.object.select_all(action="DESELECT"); final.select_set(True)
    ruta = os.path.join(SALIDA, nombre + ".fbx")
    bpy.ops.export_scene.fbx(filepath=ruta, use_selection=True, apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS",
                             object_types={"MESH"}, use_mesh_modifiers=True, mesh_smooth_type="FACE", add_leaf_bones=False,
                             bake_anim=False, axis_forward="-Z", axis_up="Y")
    informe.append("%s: %d objetos, %d triángulos, materiales %s" % (nombre, len(obs), n_tri, mats))
    bpy.data.objects.remove(final, do_unlink=True)

# Colores de los materiales de Blender (para teñir las instancias hasta que lleguen las texturas de Fab)
def color_material(m):
    import statistics
    if not m.use_nodes:
        return list(m.diffuse_color[:3]), 0.8, 0.0
    bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        e = next((n for n in m.node_tree.nodes if n.type in ("EMISSION", "BSDF_DIFFUSE")), None)
        return (list(e.inputs[0].default_value[:3]) if e else [0.5, 0.5, 0.5]), 0.8, 0.0
    def valor(inp, defecto):
        return inp.default_value if not inp.is_linked else defecto
    rough = valor(bsdf.inputs["Roughness"], 0.8); metal = valor(bsdf.inputs["Metallic"], 0.0)
    bc = bsdf.inputs["Base Color"]
    if not bc.is_linked:
        return list(bc.default_value[:3]), rough, metal
    cols, vistos, pila = [], set(), [bc.links[0].from_node]
    while pila:
        n = pila.pop()
        if n.name in vistos: continue
        vistos.add(n.name)
        if n.type == "RGB":
            cols.append(n.outputs[0].default_value[:3])
        elif n.type == "VALTORGB":
            cols += [e.color[:3] for e in n.color_ramp.elements]
        else:
            for i in n.inputs:
                if i.is_linked:
                    pila.append(i.links[0].from_node)
                elif i.type == "RGBA" and n.type in ("MIX", "MIX_RGB"):
                    cols.append(i.default_value[:3])
    if not cols:
        return [0.5, 0.5, 0.5], rough, metal
    return [statistics.mean(c[k] for c in cols) for k in range(3)], rough, metal

import json
colores = {}
for m in bpy.data.materials:
    if m.users:
        c, r, mt = color_material(m)
        colores[m.name] = dict(color=[round(v, 4) for v in c], rugosidad=round(float(r), 3), metal=round(float(mt), 3))
json.dump(colores, open(os.path.join(SALIDA, "materiales.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

for l in informe:
    print("EXPORT", l)
print("EXPORT carpeta", SALIDA)
