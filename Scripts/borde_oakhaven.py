# -*- coding: utf-8 -*-
"""LA EFIGE · El borde de Oakhaven: bosque denso y muro invisible (7-XII-2026, a petición del autor).

El valle lo cierran las montañas del plano (plano_v2.MONTE: un anillo que sube desde 330 m del centro, abierto al
sureste por la carretera y el arroyo). El autor quiere que lo que no deja pasar sea un BOSQUE DENSO (sin riscos):
  · Un BORDE INTERIOR por sectores de 5°: 35 m detrás de lo último del pueblo en esa dirección (calles, casas,
    cementerio, estación…), nunca a menos de 340 m del centro, con un vaivén suave para que no sea un círculo.
  · MURO INVISIBLE 3 m por dentro del borde: cubos ocultos con colisión, 40 m de alto. Corta también la carretera
    (que sigue a la vista y se pierde en la niebla) y el arroyo. Es lo que de verdad impide salir.
  · BOSQUE de carpes (Megaplant «Tree_Hornbeam_01», variantes A–D) en 4 InstancedSkinnedMeshComponent (uno por
    variante: miles de árboles en 4 componentes, que es lo barato). Por franjas, contadas desde el borde hacia fuera:
      CERRADO  (0–40 m)   un árbol cada ~6 m y SOTOBOSQUE (carpes jóvenes a media escala) entre ellos: a la altura de
                          los ojos no se ve a través; es la pared.
      MEDIO    (40–110 m) cada ~9 m.
      MONTE    (110–260 m) cada ~15 m: la silueta de las laderas que se ve desde el pueblo.
    Claros por ruido sólo en el monte; ninguno a menos de 11 m de la carretera ni de 7 m del arroyo.
Los árboles llevan hijas de sus materiales (MI_Oakhaven_Carpe_*) para poder ajustar el color.
Necesita Nanite Foliage (Project Settings > Rendering; r.Nanite.Foliage=1 en DefaultEngine.ini): sin él las copas
(«Nanite Assemblies») no se dibujan y de lejos no pasan a vóxeles.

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
# franjas desde el borde: (hasta qué fondo en m, separación media en m)
FRANJAS = [(40.0, 6.0), (110.0, 9.0), (260.0, 15.0)]
PASO_BASE = 6.0                                  # rejilla fina; las franjas más claras descartan al azar
SOTO_FONDO, SOTO_PROB, SOTO_ESC = 40.0, 0.75, (0.4, 0.62)   # sotobosque: hasta dónde, cuánto, a qué escala
LEJOS_CARRETERA, LEJOS_ARROYO = 11.0, 7.0
CLAROS = -0.55                                   # ruido por debajo de esto: claro sin árboles

ARBOL = "/Game/Megaplant_Library/Tree_Hornbeam/Tree_Hornbeam_01/Tree_Hornbeam_01_%s"
ARBOL_MATS = "/Game/Megaplant_Library/Tree_Hornbeam/Materials/MI_Tree_Hornbeam_01_%s"
VARIANTES = {"A": 0.25, "B": 0.25, "C": 0.25, "D": 0.25}
MATS = "/Game/Efige/Materiales"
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


def main():
    quitar()
    rnd = random.Random(SEMILLA)
    pts, carretera, arroyo = datos()
    r = borde_interior(pts)
    mats = materiales()
    tarea = unreal.ScopedSlowTask(3, "Oakhaven · borde (bosque, muro)")
    tarea.make_dialog(True)

    # bosque: rejilla fina con vaivén; cada franja se queda con (PASO_BASE / su separación)² de los puntos
    tarea.enter_progress_frame(1, "Bosque")
    filas = {v: [] for v in VARIANTES}
    cuenta = {"cerrado": 0, "medio": 0, "monte": 0, "soto": 0}
    variantes, pesos = list(VARIANTES), list(VARIANTES.values())

    def arbol(x, y, esc):
        z = suelo(x, y)
        if z is None:
            return False
        v = rnd.choices(variantes, weights=pesos)[0]
        filas[v].append(unreal.Transform(location=unreal.Vector(y * 100, x * 100, z - 30),
                                         rotation=unreal.Rotator(roll=rnd.uniform(-2, 2), pitch=rnd.uniform(-2, 2), yaw=rnd.uniform(0, 360)),
                                         scale=unreal.Vector(esc, esc, esc)))
        return True

    g = int(MAPA / PASO_BASE)
    for i in range(-g, g + 1):
        for j in range(-g, g + 1):
            for soto in (False, True):
                off = 0.5 * PASO_BASE if soto else 0.0      # el sotobosque, en los huecos de la rejilla
                x = i * PASO_BASE + off + rnd.uniform(-0.45, 0.45) * PASO_BASE
                y = j * PASO_BASE + off + rnd.uniform(-0.45, 0.45) * PASO_BASE
                if abs(x) > MAPA or abs(y) > MAPA:
                    continue
                dx, dy = x - CENTRO[0], y - CENTRO[1]
                rr = math.hypot(dx, dy)
                fondo = rr - r_borde(r, math.atan2(dy, dx))
                if fondo < 0 or fondo > FRANJAS[-1][0]:
                    continue
                if soto and (fondo > SOTO_FONDO or rnd.random() > SOTO_PROB):
                    continue
                k = next(n for n, (hasta, _) in enumerate(FRANJAS) if fondo <= hasta)
                if not soto and rnd.random() > (PASO_BASE / FRANJAS[k][1]) ** 2:
                    continue
                if k == 2 and ruido(x, y) < CLAROS:
                    continue
                if _cerca(x, y, carretera, LEJOS_CARRETERA) or _cerca(x, y, arroyo, LEJOS_ARROYO):
                    continue
                esc = rnd.uniform(*SOTO_ESC) if soto else rnd.uniform(0.8, 1.15) * (1.1 if k == 2 else 1.0)
                if arbol(x, y, esc):
                    cuenta["soto" if soto else ("cerrado", "medio", "monte")[k]] += 1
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
    unreal.log("Oakhaven · borde: %d árboles (%s; %s), %d tramos de muro; borde interior %.0f–%.0f m"
               % (total, ", ".join("%s %d" % (k, n) for k, n in cuenta.items()),
                  ", ".join("%s %d" % (v, len(t)) for v, t in filas.items()), n_muro, min(r), max(r)))


if len(sys.argv) > 1 and sys.argv[1] == "quitar":
    quitar()
else:
    main()
