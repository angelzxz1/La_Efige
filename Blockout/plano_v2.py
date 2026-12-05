# -*- coding: utf-8 -*-
"""
LA EFIGE · Plano de Oakhaven v2 (5-XII-2026) — PROPUESTA, pendiente del visto bueno del autor
=============================================================================================
Pueblo más compacto (≈ 60 % del plano v1) y con la estructura de un pueblo colonial boyacense
(referencia del autor: Nobsa, Boyacá): cuadrícula de manzanas alrededor de una plaza mayor
cuadrada, casas bajas en hilera con aleros, plaza con árboles y montañas que cierran el valle.

Lo que se conserva del canon y de v1: el roble y el anillo de 8 m en el centro de la plaza; los seis
sectores por las horas del anillo (P1) — cada bocacalle sale hacia su casa —; hotel al norte en una
loma, con 40 m de grava de la verja al portón; ayuntamiento en la esquina noreste de la plaza; la
Cuesta de la Procesión, recta y empinada hacia el noroeste, con la Estación I en el primer recodo,
mano izquierda; San Cipriano y el cementerio en lo alto (la tumba de Margaretha, lo más alto del
pueblo, contra el muro del fondo); la Calle del Tejo bajando hacia el arroyo; una sola carretera,
por el sureste; la placita con la callejuela y la calle del fondo.

Coordenadas: metros, x = este, y = norte, origen = el roble; cotas desde el suelo de la plaza.
Este módulo es Python puro (lo importa el editor). Para regenerar oakhaven.json y el heightmap:
    python plano_v2.py          (necesita numpy y Pillow)
"""
import math, random

# ── RELIEVE ───────────────────────────────────────────────────────────────────
INCLINACION = 0.0105                 # el valle baja suavemente hacia el sureste: z += k·(y − x)
GAUSS = [  # (altura m, cx, cy, sx, sy)
    (14.0,    0, 250, 110, 70),      # loma del hotel
    (32.0, -240, 180, 115, 95),      # cerro Crowe (capilla y cementerio)
    (11.0, -271.5, 228.5, 45, 32),      # coronación, tras el muro del fondo: la tumba de Margaretha queda en lo más alto
    (8.0,   235, 235, 120, 90),      # loma del noreste
    (6.0,  -330, -200, 130, 100),    # lomas de pasto del suroeste
    (-3.0,    0,   0,  55, 55),      # hondonada leve de la plaza (el agua iría al centro: los canales)
    (-5.0,  250, -170, 130, 110),     # el valle se abre al sureste: la estación, por debajo de la plaza
]
ARROYO_HONDO, ARROYO_ANCHO = 4.0, 14.0
# Montañas que cierran el valle: un anillo que empieza a subir a 330 m del centro y llega a ~95 m
# de altura a 640 m. Sólo se abre al sureste, por donde salen la carretera y el arroyo.
MONTE = dict(cx=0.0, cy=20.0, r0=330.0, r1=640.0, alto=95.0, rumbo_paso=-46.0, ancho_paso=26.0, hondo_paso=0.9)

ARROYO = [(-280, 420), (-300, 330), (-318, 240), (-330, 150), (-334, 60), (-328, -20), (-312, -100),
          (-280, -170), (-220, -230), (-140, -268), (-40, -290), (80, -305), (220, -360), (380, -480),
          (560, -640), (760, -800)]

def _segd(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / (vx * vx + vy * vy)))
    return math.hypot(px - (ax + t * vx), py - (ay + t * vy))

def dist_poly(px, py, pts):
    return min(_segd(px, py, *pts[i], *pts[i + 1]) for i in range(len(pts) - 1))

def _monte(x, y):
    M = MONTE
    dx, dy = x - M["cx"], y - M["cy"]
    t = max(0.0, min(1.0, (math.hypot(dx, dy) - M["r0"]) / (M["r1"] - M["r0"])))
    s = t * t * (3 - 2 * t)
    th = math.atan2(dy, dx)
    mod = 1 + 0.25 * math.sin(3 * th + 0.7) + 0.12 * math.sin(7 * th + 2.1)
    dif = math.degrees(math.atan2(math.sin(th - math.radians(M["rumbo_paso"])), math.cos(th - math.radians(M["rumbo_paso"]))))
    paso = 1 - M["hondo_paso"] * math.exp(-(dif / M["ancho_paso"]) ** 2)
    return M["alto"] * s * mod * paso

