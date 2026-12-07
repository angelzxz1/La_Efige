# -*- coding: utf-8 -*-
"""LA EFIGE · Exporta el Grand Hotel Heinrich de Blender a FBX para Unreal.

Uso (sin abrir Blender):
  blender -b "05 Arte/3D/grand_hotel_heinrich_v3_realismo.blend" --python blender_exportar_hotel.py -- <carpeta_salida>

· TODO POR PIEZAS (exportar_piezas, grupos de MODULAR: estructura, fachada, cubierta, porche, torre, escalinata, tablones,
  hiedra, jardín, setos, verja —en tramos de 15 barrotes—, faroles, césped y realismo —bajantes, canalones, cortinas…—):
  cada objeto —o familia de objetos que forman una cosa, ver FAMILIAS— se parte en piezas (lo que se toca, o está a
  menos de CERCA: una esquina de sillares, una ventana con su recerco…). Las piezas iguales, aunque estén giradas 90°
  o en espejo, comparten una malla (Piezas/<Grupo>/SM_Hotel_*.fbx, origen abajo en el centro) y piezas.json dice dónde
  va cada copia. Antes, separar_coplanares() adelanta 4 mm el detalle que coincide con el muro (sin parpadeo).
  Cada copia lleva un id estable (grupo/familia@pos) para que importar_hotel.py respete lo que se toque a mano.
· Los árboles muertos (REA_Arbol_muerto_*) no se exportan: arboles.json apunta su sitio para los de Megascans.
· La hiedra seca tampoco: hiedra.json dice qué trozos de qué muros cubría (rejilla de HIEDRA_CELDA) y importar_hotel.py
  los cubre con matas de la English Ivy de Quixel (exportar_hiedra).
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
    "SM_Hotel_Cesped": ["REA_Realismo:REA_Cesped_hierba_seca"],     # (antes que Realismo: cada objeto va al primer grupo que lo pide)
    "SM_Hotel_Realismo": ["REA_Realismo"],
}
NO_MATERIALES = {"REA_Niebla"}   # piezas de niebla de Blender: no van al juego
# Los árboles muertos de Blender no se exportan: se sustituirán por árboles de Megascans (Quixel). Sólo se apunta dónde
# estaban (arboles.json: pie del tronco, altura y copa) e importar_hotel.py deja un marcador en cada sitio.
ARBOLES = r"^REA_Arbol_muerto_\d+$"

# Puertas: salen de las mallas del hotel y se exportan aparte, con el origen en la bisagra (ver exportar_puertas()).
PUERTAS_OBJ = {"PB_Puertas_cerradas", "P1_Puertas_cerradas", "SO_Puertas_cerradas", "P1_Puertas_clavadas_tapiadas",
               "PB_Puertas_clavadas_tapiadas", "PB_Puerta_enjalbegada", "PB_Puerta_de_servicio_bajo_la_escalera",
               "HOT_Puerta_principal", "HOT_Puerta_principal_herrajes", "HOT_Puerta_G15", "HOT_Puerta_G20", "HOT_Puerta_G4"}
GEO_V3 = os.path.normpath(os.path.join(os.path.dirname(bpy.data.filepath), "..", "..", "09 Planos", "v3", "geo_v3.json"))

# Plano v2 del pueblo: 40 m de grava de la verja (y 191) al portón; en Blender eran ~56 m.
# La verja y sus pilares se adelantan hasta y 191 (Blender Y −41) y todo lo que quedaba al sur se corta.
MOVER = {"HOT_Verja_de_hierro": (0.0, 17.3, 0.0), "HOT_Pilares_de_la_verja": (0.0, 17.3, 0.0)}
CORTE_Y = -41.2                  # Blender Y (fachada = 0, sur negativo); v2 y ≈ 190,8
CORTAR_PLANO = {"HOT_Camino_de_grava", "REA_Cesped_hierba_seca", "HOT_Explanada_de_grava", "HOT_Glorieta_de_carruajes"}
# (los faroles no se cortan: van por piezas y los que quedan enteros al sur de CORTE_Y se quitan enteros)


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
    obs = [o for o in obs if not _re.match(ARBOLES, o.name)]          # los árboles: sólo su sitio (exportar_arboles)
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

# ── HILADAS QUE CASAN CON DINTELES E IMPOSTAS ────────────────────────────────
# La textura del ladrillo (Fab, Brick_Wall_Worn_sexkaitb, 2048×1024 px) tiene 17 hiladas en su alto. En Unreal se pone
# a 2,55 × 1,275 m (importar_hotel.py: tamano 2,55, proporcion 2) → hilada de 7,5 cm, la del ladrillo inglés de la época
# (9 × 3 pulgadas con su junta). Las juntas horizontales están en la fila 30 + k·60,24 px de la imagen.
# En vez de V = altura, V = hiladas(z): una función a trozos que lleva cada altura importante del ladrillo (donde
# empieza o acaba: dinteles, alféizares, impostas, zócalo, alero) a una junta. Entre dos alturas, la hilada se estira o
# encoge lo justo para que quepa un número entero (como hace el albañil con el grueso de la junta); como mucho un 5 %.
# Se elige la cadena de alturas con más peso (metros de borde de ladrillo a esa altura) en la que todas caben.
TEX_ALTO = 1.275                 # m que cubre el alto de la textura en Unreal
TEX_HILADAS = 17
HILADA = TEX_ALTO / TEX_HILADAS  # 0,075 m
JUNTA_FILA = 30.0 / 1024         # fracción del alto de la imagen (desde arriba) donde está una junta
# El importador de FBX de Unreal da la vuelta a la V (V_ue = 1 − V): la imagen avanza hacia arriba del muro; las juntas
# caen en V ≡ 1 − JUNTA_FILA·TEX_ALTO (mód. HILADA).
HILADA_FASE = (1.0 - JUNTA_FILA * TEX_ALTO) % HILADA
ESTIRA_MAX = 0.05
PESO_MIN = 0.6                   # m de borde: menos que esto no cuenta como altura importante
_NUDOS = None                    # [(z, v)] — lo calcula calcular_hiladas(); None = V = z


def calcular_hiladas(mallas):
    """mallas: mallas del hotel (marco del hotel). Fija _NUDOS y devuelve un informe."""
    import collections
    global _NUDOS
    peso = collections.defaultdict(float)
    for me in mallas.values():
        idx = {i for i, m in enumerate(me.materials) if m and m.name == LADRILLO}
        if not idx:
            continue
        cuenta = collections.Counter()
        for p in me.polygons:
            if p.material_index in idx and abs(p.normal.z) < 0.3:
                cuenta.update(p.edge_keys)
        for (a, b), n in cuenta.items():
            if n != 1:                                   # arista interior del paño: no marca nada
                continue
            va, vb = me.vertices[a].co, me.vertices[b].co
            if abs(va.z - vb.z) > 0.002:
                continue
            peso[round((va.z + vb.z) / 2, 3)] += (va - vb).length
    # alturas a menos de 1 cm, juntas (media pesada)
    alturas = []
    for z in sorted(peso):
        if alturas and z - alturas[-1][0] / alturas[-1][1] < 0.01:
            alturas[-1][0] += z * peso[z]; alturas[-1][1] += peso[z]
        else:
            alturas.append([z * peso[z], peso[z]])
    alturas = [(zw / w, w) for zw, w in alturas if w >= PESO_MIN]
    def cabe(a, b):
        n = round((b - a) / HILADA)
        return n >= 1 and abs((b - a) / (n * HILADA) - 1) <= ESTIRA_MAX
    # la cadena de alturas (de abajo arriba, cada par seguido cabe) con más peso en total: programación dinámica
    alturas.sort()
    mejor, previa = [], []
    for i, (z, w) in enumerate(alturas):
        cand = [(mejor[j], j) for j in range(i) if cabe(alturas[j][0], z)]
        m, j = max(cand) if cand else (0.0, None)
        mejor.append(m + w); previa.append(j)
    i = max(range(len(alturas)), key=lambda i: mejor[i]) if alturas else None
    elegidas = []
    while i is not None:
        elegidas.append(alturas[i]); i = previa[i]
    elegidas.sort()
    dejadas = [a for a in alturas if a not in elegidas]
    if not elegidas:
        _NUDOS = None; return "hiladas: sin alturas"
    z0 = elegidas[0][0]
    v0 = HILADA_FASE + round((z0 - HILADA_FASE) / HILADA) * HILADA   # la junta más cercana a la primera altura
    _NUDOS = [(z0, v0)]
    for (za, _), (zb, _) in zip(elegidas, elegidas[1:]):
        _NUDOS.append((zb, _NUDOS[-1][1] + round((zb - za) / HILADA) * HILADA))
    estira = [((vb - va) / (zb - za) - 1) * 100 for (za, va), (zb, vb) in zip(_NUDOS, _NUDOS[1:])]
    return ("hiladas de %.1f cm: %d alturas casan con una junta (%s); estiramiento entre %+.1f %% y %+.1f %%; "
            "%d alturas no caben (%s)" % (HILADA * 100, len(elegidas), ", ".join("%.3f" % z for z, _ in elegidas),
                                           min(estira or [0]), max(estira or [0]), len(dejadas),
                                           ", ".join("%.3f (%.1f m)" % t for t in sorted(dejadas, key=lambda t: -t[1])[:8])))


def hiladas(z):
    """V del ladrillo para la altura z (m, marco del hotel)."""
    if not _NUDOS:
        return z
    if z <= _NUDOS[0][0]:
        return _NUDOS[0][1] + (z - _NUDOS[0][0])
    if z >= _NUDOS[-1][0]:
        return _NUDOS[-1][1] + (z - _NUDOS[-1][0])
    for (za, va), (zb, vb) in zip(_NUDOS, _NUDOS[1:]):
        if z <= zb:
            return va + (z - za) * (vb - va) / (zb - za)


def uv_ladrillo_continuo(me):
    """Sobre uv_metros: en las caras verticales de ladrillo, U sigue el muro y continúa al doblar las esquinas y al
    entrar en las jambas (las hiladas no se cortan). Cada plano de muro recibe un desplazamiento de U; los planos se
    enlazan por las aristas VERTICALES que comparten (árbol de máximo peso = longitud compartida). En un contorno
    cerrado queda una costura: se deja en la esquina más al norte (la trasera). V = hiladas(altura): las juntas casan
    con dinteles, alféizares e impostas (ver HILADAS)."""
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
            uv[li].uv = (co.x * r[0] + co.y * r[1] + c[k], hiladas(co.z))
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


# ── PIEZAS (LEGO) ────────────────────────────────────────────────────────────
# En vez de una malla por grupo, los grupos de MODULAR salen por piezas: cada objeto de Blender (o cada FAMILIA de
# objetos que forman una cosa, p. ej. carpintería + vidrio + recerco = ventana) se parte en las piezas que se tocan
# (las piedras de una esquina juntas, cada ventana entera…). Las piezas iguales —aunque estén giradas 90° o en espejo—
# comparten UNA malla: se exporta una vez (Piezas/<Grupo>/SM_Hotel_….fbx, origen abajo en el centro) y piezas.json dice
# dónde va cada copia (pos en m del marco del hotel, giro en grados alrededor de Z, espejo en X). importar_hotel.py las
# coloca como actores sueltos en Oakhaven/Hotel/<Grupo>/<familia>.
# Antes de partir, separar_coplanares() quita el parpadeo (z-fighting): donde dos caras visibles de objetos distintos
# están en el mismo plano, la del detalle (recerco, carpintería, chimenea…) se adelanta 4 mm sobre la del muro.
import re as _re2, json as _json2, numpy as _np, mathutils as _mu
from mathutils.kdtree import KDTree as _KD
MODULAR = {"SM_Hotel_Estructura": "Estructura", "SM_Hotel_Fachada": "Fachada", "SM_Hotel_Cubierta": "Cubierta",
           "SM_Hotel_Porche": "Porche", "SM_Hotel_Torre": "Torre", "SM_Hotel_Escalinata": "Escalinata",
           "SM_Hotel_Alas_tablones": "Alas_tablones", "SM_Hotel_Hiedra_seca": "Hiedra", "SM_Hotel_Jardin": "Jardin",
           "SM_Hotel_Setos": "Setos", "SM_Hotel_Verja": "Verja", "SM_Hotel_Faroles": "Faroles",
           "SM_Hotel_Cesped": "Cesped", "SM_Hotel_Realismo": "Realismo"}
SIN_SOLAPES = {"Hiedra", "Setos", "Cesped"}     # grupos que no pasan por separar_coplanares (hojas y matas: no parpadean y son muchas caras)
ENTERAS = {"REA_Cesped_hierba_seca"}            # familias que no se parten (las 1 132 matas de hierba son un solo suelo)
# Objetos que se reparten en dos antes de agrupar, según la forma de cada parte: {objeto: (prueba(caja), si, no)}.
# Canalones y bajantes: lo horizontal y largo es canalón; lo demás (tubo, codo de arriba, zapata) es bajante.
DIVIDIR = {"REA_Canalones_y_bajantes": (lambda lo, hi: max(hi[0] - lo[0], hi[1] - lo[1]) > 1.0 and hi[2] - lo[2] < 0.3,
                                        "REA_Canalones", "REA_Bajantes")}
FAMILIAS = [   # (expresión sobre el nombre del objeto, familia). Lo que no encaja: su propio nombre (sin .001…)
    (r"^HOT_Faroles_", "Farol"),
    (r"^HOT_(Fuente_seca|Hielo_de_la_fuente)$", "Fuente"),
    (r"^REA_(Cortinas_terciopelo|Cortinas_sabanas|Barras_de_cortina)$", "Cortina"),
    (r"^REA_(Bajantes|Embudos_y_abrazaderas)$", "Bajante"),
    (r"^REA_Canalones$", "Canalon"),
    (r"^HOT_(Carpinteria_verde|Vidrios|Recercos_de_piedra|Balcones_franceses)$", "Ventana"),
    (r"^HOT_Arcos_", "Arco"),
    (r"^HOT_Mirador_(G2|G12)_", r"Mirador_\1"),
    (r"^HOT_(Buhardilla_muros|Buhardilla_tejado|Pinaculos_buhardillas)", "Buhardilla"),
    (r"^HOT_Rotulo_", "Rotulo"),
    (r"^HOT_Reloj_(\w)_", r"Reloj_\1"),
    (r"^HOT_Porche_dovelas_", "Porche_arco"),
    (r"^HOT_Balcon_106_", "Balcon_106"),
    (r"^HOT_Farol_porche_", "Farol_porche"),
]
ESTRUCTURA = _re2.compile(r"^(PB|P1|SO)_(Muros|Forjado|Solera)$")
SEPARACION = 0.004            # m que se adelanta el detalle sobre el muro
TOQUE = 0.003                 # m: dos partes cuya caja se toca (o se cruza) van en la misma pieza
TOL = 0.003                   # m: tolerancia al comparar piezas
# Familias cuyas partes no se tocan pero son una sola cosa: se juntan si están a menos de esta distancia (m).
# (Las piedras de una esquina van separadas por la junta; las letras flotan delante de la placa.)
CERCA = {"HOT_Esquinales": 0.30, "HOT_Torre_cornisa_y_esquinales": 0.30, "Rotulo": 0.05, "HOT_Ventanas_tapiadas_tablones": 0.05,
         "Farol": 0.05, "Bajante": 0.05,
         # (None: sólo lo que está unido de verdad; las tablas del alero, las cumbreras y los canalones se cruzan en las
         # esquinas y, juntando por cajas, cada uno sería una sola pieza alrededor de todo el hotel)
         "Canalon": None, "REA_Tablas_de_alero": None, "REA_Cumbreras": None}


def familia(nombre):
    for exp, fam in FAMILIAS:
        m = _re2.match(exp, nombre)
        if m:
            return m.expand(fam)
    return _re2.sub(r"\.\d+$", "", nombre)


def malla_mundo(o, dg):
    """La malla del objeto con modificadores, en coordenadas del hotel (m, origen en el porche), con los materiales
    de sala, techos, ladrillo interior, movida/cortada igual que en juntar()."""
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    me.transform(o.matrix_world)
    ms = SUELO_SALA.match(o.name)
    if ms:
        suelo = SALA_MAT[ms.group(2)][1]
        me.materials.clear(); me.materials.append(bpy.data.materials.get(suelo) or mat_int(suelo))
        for p in me.polygons:
            p.material_index = 0
    elif o.name in MUROS_INT:
        INFORME_INT.append("%s: %d caras de pared interior" % (o.name, interiorizar_muros(me)))
    elif o.name in FORJADOS:
        INFORME_INT.append("%s: %d caras de techo" % (o.name, techos(me)))
    if o.name in MOVER:
        me.transform(_mu.Matrix.Translation(MOVER[o.name]))
    elif o.name in CORTAR_PLANO:
        cortar_sur(me)
    me.transform(_mu.Matrix.Translation([-v for v in ORIGEN]))
    return me


def _ejes(n):
    u = _np.cross(n, [0, 0, 1]) if abs(n[2]) < 0.9 else _np.cross(n, [1, 0, 0]); u = u / _np.linalg.norm(u)
    return u, _np.cross(n, u)


def _dentro(p, tris):
    for a, b, c in tris:
        d1 = (p[0]-b[0])*(a[1]-b[1])-(a[0]-b[0])*(p[1]-b[1]); d2 = (p[0]-c[0])*(b[1]-c[1])-(b[0]-c[0])*(p[1]-c[1])
        d3 = (p[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(p[1]-a[1])
        if not ((d1 < -1e-9 or d2 < -1e-9 or d3 < -1e-9) and (d1 > 1e-9 or d2 > 1e-9 or d3 > 1e-9)):
            return True
    return False


def _prioridad(nombre):
    """Quién queda delante cuando dos caras coinciden: muros y forjados detrás; luego el vidrio (el marco va
    siempre por delante del cristal); luego todo lo demás."""
    return 0 if ESTRUCTURA.match(nombre) else 1 if "Vidrio" in nombre or "vidrio" in nombre else 2


def separar_coplanares(mallas):
    """mallas: {nombre de objeto: malla}. Devuelve [(quién se adelanta, sobre quién, m², punto)]."""
    import collections
    caras = []
    for nom, me in mallas.items():
        for p in me.polygons:
            if p.area < 1e-5 or p.normal.z < -0.5:          # las de abajo apoyan en algo: no se ven
                continue
            n = _np.array(p.normal[:]); pts = _np.array([me.vertices[i].co[:] for i in p.vertices])
            caras.append((nom, p.index, n, float(n @ pts[0]), pts, p.area))
    cub = collections.defaultdict(list)
    for i, c in enumerate(caras):
        cub[(tuple(_np.round(c[2], 2)), round(c[3] / 0.004))].append(i)
    mover = {}                                              # (objeto, cara) → desplazamiento a lo largo de la normal
    hechos = collections.defaultdict(float)
    for (k, dk), idx in cub.items():
        cand = idx + cub.get((k, dk + 1), [])
        if len({caras[i][0] for i in cand}) < 2:
            continue
        n = _np.array(k, dtype=float); n /= _np.linalg.norm(n); u, v = _ejes(n)
        T = {i: [(q[0], q[j], q[j + 1]) for q in [_np.c_[caras[i][4] @ u, caras[i][4] @ v]] for j in range(1, len(q) - 1)] for i in cand}
        for a in range(len(cand)):
            for b in range(a + 1, len(cand)):
                A, B = caras[cand[a]], caras[cand[b]]
                if A[0] == B[0]:
                    continue
                pa = _np.c_[A[4] @ u, A[4] @ v]; pb = _np.c_[B[4] @ u, B[4] @ v]
                x0 = max(pa[:, 0].min(), pb[:, 0].min()); x1 = min(pa[:, 0].max(), pb[:, 0].max())
                y0 = max(pa[:, 1].min(), pb[:, 1].min()); y1 = min(pa[:, 1].max(), pb[:, 1].max())
                if x1 - x0 < 0.005 or y1 - y0 < 0.005:
                    continue
                paso = max(0.004, min(0.05, (x1 - x0) / 4, (y1 - y0) / 4))
                dentro = sum(1 for x in _np.arange(x0 + paso / 2, x1, paso) for y in _np.arange(y0 + paso / 2, y1, paso)
                             if _dentro((x, y), T[cand[a]]) and _dentro((x, y), T[cand[b]]))
                if not dentro:
                    continue
                pa_, pb_ = _prioridad(A[0]), _prioridad(B[0])
                if pa_ != pb_:
                    M, F = (A, B) if pa_ > pb_ else (B, A)          # se adelanta el de más prioridad
                else:
                    M, F = (A, B) if A[5] <= B[5] else (B, A)      # a igualdad, la cara pequeña (el detalle)
                d = (F[3] + SEPARACION) - M[3]
                if d > 0:
                    mover[(M[0], M[1])] = max(mover.get((M[0], M[1]), 0.0), d)
                hechos[(M[0], F[0])] += dentro * paso * paso
    for (nom, ci), d in mover.items():
        me = mallas[nom]; p = me.polygons[ci]; nv = p.normal.copy()
        for vi in p.vertices:
            me.vertices[vi].co += nv * d
    for me in mallas.values():
        me.update()
    return sorted(hechos.items(), key=lambda x: -x[1])


def _partir(datos, toque=TOQUE, entera=False):
    """datos: [(nombre_objeto, malla)] de una familia → lista de piezas {v, f, m, mats, objetos}.
    toque=None: sólo lo unido por aristas; entera=True: todo en una pieza."""
    V, F, M, mats, origen = [], [], [], [], []
    for nom, me in datos:
        base = len(V); V.extend(v.co[:] for v in me.vertices)
        remap = []
        for s in me.materials:
            n = s.name if s else "Sin_material"
            if n not in mats:
                mats.append(n)
            remap.append(mats.index(n))
        for p in me.polygons:
            F.append(tuple(base + i for i in p.vertices)); M.append(remap[p.material_index] if remap else 0); origen.append(nom)
    V = _np.array(V) if V else _np.zeros((0, 3))
    padre = list(range(len(V)))
    def raiz(i):
        while padre[i] != i:
            padre[i] = padre[padre[i]]; i = padre[i]
        return i
    for f in (F if not entera else [tuple(range(len(V)))] if len(V) else []):
        r0 = raiz(f[0])
        for i in f[1:]:
            ri = raiz(i)
            if ri != r0:
                padre[ri] = r0
    comp = {}
    for fi, f in enumerate(F):
        comp.setdefault(raiz(f[0]), []).append(fi)
    partes = list(comp.values())
    cajas = []
    for caras in partes:
        vs = _np.array(sorted({i for fi in caras for i in F[fi]}))
        cajas.append((V[vs].min(0), V[vs].max(0)))
    # partes cuyas cajas se tocan → misma pieza
    pp = list(range(len(partes)))
    def rp(i):
        while pp[i] != i:
            pp[i] = pp[pp[i]]; i = pp[i]
        return i
    if toque is not None and len(partes) > 1:            # barrido por X, con numpy (la hiedra son ~19 000 partes)
        LO = _np.array([c[0] for c in cajas]); HI = _np.array([c[1] for c in cajas])
        orden = _np.argsort(LO[:, 0], kind="stable"); LO, HI = LO[orden], HI[orden]
        for i in range(len(orden) - 1):
            j1 = int(_np.searchsorted(LO[:, 0], HI[i, 0] + toque, side="right"))
            if j1 <= i + 1:
                continue
            ok = _np.all(LO[i + 1:j1] <= HI[i] + toque, axis=1) & _np.all(LO[i] <= HI[i + 1:j1] + toque, axis=1)
            for j in _np.nonzero(ok)[0]:
                ra, rb = rp(int(orden[i])), rp(int(orden[i + 1 + j]))
                if ra != rb:
                    pp[rb] = ra
    grupos = {}
    for i in range(len(partes)):
        grupos.setdefault(rp(i), []).extend(partes[i])
    piezas = []
    for caras in grupos.values():
        vs = sorted({i for fi in caras for i in F[fi]}); idx = {v: k for k, v in enumerate(vs)}
        usados = sorted({M[fi] for fi in caras}); mi = {m: k for k, m in enumerate(usados)}
        piezas.append(dict(v=V[vs], f=[tuple(idx[i] for i in F[fi]) for fi in caras], m=[mi[M[fi]] for fi in caras],
                           mats=[mats[m] for m in usados], objetos=sorted({origen[fi] for fi in caras})))
    return piezas


def _clave(p):
    c = p["v"]; lo, hi = c.min(0), c.max(0); d = hi - lo
    mats = tuple(sorted(p["mats"][m] for m in p["m"]))
    return (len(c), len(p["f"]), round(d[2], 2), tuple(sorted((round(d[0], 2), round(d[1], 2)))), hash(mats))


def _pivote(v):
    lo, hi = v.min(0), v.max(0)
    return _np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]])


def _centros(p, loc):
    return [(loc[list(f)].mean(0), p["mats"][m]) for f, m in zip(p["f"], p["m"])]


def _encaja(can, inst):
    """¿inst = giro(k·90°)·espejo(can)? Devuelve (grados, espejo) o None."""
    lc = can["v"] - _pivote(can["v"]); li = inst["v"] - _pivote(inst["v"])
    kd = _KD(len(li))
    for i, c in enumerate(li):
        kd.insert(c, i)
    kd.balance()
    ci = _centros(inst, li); kdf = _KD(len(ci))
    for i, (c, _) in enumerate(ci):
        kdf.insert(c, i)
    kdf.balance()
    cc = _centros(can, lc)
    for espejo in (False, True):
        for k in range(4):
            a = k * _np.pi / 2; R = _np.array([[_np.cos(a), -_np.sin(a), 0], [_np.sin(a), _np.cos(a), 0], [0, 0, 1]])
            S = _np.diag([-1.0, 1, 1]) if espejo else _np.eye(3)
            X = (R @ S @ lc.T).T
            if any(kd.find(x)[2] > TOL for x in X):
                continue
            ok = True
            for c, mat in cc:                           # (puede haber caras con el mismo centro: vale cualquiera)
                if not any(ci[j][1] == mat for _, j, _ in kdf.find_range(R @ S @ c, TOL)):
                    ok = False; break
            if ok:
                return k * 90.0, espejo
    return None


def _malla_de(nombre, piezas):
    """Una malla de Blender con las piezas dadas (v, f, m, mats)."""
    V, F, M, mats = [], [], [], []
    for p in piezas:
        base = len(V); V.extend(tuple(float(x) for x in v) for v in p["v"])
        for f, m in zip(p["f"], p["m"]):
            n = p["mats"][m]
            if n not in mats:
                mats.append(n)
            F.append(tuple(base + i for i in f)); M.append(mats.index(n))
    me = bpy.data.meshes.new(nombre); me.from_pydata(V, [], F)
    for n in mats:
        me.materials.append(bpy.data.materials.get(n) or mat_int(n))
    me.polygons.foreach_set("material_index", M)
    me.update()
    return me


# La verja: dos tiradas de 37 y 51 m. Se parte en tramos iguales de 15 barrotes (2,10 m): los largueros se cortan
# a medio hueco entre barrotes y cada tramo lleva sus barrotes y su trozo de larguero. Los tramos de en medio son todos
# la misma malla; los de los extremos, más cortos, otra.
TRAMOS = {"HOT_Verja_de_hierro": (2.10, 0.055)}   # familia: (largo del tramo en m, medio hueco entre barrotes en m)


def _juntar_piezas(lista):
    V, F, M, mats, obs = [], [], [], [], set()
    for p in lista:
        base = sum(len(v) for v in V); V.append(p["v"])
        for f, m in zip(p["f"], p["m"]):
            n = p["mats"][m]
            if n not in mats:
                mats.append(n)
            F.append(tuple(base + i for i in f)); M.append(mats.index(n))
        obs.update(p["objetos"])
    return dict(v=_np.vstack(V), f=F, m=M, mats=mats, objetos=sorted(obs))


def _tramos(datos, largo, medio):
    """Parte una verja recta (a lo largo de X) en tramos de `largo` m. Los largueros (cajas de 8 vértices más largas que
    un tramo) se cortan; lo que no está en ninguna tirada (las alas junto a los pilares) va como en _partir."""
    partes = _partir(datos, None)
    tiradas = sorted({(round(float(p["v"][:, 0].min()), 3), round(float(p["v"][:, 0].max()), 3)) for p in partes
                      if _np.ptp(p["v"][:, 0]) > largo})
    grupos, resto = {}, []
    for p in partes:
        lo, hi = p["v"].min(0), p["v"].max(0)
        if hi[0] - lo[0] > largo and len(p["v"]) == 8:                       # larguero: un trozo por tramo
            x0, x1 = round(float(lo[0]), 3), round(float(hi[0]), 3); n = int((x1 - x0) // largo)
            cortes = [x0] + [x0 + k * largo - medio for k in range(1, n + 1)] + [x1]
            medio_x = (lo[0] + hi[0]) / 2
            for k in range(len(cortes) - 1):
                if cortes[k + 1] - cortes[k] < 1e-3:
                    continue
                v = p["v"].copy(); v[:, 0] = _np.where(p["v"][:, 0] < medio_x, cortes[k], cortes[k + 1])
                grupos.setdefault(((x0, x1), k), []).append(dict(p, v=v))
            continue
        cx = (lo[0] + hi[0]) / 2
        t = next((t for t in tiradas if t[0] - 0.01 <= cx <= t[1] + 0.01), None)
        if t is None or hi[1] - lo[1] > 0.5:
            resto.append(p); continue
        grupos.setdefault((t, int((lo[0] - t[0] + medio) // largo)), []).append(p)
    piezas = [_juntar_piezas(l) for _, l in sorted(grupos.items())]
    if resto:
        piezas += _partir([(n, _malla_de(n + "_resto", [p for p in resto if n in p["objetos"]])) for n in {o for p in resto for o in p["objetos"]}])
    return piezas


def exportar_arboles():
    """Dónde estaban los árboles muertos de Blender: arboles.json (marco del hotel, m): pie del tronco, altura, copa."""
    dg = bpy.context.evaluated_depsgraph_get(); lista = []
    for o in sorted(bpy.data.objects, key=lambda o: o.name):
        if not _re2.match(ARBOLES, o.name) or o.hide_render:
            continue
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg); me.transform(o.matrix_world)
        v = _np.array([x.co[:] for x in me.vertices]); bpy.data.meshes.remove(me)
        lo, hi = v.min(0), v.max(0)
        if hi[1] < CORTE_Y:                                   # al sur de la verja: fuera del pueblo
            continue
        pie = v[v[:, 2] < lo[2] + 0.6]                        # el arranque del tronco
        cx, cy = pie[:, 0].mean(), pie[:, 1].mean()
        lista.append(dict(nombre=o.name.replace("REA_", ""), pos=[round(float(cx - ORIGEN[0]), 3), round(float(cy - ORIGEN[1]), 3),
                                                                round(float(lo[2] - ORIGEN[2]), 3)],
                          altura=round(float(hi[2] - lo[2]), 2), copa=round(float(max(hi[0] - lo[0], hi[1] - lo[1])), 2)))
    _json2.dump(lista, open(os.path.join(SALIDA, "arboles.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    informe.append("Árboles: %d sitios apuntados en arboles.json (no se exportan)" % len(lista))


# ── HIEDRA → QUIXEL ──────────────────────────────────────────────────────────
# La hiedra de Blender no se exporta como malla: se sustituye por matas de la English Ivy de Quixel. Para cada hoja se
# busca el muro más cercano (a menos de HIEDRA_DIST) y se apunta en una rejilla de HIEDRA_CELDA sobre ese muro: qué
# celdas cubría, cuánta hoja había en cada una y dónde está la cara del muro. importar_hotel.py (hiedra_entradas) llena
# esas celdas con matas de Quixel, pegadas a la pared y de cara afuera.
HIEDRA_CELDA = 0.4               # m
HIEDRA_DIST = 0.6                # m: más lejos de un muro, la hoja no cuenta (suelta)
HIEDRA_MIN = 0.01                # m² de hoja para que una celda cuente
HIEDRA_MUROS = {"Estructura", "Fachada", "Alas_tablones", "Torre", "Porche", "Cubierta", "Escalinata"}


def exportar_hiedra(hojas, muros):
    """hiedra.json (marco del hotel, m): {celda, planos: [{eje, signo, celdas: [[iu, iv, m2, muro], …]}]}. eje = «x» si el muro
    mira al este/oeste (signo +1/−1), «y» si mira al norte/sur; u = la otra coordenada horizontal, v = z; la celda (iu, iv)
    va de iu·celda a (iu+1)·celda; muro = la coordenada (en el eje) de la cara del muro."""
    from mathutils.bvhtree import BVHTree
    vs, fs = [], []
    for me in muros.values():
        b = len(vs); vs += [v.co.copy() for v in me.vertices]; fs += [[b + i for i in p.vertices] for p in me.polygons]
    bvh = BVHTree.FromPolygons(vs, fs)
    planos, sur, sueltas, tumbadas, dentro, hojas_n = {}, 0, 0, 0, 0, 0
    for me in hojas.values():
        n = len(me.polygons); c = _np.empty(n * 3); a = _np.empty(n)
        me.polygons.foreach_get("center", c); me.polygons.foreach_get("area", a)
        for p, ar in zip(c.reshape(-1, 3), a):
            hojas_n += 1
            if p[1] < CORTE_Y - ORIGEN[1]:
                sur += 1; continue
            loc, nor, _, dist = bvh.find_nearest(_mu.Vector(p), HIEDRA_DIST)
            if loc is None:
                sueltas += 1; continue
            ax = max(range(3), key=lambda i: abs(nor[i]))
            if ax == 2:                                   # sobre un alféizar, una cornisa o el tejado
                tumbadas += 1; continue
            signo = 1 if nor[ax] > 0 else -1
            if (p[ax] - loc[ax]) * signo < -0.005:            # detrás de la cara: la hoja atraviesa el muro
                dentro += 1; continue
            u = p[1 - ax]
            clave = ("x" if ax == 0 else "y", signo, int(round(loc[ax] / 0.5)))    # muros paralelos a más de 0,5 m: aparte
            k = (int(_np.floor(u / HIEDRA_CELDA)), int(_np.floor(p[2] / HIEDRA_CELDA)))
            cel = planos.setdefault(clave, {}).setdefault(k, [0.0, -1e9])
            cel[0] += ar; cel[1] = max(cel[1], signo * loc[ax])          # la cara más adelantada del muro en la celda
    # el mismo muro puede caer en dos claves (la cara y los recercos, a pocos cm, a un lado y otro del redondeo): se juntan
    juntos = {}
    for clave in sorted(planos, key=lambda k: -sum(m2 for m2, _ in planos[k].values())):
        cel = planos[clave]; f = float(_np.median([fr for _, fr in cel.values()]))
        r = next((r for r in juntos if r[:2] == clave[:2] and abs(juntos[r][0] - f) < 0.25), None)
        if r is None:
            juntos[clave] = (f, dict(cel)); continue
        for k, (m2, fr) in cel.items():
            o = juntos[r][1].setdefault(k, [0.0, -1e9]); juntos[r][1][k] = [o[0] + m2, max(o[1], fr)]
    planos = {k: c for k, (_, c) in juntos.items()}
    salida = dict(celda=HIEDRA_CELDA, planos=[])
    total = 0
    for (eje, signo, _), cel in sorted(planos.items()):
        celdas = [[iu, iv, round(m2, 4), round(signo * frente, 3)] for (iu, iv), (m2, frente) in sorted(cel.items()) if m2 >= HIEDRA_MIN]
        if celdas:
            salida["planos"].append(dict(eje=eje, signo=signo, celdas=celdas)); total += len(celdas)
    _json2.dump(salida, open(os.path.join(SALIDA, "hiedra.json"), "w", encoding="utf-8"), ensure_ascii=False)
    informe.append("Hiedra: %d hojas → %d celdas de %.1f m en %d muros (hiedra.json); fuera: %d al sur, %d lejos de un muro, %d tumbadas, %d dentro del muro"
                   % (hojas_n, total, HIEDRA_CELDA, len(salida["planos"]), sur, sueltas, tumbadas, dentro))


def exportar_piezas(salida_piezas):
    import shutil, math
    dg = bpy.context.evaluated_depsgraph_get()
    if os.path.isdir(salida_piezas):
        shutil.rmtree(salida_piezas)
    mallas, grupo_de = {}, {}
    for nombre, grupo in MODULAR.items():
        for o in [o for s in GRUPOS[nombre] for o in objetos(s) if o.name not in grupo_de]:
            mallas[o.name] = malla_mundo(o, dg); grupo_de[o.name] = grupo
    import time; t0 = time.time()
    # la hiedra no va por piezas: sólo dónde estaba (hiedra.json), para las matas de Quixel
    hojas = {n: mallas.pop(n) for n in [n for n in mallas if grupo_de[n] == "Hiedra"]}
    exportar_hiedra(hojas, {n: me for n, me in mallas.items() if grupo_de[n] in HIEDRA_MUROS})
    for me in hojas.values():
        bpy.data.meshes.remove(me)
    print("TIEMPO hiedra %.0f s" % (time.time() - t0)); t0 = time.time()
    solapes = separar_coplanares({n: me for n, me in mallas.items() if grupo_de[n] not in SIN_SOLAPES})
    print("TIEMPO solapes %.0f s" % (time.time() - t0))
    informe.append(calcular_hiladas(mallas))
    # objetos que se reparten en dos (canalones / bajantes)
    for nom, (prueba, si, no) in DIVIDIR.items():
        if nom not in mallas:
            continue
        me = mallas.pop(nom); g = grupo_de[nom]
        partes = _partir([(nom, me)], None); bpy.data.meshes.remove(me)
        for nuevo, sel in ((si, [p for p in partes if prueba(p["v"].min(0), p["v"].max(0))]),
                           (no, [p for p in partes if not prueba(p["v"].min(0), p["v"].max(0))])):
            if sel:
                mallas[nuevo] = _malla_de(nuevo, sel); grupo_de[nuevo] = g
    # familias → piezas
    fams = {}
    for nom, me in mallas.items():
        fams.setdefault((grupo_de[nom], familia(nom)), []).append((nom, me))
    unicas, copias = [], []          # unicas: [dict(pieza, grupo, familia, nombre)]; copias: entradas de piezas.json
    por_clave = {}; fuera = 0
    for (grupo, fam), datos in sorted(fams.items()):
        t1 = time.time()
        if fam in TRAMOS:
            partes = _tramos(datos, *TRAMOS[fam])
        else:
            partes = _partir(datos, CERCA[fam] if fam in CERCA else TOQUE, entera=fam in ENTERAS)
        for p in sorted(partes, key=lambda p: tuple(_np.round(_pivote(p["v"]), 2))):
            lo, hi = p["v"].min(0), p["v"].max(0)
            if hi[1] < CORTE_Y - ORIGEN[1]:              # entera al sur de la verja (faroles del camino que ya no está)
                fuera += 1; continue
            k = _clave(p); hallada = None
            for u in por_clave.get(k, []):
                r = _encaja(u["pieza"], p)
                if r is not None:
                    hallada = (u, r); break
            if hallada is None:
                u = dict(pieza=p, grupo=grupo, familia=fam, n=0); unicas.append(u); por_clave.setdefault(k, []).append(u)
                hallada = (u, (0.0, False))
            u, (giro, espejo) = hallada; u["n"] += 1
            copias.append(dict(u=u, pos=[round(float(x), 4) for x in _pivote(p["v"])], giro=giro, espejo=espejo,
                               caja=[[round(float(x), 3) for x in lo], [round(float(x), 3) for x in hi]], objetos=p["objetos"]))
        if time.time() - t1 > 5:
            print("TIEMPO %s %.0f s" % (fam, time.time() - t1))
    # nombres: SM_Hotel_<familia>[_NN] (sin el prefijo HOT_/EXT_/CUB_/REA_)
    cuenta = {}
    for u in unicas:
        cuenta[(u["grupo"], u["familia"])] = cuenta.get((u["grupo"], u["familia"]), 0) + 1
    vistos = {}
    for u in unicas:
        base = "SM_Hotel_" + _re2.sub(r"^(HOT|EXT|CUB|REA)_", "", u["familia"])
        if cuenta[(u["grupo"], u["familia"])] > 1:
            vistos[base] = vistos.get(base, 0) + 1; base += "_%02d" % vistos[base]
        u["nombre"] = base
    t1 = time.time()
    # exportar cada malla única: UV en metros sobre su posición real (la primera copia), luego al origen
    for u in unicas:
        p = u["pieza"]; me = _malla_de(u["nombre"], [p])
        uv_metros(me); u["ladrillo"] = uv_ladrillo_continuo(me)
        me.transform(_mu.Matrix.Translation([-x for x in _pivote(p["v"])]))
        ob = bpy.data.objects.new(u["nombre"], me); bpy.context.scene.collection.objects.link(ob)
        carpeta = os.path.join(salida_piezas, u["grupo"]); os.makedirs(carpeta, exist_ok=True)
        bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.fbx(filepath=os.path.join(carpeta, u["nombre"] + ".fbx"), use_selection=True, apply_unit_scale=True,
                                 apply_scale_options="FBX_SCALE_UNITS", object_types={"MESH"}, mesh_smooth_type="FACE",
                                 add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y")
        bpy.data.objects.remove(ob, do_unlink=True)
    print("TIEMPO exportar %d mallas %.0f s" % (len(unicas), time.time() - t1))
    for me in mallas.values():
        bpy.data.meshes.remove(me)
    # id estable de cada copia (grupo/familia@posición): importar_hotel.py lo usa para respetar lo que se toque a mano
    ids = {}
    for c in copias:
        i = "%s/%s@%.2f,%.2f,%.2f" % (c["u"]["grupo"], c["u"]["familia"], *c["pos"])
        ids[i] = ids.get(i, 0) + 1
        c["id"] = i if ids[i] == 1 else "%s#%d" % (i, ids[i])
    salida = dict(sustituye=sorted(MODULAR), mallas=[dict(nombre=u["nombre"], grupo=u["grupo"], familia=u["familia"], copias=u["n"])
                                                     for u in unicas],
                  copias=[dict(id=c["id"], malla=c["u"]["nombre"], grupo=c["u"]["grupo"], familia=c["u"]["familia"], pos=c["pos"],
                               giro=c["giro"], espejo=c["espejo"], caja=c["caja"], objetos=c["objetos"],
                               **({"escala": c["escala"]} if "escala" in c else {})) for c in copias],
                  solapes=[dict(adelanta=a, sobre=b, m2=round(m2, 3)) for (a, b), m2 in solapes])
    _json2.dump(salida, open(os.path.join(SALIDA, "piezas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    por_grupo = {}
    for c in copias:
        g = por_grupo.setdefault(c["u"]["grupo"], [0, set()]); g[0] += 1; g[1].add(c["u"]["nombre"])
    for g, (n, s) in sorted(por_grupo.items()):
        informe.append("Piezas %s: %d piezas, %d mallas distintas" % (g, n, len(s)))
    informe.append("Piezas: %d piezas, %d mallas (%d quitadas al sur de la verja) · solapes corregidos: %s" % (len(copias), len(unicas), fuera,
                   ", ".join("%s sobre %s (%.2f m²)" % (a, b, m) for (a, b), m in solapes[:12])))


informe = []
for nombre, specs in GRUPOS.items():
    if nombre in MODULAR:                      # éstos salen por piezas (exportar_piezas)
        continue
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

exportar_piezas(os.path.join(SALIDA, "Piezas"))
exportar_arboles()
for _n in MODULAR:                              # las mallas de grupo de antes ya no se usan
    if os.path.exists(os.path.join(SALIDA, _n + ".fbx")):
        os.remove(os.path.join(SALIDA, _n + ".fbx"))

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
