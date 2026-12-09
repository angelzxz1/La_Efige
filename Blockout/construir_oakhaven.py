# -*- coding: utf-8 -*-
"""
LA EFIGE · Blockout de Oakhaven para Unreal Engine 5.8
=====================================================
Coloca el pueblo entero en bloques a partir de la geometría del plano (plano_v2.py → oakhaven.json):
casas, calles, plaza y roble, hotel, capilla, cementerio, estación, invernaderos, Calle del Tejo,
arroyo, rótulos y un PlayerStart en la verja del hotel. Es idempotente: al volver a ejecutarlo
borra lo que creó antes (etiqueta «OakhavenBlockout») y lo vuelve a colocar.

Ejes (los mismos que el plano):  X de Unreal = norte · Y de Unreal = este · Z = arriba · 1 m = 100 uu.
Origen = el tronco del roble. Cotas: suelo de la plaza = 0.

Uso: Output Log → modo «Python» →   py "RUTA/construir_oakhaven.py"
     (o Tools → Execute Python Script…). Necesita el plugin «Python Editor Script Plugin».
     oakhaven.json tiene que estar en la misma carpeta que este script.
Antes: importar el Landscape (ver LEEME_blockout.md). El script comprueba al final que el
terreno coincide con estas cotas y avisa si está girado o desplazado.
"""
import json, math, os, random
import unreal

ETIQUETA = "OakhavenBlockout"
RAIZ = "Oakhaven"
RUTA_MAT = "/Game/Efige/Blockout/Materiales"
ROTULOS = False   # los rótulos flotantes con el nombre de cada lugar (8-XII: el autor los quita; True para verlos al orientarse)
AQUI = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(AQUI, "oakhaven.json"), encoding="utf-8"))

# ── RELIEVE: la misma función que genera el heightmap (plano_v2.py) ──
import importlib, sys as _sys
if AQUI not in _sys.path: _sys.path.insert(0, AQUI)
import plano_v2
importlib.reload(plano_v2)
cota = plano_v2.cota          # x = este, y = norte (m) → cota en m
L = D["lugares"]

# ── CONVERSIONES ──
def ue(x_este, y_norte, z):
    return unreal.Vector(y_norte * 100.0, x_este * 100.0, z * 100.0)

def yaw_de(ang_mat_deg):
    """Ángulo matemático del plano (desde el este, antihorario) → yaw de Unreal (desde el norte, horario)."""
    return 90.0 - ang_mat_deg

def rect_rot(cx, cy, w, h, ang):
    a = math.radians(ang); c, s = math.cos(a), math.sin(a)
    return [(cx + dx * c - dy * s, cy + dx * s + dy * c) for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]

def rect_de_poligono(p):
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = p
    cx, cy = (x0 + x1 + x2 + x3) / 4, (y0 + y1 + y2 + y3) / 4
    w = math.hypot(x1 - x0, y1 - y0); d = math.hypot(x2 - x1, y2 - y1)
    return cx, cy, w, d, math.degrees(math.atan2(y1 - y0, x1 - x0))

def densa(pts, paso):
    out = [tuple(pts[0])]
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        n = max(1, int(math.ceil(math.hypot(bx - ax, by - ay) / paso)))
        for k in range(1, n + 1):
            out.append((ax + (bx - ax) * k / n, ay + (by - ay) * k / n))
    return out

def dentro(x, y, P):
    ins = False; j = len(P) - 1
    for i in range(len(P)):
        xi, yi = P[i]; xj, yj = P[j]
        if (yi > y) != (yj > y) and x < xi + (y - yi) * (xj - xi) / (yj - yi): ins = not ins
        j = i
    return ins

# ── MALLAS DEL MOTOR Y MATERIALES ──
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
ATOOLS = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary

def _malla(ruta):
    m = unreal.load_asset(ruta)
    bb = m.get_bounding_box()
    mn, mx = bb.min, bb.max
    tam = unreal.Vector(mx.x - mn.x, mx.y - mn.y, mx.z - mn.z)
    centro = unreal.Vector((mx.x + mn.x) / 2, (mx.y + mn.y) / 2, (mx.z + mn.z) / 2)
    return m, tam, centro

CUBO = _malla("/Engine/BasicShapes/Cube.Cube")
CILINDRO = _malla("/Engine/BasicShapes/Cylinder.Cylinder")
CONO = _malla("/Engine/BasicShapes/Cone.Cone")

COLORES = {  # tonos de las paletas de 04-arte, aclarados para que el blockout se lea.
    # Valores lineales: la saturación de la paleta (≤ 12 % en exteriores) se mide en sRGB, como los hex.
    # Plenos sólo hotel (ladrillo del Grand Hotel Heinrich), vidrio y verde (invernaderos y huerto de Margaretha).
    "casa": (0.52, 0.52, 0.50), "casa_res": (0.46, 0.46, 0.45), "tejado": (0.15, 0.138, 0.134), "cobertizo": (0.30, 0.31, 0.32),
    "calle": (0.20, 0.23, 0.26), "carretera": (0.26, 0.28, 0.30), "senda": (0.33, 0.31, 0.27), "plaza": (0.30, 0.33, 0.35),
    "anillo": (0.02, 0.02, 0.03), "roble": (0.01, 0.01, 0.01), "hotel": (0.42, 0.17, 0.13), "hotel_tejado": (0.10, 0.09, 0.10),
    "piedra": (0.45, 0.46, 0.44), "piedra_osc": (0.22, 0.23, 0.22), "civico": (0.48, 0.48, 0.47), "ladrillo": (0.27, 0.27, 0.26),
    "vidrio": (0.30, 0.48, 0.16), "verde": (0.25, 0.40, 0.14), "andrew": (0.42, 0.42, 0.41), "agua": (0.05, 0.12, 0.12),
    "lapida": (0.55, 0.56, 0.55), "tejo": (0.03, 0.05, 0.04), "fosa": (0.0, 0.0, 0.0),
    "suelo": (0.10, 0.10, 0.10),
    # Detalle urbano (detalle_oakhaven.py)
    "acera": (0.27, 0.28, 0.29), "arbol": (0.10, 0.10, 0.09), "hierro": (0.04, 0.04, 0.04), "puerta": (0.05, 0.05, 0.05),
}

