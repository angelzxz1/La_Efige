# -*- coding: utf-8 -*-
"""LA EFIGE · El borde de Oakhaven: bosque, riscos y muro invisible (7-XII-2026, a petición del autor).

El valle lo cierran las montañas del plano (plano_v2.MONTE: un anillo que sube desde 330 m del centro, abierto al
sureste por la carretera y el arroyo). Este script pone en ese anillo:
  · Un BORDE INTERIOR por sectores de 5°: 35 m detrás de lo último del pueblo en esa dirección (calles, casas,
    cementerio, estación…), nunca a menos de 340 m del centro, con un vaivén suave para que no sea un círculo.
  · MURO INVISIBLE 3 m por dentro del borde: cubos ocultos con colisión, 40 m de alto. Corta también la carretera
    (que sigue a la vista y se pierde en la niebla) y el arroyo. Es lo que de verdad impide salir.
  · BOSQUE de carpes (Megaplant «Tree_Hornbeam_01», variantes A–D) con un componente instanciado por variante
    (InstancedSkinnedMeshComponent: miles de árboles en 4 componentes). Denso en los primeros 70 m, más claro monte
    arriba; claros por ruido; ninguno a menos de 11 m de la carretera ni de 7 m del arroyo.
  · RISCOS («Granite Cliff» de Megascans): tramos de pared de roca en el borde, donde el monte es más alto
    (los picos de plano_v2._monte), lejos del paso del sureste; y peñas sueltas más arriba, por encima del bosque.
    «Forest Rock Wall» a los pies de los riscos y sueltas por el bosque.
Las rocas van con instancias de M_Oakhaven_Superficie; los árboles con hijas de sus materiales (para poder ajustarlos).

  py ".../Scripts/borde_oakhaven.py"            lo quita (etiqueta OakhavenBorde) y lo vuelve a poner
  py ".../Scripts/borde_oakhaven.py" quitar     sólo lo quita
Todo es determinista (SEMILLA): volver a ejecutarlo da el mismo bosque.
"""
import json
import math
import os
import random
import sys

import unreal

AQUI = os.path.dirname(os.path.abspath(__file__))
BLOCKOUT = os.path.normpath(os.path.join(AQUI, "..", "Blockout"))
sys.path.insert(0, BLOCKOUT)
import plano_v2 as P  # noqa: E402

ETIQUETA = "OakhavenBorde"
CARPETA = "Oakhaven/Borde"
SEMILLA = 1226
CENTRO = (P.MONTE["cx"], P.MONTE["cy"])         # m (x este, y norte)
SECTORES = 72
R_MIN, HOLGURA, R_MAX = 340.0, 35.0, 600.0       # m
MURO_DENTRO, MURO_ALTO = 3.0, 4000.0             # m, cm
MAPA = 745.0                                     # m: medio lado útil del terreno (1512 m)
BANDA1, PASO1 = 60.0, 11.0                       # bosque denso: ancho y separación (m)
BANDA2, PASO2 = 220.0, 20.0                      # bosque de monte, más claro
# (~2900 árboles. Las copas de Megaplant son «Nanite Assemblies»: cada rama es una pieza, y el motor dibuja como mucho
#  r.Nanite.MaxVisibleAssemblyParts = 262 144 a la vez. Con ~5000 árboles se pasaba. Necesita r.Nanite.AllowAssemblies=1.)
LEJOS_CARRETERA, LEJOS_ARROYO = 11.0, 7.0
CLAROS = -0.55                                   # ruido por debajo de esto: claro sin árboles