def _cota0(x, y):
    z = INCLINACION * (y - x)
    for a, cx, cy, sx, sy in GAUSS:
        z += a * math.exp(-(((x - cx) / sx) ** 2 + ((y - cy) / sy) ** 2))
    z -= ARROYO_HONDO * math.exp(-(dist_poly(x, y, ARROYO) / ARROYO_ANCHO) ** 2)
    return z + _monte(x, y)

_Z0 = _cota0(0.0, 0.0)

# Terraza del hotel: la loma se allana para el jardín del modelo de Blender (plano v3), que es plano
# (la grava a −1,50 del suelo de la planta baja). Va de la verja (y 191) a la espalda del patio de carros.
# Fuera del rectángulo el terreno vuelve a la loma en TERRAZA["borde"] m (talud suave).
TERRAZA = dict(x0=-42.0, x1=58.0, y0=189.0, y1=280.0, z=13.5, borde=24.0)

def _terraza_w(dx, dy):
    """Peso 1 dentro de la terraza → 0 a «borde» metros fuera (smoothstep)."""
    T = TERRAZA
    d = math.hypot(dx, dy)
    t = min(1.0, d / T["borde"])
    return 1 - t * t * (3 - 2 * t)

def cota(x, y):
    """x = este, y = norte (m) → cota en m (0 = suelo de la plaza)."""
    T = TERRAZA
    z = _cota0(x, y) - _Z0
    w = _terraza_w(max(T["x0"] - x, 0, x - T["x1"]), max(T["y0"] - y, 0, y - T["y1"]))
    return z + (T["z"] - z) * w

def cota_np(X, Y):
    """La misma cota, vectorizada (para el heightmap)."""
    import numpy as np
    z = INCLINACION * (Y - X)
    for a, cx, cy, sx, sy in GAUSS:
        z = z + a * np.exp(-(((X - cx) / sx) ** 2 + ((Y - cy) / sy) ** 2))
    d = None
    for (ax, ay), (bx, by) in zip(ARROYO[:-1], ARROYO[1:]):
        vx, vy = bx - ax, by - ay
        t = np.clip(((X - ax) * vx + (Y - ay) * vy) / (vx * vx + vy * vy), 0, 1)
        s = np.hypot(X - (ax + t * vx), Y - (ay + t * vy))
        d = s if d is None else np.minimum(d, s)
    z = z - ARROYO_HONDO * np.exp(-(d / ARROYO_ANCHO) ** 2)
    M = MONTE
    dx, dy = X - M["cx"], Y - M["cy"]
    t = np.clip((np.hypot(dx, dy) - M["r0"]) / (M["r1"] - M["r0"]), 0, 1)
    s = t * t * (3 - 2 * t)
    th = np.arctan2(dy, dx)
    mod = 1 + 0.25 * np.sin(3 * th + 0.7) + 0.12 * np.sin(7 * th + 2.1)
    pr = math.radians(M["rumbo_paso"])
    dif = np.degrees(np.arctan2(np.sin(th - pr), np.cos(th - pr)))
    paso = 1 - M["hondo_paso"] * np.exp(-(dif / M["ancho_paso"]) ** 2)
    z = z + M["alto"] * s * mod * paso - _Z0
    T = TERRAZA
    dx = np.maximum(np.maximum(T["x0"] - X, X - T["x1"]), 0)
    dy = np.maximum(np.maximum(T["y0"] - Y, Y - T["y1"]), 0)
    t = np.minimum(1.0, np.hypot(dx, dy) / T["borde"])
    w = 1 - t * t * (3 - 2 * t)
    return z + (T["z"] - z) * w

# ── PLAZA Y SECTORES ──────────────────────────────────────────────────────────
ANILLO_R = 8.0
CASAS_ANILLO = [(12, 0, "HEINRICH", "la mano"), (2, 60, "GILLES", "el cuerno"), (4, 120, "BÁTHORY", "el ojo"),
                (6, 180, "ABRAMOV", "la pezuña"), (8, 240, "VOSS", "la pluma"), (10, 300, "CROWE", "el colmillo")]
PLAZA = [(-36, 36), (36, 36), (36, -36), (-36, -36)]          # plaza mayor: una manzana de 72 × 72 m
PLACITA = [(70, -14), (106, -14), (106, 18), (70, 18)]         # dentro de la manzana al este de la plaza