def _material_base():
    ruta = RUTA_MAT + "/M_Blockout"
    if unreal.EditorAssetLibrary.does_asset_exist(ruta):
        return unreal.load_asset(ruta)
    mat = ATOOLS.create_asset("M_Blockout", RUTA_MAT, unreal.Material, unreal.MaterialFactoryNew())
    col = MEL.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -400, 0)
    col.set_editor_property("parameter_name", "Color")
    col.set_editor_property("default_value", unreal.LinearColor(0.4, 0.4, 0.4, 1.0))
    MEL.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
    rug = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant, -400, 200)
    rug.set_editor_property("r", 0.9)
    MEL.connect_material_property(rug, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(mat)
    unreal.EditorAssetLibrary.save_asset(ruta)
    return mat

_MATS = {}
def mat(nombre):
    if nombre in _MATS: return _MATS[nombre]
    ruta = "%s/MI_Blockout_%s" % (RUTA_MAT, nombre)
    if unreal.EditorAssetLibrary.does_asset_exist(ruta):
        mi = unreal.load_asset(ruta)
    else:
        mi = ATOOLS.create_asset("MI_Blockout_" + nombre, RUTA_MAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, BASE)
    r, g, b = COLORES[nombre]
    MEL.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(r, g, b, 1.0))
    unreal.EditorAssetLibrary.save_asset(ruta)
    _MATS[nombre] = mi
    return mi

# ── COLOCAR ──
def girar(r, v):
    """Gira el vector v con el rotador r (en UE 5.8 el Rotator de Python ya no tiene rotate_vector)."""
    ML = unreal.MathLibrary
    f, d, a = ML.get_forward_vector(r), ML.get_right_vector(r), ML.get_up_vector(r)
    return unreal.Vector(f.x * v.x + d.x * v.y + a.x * v.z,
                         f.y * v.x + d.y * v.y + a.y * v.z,
                         f.z * v.x + d.z * v.y + a.z * v.z)

CONTADOR = {"n": 0}
def pieza(malla, centro_m, tam_m, rot, material, carpeta, nombre, etiquetas=()):
    """Coloca una malla básica para que su caja ocupe tam_m (metros) centrada en centro_m, con la rotación rot."""
    m, tam, off = malla
    esc = unreal.Vector(tam_m[0] * 100.0 / tam.x, tam_m[1] * 100.0 / tam.y, tam_m[2] * 100.0 / tam.z)
    off_esc = unreal.Vector(off.x * esc.x, off.y * esc.y, off.z * esc.z)
    loc = ue(*centro_m) - girar(rot, off_esc)
    a = EAS.spawn_actor_from_object(m, loc, rot)
    a.set_actor_scale3d(esc)
    a.static_mesh_component.set_material(0, mat(material))
    a.set_actor_label(nombre)
    a.set_folder_path("%s/%s" % (RAIZ, carpeta))
    a.set_editor_property("tags", [unreal.Name(ETIQUETA)] + [unreal.Name(t) for t in etiquetas])
    CONTADOR["n"] += 1
    return a

def rot(yaw=0.0, pitch=0.0, roll=0.0):
    return unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw)

def bloque(cx, cy, w, d, ang, h, tejado, m_muro, m_tejado, carpeta, nombre, hundir=1.2, etiquetas=()):
    """Edificio: caja + tejado. ang = ángulo matemático del lado w. tejado: 'dos' (a dos aguas, 45°), 'cono' o 'plano'."""
    esq = rect_rot(cx, cy, w, d, ang)
    zs = [cota(x, y) for x, y in esq]
    base, techo = min(zs) - hundir, max(zs) + h
    y_ = yaw_de(ang)
    pieza(CUBO, (cx, cy, (base + techo) / 2), (w, d, techo - base), rot(y_), m_muro, carpeta, nombre, etiquetas)
    if tejado == "dos":
        if w >= d:
            s = d / math.sqrt(2); pieza(CUBO, (cx, cy, techo), (w, s, s), rot(y_, roll=45), m_tejado, carpeta, nombre + "_tejado", etiquetas)
        else:
            s = w / math.sqrt(2); pieza(CUBO, (cx, cy, techo), (s, d, s), rot(y_, pitch=45), m_tejado, carpeta, nombre + "_tejado", etiquetas)
    elif tejado == "alero":
        # Tejado de teja a dos aguas (25°), con la cumbrera paralela a la calle (lado w) y alero de 0,8 m
        # que vuela sobre la acera, como en los pueblos boyacenses. Dos faldones y un relleno bajo la cumbrera.
        pend, alero, grueso = math.radians(25), 0.8, 0.25
        sube = d / 2 * math.tan(pend)
        largo = (d / 2 + alero) / math.cos(pend)
        a = math.radians(ang); nx, ny = -math.sin(a), math.cos(a)        # normal al lado w, en el plano
        for lado in (1, -1):
            dist = (d / 2 + alero) / 2
            cx_, cy_ = cx + nx * lado * dist, cy + ny * lado * dist
            cz = techo + sube - math.tan(pend) * dist + grueso / 2
            fuera = unreal.Vector(ny * lado, nx * lado, 0)               # hacia fuera, en ejes de Unreal
            for r_ in (25.0, -25.0):
                ro = rot(y_, roll=r_)
                v = girar(ro, unreal.Vector(0, 1, 0))
                if v.z * (v.x * fuera.x + v.y * fuera.y) < 0: break     # el faldón baja hacia fuera
            pieza(CUBO, (cx_, cy_, cz), (w + 0.4, largo, grueso), ro, m_tejado, carpeta, nombre + "_faldon%+d" % lado, etiquetas)
        s = sube * math.sqrt(2)
        pieza(CUBO, (cx, cy, techo), (w, s, s), rot(y_, roll=45), m_muro, carpeta, nombre + "_hastial", etiquetas)
    elif tejado == "cono":
        lado = max(w, d) * 1.15
        pieza(CONO, (cx, cy, techo + max(w, d) * 0.5), (lado, lado, max(w, d)), rot(y_), m_tejado, carpeta, nombre + "_tejado", etiquetas)
    return techo

