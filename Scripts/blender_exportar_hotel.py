# -*- coding: utf-8 -*-
"""LA EFIGE · Exporta el Grand Hotel Heinrich de Blender a FBX para Unreal.

Uso (sin abrir Blender):
  blender -b "05 Arte/3D/grand_hotel_heinrich_v3_realismo.blend" --python blender_exportar_hotel.py -- <carpeta_salida>

· Una malla por grupo (colección): se juntan sus objetos con los modificadores aplicados y conservan los
  huecos de material con el nombre de Blender (HOT_Ladrillo_rojo_bandas_crema, HOT_Pizarra…). En Unreal,
  cada hueco recibe una instancia de M_Oakhaven_Superficie.
· Origen = centro del porche, a la altura del suelo de la planta baja (la grava queda a −1,5 m).
  Ejes del archivo de Blender: X este, Y norte, Z arriba, metros.
· UV0 en metros por proyección en caja (uv_metros): el material usa UV con Tiling = 1 / metros por repetición.
  En el ladrillo, además, U sigue el muro y dobla las esquinas y las jambas sin cortar las hiladas (uv_ladrillo_continuo).
· Interior por sala (SALA_MAT): paredes que miran a una sala → INT_Pared_*; suelos de trabajo de cada sala → INT_Suelo_*
  (o losas/tierra); caras de abajo de los forjados → INT_Techo.
· Las puertas salen aparte (exportar_puertas): una malla por hoja con el origen en la bisagra, y puertas.json.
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

# Puertas: salen de las mallas del hotel y se exportan aparte, con el origen en la bisagra (ver exportar_puertas()).
PUERTAS_OBJ = {"PB_Puertas_cerradas", "P1_Puertas_cerradas", "SO_Puertas_cerradas", "P1_Puertas_clavadas_tapiadas",
               "PB_Puertas_clavadas_tapiadas", "PB_Puerta_enjalbegada", "PB_Puerta_de_servicio_bajo_la_escalera",
               "HOT_Puerta_principal", "HOT_Puerta_principal_herrajes", "HOT_Puerta_G15", "HOT_Puerta_G20", "HOT_Puerta_G4"}
GEO_V3 = os.path.normpath(os.path.join(os.path.dirname(bpy.data.filepath), "..", "..", "09 Planos", "v3", "geo_v3.json"))

# Plano v2 del pueblo: 40 m de grava de la verja (y 191) al portón; en Blender eran ~56 m.
# La verja y sus pilares se adelantan hasta y 191 (Blender Y −41) y todo lo que quedaba al sur se corta.
MOVER = {"HOT_Verja_de_hierro": (0.0, 17.3, 0.0), "HOT_Pilares_de_la_verja": (0.0, 17.3, 0.0)}
CORTE_Y = -41.2                  # Blender Y (fachada = 0, sur negativo); v2 y ≈ 190,8
CORTAR_PLANO = {"HOT_Camino_de_grava", "REA_Cesped_hierba_seca", "HOT_Faroles_hierro", "HOT_Faroles_postes",
                "HOT_Faroles_vidrio_apagado", "HOT_Explanada_de_grava", "HOT_Glorieta_de_carruajes"}


# ── INTERIOR POR SALA ────────────────────────────────────────────────────────
# Las caras de ladrillo que miran a una sala pasan al material de pared de esa sala; los suelos de trabajo de cada
# sala (PB_Suelo_G1…, ocultos en el render de Blender) se exportan con el suelo que le toca; las caras de abajo
# de los forjados son techo. Salas del plano v3 (geo_v3.json): x este, y SUR; aquí Blender X = x, Blender Y = 30,2 − y.
import json as _json, re as _re
G3 = _json.load(open(GEO_V3, encoding="utf-8"))
P_, Y_, C_ = "INT_Pared_papel", "INT_Pared_yeso", "INT_Pared_clara"
MA, BH, BS, PI, TI, LO = ("INT_Suelo_madera", "INT_Suelo_baldosa", "INT_Suelo_baldosa_sucia", "INT_Suelo_piedra",
                          "INT_Suelo_tierra", "HOT_Losas_de_piedra")
SALA_MAT = {   # sala: (paredes, suelo); None = se queda como está (ladrillo, o sin suelo propio)
    "G2": (P_, MA), "G1": (P_, BH), "G10": (P_, MA), "G12": (P_, MA), "G13": (P_, MA), "G6": (P_, MA), "G7": (Y_, MA),
    "G18": (Y_, BS), "G3": (P_, MA), "G21": (Y_, BS), "G5": (P_, MA), "G17": (Y_, BS), "G14": (Y_, BS), "G16": (Y_, MA),
    "G15": (None, LO), "G20": (None, TI), "G4": (Y_, BS), "G8": (Y_, MA), "G9": (C_, MA), "G23": (Y_, MA), "G22": (Y_, MA),
    "P10": (P_, MA), "P11": (P_, MA), "P5": (P_, MA), "P1": (P_, MA), "P3": (P_, MA), "P4": (P_, MA), "P2": (P_, MA),
    "P6": (Y_, MA), "P8": (Y_, BS), "P7": (Y_, MA), "P9": (P_, MA), "P7b": (Y_, MA), "P13": (Y_, MA), "P15": (P_, MA),
    "P16": (P_, MA), "P14": (P_, MA),
    "S1": (None, PI), "S6": (None, PI), "S3": (None, TI), "S4": (None, PI), "S7": (None, PI), "S2": (None, TI), "S5": (None, PI),
}
COLOR_INT = {  # color lineal de partida (en Unreal pasa por la paleta y se tiñe la textura con él)
    P_: (0.26, 0.22, 0.17), Y_: (0.40, 0.38, 0.34), C_: (0.62, 0.60, 0.55), "INT_Techo": (0.45, 0.43, 0.40),
    MA: (0.11, 0.08, 0.055), BH: (0.16, 0.13, 0.10), BS: (0.20, 0.19, 0.17), PI: (0.10, 0.10, 0.095), TI: (0.05, 0.042, 0.035),
}
SUELO_SALA = _re.compile(r"^(PB|P1|SO)_Suelo_(\w+)$")
MUROS_INT = {"PB_Muros", "P1_Muros"}
FORJADOS = {"PB_Forjado", "P1_Forjado"}


def mat_int(nombre):
    m = bpy.data.materials.get(nombre)
    if m is None:
        m = bpy.data.materials.new(nombre)
        m.diffuse_color = (*COLOR_INT[nombre], 1.0)
    return m


def sala_en(x, y, z):
    nivel = "SO" if z < -0.2 else "PB" if z < 3.35 else "P1"
    yp = 30.2 - y
    for r in G3["SALAS"][nivel]:
        if r[2] <= x <= r[3] and r[4] <= yp <= r[5]:
            return r
    return None


def _material(me, nombre, cache):
    if nombre not in cache:
        me.materials.append(mat_int(nombre)); cache[nombre] = len(me.materials) - 1
    return cache[nombre]


def interiorizar_muros(me):
    """Caras verticales de ladrillo que miran a una sala (a 6 cm de la cara) → pared de esa sala."""
    lad = {i for i, m in enumerate(me.materials) if m and m.name == LADRILLO}
    cache, n = {}, 0
    for p in me.polygons:
        if p.material_index not in lad or abs(p.normal.z) > 0.3:
            continue
        q = p.center + p.normal * 0.06
        r = sala_en(q.x, q.y, q.z)
        if r and SALA_MAT.get(r[0], (None,))[0]:
            p.material_index = _material(me, SALA_MAT[r[0]][0], cache); n += 1
    return n


def techos(me):
    cache, n = {}, 0
    for p in me.polygons:
        if p.normal.z < -0.7:
            p.material_index = _material(me, "INT_Techo", cache); n += 1
    return n


INFORME_INT = []


def objetos(spec):
    col, _, solo = spec.partition(":")
    c = bpy.data.collections[col]
    obs = [o for o in c.objects if o.type in ("MESH", "CURVE", "FONT")]    # sólo los suyos, no los de las subcolecciones
    if solo:
        obs = [o for o in obs if o.name == solo]
    def suelo_util(o):                    # suelo de trabajo de una sala con suelo propio (ver SALA_MAT)
        m = SUELO_SALA.match(o.name)
        return bool(m) and SALA_MAT.get(m.group(2), (None, None))[1] is not None
    obs = [o for o in obs if (not o.hide_render or suelo_util(o)) and o.name not in PUERTAS_OBJ]      # fuera lo oculto: etiquetas (los textos visibles, como el rótulo, salen como malla) (y los suelos de trabajo sin uso)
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


def uv_metros(me):
    """UV0 por proyección en caja, a escala real: 1 unidad de UV = 1 m. Cada cara se proyecta desde el eje al que
    más mira (como el triplanar del maestro, pero horneado: una sola lectura por textura, y no resbala si la pieza
    se mueve). En Unreal, Tiling = 1 / metros que cubre una repetición. Muros: U horizontal, V hacia arriba, sin
    espejo vista desde fuera de la cara. Borra las UV que hubiera (las mallas de Blender del hotel no tenían)."""
    import numpy as np
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    capa = me.uv_layers.new(name="UV_metros")
    nl, nf = len(me.loops), len(me.polygons)
    if not nl:
        return
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    vi = np.empty(nl, dtype=np.int64); me.loops.foreach_get("vertex_index", vi)
    pn = np.empty(nf * 3); me.polygons.foreach_get("normal", pn); pn = pn.reshape(-1, 3)
    ls = np.empty(nf, dtype=np.int64); me.polygons.foreach_get("loop_start", ls)
    lt = np.empty(nf, dtype=np.int64); me.polygons.foreach_get("loop_total", lt)
    orden = np.argsort(ls)
    cara = np.repeat(orden, lt[orden])         # cara de cada esquina (en Blender los bucles de una cara son contiguos)
    p = co[vi]; n = pn[cara]; eje = np.argmax(np.abs(n), axis=1); sg = np.where(n[np.arange(nl), eje] >= 0, 1.0, -1.0)
    u = np.where(eje == 0, p[:, 1] * sg, np.where(eje == 1, -p[:, 0] * sg, p[:, 0] * sg))
    v = np.where(eje == 2, p[:, 1], p[:, 2])
    capa.data.foreach_set("uv", np.column_stack([u, v]).ravel())


LADRILLO = "HOT_Ladrillo_rojo_bandas_crema"


def uv_ladrillo_continuo(me):
    """Sobre uv_metros: en las caras verticales de ladrillo, U sigue el muro y continúa al doblar las esquinas y al
    entrar en las jambas (las hiladas no se cortan). Cada plano de muro recibe un desplazamiento de U; los planos se
    enlazan por las aristas VERTICALES que comparten (árbol de máximo peso = longitud compartida). En un contorno
    cerrado queda una costura: se deja en la esquina más al norte (la trasera). V = altura (m) sin tocar."""
    import math
    idx = {i for i, m in enumerate(me.materials) if m and m.name == LADRILLO}
    if not idx or not me.uv_layers:
        return None
    caras = [p for p in me.polygons if p.material_index in idx and abs(p.normal.z) < 0.3]
    plano_de, planos = {}, {}
    for p in caras:
        n = p.normal; h = math.hypot(n.x, n.y); nx, ny = n.x / h, n.y / h
        k = (round(nx, 2), round(ny, 2), round((nx * p.center.x + ny * p.center.y) / 0.02))
        plano_de[p.index] = k
        e = planos.setdefault(k, dict(r=(-ny, nx), area=0.0)); e["area"] += p.area
    pos = lambda v: tuple(round(c, 3) for c in me.vertices[v].co)
    aristas = {}
    for p in caras:
        vs = list(p.vertices)
        for a, b in zip(vs, vs[1:] + vs[:1]):
            ka, kb = pos(a), pos(b)
            if abs(ka[2] - kb[2]) < 0.05 or abs(ka[0] - kb[0]) > 0.01 or abs(ka[1] - kb[1]) > 0.01:
                continue                                   # sólo aristas verticales
            aristas.setdefault((min(ka, kb), max(ka, kb)), set()).add(plano_de[p.index])
    enlaces = {}
    for (ka, kb), ps in aristas.items():
        ps = sorted(ps)
        for i in range(len(ps)):
            for j in range(i + 1, len(ps)):
                e = enlaces.setdefault((ps[i], ps[j]), [0.0, ka, -1e9])
                e[0] += abs(ka[2] - kb[2]); e[2] = max(e[2], ka[1])
    # Kruskal: más longitud compartida primero; a igualdad, la esquina más al sur (la costura se va al norte)
    padre = {k: k for k in planos}
    def raiz(k):
        while padre[k] != k:
            padre[k] = padre[padre[k]]; k = padre[k]
        return k
    arbol = {k: [] for k in planos}
    for (a, b), (L, q, ymax) in sorted(enlaces.items(), key=lambda it: (-round(it[1][0], 1), it[1][2])):
        ra, rb = raiz(a), raiz(b)
        if ra != rb:
            padre[ra] = rb; arbol[a].append((b, q)); arbol[b].append((a, q))
    # desplazamientos: desde el plano de más área de cada grupo, por el árbol
    c, grupos = {}, 0
    for k0 in sorted(planos, key=lambda k: -planos[k]["area"]):
        if k0 in c:
            continue
        grupos += 1; c[k0] = 0.0; pila = [k0]
        while pila:
            a = pila.pop(); ra = planos[a]["r"]
            for b, q in arbol[a]:
                if b in c:
                    continue
                rb = planos[b]["r"]
                c[b] = (q[0] * ra[0] + q[1] * ra[1] + c[a]) - (q[0] * rb[0] + q[1] * rb[1]); pila.append(b)
    uv = me.uv_layers[0].data
    for p in caras:
        k = plano_de[p.index]; r = planos[k]["r"]
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv[li].uv = (co.x * r[0] + co.y * r[1] + c[k], co.z)
    return "%d caras de ladrillo, %d planos, %d enlaces, %d grupos" % (len(caras), len(planos), sum(len(v) for v in arbol.values()) // 2, grupos)


def juntar(nombre, obs):
    """Copia cada objeto con sus modificadores aplicados y las junta en una sola malla."""
    dg = bpy.context.evaluated_depsgraph_get()
    copias = []
    for o in obs:
        ev = o.evaluated_get(dg)
        me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
        me.transform(o.matrix_world)
        ms = SUELO_SALA.match(o.name)
        if ms:                                         # suelo de la sala con su material
            suelo = SALA_MAT[ms.group(2)][1]
            me.materials.clear(); me.materials.append(bpy.data.materials.get(suelo) or mat_int(suelo))
            for p in me.polygons:
                p.material_index = 0
            INFORME_INT.append("%s→%s" % (ms.group(2), suelo))
        elif o.name in MUROS_INT:
            INFORME_INT.append("%s: %d caras de pared interior" % (o.name, interiorizar_muros(me)))
        elif o.name in FORJADOS:
            INFORME_INT.append("%s: %d caras de techo" % (o.name, techos(me)))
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
    con_uv = sum(1 for o in obs if o.type == "MESH" and len(o.data.uv_layers))
    final = juntar(nombre, obs)
    uv_metros(final.data)
    lad = uv_ladrillo_continuo(final.data)
    n_tri = sum(len(p.vertices) - 2 for p in final.data.polygons)
    mats = sorted({s.material.name for s in final.material_slots if s.material})
    bpy.ops.object.select_all(action="DESELECT"); final.select_set(True)
    ruta = os.path.join(SALIDA, nombre + ".fbx")
    bpy.ops.export_scene.fbx(filepath=ruta, use_selection=True, apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS",
                             object_types={"MESH"}, use_mesh_modifiers=True, mesh_smooth_type="FACE", add_leaf_bones=False,
                             bake_anim=False, axis_forward="-Z", axis_up="Y")
    informe.append("%s: %d objetos (%d con UV propias, sustituidas), %d triángulos, materiales %s%s" % (nombre, len(obs), con_uv, n_tri, mats,
                   " · ladrillo continuo: " + lad if lad else ""))
    bpy.data.objects.remove(final, do_unlink=True)

# ── PUERTAS ──────────────────────────────────────────────────────────────────
# Cada hoja es una malla con el origen en la bisagra (abajo, en el centro del grueso) y la hoja a lo largo de +X.
# Las interiores son tres hojas tipo (1 m de ancho; 2,0 / 2,1 / 2,2 m de alto) que se repiten; las tapiadas y la
# enjalbegada, una caja unitaria que se escala al grueso del muro; las exteriores salen del modelo (la doble, partida).
# puertas.json: una entrada por hoja con bisagra (m, marco del hotel: X este desde el porche, Y norte desde la
# fachada, Z desde la planta baja), yaw de Unreal, sentido de apertura (hacia la sala «b» o hacia dentro) y estado.
import math, mathutils, bmesh

def _caja(nombre, x0, x1, y0, y1, z0, z1, material):
    me = bpy.data.meshes.new(nombre); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = x0 if v.co.x < 0 else x1; v.co.y = y0 if v.co.y < 0 else y1; v.co.z = z0 if v.co.z < 0 else z1
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(bpy.data.materials[material])
    return ob

def _exportar_obj(ob, nombre):
    uv_metros(ob.data)                     # en el marco de la hoja: la veta se mueve con ella
    bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(SALIDA, nombre + ".fbx"), use_selection=True, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_UNITS", object_types={"MESH"}, mesh_smooth_type="FACE",
                             add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y")
    bpy.data.objects.remove(ob, do_unlink=True)

def _yaw_y_sentido(d, n):
    """d: dirección de la hoja desde la bisagra; n: hacia dónde abre (este, norte). → yaw de Unreal y ±1."""
    yaw = math.degrees(math.atan2(d[0], d[1]))            # Unreal: X norte, Y este; yaw 0 = norte, 90 = este
    r = math.radians(yaw)
    giro = (math.cos(r), -math.sin(r))                       # (este, norte) hacia donde va la punta al subir el yaw
    return round(yaw, 1), (1 if giro[0] * n[0] + giro[1] * n[1] > 0 else -1)

def exportar_puertas():
    import json
    G = json.load(open(GEO_V3, encoding="utf-8"))
    entradas = []
    # mallas tipo
    for h in (2.0, 2.1, 2.2):
        _exportar_obj(_caja("SM_Puerta_hoja", 0.01, 0.99, -0.025, 0.025, 0.0, h - 0.01, "Puerta_cerrada"), "SM_Puerta_hoja_%d" % round(h * 100))
    _exportar_obj(_caja("SM_Puerta_tapiada", 0.0, 1.0, -0.5, 0.5, 0.0, 2.1, "Clavada_tapiada"), "SM_Puerta_tapiada")
    _exportar_obj(_caja("SM_Puerta_enjalbegada", 0.0, 1.0, -0.5, 0.5, 0.0, 2.1, "Enjalbegada"), "SM_Puerta_enjalbegada")

    def a_hotel(x, y_sur, z):              # plano v3 (x este, y sur) → marco del hotel
        return [round(x - ORIGEN[0], 3), round(30.2 - y_sur, 3), round(z, 3)]

    ESTADO = {"puerta": "libre", "cerrada": "cerrada", "tapiada": "clavada", "oculta": "oculta"}
    for nivel in ("SO", "PB", "P1"):
        z0 = G["NIVEL"][nivel][0]
        salas = {r[0]: r for r in G["SALAS"][nivel]}
        for v in G["VANOS"][nivel]:
            if v["tipo"] not in ESTADO:
                continue
            rect = v["hoja"] if v["tipo"] in ("puerta", "cerrada") else v["marca"]
            b = salas.get(v["b"])
            bx, by = ((b[2] + b[3]) / 2, (b[4] + b[5]) / 2) if b else (0, 0)
            if v["o"] == "H":                  # hoja a lo largo de x; bisagra al oeste
                ymid = (rect[2] + rect[3]) / 2; bis = a_hotel(rect[0], ymid, z0)
                d = (1, 0); n = (0, -1) if by > ymid else (0, 1); grueso = rect[3] - rect[2]
            else:                              # hoja a lo largo de y; bisagra al norte, la hoja hacia el sur
                xmid = (rect[0] + rect[1]) / 2; bis = a_hotel(xmid, rect[2], z0)
                d = (0, -1); n = (1, 0) if bx > xmid else (-1, 0); grueso = rect[1] - rect[0]
            yaw, sentido = _yaw_y_sentido(d, n)
            malla = {"puerta": "SM_Puerta_hoja_%d" % round(v["h"] * 100), "cerrada": "SM_Puerta_hoja_%d" % round(v["h"] * 100),
                     "tapiada": "SM_Puerta_tapiada", "oculta": "SM_Puerta_enjalbegada"}[v["tipo"]]
            entradas.append(dict(id="%s_%s_%s" % (nivel, v["a"], v["b"]), nivel=nivel, de=v["a"], a=v["b"],
                                 sala=b[1] if b else "", tipo=v["tipo"], estado=ESTADO[v["tipo"]], nota=v["nota"], malla=malla,
                                 bisagra=bis, yaw=yaw, sentido=sentido,
                                 escala_y=round(grueso, 3) if v["tipo"] in ("tapiada", "oculta") else 1.0))
    # la puerta de servicio bajo la escalera (cerrada la noche 1)
    x1, x2, y1, y2, z1, z2 = G["HOJA_SERVICIO"]
    yaw, sentido = _yaw_y_sentido((1, 0), (0, 1))
    entradas.append(dict(id="PB_G10_servicio", nivel="PB", de="G10", a="", sala="bajo la escalera", tipo="cerrada", estado="cerrada",
                         nota="la puerta de servicio (cerrada la noche 1)", malla="SM_Puerta_hoja_200",
                         bisagra=a_hotel(x1, (y1 + y2) / 2, 0.0), yaw=yaw, sentido=sentido, escala_y=1.0))

    # exteriores: del modelo de Blender; las dobles se parten por la mitad
    dg = bpy.context.evaluated_depsgraph_get()
    def malla_mundo(nombre):
        o = bpy.data.objects[nombre]
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        me.transform(o.matrix_world); return me
    def bbox(me):
        xs = [v.co for v in me.vertices]
        return [min(p[i] for p in xs) for i in range(3)], [max(p[i] for p in xs) for i in range(3)]
    def mitad(me, xc, lado):          # lado −1: se queda x < xc
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(xc, 0, 0),
                               plane_no=(1, 0, 0), clear_inner=(lado > 0), clear_outer=(lado < 0))
        out = bpy.data.meshes.new(me.name + ("_izq" if lado < 0 else "_der")); bm.to_mesh(out); bm.free()
        for v in out.vertices:                 # en el modelo las hojas dejan 2 cm en el centro: el canto va hasta el eje
            if (lado < 0 and v.co.x > xc - 0.015) or (lado > 0 and v.co.x < xc + 0.015):
                v.co.x = xc
        for m in me.materials:
            out.materials.append(m)
        return out
    EXT = [("HOT_Puerta_principal", "porton", True, "G1", "el portón · puerta doble", (0, 1)),
           ("HOT_Puerta_G15", "carros", True, "G15", "portón de carros (carbón, leña)", (0, -1)),
           ("HOT_Puerta_G20", "lenera", False, "G20", "no cierra bien", (0, -1)),
           ("HOT_Puerta_G4", "proveedores", False, "G4", "puerta de proveedores", (0, -1))]
    for obj_nombre, clave, doble, sala, nota, hacia_dentro in EXT:
        me = malla_mundo(obj_nombre)
        if obj_nombre == "HOT_Puerta_principal":       # los herrajes van con la hoja que les toca
            her = malla_mundo("HOT_Puerta_principal_herrajes")
            base = len(me.materials)
            for f in her.polygons:
                f.material_index += base
            for m in her.materials:
                me.materials.append(m)
            bm = bmesh.new(); bm.from_mesh(me); bm.from_mesh(her); bm.to_mesh(me); bm.free()
        (x0, y0, z0_), (x1_, y1_, z1_) = bbox(me); xc = (x0 + x1_) / 2; ymid = (y0 + y1_) / 2
        hojas = [(-1, x0, (1, 0)), (1, x1_, (-1, 0))] if doble else [(-1, x0, (1, 0))]
        for lado, xb, d in hojas:
            parte = mitad(me, xc, lado) if doble else me
            parte.transform(mathutils.Matrix.Translation((-xb, -ymid, -z0_)))
            nombre = "SM_Puerta_%s%s" % (clave, ("_izq" if lado < 0 else "_der") if doble else "")
            ob = bpy.data.objects.new(nombre, parte); bpy.context.scene.collection.objects.link(ob)
            _exportar_obj(ob, nombre)
            _, sentido = _yaw_y_sentido(d, hacia_dentro)
            yaw = 90.0                         # la malla conserva la orientación del modelo (como el hotel)
            entradas.append(dict(id="EXT_%s%s" % (clave, ("_izq" if lado < 0 else "_der") if doble else ""), nivel="PB", de="fuera",
                                 a=sala, sala=sala, tipo="exterior", estado="cerrada", nota=nota, malla=nombre,
                                 bisagra=[round(xb - ORIGEN[0], 3), round(ymid, 3), round(z0_, 3)],
                                 yaw=yaw, sentido=sentido, escala_y=1.0))
    json.dump(entradas, open(os.path.join(SALIDA, "puertas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("EXPORT puertas: %d hojas" % len(entradas))

exportar_puertas()

# Colores de los materiales de Blender (para teñir las instancias hasta que lleguen las texturas de Fab)
def color_material(m):
    import statistics
    if m.name in COLOR_INT:
        return list(COLOR_INT[m.name]), 0.8, 0.0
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
print("EXPORT interior:", " · ".join(INFORME_INT))
print("EXPORT carpeta", SALIDA)