# ── CALLES ────────────────────────────────────────────────────────────────────
# Cuadrícula: ejes x = −183, −111, −39,5, 0 (La Cuesta / Mercado), 39,5, 111 y la carretera (≈ 198);
# y = −183, −111, −39,5, 39,5, 111. Las seis bocacalles: La Cuesta (12, norte), Calle del Cuerno (2),
# Calle del Ojo (4), Calle del Mercado (6, sur, el bulevar), Calle de la Pluma (8) y la Procesión (10).
P, S, SENDA, CARR = "pri", "sec", "senda", "carretera"
CALLES = {
    "plaza_n":       (P, 6.5, [(-39.5, 39.5), (39.5, 39.5)]),
    "plaza_s":       (P, 6.5, [(-39.5, -39.5), (39.5, -39.5)]),
    "plaza_e":       (P, 6.5, [(39.5, -39.5), (39.5, 39.5)]),
    "plaza_o":       (P, 6.5, [(-39.5, -39.5), (-39.5, 39.5)]),
    "cuesta_hotel":  (P, 7.0, [(0, 39.5), (0, 111), (0, 191)]),
    "calle_mercado": (P, 7.0, [(0, -39.5), (0, -111), (0, -183)]),
    "calle_cuerno":  (P, 6.0, [(39.5, 39.5), (111, 39.5), (198, 39.5)]),
    "calle_ojo":     (P, 6.0, [(39.5, -39.5), (111, -39.5), (198, -39.5)]),
    "calle_pluma":   (P, 6.0, [(-39.5, -39.5), (-111, -39.5), (-183, -39.5), (-232, -58), (-290, -84)]),
    "procesion":     (P, 6.5, [(-39.5, 39.5), (-111, 39.5), (-190, 85)]),
    "calle_e1n":     (S, 5.5, [(39.5, 39.5), (39.5, 111)]),
    "calle_o1n":     (S, 5.5, [(-39.5, 39.5), (-39.5, 111)]),
    "calle_o1s":     (S, 5.5, [(-39.5, -39.5), (-39.5, -111), (-39.5, -183)]),
    "calle_o2":      (S, 5.5, [(-111, -183), (-111, -111), (-111, -39.5), (-111, 39.5), (-111, 111)]),
    "calle_e2":      (S, 5.5, [(111, -183), (111, -111), (111, -39.5), (111, 39.5), (111, 111)]),
    "calle_o3":      (S, 5.5, [(-183, 39.5), (-111, 39.5)]),
    "ronda_o":       (S, 5.5, [(-183, -111), (-183, -39.5), (-183, 39.5), (-165, 70)]),
    "calle_n":       (S, 5.5, [(-111, 111), (-39.5, 111), (0, 111), (39.5, 111), (111, 111), (198, 111)]),
    "calle_s":       (S, 5.5, [(-183, -111), (-111, -111), (-39.5, -111), (0, -111), (111, -111), (218, -111)]),
    "ronda_s":       (S, 5.5, [(-111, -183), (-39.5, -183), (0, -183), (111, -183)]),
    "carretera":     (CARR, 7.5, [(760, -770), (520, -520), (340, -270), (232, -128), (198, -75), (198, 140),
                                  (175, 172), (110, 180), (40, 182), (0, 186)]),
    "callejuela":    (SENDA, 3.2, [(64, 39.5), (64, 18), (76, 8)]),
    "calle_fondo":   (S, 4.0, [(106, 2), (111, 2)]),
    "calle_tejo":    (P, 4.5, [(-283, 159), (-292, 120), (-298, 80), (-300, 52)]),
    "camino_ribera": (SENDA, 3.5, [(-300, 52), (-290, 10), (-292, -40), (-290, -84)]),
    "subida_cem":    (S, 4.0, [(-190, 85), (-209.5, 103.5), (-220, 121.5), (-229, 138)]),   # empieza donde acaba la procesión: cruza el atrio
    "camino_pastos": (SENDA, 3.0, [(-183, -111), (-215, -170), (-260, -215)]),
    "camino_huertas": (SENDA, 3.0, [(0, -183), (50, -215), (120, -235)]),
}
ACERA = {"calle_mercado": 3.2}      # el bulevar; el resto, aceras estrechas
ACERA_DEF = 1.2