def tira(pts, ancho, material, carpeta, nombre, paso=10.0, grosor=0.6, sobre=0.15):
    """Cinta sobre el terreno (calles, arroyo): cajas finas de ≤ paso metros que siguen la pendiente."""
    d = densa(pts, paso)
    for k, ((ax, ay), (bx, by)) in enumerate(zip(d[:-1], d[1:])):
        L = math.hypot(bx - ax, by - ay)
        if L < 0.05: continue
        za, zb = cota(ax, ay), cota(bx, by)
        ang = math.degrees(math.atan2(by - ay, bx - ax))
        incl = math.degrees(math.atan2(zb - za, L))
        pieza(CUBO, ((ax + bx) / 2, (ay + by) / 2, (za + zb) / 2 + sobre - grosor / 2 + 0.3),
              (L + ancho * 0.5, ancho, grosor), rot(yaw_de(ang), pitch=incl), material, carpeta, "%s_%02d" % (nombre, k))

def rotulo(x, y, texto, alto=14.0, tam=900.0, carpeta="Rotulos", color=(1.0, 0.93, 0.75)):
    z = cota(x, y) + alto
    a = EAS.spawn_actor_from_class(unreal.TextRenderActor, ue(x, y, z), rot(180.0))
    c = a.text_render
    try: c.set_text(texto)
    except Exception: c.set_editor_property("text", unreal.Text(texto))
    c.set_editor_property("world_size", tam)
    try: c.set_editor_property("horizontal_alignment", unreal.HorizTextAligment.EHTA_CENTER)
    except Exception: pass
    c.set_editor_property("text_render_color", unreal.Color(r=int(color[0] * 255), g=int(color[1] * 255), b=int(color[2] * 255), a=255))
    a.set_actor_label("Rotulo_" + texto)
    a.set_folder_path("%s/%s" % (RAIZ, carpeta))
    a.set_editor_property("tags", [unreal.Name(ETIQUETA)])
    CONTADOR["n"] += 1

def rotacion_para_eje(dx, dy, dz):
    """Rotador que lleva el eje Z local (el de un cilindro) a la dirección (dx este, dy norte, dz arriba). Lo prueba en el motor."""
    objetivo = unreal.Vector(dy, dx, dz); objetivo = objetivo / objetivo.length()
    mejor, err = None, 9.0
    incl = math.degrees(math.acos(max(-1.0, min(1.0, objetivo.z))))
    rumbo = math.degrees(math.atan2(objetivo.y, objetivo.x))
    for p in (incl, -incl):
        for y_ in (rumbo, rumbo + 180.0):
            r = rot(y_, pitch=p)
            v = girar(r, unreal.Vector(0, 0, 1))
            e = (v - objetivo).length()
            if e < err: mejor, err = r, e
    return mejor

# ── DETALLE URBANO: aceras, callejones, farolas, árboles… como instancias (un actor por tipo) ──
import detalle_oakhaven
importlib.reload(detalle_oakhaven)
RUTA_BP_INST = "/Game/Efige/Blockout/BP_Instancias"
CARPETA_DETALLE = RAIZ + "/Detalle"

def _bp_instancias():
    """Blueprint con un único HierarchicalInstancedStaticMeshComponent: miles de piezas en un actor."""
    EAL = unreal.EditorAssetLibrary
    if EAL.does_asset_exist(RUTA_BP_INST):
        return unreal.load_asset(RUTA_BP_INST)
    f = unreal.BlueprintFactory(); f.set_editor_property("parent_class", unreal.Actor)
    bp = ATOOLS.create_asset("BP_Instancias", "/Game/Efige/Blockout", unreal.Blueprint, f)
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    raiz = sds.k2_gather_subobject_data_for_blueprint(bp)[0]
    h, _ = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=raiz, new_class=unreal.HierarchicalInstancedStaticMeshComponent, blueprint_context=bp))
    sds.rename_subobject(h, unreal.Text("Instancias"))
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    EAL.save_asset(RUTA_BP_INST)
    return bp

def plan_detalle():
    """(piezas, info) del detalle urbano; info["casas_quitadas"] = casas de relleno que pisan los callejones."""
    return detalle_oakhaven.generar(D, cota)

def colocar_detalle(piezas):
    viejos = [a for a in EAS.get_all_level_actors()
              if unreal.Name(ETIQUETA) in list(a.tags) and str(a.get_folder_path()).startswith(CARPETA_DETALLE)]
    if viejos: EAS.destroy_actors(viejos)
    mallas = {"CUBO": CUBO, "CILINDRO": CILINDRO}
    lotes = {}
    for tipo, malla, material, c, t, r in piezas:
        m, tam, off = mallas[malla]
        esc = unreal.Vector(t[0] * 100.0 / tam.x, t[1] * 100.0 / tam.y, t[2] * 100.0 / tam.z)
        ro = rot(yaw_de(r[1]), pitch=r[2], roll=r[3]) if r[0] == "yaw" else rotacion_para_eje(*r[1:])
        loc = ue(*c) - girar(ro, unreal.Vector(off.x * esc.x, off.y * esc.y, off.z * esc.z))
        lotes.setdefault((tipo, malla, material), []).append(unreal.Transform(location=loc, rotation=ro, scale=esc))
    bp = _bp_instancias()
    for (tipo, malla, material), trs in sorted(lotes.items()):
        a = EAS.spawn_actor_from_object(bp, unreal.Vector(0, 0, 0), rot())
        a.set_actor_label("Detalle_%s_%s" % (tipo, material))
        a.set_folder_path(CARPETA_DETALLE)
        a.set_editor_property("tags", [unreal.Name(ETIQUETA), unreal.Name("OakhavenDetalle")])
        ism = a.get_component_by_class(unreal.InstancedStaticMeshComponent)
        ism.set_static_mesh(mallas[malla][0])
        ism.set_material(0, mat(material))
        try:
            ism.add_instances(trs, False, True)
        except Exception:
            for tr in trs: ism.add_instance(tr, True)
        CONTADOR["n"] += 1
    unreal.log("Oakhaven · detalle: %d piezas en %d actores de instancias." % (len(piezas), len(lotes)))
    return len(lotes)