ARBOL = "/Game/Megaplant_Library/Tree_Hornbeam/Tree_Hornbeam_01/Tree_Hornbeam_01_%s"
ARBOL_MATS = "/Game/Megaplant_Library/Tree_Hornbeam/Materials/MI_Tree_Hornbeam_01_%s"
VARIANTES = {"A": 0.25, "B": 0.25, "C": 0.25, "D": 0.25}
ROCAS = {
    "Granito": dict(malla="/Game/Fab/Megascans/3D/Granite_Cliff_rivav/Medium/rivav_tier_2/StaticMeshes/rivav_tier_2",
                    tex="/Game/Fab/Megascans/3D/Granite_Cliff_rivav/Medium/rivav_tier_2/Textures/T_rivav_2K_",
                    ancho=29.5, alto=16.3),
    "Pared": dict(malla="/Game/Fab/Megascans/3D/Forest_Rock_Wall_vkyjaataw/Medium/vkyjaataw_tier_2/StaticMeshes/vkyjaataw_tier_2",
                  tex="/Game/Fab/Megascans/3D/Forest_Rock_Wall_vkyjaataw/Medium/vkyjaataw_tier_2/Textures/T_vkyjaataw_2K_",
                  ancho=8.5, alto=4.9),
}
ROCA_MI = dict(Desaturacion=0.35, Brillo=0.85, Rugosidad=1.0, Tiling=1.0, Humedad=0.15)   # piedra natural, algo mojada
MATS = "/Game/Efige/Materiales"
MAESTRO = MATS + "/M_Oakhaven_Superficie"
CUBO = "/Engine/BasicShapes/Cube"

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
AT = unreal.AssetToolsHelpers.get_asset_tools()
MUNDO = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


# ── el pueblo: hasta dónde llega en cada dirección ─────────────────────────
def _puntos(o, out):
    if isinstance(o, dict):
        for v in o.values():
            _puntos(v, out)
    elif isinstance(o, (list, tuple)):
        if len(o) >= 2 and all(isinstance(v, (int, float)) for v in o[:2]) and abs(o[0]) < 900 and abs(o[1]) < 900:
            out.append((float(o[0]), float(o[1])))
        else:
            for v in o:
                _puntos(v, out)


def _densa(pts, paso=5.0):
    out = []
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(bx - ax, by - ay) / paso))
        out += [(ax + (bx - ax) * i / n, ay + (by - ay) * i / n) for i in range(n)]
    return out + [tuple(pts[-1])]


def datos():
    D = json.load(open(os.path.join(BLOCKOUT, "oakhaven.json"), encoding="utf-8"))
    pts = []
    for k in ("casas", "plaza", "placita", "cementerio", "hotel", "estaciones", "lugares"):
        _puntos(D.get(k), pts)
    for k, c in D["calles"].items():
        if k != "carretera":
            pts += _densa(c["pts"])
    carretera = _densa(D["calles"]["carretera"]["pts"], 4.0)
    arroyo = _densa(D["arroyo"], 4.0)
    return pts, carretera, arroyo


def borde_interior(pts):
    fr = [0.0] * SECTORES
    for x, y in pts:
        dx, dy = x - CENTRO[0], y - CENTRO[1]
        s = int((math.atan2(dy, dx) % (2 * math.pi)) / (2 * math.pi) * SECTORES) % SECTORES
        fr[s] = max(fr[s], math.hypot(dx, dy))
    r = [min(R_MAX, max(R_MIN, max(fr[(s + d) % SECTORES] for d in (-1, 0, 1)) + HOLGURA)) for s in range(SECTORES)]
    for _ in range(3):          # suaviza sin acercarse nunca al pueblo
        r = [max(r[s], (r[s - 1] + 2 * r[s] + r[(s + 1) % SECTORES]) / 4) for s in range(SECTORES)]
    return r


def r_borde(r, th):
    """Radio del borde en el ángulo th (interpolado) con un vaivén que sólo lo aleja."""
    f = (th % (2 * math.pi)) / (2 * math.pi) * SECTORES
    i = int(f) % SECTORES; t = f - int(f)
    base = r[i] * (1 - t) + r[(i + 1) % SECTORES] * t
    return base + 7 * (1 + math.sin(5 * th + 1.3)) + 4 * (1 + math.sin(13 * th + 0.4))


def _cerca(x, y, linea, d):
    d2 = d * d
    return any((x - a) ** 2 + (y - b) ** 2 < d2 for a, b in linea)


def ruido(x, y):
    return (math.sin(x * 0.021 + 1.7) * math.cos(y * 0.017 + 0.3) + 0.6 * math.sin((x + y) * 0.043 + 2.2)
            + 0.4 * math.cos((x - 2 * y) * 0.061)) / 2.0