def acera(nombre):
    t = CALLES[nombre][0]
    if t in (SENDA,): return 0.0
    return ACERA.get(nombre, ACERA_DEF)

# ── LUGARES ───────────────────────────────────────────────────────────────────
# El hotel con la planta del modelo de Blender (plano v3, 34 × 30,2 m), como se coloca en Unreal
# (Scripts/importar_hotel.py): Blender X → x − 9,8; Blender Y → y + 232 (fachada a la grava en y 232, porche en x 0).
def _hb(x1, x2, y1, y2):   # rectángulo en metros de Blender → plano v2
    return [(round(x1 - 9.8, 1), round(y1 + 232, 1)), (round(x2 - 9.8, 1), round(y1 + 232, 1)),
            (round(x2 - 9.8, 1), round(y2 + 232, 1)), (round(x1 - 9.8, 1), round(y2 + 232, 1))]
HOTEL = dict(
    cuerpo=_hb(0, 34, 0, 16.9),            # cuerpo principal, fachada a la grava
    ala_o=_hb(0, 8.3, 10.45, 30.2),        # ala muerta oeste
    ala_e=_hb(24.5, 34, 10.45, 23.9),      # ala muerta este
    servicio=_hb(8.3, 34, 16.9, 30.2),     # ala de servicio, de una planta, entre las alas
    torre=_hb(13.4, 20.6, -0.4, 8.7),      # torre del reloj (parado a las 5:54)
    porche=_hb(8.0, 11.6, -2.05, 0),
)
CAPILLA = (-214.0, 99.0)          # ancla del conjunto de San Cipriano (= «CAPILLA» de v1)
def _tc(dx, dy): return (round(CAPILLA[0] + dx, 1), round(CAPILLA[1] + dy, 1))
CEMENTERIO = [_tc(-16.5, 39), _tc(13.5, 60), _tc(-9, 127.5), _tc(-58.5, 138), _tc(-94.5, 90), _tc(-58.5, 43.5)]

def _procesion_estaciones():
    (ax, ay), (bx, by) = (-111, 39.5), (-190, 85)
    L = math.hypot(bx - ax, by - ay); ux, uy = (bx - ax) / L, (by - ay) / L
    nx, ny = -uy, ux                 # izquierda de quien sube
    out = [["I", [-113.0, 33.0], "1ª · Voss", "primer recodo, mano izquierda (CAP-01)"]]
    for num, f, lab in (("II", .22, "2ª · Gilles"), ("III", .44, "3ª · Abramov"), ("IV", .66, "4ª · Báthory"),
                        ("V", .84, "5ª · Crowe"), ("—", .96, "hueco de la 6ª")):
        x, y = ax + ux * L * f + nx * 4.6, ay + uy * L * f + ny * 4.6
        nota = "liso; placa «PUESTA POR LA CASA HEI—»" if num == "—" else ("a la altura de los tejos" if num == "II" else "")
        out.append([num, [round(x, 1), round(y, 1)], lab, nota])
    return out, math.degrees(math.atan2(uy, ux))

ESTACIONES, ANG_PROCESION = _procesion_estaciones()

def _estacion_bus():
    (ax, ay), (bx, by) = (340, -270), (232, -128)
    L = math.hypot(bx - ax, by - ay); ux, uy = (bx - ax) / L, (by - ay) / L
    nx, ny = uy, -ux                 # lado este de la carretera
    if nx < 0: nx, ny = -nx, -ny
    ang = math.degrees(math.atan2(uy, ux))
    c = (232.0, -128.0)
    return dict(pos=list(c), ang=round(ang, 1),
                anden=[round(c[0] + nx * 7.8 - ux * 6, 1), round(c[1] + ny * 7.8 - uy * 6, 1)],
                edificio=[round(c[0] + nx * 18.5 + ux * 6, 1), round(c[1] + ny * 18.5 + uy * 6, 1)])