def colocar_casas(info_det):
    """Borra y vuelve a colocar las casas de relleno (carpetas Casas/Casco viejo y Casas/Afueras). Las que pisa un
    callejón no se colocan enteras: van sus trozos (Casa_0123_a, _b), uno a cada lado del pasaje."""
    viejas = [a for a in EAS.get_all_level_actors() if unreal.Name(ETIQUETA) in list(a.tags)
              and (str(a.get_folder_path()).startswith(RAIZ + "/Casas/Casco viejo") or str(a.get_folder_path()).startswith(RAIZ + "/Casas/Afueras"))]
    if viejas: EAS.destroy_actors(viejas)
    quitadas = set(info_det["casas_quitadas"])
    lista = [(n, "", c) for n, c in enumerate(D["casas"]) if n not in quitadas]
    lista += [(n, "_" + suf, c) for n, suf, c in info_det["casas_partidas"]]
    for n, suf, (cx, cy, w, d, ang, h, k) in lista:
        carpeta = "Casas/Casco viejo" if math.hypot(cx, cy) < 200 else "Casas/Afueras"
        if k == 2:
            bloque(cx, cy, w, d, math.degrees(ang), h, "plano", "cobertizo", "cobertizo", carpeta, "Cobertizo_%04d%s" % (n, suf))
        else:
            bloque(cx, cy, w, d, math.degrees(ang), h, "alero", "casa_res" if k == 1 else "casa", "tejado", carpeta, "Casa_%04d%s" % (n, suf))
    unreal.log("Oakhaven · casas: %d colocadas (%d partidas por callejones)." % (len(lista), len(quitadas)))
    return len(lista)

# ── LIMPIAR LO ANTERIOR ──
def limpiar():
    viejos = [a for a in EAS.get_all_level_actors() if unreal.Name(ETIQUETA) in list(a.tags)]
    if viejos:
        EAS.destroy_actors(viejos)
    unreal.log("Oakhaven: borrados %d actores del blockout anterior" % len(viejos))

# ── LUZ: cielo gris «de tapa», sin sol ni sombras (biblia §2.3 y checklist) ──
# Cielo y niebla neutros (saturación 0); el suelo, más oscuro que el cielo. Exposición fija.
LUZ = {
    "sol_lux": 4.0,                      # luz difusa desde arriba: da forma, sin sombra ni disco de sol
    "cielo_intensidad": 1.0,             # SkyLight (captura en tiempo real de la atmósfera gris)
    "niebla_color": (0.36, 0.37, 0.38),  # gris frío, saturación < 5 %
    "niebla_densidad": 0.035,
    "niebla_caida": 0.2,                 # cuánto se aclara con la altura (antes 0,05: tapaba el cielo entero y no dejaba ver las nubes)
    "exposicion": 0.0,                   # sesgo de exposición manual (EV)
    "suelo": (0.10, 0.10, 0.10),         # Landscape: siempre más oscuro que el cielo (sólo si no hay MI_Oakhaven_Terreno)
    # Nubes (volumétricas, material del motor m_SimpleVolumetricCloud): tapa gris con forma, sin claros de cielo azul.
    "nubes_cobertura": 0.35,             # Cloud_GlobalCoverage (−1 despejado … 1 cubierto del todo)
    "nubes_densidad": 0.012,             # Cloud_GlobalDensity
    "nubes_albedo": (0.86, 0.93, 0.92),  # el gris verdoso de #9DA6A5 (saturación ~7 %)
    "nubes_luz": 1.6,                    # cloud_scattered_luminance_scale de la luz: aclara sólo las nubes (con 4 lux, de abajo, se veían negras)
    "nubes_escala": 160.0,               # Layout_CloudGlobalScale: tamaño de las formaciones (más = más grandes)
    "nubes_viento": (0.0, 0.25, 0.0),    # Layout_WindControls: deriva lenta
    "nubes_base_km": 0.9,                # altura de la base de la capa (km): nubes bajas, de tapa
    "nubes_grosor_km": 2.5,
}
TERRENO = "/Game/Efige/Materiales/MI_Oakhaven_Terreno"     # Scripts/material_terreno.py
NUBES = "/Game/Efige/Materiales/MI_Oakhaven_Nubes"

def _prop(obj, nombres, valor):
    for n in nombres:
        try:
            obj.set_editor_property(n, valor); return True
        except Exception:
            pass
    unreal.log_warning("Oakhaven · luz: no se pudo fijar %s en %s" % (nombres, obj.get_name()))
    return False

def _actor_luz(clase, nombre, loc=unreal.Vector(0, 0, 0), r=None):
    a = EAS.spawn_actor_from_class(clase, loc, r or rot())
    a.set_actor_label(nombre); a.set_folder_path(RAIZ + "/Luz"); a.set_editor_property("tags", [unreal.Name(ETIQUETA)])
    return a

def _material_nubes():
    """MI_Oakhaven_Nubes: hija de la instancia de nubes del motor, con los valores de LUZ."""
    MEL = unreal.MaterialEditingLibrary
    if unreal.EditorAssetLibrary.does_asset_exist(NUBES):
        mi = unreal.load_asset(NUBES)
    else:
        carpeta, nombre = NUBES.rsplit("/", 1)
        mi = ATOOLS.create_asset(nombre, carpeta, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, unreal.load_asset("/Engine/EngineSky/VolumetricClouds/m_SimpleVolumetricCloud_Inst"))
    # (hija de la instancia del motor, no del material: ésa trae el tipo de nube y el ruido; sin ellos no sale ninguna)
    for k, v in (("Cloud_GlobalCoverage", LUZ["nubes_cobertura"]), ("Cloud_GlobalDensity", LUZ["nubes_densidad"]),
                 ("Layout_CloudGlobalScale", LUZ["nubes_escala"])):
        MEL.set_material_instance_scalar_parameter_value(mi, k, v)
    MEL.set_material_instance_vector_parameter_value(mi, "Cloud_AlbedoColor", unreal.LinearColor(*LUZ["nubes_albedo"], 1.0))
    MEL.set_material_instance_vector_parameter_value(mi, "Layout_WindControls", unreal.LinearColor(*LUZ["nubes_viento"], 0.0))
    MEL.update_material_instance(mi)
    unreal.EditorAssetLibrary.save_asset(NUBES, only_if_is_dirty=False)
    return mi