# ── suelo ───────────────────────────────────────────────────────────────────
def suelo(x, y):
    """Cota del landscape (cm) en el punto del plano (m), o None."""
    X, Y = y * 100.0, x * 100.0
    h = unreal.SystemLibrary.line_trace_single(MUNDO, unreal.Vector(X, Y, 50000), unreal.Vector(X, Y, -50000),
                                               unreal.TraceTypeQuery.ECC_VISIBILITY, True, [],
                                               unreal.DrawDebugTrace.NONE, True)
    if not h:
        return None
    t = h.to_tuple()
    if t[9] is None or not isinstance(t[9], unreal.LandscapeProxy):
        return P.cota(x, y) * 100.0
    return t[4].z


# ── materiales ──────────────────────────────────────────────────────────────
def _mi(nombre, carpeta, padre):
    ruta = "%s/%s" % (carpeta, nombre)
    mi = unreal.load_asset(ruta) if EAL.does_asset_exist(ruta) else \
        AT.create_asset(nombre, carpeta, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, padre)
    return mi, ruta


def materiales():
    out = {}
    for nombre, d in ROCAS.items():
        mi, ruta = _mi("MI_Oakhaven_Roca_" + nombre, MATS + "/Borde", unreal.load_asset(MAESTRO))
        for p, suf in (("Albedo", "B"), ("Normal", "N"), ("ORD", "ORM")):
            MEL.set_material_instance_texture_parameter_value(mi, p, unreal.load_asset(d["tex"] + suf))
        for k, v in ROCA_MI.items():
            MEL.set_material_instance_scalar_parameter_value(mi, k, float(v))
        MEL.update_material_instance(mi); EAL.save_asset(ruta, only_if_is_dirty=False)
        out[nombre] = mi
    for parte, nombre in (("Bark", "Corteza"), ("Foliage", "Hoja")):
        mi, ruta = _mi("MI_Oakhaven_Carpe_" + nombre, MATS + "/Borde", unreal.load_asset(ARBOL_MATS % parte))
        MEL.update_material_instance(mi); EAL.save_asset(ruta, only_if_is_dirty=False)
        out[parte] = mi
    return out


# ── colocar ─────────────────────────────────────────────────────────────────
def quitar():
    n = 0
    for a in EAS.get_all_level_actors():
        if unreal.Name(ETIQUETA) in a.tags:
            EAS.destroy_actor(a); n += 1
    unreal.log("Oakhaven · borde: %d actores quitados" % n)


def _actor(a, etiqueta, carpeta):
    a.set_actor_label(etiqueta); a.set_folder_path(CARPETA + "/" + carpeta)
    a.tags = [unreal.Name(ETIQUETA)]
    return a