INVERNADEROS = [(n, 38.0, round(-49.2 - (6 - n) * 10.4, 1)) for n in range(6, 0, -1)]   # el 6, el más cercano (P5)
LUGARES = dict(
    hotel=dict(verja=[0, 191], porton=[0, 231], glorieta=[0, 210], explanada=[7, 225], patio_carros=[11.5, 269.4],
               verjas=[[-50, -4], [4, 52]], player_start=[0, 185]),
    ayuntamiento=[53.4, 49.9, 20, 13, 0], piedra_fundacional=[43.6, 43.6],
    estacion=_estacion_bus(),
    invernaderos=[[n, x, y, 56, 9] for n, x, y in INVERNADEROS],
    nave=[18, -145, 22, 58, 0],
    capilla=list(CAPILLA), casa_parroquial=list(_tc(20, 31)),
    arco=list(_tc(-15, 42)), esclusa=list(_tc(-3, 48)), portillo=list(_tc(-69, 60)),
    sepulturero=list(_tc(-25.5, 54)), fosa=list(_tc(-33, 61.5)), tumba=list(_tc(-49.5, 121.5)),
    casa_andrew=[182, 95, 11, 8, 90],
    casa_tejo=[-308, 44, 13, 8, 10], huerto=[-309.5, 24.5, 24, 30, 8],
    tejos=[list(_tc(26, 40)), list(_tc(34, 28)), list(_tc(12, 50)), list(_tc(36, 14)), list(_tc(20, 54)),
           list(_tc(42, 44)), [-136, 63], [-128, 74], [-145, 72], [-292, 100]],
    placita=[88, 2],
)
LUGARES["rotulos"] = [
    [0, 0, "PLAZA MAYOR · EL ROBLE", 22], [53, 50, "Ayuntamiento", 18], [0, 252, "GRAND HOTEL HEINRICH", 40],
    [232, -128, "Estación", 14], [38, -75, "Invernaderos Abramov", 12], [18, -145, "Mercado · botica", 14],
    [CAPILLA[0], CAPILLA[1], "San Cipriano", 24], [LUGARES["casa_parroquial"][0], LUGARES["casa_parroquial"][1], "Casa parroquial", 14],
    [-245, 190, "CEMENTERIO", 14], [LUGARES["tumba"][0], LUGARES["tumba"][1], "Margaretha", 6],
    [-308, 44, "La casa vieja · Calle del Tejo", 12], [182, 95, "Casa de Andrew", 12], [88, 2, "La placita", 8],
    [-150, 62, "Cuesta de la Procesión", 12], [LUGARES["sepulturero"][0], LUGARES["sepulturero"][1], "Sepulturero", 8],
]
LUGARES["comprobar"] = [["roble", 0, 0], ["portón del hotel", 0, 231], ["San Cipriano", CAPILLA[0], CAPILLA[1]],
                        ["tumba de Margaretha", LUGARES["tumba"][0], LUGARES["tumba"][1]], ["estación", 232, -128],
                        ["casa vieja", -308, 44], ["arroyo", -334, 60], ["montaña NE", 450, 400]]

# subsuelo (propuestas de v1 a escala 0,6; la caverna conserva su tamaño)
def _e(pts, f=0.6): return [(round(x * f, 1), round(y * f, 1)) for x, y in pts]
CANALES = {
    "ramal norte · a la casa grande": [(0, 40), (0, 120), (0, 225)],
    "ramal de la iglesia":            [(-38, 22), (-111, 39.5), (-190, 85), (-210, 99)],
    "ramal del cementerio":           [(-34, 28), (-110, 70), (-200, 125), (-217, 147)],
    "ramal del huerto Abramov":       [(0, -40), (0, -110), (18, -145)],
}
CANAL_RASPADO = [(-38, -22), (-64, -37)]
K = dict(anillo=ANILLO_R, colector=40.0, caverna=72.0, raices=46.0, pozo=15.0)


# ── CASAS DE RELLENO ──────────────────────────────────────────────────────────
def _rect(cx, cy, w, d, ang):
    c, s = math.cos(ang), math.sin(ang)
    return [(cx + dx * c - dy * s, cy + dx * s + dy * c) for dx, dy in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]

def _dentro(x, y, Pl):
    ins = False; j = len(Pl) - 1
    for i in range(len(Pl)):
        xi, yi = Pl[i]; xj, yj = Pl[j]
        if (yi > y) != (yj > y) and x < xi + (y - yi) * (xj - xi) / (yj - yi): ins = not ins
        j = i
    return ins