def montar_luz():
    """Borra la luz del blockout (carpeta Oakhaven/Luz) y la coloca de nuevo con los valores de LUZ."""
    viejos = [a for a in EAS.get_all_level_actors()
              if unreal.Name(ETIQUETA) in list(a.tags) and str(a.get_folder_path()).startswith(RAIZ + "/Luz")]
    if viejos: EAS.destroy_actors(viejos)
    gris = lambda c: unreal.LinearColor(c[0], c[1], c[2], 1.0)

    # Luz cenital sin sombra: ilumina desde casi la vertical, como una tapa de nubes. Sin disco de sol.
    sol = _actor_luz(unreal.DirectionalLight, "Luz_gris_sin_sombra", unreal.Vector(0, 0, 50000), rot(0, pitch=-75))
    lc = sol.get_component_by_class(unreal.DirectionalLightComponent)
    _prop(lc, ["intensity"], LUZ["sol_lux"]); _prop(lc, ["cast_shadows"], False)
    _prop(lc, ["light_color"], unreal.Color(r=255, g=255, b=255, a=255))
    _prop(lc, ["atmosphere_sun_light"], True)
    _prop(lc, ["atmosphere_sun_disk_color_scale"], unreal.LinearColor(0, 0, 0, 1))
    _prop(lc, ["light_source_angle"], 30.0)

    # Atmósfera con dispersión neutra (sin azul) y mucha bruma: cielo gris uniforme.
    cielo = _actor_luz(unreal.SkyAtmosphere, "Cielo_gris")
    sc = cielo.get_component_by_class(unreal.SkyAtmosphereComponent)
    _prop(sc, ["rayleigh_scattering"], unreal.LinearColor(0.6, 0.6, 0.6, 1.0))
    _prop(sc, ["mie_scattering_scale"], 0.02)
    _prop(sc, ["mie_absorption_scale"], 0.004)
    _prop(sc, ["mie_anisotropy"], 0.2)
    _prop(sc, ["ground_albedo"], unreal.Color(r=60, g=60, b=60, a=255))

    luz_cielo = _actor_luz(unreal.SkyLight, "Luz_cielo")
    slc = luz_cielo.get_component_by_class(unreal.SkyLightComponent)
    _prop(slc, ["real_time_capture"], True); _prop(slc, ["intensity"], LUZ["cielo_intensidad"])
    _prop(slc, ["cast_shadows"], False)

    niebla = _actor_luz(unreal.ExponentialHeightFog, "Niebla_gris")
    fc = niebla.get_component_by_class(unreal.ExponentialHeightFogComponent)
    _prop(fc, ["fog_density"], LUZ["niebla_densidad"]); _prop(fc, ["fog_height_falloff"], LUZ["niebla_caida"])
    _prop(fc, ["fog_inscattering_luminance", "fog_inscattering_color"], gris(LUZ["niebla_color"]))
    _prop(fc, ["sky_atmosphere_ambient_contribution_color_scale"], unreal.LinearColor(0, 0, 0, 1))
    _prop(fc, ["fog_max_opacity"], 1.0); _prop(fc, ["start_distance"], 0.0)
    _prop(fc, ["directional_inscattering_luminance", "directional_inscattering_color"], unreal.LinearColor(0, 0, 0, 1))

    # Exposición fija: el gris no se aclara solo al mirar al suelo ni se oscurece al mirar al cielo.
    pp = _actor_luz(unreal.PostProcessVolume, "Exposicion_fija")
    pp.set_editor_property("unbound", True)
    s = pp.settings
    for k, v in (("override_auto_exposure_method", True), ("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL),
                 ("override_auto_exposure_apply_physical_camera_exposure", True), ("auto_exposure_apply_physical_camera_exposure", False),
                 ("override_auto_exposure_bias", True), ("auto_exposure_bias", LUZ["exposicion"]),
                 # Luz y cristal (biblia): el vidrio translúcido sólo refleja la sala con los reflejos de capa frontal
                 # de Lumen; sin ellos, de noche con la lámpara encendida el ventanal no haría de espejo.
                 ("override_lumen_front_layer_translucency_reflections", True),
                 ("lumen_front_layer_translucency_reflections", True)):
        _prop(s, [k], v)
    pp.set_editor_property("settings", s)

    # Nubes volumétricas: la tapa gris tiene forma (biblia: cielo gris «de tapa»; sin sol, sin estrellas, sin claros).
    nubes = _actor_luz(unreal.VolumetricCloud, "Nubes")
    nc = nubes.get_component_by_class(unreal.VolumetricCloudComponent)
    _prop(nc, ["material"], _material_nubes())
    _prop(nc, ["layer_bottom_altitude"], LUZ["nubes_base_km"]); _prop(nc, ["layer_height"], LUZ["nubes_grosor_km"])
    _prop(lc, ["cast_cloud_shadows"], False)          # sin sombras en el suelo, tampoco de nubes
    _prop(lc, ["cloud_scattered_luminance_scale"], unreal.LinearColor(LUZ["nubes_luz"], LUZ["nubes_luz"], LUZ["nubes_luz"], 1.0))

    # El suelo: el material del terreno (material_terreno.py) o, si aún no está, el de blockout oscuro.
    suelo = unreal.load_asset(TERRENO) if unreal.EditorAssetLibrary.does_asset_exist(TERRENO) else mat("suelo")
    for ls in [a for a in EAS.get_all_level_actors() if isinstance(a, unreal.LandscapeProxy)]:
        _prop(ls, ["landscape_material"], suelo)
    unreal.log("Oakhaven · luz gris montada (sin sombras, sin disco de sol, exposición fija).")

# ── EL PUEBLO ──
def construir():
    # Primero el terreno: si no está o no coincide, no se toca nada (ni se borra el blockout anterior).
    if not comprobar_terreno():
        unreal.log_error("Oakhaven · construcción CANCELADA: el terreno no pasa la comprobación. No se ha borrado ni colocado nada.")
        return
    global BASE
    BASE = _material_base()   # sólo crea M_Blockout si no existe todavía
    limpiar()
    casas = D["casas"]
    detalle, info_det = plan_detalle()
    tareas = 14
    with unreal.ScopedSlowTask(tareas, "Levantando Oakhaven…") as tarea:
        tarea.make_dialog(True)

        tarea.enter_progress_frame(1, "Calles y arroyo")
        for k, c in D["calles"].items():
            m = {"carretera": "carretera", "senda": "senda"}.get(c["tipo"], "calle")
            ancho = c["w"] * (0.75 if c["tipo"] == "senda" else 1.0)
            tira(c["pts"], ancho, m, "Calles", k)
        tira(D["arroyo"], 6.0, "agua", "Arroyo", "arroyo", paso=14.0, grosor=0.4, sobre=-0.1)

        tarea.enter_progress_frame(1, "Plaza y roble")
        z_plaza = max(cota(x, y) for x, y in D["plaza"]) + 0.35
        xs = [p[0] for p in D["plaza"]]; ys = [p[1] for p in D["plaza"]]
        pieza(CUBO, (0, 0, z_plaza - 1.5), (max(xs) - min(xs), max(ys) - min(ys), 3.0), rot(), "plaza", "Plaza", "Plaza_Mayor")
        pieza(CILINDRO, (0, 0, z_plaza + 0.05), (2 * D["k"]["anillo"], 2 * D["k"]["anillo"], 0.1), rot(), "anillo", "Plaza", "Anillo_8m")
        for hora, rb, casa, ofr in D["casasAnillo"]:
            x, y = 6.8 * math.sin(math.radians(rb)), 6.8 * math.cos(math.radians(rb))
            pieza(CUBO, (x, y, z_plaza + 0.12), (1.4, 1.4, 0.14), rot(rb), "piedra", "Plaza", "Adoquin_%s_%s" % (hora, casa))
        pieza(CILINDRO, (0, 0, z_plaza + 3.5), (2.6, 2.6, 7.0), rot(), "roble", "Plaza", "Roble_tronco")
        for i in range(6):
            rb = i * 60 + 17; t = 30 + (i % 2) * 9
            dx = math.sin(math.radians(t)) * math.sin(math.radians(rb)); dy = math.sin(math.radians(t)) * math.cos(math.radians(rb)); dz = math.cos(math.radians(t))
            largo = 9.0 if i not in (0, 5) else 7.0
            c = (dx * largo / 2, dy * largo / 2, z_plaza + 6.5 + dz * largo / 2)
            pieza(CILINDRO, c, (0.9, 0.9, largo), rotacion_para_eje(dx, dy, dz), "roble", "Plaza", "Roble_dedo_%d" % (i + 1))
        ax_, ay_, aw, ad, aa = L["ayuntamiento"]
        bloque(ax_, ay_, aw, ad, aa, 11, "alero", "civico", "piedra_osc", "Plaza", "Ayuntamiento")
        px_, py_ = L["piedra_fundacional"]
        pieza(CUBO, (px_ + 0.4, py_ + 0.4, cota(px_, py_) + 0.6), (0.9, 0.9, 1.2), rot(45), "piedra_osc", "Plaza", "Piedra_fundacional")
        cx, cy, w, d, a = rect_de_poligono(D["placita"])
        pieza(CUBO, (cx, cy, cota(cx, cy) + 0.1), (w, d, 0.5), rot(yaw_de(a)), "plaza", "Plaza", "Placita")

        tarea.enter_progress_frame(4, "Casas (%d)" % len(casas))
        colocar_casas(info_det)

        tarea.enter_progress_frame(1, "Grand Hotel Heinrich")
        H = D["hotel"]; LH = L["hotel"]
        # Si ya está importado el hotel de Blender (Scripts/importar_hotel.py), el blockout no lo dibuja.
        hotel_real = unreal.EditorAssetLibrary.does_asset_exist("/Game/Efige/Hotel/Mallas/SM_Hotel_Fachada")
        if not hotel_real:
            for parte, h, tej in (("cuerpo", 14, "dos"), ("ala_o", 11.5, "dos"), ("ala_e", 11.5, "dos"), ("servicio", 8, "dos")):
                cx, cy, w, d, a = rect_de_poligono(H[parte])
                bloque(cx, cy, w, d, a, h, tej, "hotel", "hotel_tejado", "Hotel", "Hotel_" + parte)
            cx, cy, w, d, a = rect_de_poligono(H["torre"]); bloque(cx, cy, w, d, a, 27, "cono", "hotel", "hotel_tejado", "Hotel", "Hotel_torre_5_54")
            cx, cy, w, d, a = rect_de_poligono(H["porche"]); bloque(cx, cy, w, d, a, 4.5, "plano", "piedra", "piedra", "Hotel", "Hotel_porche")
            tira([LH["verja"], LH["porton"]], 2.6, "senda", "Hotel", "Grava_40m", paso=5)
            gx, gy = LH["glorieta"]
            pieza(CILINDRO, (gx, gy, cota(gx, gy) + 0.15), (20, 20, 0.6), rot(), "senda", "Hotel", "Glorieta")
            pieza(CILINDRO, (gx, gy, cota(gx, gy) + 0.7), (3.2, 3.2, 1.2), rot(), "piedra", "Hotel", "Fuente_seca")
            ex_, ey_ = LH["explanada"]
            pieza(CUBO, (ex_, ey_, cota(ex_, ey_) + 0.2), (70, 16, 0.6), rot(), "senda", "Hotel", "Explanada_carruajes")
            for a_, b_ in LH["verjas"]:
                bloque((a_ + b_) / 2, LH["verja"][1], b_ - a_, 0.5, 0, 2.2, "plano", "hotel_tejado", "hotel_tejado", "Hotel", "Verja_%d" % a_, hundir=0.5)

        tarea.enter_progress_frame(1, "Estación")
        E = L["estacion"]; angE = E["ang"]
        cx, cy = E["edificio"]; bloque(cx, cy, 34, 12, angE, 5, "alero", "civico", "piedra_osc", "Estacion", "Estacion_edificio")
        marq = rect_rot(E["anden"][0], E["anden"][1], 40, 7, angE); zm = max(cota(x, y) for x, y in marq) + 4.2
        cx, cy, w, d, a = rect_de_poligono(marq)
        pieza(CUBO, (cx, cy, zm), (w, d, 0.4), rot(yaw_de(a)), "piedra_osc", "Estacion", "Marquesina")
        for i, (x, y) in enumerate(marq):
            pieza(CUBO, (x, y, (cota(x, y) + zm) / 2), (0.4, 0.4, zm - cota(x, y)), rot(), "piedra_osc", "Estacion", "Poste_%d" % i)
        pieza(CUBO, (cx, cy, cota(cx, cy) + 0.3), (40, 7, 0.6), rot(yaw_de(angE)), "plaza", "Estacion", "Anden")

        tarea.enter_progress_frame(1, "Invernaderos Abramov")
        nx_, ny_, nw, nd, na = L["nave"]
        bloque(nx_, ny_, nw, nd, na, 7.5, "plano", "ladrillo", "piedra_osc", "Invernaderos", "Nave_mercado_botica")
        for n, x, y, w, d in L["invernaderos"]:
            bloque(x, y, w, d, 0, 3.2, "dos", "vidrio", "vidrio", "Invernaderos", "Invernadero_%d" % n, etiquetas=("invernadero",))

        tarea.enter_progress_frame(1, "Procesión y San Cipriano")
        angP = D["angProcesion"] - 180.0          # las piezas de la capilla y las estaciones, alineadas con la cuesta
        for num, (x, y), lab, nota in D["estaciones"]:
            nombre = "Estacion_procesion_" + ("hueco_6" if num == "—" else num)
            bloque(x, y, 1.4, 0.6, angP, 2.6 if num != "—" else 2.2, "plano", "piedra", "piedra", "Procesion", nombre, hundir=0.3)
        CX, CY = L["capilla"]
        def cap(dx, dy): return CX + dx, CY + dy     # desplazamientos de v1 respecto al ancla de la capilla
        bloque(*cap(-4, 2), 26, 11, angP, 9, "dos", "piedra", "piedra_osc", "San Cipriano", "Capilla_nave")
        bloque(*cap(-6, 1), 6, 17, angP, 8, "dos", "piedra", "piedra_osc", "San Cipriano", "Capilla_crucero")
        bloque(*cap(7.3, -4.5), 1.2, 5, angP, 17, "plano", "piedra", "piedra", "San Cipriano", "Espadana")
        bloque(*cap(11.5, -6.7), 4.5, 5, angP, 1.1, "plano", "piedra", "piedra", "San Cipriano", "Seis_escalones", hundir=0.5)
        px_, py_ = L["casa_parroquial"]
        bloque(px_, py_, 15, 10, angP + 60, 7, "alero", "casa", "tejado", "San Cipriano", "Casa_parroquial")
        x, y = cap(18, -10)
        pieza(CUBO, (x, y, cota(x, y) + 0.15), (22, 16, 0.6), rot(yaw_de(angP)), "plaza", "San Cipriano", "Atrio")
        for i, (x, y) in enumerate(L["tejos"]):
            pieza(CONO, (x, y, cota(x, y) + 4.3), (5.2, 5.2, 9.0), rot(), "tejo", "Tejos", "Tejo_%02d" % i)

        tarea.enter_progress_frame(1, "Cementerio")
        C = D["cementerio"]
        arco, portillo = L["arco"], L["portillo"]
        for i in range(len(C)):
            seg = densa([C[i], C[(i + 1) % len(C)]], 4.0)
            for k, ((ax, ay), (bx, by)) in enumerate(zip(seg[:-1], seg[1:])):
                mx_, my_ = (ax + bx) / 2, (ay + by) / 2
                if math.hypot(mx_ - arco[0], my_ - arco[1]) < 3 or math.hypot(mx_ - portillo[0], my_ - portillo[1]) < 2.5: continue
                ang = math.degrees(math.atan2(by - ay, bx - ax))
                bloque(mx_, my_, math.hypot(bx - ax, by - ay) + 0.3, 0.6, ang, 2.4, "plano", "piedra", "piedra", "Cementerio/Muro", "Muro_%d_%02d" % (i, k), hundir=0.6)
        ang_arco = math.degrees(math.atan2(C[1][1] - C[0][1], C[1][0] - C[0][0]))      # el lado del muro donde está el arco
        ca, sa = math.cos(math.radians(ang_arco)), math.sin(math.radians(ang_arco))
        za = cota(*arco)
        for dx in (-2.6, 2.6):
            pieza(CUBO, (arco[0] + dx * ca, arco[1] + dx * sa, za + 1.8), (0.7, 0.7, 5.6), rot(yaw_de(ang_arco)), "hotel_tejado", "Cementerio", "Arco_DESCANSO_pilar")
        pieza(CUBO, (arco[0], arco[1], za + 4.55), (6.2, 0.5, 0.7), rot(yaw_de(ang_arco)), "hotel_tejado", "Cementerio", "Arco_DESCANSO")
        sx_, sy_ = L["sepulturero"]; bloque(sx_, sy_, 8, 5, 30, 3, "dos", "cobertizo", "tejado", "Cementerio", "Cobertizo_sepulturero")
        ex_, ey_ = L["esclusa"]; bloque(ex_, ey_, 4, 4, 30, 2.6, "dos", "piedra", "piedra_osc", "Cementerio", "Caseta_esclusa")
        fx_, fy_ = L["fosa"]; pieza(CUBO, (fx_, fy_, cota(fx_, fy_) - 0.9), (1.6, 2.4, 2.0), rot(yaw_de(30)), "fosa", "Cementerio", "La_fosa_siempre_abierta")
        tx_, ty_ = L["tumba"]; pieza(CUBO, (tx_, ty_, cota(tx_, ty_) + 0.15), (2.4, 4.0, 0.5), rot(yaw_de(18)), "verde", "Cementerio", "Tumba_de_Margaretha")
        ccx = sum(p[0] for p in C) / len(C); ccy = sum(p[1] for p in C) / len(C)
        rl = random.Random(1234); Cin = [(a * 0.96 + ccx * 0.04, b * 0.96 + ccy * 0.04) for a, b in C]; n = 0
        for gx in range(int(min(p[0] for p in C)), int(max(p[0] for p in C)), 5):
            for gy in range(int(min(p[1] for p in C)), int(max(p[1] for p in C)), 6):
                x = gx + (rl.random() - 0.5) * 1.5
                if dentro(x, gy, Cin) and rl.random() < 0.65 and math.hypot(x - tx_, gy - ty_) > 10 and math.hypot(x - sx_, gy - sy_) > 8:
                    pieza(CUBO, (x, gy, cota(x, gy) + 0.5), (0.8, 0.25, 1.2), rot(yaw_de(30 + (rl.random() - 0.5) * 16)), "lapida", "Cementerio/Lapidas", "Lapida_%03d" % n); n += 1

        tarea.enter_progress_frame(1, "Casas con nombre")
        bloque(*L["casa_andrew"], 6, "alero", "andrew", "tejado", "Casas con nombre", "Casa_de_Andrew")
        bloque(*L["casa_tejo"], 3.4, "dos", "casa", "tejado", "Casas con nombre", "Casa_vieja_Calle_del_Tejo")
        hx_, hy_, hw, hd, ha = L["huerto"]
        pieza(CUBO, (hx_, hy_, cota(hx_, hy_) + 0.2), (hw, hd, 0.6), rot(yaw_de(ha)), "verde", "Casas con nombre", "Huerto_de_Margaretha")

        tarea.enter_progress_frame(1, "Rótulos, luz y PlayerStart")
        for x, y, t, alto in (L["rotulos"] if ROTULOS else []):
            rotulo(x, y, t, alto, 900 if t.isupper() else 600)
        montar_luz()
        tarea.enter_progress_frame(1, "Detalle urbano")
        colocar_detalle(detalle)
        psx, psy = LH["player_start"]
        ps = EAS.spawn_actor_from_class(unreal.PlayerStart, ue(psx, psy, cota(psx, psy) + 1.2), rot(0))
        ps.set_actor_label("PlayerStart_verja_del_hotel"); ps.set_folder_path(RAIZ); ps.set_editor_property("tags", [unreal.Name(ETIQUETA)])

    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    unreal.log("Oakhaven: %d piezas colocadas." % CONTADOR["n"])

# ── COMPROBACIÓN DEL LANDSCAPE ──
def comprobar_terreno():
    try:
        mundo = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    except Exception:
        mundo = unreal.EditorLevelLibrary.get_editor_world()
    puntos = [tuple(p) for p in L["comprobar"]]
    canal = getattr(unreal.TraceTypeQuery, "ECC_VISIBILITY", None) or unreal.TraceTypeQuery.TRACE_TYPE_QUERY1
    ignorar = [a for a in EAS.get_all_level_actors()                                          # el rayo atraviesa el blockout
               if unreal.Name(ETIQUETA) in list(a.tags) or unreal.Name("OakhavenHotel") in list(a.tags)]   # y el hotel importado
    errores = []      # diferencia de cota en los puntos que sí tocan el Landscape
    sin_terreno = []  # puntos sin suelo, o cuyo suelo no es el Landscape
    for nombre, x, y in puntos:
        ini = ue(x, y, 400); fin = ue(x, y, -400)
        hit = unreal.SystemLibrary.line_trace_single(mundo, ini, fin, canal, False, ignorar,
                                                     unreal.DrawDebugTrace.NONE, True)
        if isinstance(hit, tuple):
            hit = hit[1] if len(hit) > 1 and hit[0] else None
        if not hit:
            unreal.log_warning("Oakhaven · %-20s SIN SUELO. ¿Falta importar el Landscape?" % nombre)
            sin_terreno.append(nombre); continue
        datos = hit.to_tuple(); z = None; actor = None
        for v in datos:
            if z is None and isinstance(v, unreal.Vector): z = v.z / 100.0
            if actor is None and isinstance(v, unreal.Actor): actor = v
        if actor is None or not isinstance(actor, unreal.LandscapeProxy):
            quien = actor.get_actor_label() if actor is not None else "?"
            unreal.log_warning("Oakhaven · %-20s el rayo toca «%s», no el Landscape." % (nombre, quien))
            sin_terreno.append(nombre); continue
        esperado = cota(x, y)
        errores.append(abs(z - esperado))
        unreal.log("Oakhaven · %-20s terreno %+7.2f m · esperado %+7.2f m" % (nombre, z, esperado))
    if sin_terreno:
        unreal.log_error("Oakhaven · NO HAY TERRENO en %d de %d puntos (%s). Importa el Landscape (LEEME_blockout.md) "
                         "con Location 0,0,0 y Scale 150/150/100." % (len(sin_terreno), len(puntos), ", ".join(sin_terreno)))
        return False
    peor = max(errores)
    if peor < 1.0:
        unreal.log("Oakhaven · TERRENO CORRECTO en los %d puntos (error máximo %.2f m)." % (len(puntos), peor))
        return True
    unreal.log_error("Oakhaven · EL TERRENO NO COINCIDE (error máximo %.1f m). Si el relieve parece girado, vuelve a importar "
                     "Oakhaven_Heightmap_1009_TRASPUESTO.png. Si está desplazado, comprueba Location 0,0,0 y Scale 150/150/100." % peor)
    return False

# Desde el Output Log: py ".../construir_oakhaven.py"            → construye todo
#                     py ".../construir_oakhaven.py" comprobar  → sólo comprueba el terreno
import sys
def _en_play():
    try:
        return unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor()
    except Exception:
        return False

if _en_play():
    # En Play, las funciones de assets no responden: el script creería que M_Blockout no existe e intentaría crearlo.
    unreal.log_error("Oakhaven · el editor está en Play. Para la partida (Esc) y vuelve a ejecutar el script. No se ha tocado nada.")
elif len(sys.argv) > 1 and sys.argv[1] == "comprobar":
    comprobar_terreno()
elif len(sys.argv) > 1 and sys.argv[1] == "luz":   # py ".../construir_oakhaven.py" luz → sólo rehace la luz
    BASE = _material_base()
    montar_luz()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
elif len(sys.argv) > 1 and sys.argv[1] == "detalle":   # py ".../construir_oakhaven.py" detalle → sólo rehace el detalle urbano
    BASE = _material_base()
    piezas, info = plan_detalle()
    with unreal.ScopedSlowTask(2, "Detalle urbano de Oakhaven…") as tarea:
        tarea.make_dialog(True)
        tarea.enter_progress_frame(1, "Casas"); colocar_casas(info)
        tarea.enter_progress_frame(1, "Detalle"); colocar_detalle(piezas)
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    unreal.log("Oakhaven · detalle: %d callejones, %d árboles." % (info["callejones"], info["arboles"]))
elif len(sys.argv) > 1 and sys.argv[1] == "colores":   # py ".../construir_oakhaven.py" colores → aplica COLORES a los MI_Blockout_*
    BASE = _material_base()
    for nombre in COLORES:
        mat(nombre)
    unreal.log("Oakhaven · colores actualizados: %d materiales." % len(COLORES))
else:
    construir()