def roca(nombre, mi, x, y, yaw, esc, hundir, n):
    z = suelo(x, y)
    if z is None:
        return None
    d = ROCAS[nombre]
    a = EAS.spawn_actor_from_object(unreal.load_asset(d["malla"]),
                                    unreal.Vector(y * 100, x * 100, z - hundir * d["alto"] * 100 * esc),
                                    unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
    a.set_actor_scale3d(unreal.Vector(esc, esc, esc))
    a.static_mesh_component.set_material(0, mi)
    return _actor(a, "%s_%03d" % (nombre, n), "Riscos")


def yaw_hacia_centro(x, y):
    """Yaw de Unreal para que el +Y local de la roca mire al centro del valle (la cara de los riscos)."""
    dx, dy = CENTRO[0] - x, CENTRO[1] - y           # plano: x este, y norte
    X, Y = dy, dx                                   # Unreal: X norte, Y este
    return math.degrees(math.atan2(Y, X)) - 90.0


def main():
    quitar()
    rnd = random.Random(SEMILLA)
    pts, carretera, arroyo = datos()
    r = borde_interior(pts)
    mats = materiales()
    paso_sur = math.radians(P.MONTE["rumbo_paso"])
    tarea = unreal.ScopedSlowTask(5, "Oakhaven · borde (bosque, riscos, muro)")
    tarea.make_dialog(True)

    # riscos: en los picos del monte (lejos del paso), un tramo de 3–4 paredes seguidas en el borde
    tarea.enter_progress_frame(1, "Riscos")
    ocupado = []                                    # (x, y, radio) donde no van árboles
    picos = []
    for k in range(360):
        th = math.radians(k)
        mod = 1 + 0.25 * math.sin(3 * th + 0.7) + 0.12 * math.sin(7 * th + 2.1)
        dif = abs(math.degrees(math.atan2(math.sin(th - paso_sur), math.cos(th - paso_sur))))
        if dif > 40:
            picos.append((mod, th))
    picos.sort(reverse=True)
    elegidos = []
    for mod, th in picos:
        if all(abs(math.atan2(math.sin(th - t), math.cos(th - t))) > math.radians(42) for t in elegidos):
            elegidos.append(th)
        if len(elegidos) == 6:
            break
    n_roca = 0
    for th in elegidos:
        rb = r_borde(r, th) + 18
        tramos = rnd.choice((3, 4))
        esc_tramo = rnd.uniform(1.3, 1.7)                   # paredes de 20–28 m de alto
        for j in range(tramos):
            a = th + (j - (tramos - 1) / 2) * (24.0 * esc_tramo / rb)
            x, y = CENTRO[0] + rb * math.cos(a), CENTRO[1] + rb * math.sin(a)
            if _cerca(x, y, carretera, 25) or _cerca(x, y, arroyo, 20):
                continue
            esc = esc_tramo * rnd.uniform(0.9, 1.1)
            if roca("Granito", mats["Granito"], x, y, yaw_hacia_centro(x, y) + rnd.uniform(-12, 12), esc, 0.12, n_roca):
                n_roca += 1; ocupado.append((x, y, 17 * esc))
                for _ in range(2):                  # peñas al pie
                    b = a + rnd.uniform(-0.6, 0.6) * (24.0 / rb)
                    px, py = CENTRO[0] + (rb - rnd.uniform(9, 14)) * math.cos(b), CENTRO[1] + (rb - rnd.uniform(9, 14)) * math.sin(b)
                    if math.hypot(px - CENTRO[0], py - CENTRO[1]) > r_borde(r, b) + 1:
                        if roca("Pared", mats["Pared"], px, py, rnd.uniform(0, 360), rnd.uniform(0.8, 1.4), 0.3, n_roca):
                            n_roca += 1; ocupado.append((px, py, 6))
    # peñas grandes monte arriba, por encima del bosque
    for k in range(14):
        th = rnd.uniform(0, 2 * math.pi)
        dif = abs(math.degrees(math.atan2(math.sin(th - paso_sur), math.cos(th - paso_sur))))
        if dif < 35:
            continue
        rb = r_borde(r, th) + rnd.uniform(130, 240)
        x, y = CENTRO[0] + rb * math.cos(th), CENTRO[1] + rb * math.sin(th)
        if abs(x) > MAPA - 30 or abs(y) > MAPA - 30:
            continue
        esc = rnd.uniform(1.4, 2.2)
        if roca("Granito", mats["Granito"], x, y, yaw_hacia_centro(x, y) + rnd.uniform(-25, 25), esc, 0.3, n_roca):
            n_roca += 1; ocupado.append((x, y, 17 * esc))

    # bosque
    tarea.enter_progress_frame(2, "Bosque")
    filas = {v: [] for v in VARIANTES}
    n_pared = 0
    paso = PASO1
    g = int(MAPA / paso)
    for i in range(-g, g + 1):
        for j in range(-g, g + 1):
            x = i * paso + rnd.uniform(-0.45, 0.45) * paso
            y = j * paso + rnd.uniform(-0.45, 0.45) * paso
            if abs(x) > MAPA or abs(y) > MAPA:
                continue
            dx, dy = x - CENTRO[0], y - CENTRO[1]
            rr = math.hypot(dx, dy); th = math.atan2(dy, dx)
            rb = r_borde(r, th)
            if rr < rb:
                continue
            fondo = rr - rb
            if fondo > BANDA1 + BANDA2:
                continue
            if fondo > BANDA1 and rnd.random() > (PASO1 / PASO2) ** 2:
                continue
            if ruido(x, y) < CLAROS and fondo > 12:
                continue
            if _cerca(x, y, carretera, LEJOS_CARRETERA) or _cerca(x, y, arroyo, LEJOS_ARROYO):
                continue
            if any((x - ox) ** 2 + (y - oy) ** 2 < orad * orad for ox, oy, orad in ocupado):
                continue
            if rnd.random() < 0.012:                 # peña suelta en el bosque
                if roca("Pared", mats["Pared"], x, y, rnd.uniform(0, 360), rnd.uniform(0.7, 1.5), 0.35, 1000 + n_pared):
                    n_pared += 1
                continue
            z = suelo(x, y)
            if z is None:
                continue
            v = rnd.choices(list(VARIANTES), weights=list(VARIANTES.values()))[0]
            esc = rnd.uniform(0.8, 1.15) * (1.1 if fondo > BANDA1 else 1.0)
            t = unreal.Transform(location=unreal.Vector(y * 100, x * 100, z - 30),
                                 rotation=unreal.Rotator(roll=rnd.uniform(-2, 2), pitch=rnd.uniform(-2, 2), yaw=rnd.uniform(0, 360)),
                                 scale=unreal.Vector(esc, esc, esc))
            filas[v].append(t)
    bosque = _actor(EAS.spawn_actor_from_class(unreal.Actor, unreal.Vector(0, 0, 0)), "Bosque_carpes", "Bosque")
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    raiz = sds.k2_gather_subobject_data_for_instance(bosque)[0]
    total = 0
    for v, ts in filas.items():
        h, fallo = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=raiz, new_class=unreal.InstancedSkinnedMeshComponent))
        L = unreal.SubobjectDataBlueprintFunctionLibrary
        c = (getattr(L, "get_associated_object", None) or L.get_object)(L.get_data(h))
        sds.rename_subobject(h, unreal.Text("Carpe_" + v))
        sk = unreal.load_asset(ARBOL % v)
        c.set_editor_property("skinned_asset", sk)
        for i, m in enumerate(sk.materials):
            nombre = str(m.get_editor_property("material_interface").get_name())
            c.set_material(i, mats["Bark"] if "Bark" in nombre else mats["Foliage"])
        c.set_editor_property("cast_shadow", False)
        c.set_collision_profile_name("NoCollision")
        if ts:
            c.add_instances(ts, [0] * len(ts), False, True)
        total += len(ts)

    # muro invisible
    tarea.enter_progress_frame(1, "Muro invisible")
    cubo = unreal.load_asset(CUBO)
    paso_g = 2
    prev = None; n_muro = 0
    for k in range(0, 360 + paso_g, paso_g):
        th = math.radians(k)
        rb = r_borde(r, th) - MURO_DENTRO
        p = (CENTRO[0] + rb * math.cos(th), CENTRO[1] + rb * math.sin(th))
        if prev is not None:
            mx, my = (prev[0] + p[0]) / 2, (prev[1] + p[1]) / 2
            largo = math.hypot(p[0] - prev[0], p[1] - prev[1]) + 1.0
            z = suelo(mx, my) or 0.0
            yaw = math.degrees(math.atan2(p[0] - prev[0], p[1] - prev[1]))     # Unreal: X = norte (y), Y = este (x)
            a = EAS.spawn_actor_from_object(cubo, unreal.Vector(my * 100, mx * 100, z + MURO_ALTO / 2 - 1000),
                                            unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
            a.set_actor_scale3d(unreal.Vector(largo, 1.0, MURO_ALTO / 100))
            c = a.static_mesh_component
            c.set_visibility(False); c.set_editor_property("cast_shadow", False)
            c.set_collision_profile_name("BlockAll")
            a.set_actor_hidden_in_game(True)
            _actor(a, "Muro_invisible_%03d" % n_muro, "Muro_invisible"); n_muro += 1
        prev = p

    tarea.enter_progress_frame(1, "Guardar")
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    unreal.log("Oakhaven · borde: %d árboles (%s), %d riscos y peñas, %d peñas en el bosque, %d tramos de muro; borde interior %.0f–%.0f m"
               % (total, ", ".join("%s %d" % (v, len(t)) for v, t in filas.items()), n_roca, n_pared, n_muro, min(r), max(r)))


if len(sys.argv) > 1 and sys.argv[1] == "quitar":
    quitar()
else:
    main()