def _reservas():
    R = [("r", (-40, -40, 40, 40)),                       # plaza
         ("r", (-62, 183, 72, 275)),                      # terrenos del hotel
         ("p", [(x + (x - (-240)) * .08, y + (y - 180) * .08) for x, y in CEMENTERIO]),
         ("c", (CAPILLA[0] + 4, CAPILLA[1] + 12, 34)),   # capilla, atrio, casa parroquial, tejos
         ("c", (240, -122, 30)),                          # estación
         ("r", (3.5, -107.5, 68, -43.5)),                 # invernaderos
         ("r", (3.5, -183, 32, -111)),                    # nave Abramov
         ("r", (68, -16, 108, 20)),                       # la placita
         ("r", (43, 43, 64.5, 57.5)),                     # ayuntamiento
         ("c", (182, 95, 10)),                            # casa de Andrew
         ("c", (-306, 38, 30)),                           # casa vieja del Tejo, huerto y baldío
         ]
    return R

def _reservado(x, y, R):
    for t, z in R:
        if t == "r" and z[0] <= x <= z[2] and z[1] <= y <= z[3]: return True
        if t == "c" and math.hypot(x - z[0], y - z[1]) < z[2]: return True
        if t == "p" and _dentro(x, y, z): return True
    return False

def _choca(rect, extra=0.2, salvo=()):
    pts = rect + [(sum(p[0] for p in rect) / 4, sum(p[1] for p in rect) / 4)]
    for k, (t, w, cpts) in CALLES.items():
        if k in salvo: continue
        for x, y in pts:
            if dist_poly(x, y, cpts) < w / 2 + extra: return True
    return False

def _ocupa(rect, ocupado):
    cx = sum(p[0] for p in rect) / 4; cy = sum(p[1] for p in rect) / 4
    r = max(math.hypot(p[0] - cx, p[1] - cy) for p in rect) * 0.8
    for ox, oy, orr in ocupado:
        if math.hypot(cx - ox, cy - oy) < r + orr: return True
    return False

def _altura(rng, x, y):
    r = math.hypot(x, y)
    dos = rng.random() < (0.65 if r < 90 else 0.35 if r < 180 else 0.15)
    return round((6.6 if dos else 3.8) + rng.uniform(-0.2, 0.3), 1)

# manzanas: (calle izq, x izq, calle der, x der, calle abajo, y abajo, calle arriba, y arriba)
MANZANAS = [
    ("calle_o2", -111, "calle_o1n", -39.5, "procesion", 39.5, "calle_n", 111),
    ("calle_o1n", -39.5, "cuesta_hotel", 0, "plaza_n", 39.5, "calle_n", 111),
    ("cuesta_hotel", 0, "calle_e1n", 39.5, "plaza_n", 39.5, "calle_n", 111),
    ("calle_e1n", 39.5, "calle_e2", 111, "calle_cuerno", 39.5, "calle_n", 111),
    ("calle_e2", 111, "carretera", 198, "calle_cuerno", 39.5, "calle_n", 111),
    ("ronda_o", -183, "calle_o2", -111, "calle_pluma", -39.5, "calle_o3", 39.5),
    ("calle_o2", -111, "plaza_o", -39.5, "calle_pluma", -39.5, "procesion", 39.5),
    ("plaza_e", 39.5, "calle_e2", 111, "calle_ojo", -39.5, "calle_cuerno", 39.5),
    ("calle_e2", 111, "carretera", 198, "calle_ojo", -39.5, "calle_cuerno", 39.5),
    ("ronda_o", -183, "calle_o2", -111, "calle_s", -111, "calle_pluma", -39.5),
    ("calle_o2", -111, "calle_o1s", -39.5, "calle_s", -111, "calle_pluma", -39.5),
    ("calle_o1s", -39.5, "calle_mercado", 0, "calle_s", -111, "plaza_s", -39.5),
    ("calle_mercado", 0, "calle_e2", 111, "calle_s", -111, "calle_ojo", -39.5),
    ("calle_e2", 111, "carretera", 198, "calle_s", -111, "calle_ojo", -39.5),
    ("calle_o2", -111, "calle_o1s", -39.5, "ronda_s", -183, "calle_s", -111),
    ("calle_o1s", -39.5, "calle_mercado", 0, "ronda_s", -183, "calle_s", -111),
    ("calle_mercado", 0, "calle_e2", 111, "ronda_s", -183, "calle_s", -111),
]

def _borde(nombre, coord, lado):
    t, w, _ = CALLES[nombre]
    return coord + lado * (w / 2 + acera(nombre))

def casas_en_hilera(rng, R, ocupado):
    """Manzanas: casas bajas en hilera, pegadas, con la fachada a la acera, y el patio dentro."""
    out = []
    for nl, xl, nr, xr, nb, yb, nt, yt in MANZANAS:
        x0, x1 = _borde(nl, xl, 1), _borde(nr, xr, -1)
        y0, y1 = _borde(nb, yb, 1), _borde(nt, yt, -1)
        fondo = {k: rng.uniform(8.0, 11.0) for k in "SNEO"}
        lados = [  # (desde, hasta, función posición(t, ancho, fondo) → (cx, cy, w, d, ang))
            ("S", x0, x1, lambda m, a, f: (m, y0 + f / 2, a, f, 0.0)),
            ("N", x0, x1, lambda m, a, f: (m, y1 - f / 2, a, f, 0.0)),
            ("O", y0 + fondo["S"], y1 - fondo["N"], lambda m, a, f: (x0 + f / 2, m, a, f, math.pi / 2)),
            ("E", y0 + fondo["S"], y1 - fondo["N"], lambda m, a, f: (x1 - f / 2, m, a, f, math.pi / 2)),
        ]
        for lado, a0, a1, pos in lados:
            f = fondo[lado]; s = a0
            while a1 - s > 3.5:
                if rng.random() < 0.06:                      # zaguán o solar: un hueco en la hilera
                    s += rng.uniform(3.0, 4.5); continue
                ancho = rng.uniform(6.5, 11.5)
                if a1 - (s + ancho) < 4.0: ancho = a1 - s    # la última llega a la esquina
                cx, cy, w, d, ang = pos(s + ancho / 2, ancho, f)
                s += ancho
                rect = _rect(cx, cy, w, d, ang)
                if _reservado(cx, cy, R) or _choca(rect, 0.3): continue
                out.append([cx, cy, w, d, ang, _altura(rng, cx, cy), 0]); ocupado.append((cx, cy, 2.0))
        # cobertizos en algunos patios
        for _ in range(rng.choice((0, 0, 1, 2))):
            cx = rng.uniform(x0 + 14, x1 - 14) if x1 - x0 > 30 else None
            cy = rng.uniform(y0 + 14, y1 - 14) if y1 - y0 > 30 else None
            if cx is None or cy is None or _reservado(cx, cy, R): continue
            w, d = rng.uniform(4, 6), rng.uniform(3, 4.5)
            rect = _rect(cx, cy, w, d, 0.0)
            if _ocupa(rect, ocupado): continue
            out.append([cx, cy, w, d, 0.0, round(rng.uniform(2.6, 3.2), 1), 2]); ocupado.append((cx, cy, 3.5))
    return out

# calles de fuera de la cuadrícula: casas sueltas a los lados (nombre, lados, desde, hasta (fracción), prob, k)
SUELTAS = [
    ("procesion", (1, -1), 0.47, 0.82, 0.85, 0), ("cuesta_hotel", (1, -1), 0.50, 0.92, 0.7, 1),
    ("carretera", (1, -1), 0.66, 0.84, 0.5, 1), ("calle_pluma", (1, -1), 0.62, 1.0, 0.55, 1),
    ("calle_tejo", (1, -1), 0.0, 0.55, 0.85, 0), ("ronda_o", (1, -1), 0.0, 0.8, 0.6, 1),
    ("ronda_s", (1, -1), 0.0, 1.0, 0.55, 1), ("calle_n", (1, -1), 0.0, 1.0, 0.5, 1),
    ("calle_s", (1, -1), 0.78, 1.0, 0.6, 1), ("calle_o3", (1, -1), 0.0, 1.0, 0.7, 0),
    ("camino_huertas", (1, -1), 0.0, 0.6, 0.25, 1),
]

def _densa(pts, paso):
    out = [tuple(pts[0])]
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        n = max(1, int(math.ceil(math.hypot(bx - ax, by - ay) / paso)))
        for k in range(1, n + 1):
            out.append((ax + (bx - ax) * k / n, ay + (by - ay) * k / n))
    return out

def casas_sueltas(rng, R, ocupado):
    out = []
    for nombre, lados, f0, f1, prob, k in SUELTAS:
        t, w, pts = CALLES[nombre]
        d = _densa(pts, 1.0); L = len(d)
        for lado in lados:
            i = int(L * f0) + rng.randint(0, 4)
            while i < int(L * f1) - 2:
                (x, y), a, b = d[i], d[max(i - 1, 0)], d[min(i + 1, L - 1)]
                tx, ty = b[0] - a[0], b[1] - a[1]; Lt = math.hypot(tx, ty) or 1
                tx, ty = tx / Lt, ty / Lt; nx, ny = -ty * lado, tx * lado
                ancho = rng.uniform(7, 11) if k == 0 else rng.uniform(9, 13)
                fondo = rng.uniform(7.5, 10) if k == 0 else rng.uniform(8, 11)
                sep = rng.uniform(0.0, 1.5) if k == 0 else rng.uniform(5, 11)
                off = w / 2 + max(acera(nombre), 1.2) + (0.0 if k == 0 else rng.uniform(1.5, 4.5)) + fondo / 2
                cx, cy = x + nx * off, y + ny * off
                ang = math.atan2(ty, tx)
                rect = _rect(cx, cy, ancho, fondo, ang)
                if rng.random() < prob and not _reservado(cx, cy, R) and not _choca(rect, 0.4) and not _ocupa(rect, ocupado):
                    out.append([cx, cy, ancho, fondo, ang, _altura(rng, cx, cy) if k == 0 else round(rng.uniform(3.6, 4.4), 1), k])
                    ocupado.append((cx, cy, math.hypot(ancho, fondo) / 2 * 0.8))
                i += int(ancho + sep)
    return out

def casas(seed=1593):
    """1593: el año de la fundación de Nobsa."""
    rng = random.Random(seed); R = _reservas(); ocupado = []
    lista = casas_en_hilera(rng, R, ocupado) + casas_sueltas(rng, R, ocupado)
    return [[round(cx, 1), round(cy, 1), round(w, 1), round(d, 1), round(a, 3), h, k] for cx, cy, w, d, a, h, k in lista]


# ── EXPORTAR ──────────────────────────────────────────────────────────────────
def datos():
    return dict(
        version=2,
        casas=casas(),
        calles={k: dict(w=w, pts=[list(p) for p in pts], tipo=t, acera=acera(k)) for k, (t, w, pts) in CALLES.items()},
        plaza=PLAZA, placita=PLACITA, arroyo=ARROYO, cementerio=CEMENTERIO, hotel=HOTEL,
        casasAnillo=CASAS_ANILLO, estaciones=ESTACIONES, angProcesion=round(ANG_PROCESION, 1),
        canales=CANALES, canalRaspado=CANAL_RASPADO, k=K, lugares=LUGARES,
    )

def heightmap(ruta, n=1009, paso=1.5):
    """PNG de 16 bits: columna → norte, fila → este; valor = 32768 + 128·cota (Z scale 100)."""
    import numpy as np
    from PIL import Image
    e = (np.arange(n) - (n - 1) / 2) * paso
    norte, este = np.meshgrid(e, e)          # [fila, columna] → fila = este, columna = norte
    z = cota_np(este, norte)
    v = np.clip(np.round(32768 + 128 * z), 0, 65535).astype(np.uint16)
    im = Image.fromarray(v)                  # uint16 → modo «I;16»
    assert im.mode == "I;16", im.mode
    im.save(ruta)
    return float(z.min()), float(z.max())

if __name__ == "__main__":
    import json, os
    aqui = os.path.dirname(os.path.abspath(__file__))
    D = datos()
    json.dump(D, open(os.path.join(aqui, "oakhaven.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    zmin, zmax = heightmap(os.path.join(aqui, "Oakhaven_Heightmap_1009.png"))
    from PIL import Image          # la copia traspuesta, por si el Landscape se importa girado
    Image.open(os.path.join(aqui, "Oakhaven_Heightmap_1009.png")).transpose(Image.Transpose.TRANSPOSE).save(
        os.path.join(aqui, "Oakhaven_Heightmap_1009_TRASPUESTO.png"))
    print("casas:", len(D["casas"]), "· cotas del terreno %.1f … %.1f m" % (zmin, zmax))
    for nombre, x, y in LUGARES["comprobar"]:
        print("  %-20s %+6.1f m" % (nombre, cota(x, y)))
